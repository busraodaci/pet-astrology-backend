"""
Authentication & User Management Routes for FastAPI/MongoDB
APIRouter prefix: /auth

Endpoints:
POST /api/auth/register        - Create new account (sends verification code)
POST /api/auth/verify-email    - Verify email with 6-digit code, returns JWT
POST /api/auth/resend-code     - Resend verification code
POST /api/auth/login           - Login with email/password (blocked if unverified)
GET  /api/auth/profile         - Get current user profile
PUT  /api/auth/profile         - Update profile (first name, preferences; NOT email)
POST /api/auth/change-email/request - {new_email, password} → code to the new address
POST /api/auth/change-email/confirm - {code} → email swapped, new token
POST /api/auth/change-password - Change password
DELETE /api/auth/account       - Delete account (body: {password}; legacy-build
                                 exception: see _legacy_passwordless_delete_ok)
GET  /api/auth/export          - Download all of the user's data (GDPR/KVKK)

Error codes (B3-04). Every failure carries {success: false, code, error}.
Most use a real status (_error). These keep HTTP 200 on purpose, because
installed builds read them from a 200 answer and would show a generic error
otherwise; new builds branch on `code`:
    register        email_registered
    verify-email    invalid_code, no_active_code, code_expired,
                    too_many_attempts, already_verified
    reset-password  invalid_code

Uses MongoDB for storage, pbkdf2 for password hashing, JWT for tokens.
Email verification: 6-digit code, 15-minute TTL, sent via Resend.
"""

import asyncio
import os
import re
import secrets
import hashlib
import hmac
import json
import logging
import time
import uuid
import base64
from datetime import datetime, timezone
from functools import wraps
from typing import Optional

from fastapi import APIRouter, HTTPException, Depends, Query, Request
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr, Field, field_validator
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo.errors import DuplicateKeyError

from security import IS_PRODUCTION, client_ip, enforce_rate_limit, _hash_key
from api_messages import msg
from i18n import current_lang
from email_service import (
    generate_verification_code,
    send_verification_email,
    send_password_reset_email,
    send_email_changed_notice,
    send_in_background,
    email_ref,
    EMAIL_ENABLED,
)

logger = logging.getLogger(__name__)

# How long a verification code is valid
VERIFICATION_CODE_TTL_SECONDS = 15 * 60  # 15 minutes
# Soft-rate-limit: don't allow resends more often than this
RESEND_COOLDOWN_SECONDS = 30
# Max attempts per code before forcing a resend
MAX_VERIFICATION_ATTEMPTS = 6

# Router
auth_router = APIRouter(prefix="/auth", tags=["auth"])

# Security
security = HTTPBearer(auto_error=False)

# –– Config ––
JWT_SECRET = os.environ.get('JWT_SECRET', 'astrology-calc-secret-' + str(uuid.uuid4()))
TOKEN_EXPIRY = 60 * 60 * 24 * 30  # 30 days

# Rate limits: (limit, window seconds). Per-IP limits stop one machine from
# hammering many accounts; per-email limits stop many machines from
# hammering one account (credential stuffing, code guessing, email bombing).
_MIN = 60
RATE_LIMITS = {
    'register_ip':     (20, 60 * _MIN),
    'register_email':  (5,  60 * _MIN),
    'login_ip':        (30, 10 * _MIN),
    'login_email':     (10, 10 * _MIN),
    'verify_ip':       (30, 10 * _MIN),
    'verify_email':    (10, 10 * _MIN),
    'resend_ip':       (10, 10 * _MIN),
    'resend_email':    (5,  60 * _MIN),
    'change_password': (5,  10 * _MIN),
    'forgot_ip':       (10, 10 * _MIN),
    'forgot_email':    (5,  60 * _MIN),
    'reset_ip':        (30, 10 * _MIN),
    'reset_email':     (10, 10 * _MIN),
    'change_email_user':    (5,  60 * _MIN),
    'change_email_target':  (5,  60 * _MIN),
    'change_email_confirm': (10, 10 * _MIN),
    'delete_account':  (5,  10 * _MIN),
    'export':          (10, 60 * _MIN),
}
# Every scope above whose subject is an email address or a user id: their
# counters are erased with the account.
_EMAIL_SCOPES = ('register_email', 'login_email', 'verify_email', 'resend_email',
                 'forgot_email', 'reset_email', 'change_email_target')
_USER_SCOPES = ('change_password', 'change_email_user', 'change_email_confirm',
                'delete_account', 'export')
# How many registrations of one not-yet-verified email are kept (each with
# its own code and password, see register()).
MAX_PENDING_REGISTRATIONS = 3

# Names end up in emails we send (e.g. "Hi <first name>"). Someone can sign up
# with another person's address, so a name must not be able to carry a link
# or markup into that email.
_NAME_FORBIDDEN = re.compile(
    r"(://|www\.|[<>{}\[\]\\/@]"
    r"|[a-z0-9-]\.[a-z]{2,})",      # domain-like "evil.com": mail apps auto-link it
    re.IGNORECASE)


def _invalid_name(name: str) -> Optional[str]:
    if len(name) > 50:
        return msg('Names can be at most 50 characters')
    # At least one letter in any script ("1234" or "--" is not a name).
    if _NAME_FORBIDDEN.search(name) or not any(c.isalpha() for c in name):
        return msg('Names can only contain letters, spaces, apostrophes and hyphens')
    return None


def _error(status: int, code: str, error: str) -> JSONResponse:
    """Uniform error answer {success: false, code, error} (B3-04). Every app
    build reads the JSON of these auth calls whatever the status (checked
    back to the November builds), so a real status code is safe here."""
    return JSONResponse(status_code=status,
                        content={'success': False, 'code': code, 'error': error})


async def _limit(request: Request, name: str, subject: str) -> None:
    limit, window = RATE_LIMITS[name]
    await enforce_rate_limit(request.app.state.db, name, subject, limit, window)

# –– Pydantic Models ––

class RegisterRequest(BaseModel):
    first_name: str = Field(..., min_length=1, max_length=100)
    # Accepted from older builds and ignored (not stored): data minimisation.
    last_name: Optional[str] = Field(None, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=256)

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

# Preferences are small app settings (language, theme, ...), not storage.
MAX_PREFERENCE_KEYS = 30
MAX_PREFERENCES_BYTES = 4096


class ProfileUpdateRequest(BaseModel):
    first_name: Optional[str] = Field(None, max_length=100)
    # last_name / phone / phone_country_code: accepted from older builds
    # (same limits as before) and IGNORED: no longer collected.
    last_name: Optional[str] = Field(None, max_length=100)
    # Accepted for older app builds that send the whole form; a CHANGED email
    # is refused here (it needs /change-email/request + /confirm).
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=30)
    phone_country_code: Optional[str] = Field(None, max_length=8)
    remember_me: Optional[bool] = None
    preferences: Optional[dict] = None

    @field_validator('preferences')
    @classmethod
    def _small_preferences(cls, v):
        if v is None:
            return v
        if len(v) > MAX_PREFERENCE_KEYS:
            raise ValueError('too many preferences')
        for k, val in v.items():
            if len(k) > 40 or k.startswith('$') or '.' in k:
                raise ValueError('invalid preference name')
            if not (val is None or isinstance(val, (bool, int, float))
                    or (isinstance(val, str) and len(val) <= 200)):
                raise ValueError('preference values must be short text, numbers or true/false')
        if len(json.dumps(v)) > MAX_PREFERENCES_BYTES:
            raise ValueError('preferences too large')
        return v


class ChangeEmailRequest(BaseModel):
    new_email: EmailStr
    password: str = Field(..., max_length=256)


class ChangeEmailConfirmRequest(BaseModel):
    code: str = Field(..., min_length=6, max_length=6)


class DeleteAccountRequest(BaseModel):
    password: Optional[str] = Field(None, max_length=256)

class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8, max_length=256)

class VerifyEmailRequest(BaseModel):
    email: EmailStr
    code: str = Field(..., min_length=6, max_length=6)
    # The password typed at sign-up (current app): verify checks the
    # code + password PAIR. Optional for older builds.
    password: Optional[str] = Field(None, max_length=256)

class ResendCodeRequest(BaseModel):
    email: EmailStr
    password: Optional[str] = Field(None, max_length=256)

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    email: EmailStr
    code: str = Field(..., min_length=6, max_length=6)
    new_password: str = Field(..., min_length=8, max_length=256)

# –– Password Hashing (no bcrypt dependency) ––

# Stored as  pbkdf2_sha256$<iterations>$<salt hex>$<key hex>.
# Legacy hashes (plain hex of salt+key) used 100k iterations; they're still
# accepted and upgraded on the next successful login (see needs_rehash).
PBKDF2_ITERATIONS = 600_000          # OWASP 2023 recommendation for PBKDF2-SHA256
_LEGACY_ITERATIONS = 100_000


def hash_password(password: str) -> str:
    salt = os.urandom(32)
    key = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt.hex()}${key.hex()}"


def _parse_hash(stored_hash: str):
    if stored_hash.startswith('pbkdf2_sha256$'):
        _, iters, salt_hex, key_hex = stored_hash.split('$')
        return int(iters), bytes.fromhex(salt_hex), bytes.fromhex(key_hex)
    raw = bytes.fromhex(stored_hash)
    return _LEGACY_ITERATIONS, raw[:32], raw[32:]


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        iters, salt, stored_key = _parse_hash(stored_hash)
        key = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, iters)
        return hmac.compare_digest(key, stored_key)
    except Exception:
        return False


async def ahash_password(password: str) -> str:
    """hash_password off the event loop: 600k PBKDF2 rounds take ~0.3-0.5 s of
    CPU, which would otherwise freeze every other request on the single worker."""
    return await asyncio.to_thread(hash_password, password)


async def averify_password(password: str, stored_hash: str) -> bool:
    return await asyncio.to_thread(verify_password, password, stored_hash or '')


def needs_rehash(stored_hash: str) -> bool:
    try:
        return _parse_hash(stored_hash)[0] < PBKDF2_ITERATIONS
    except Exception:
        return False


# Spent on unknown emails so login takes the same time either way
# (otherwise response timing reveals which emails have accounts).
_DUMMY_HASH = hash_password(uuid.uuid4().hex)

# –– JWT (simple implementation) ––

def create_token(user_id: str, token_version: int = 0) -> str:
    header = json.dumps({"alg": "HS256", "typ": "JWT"})
    payload = json.dumps({
        "sub": user_id,
        "ver": int(token_version),   # must match users.token_version (revocation)
        "iat": int(time.time()),
        "exp": int(time.time()) + TOKEN_EXPIRY
    })

    h = base64.urlsafe_b64encode(header.encode()).rstrip(b'=').decode()
    p = base64.urlsafe_b64encode(payload.encode()).rstrip(b'=').decode()
    msg = f"{h}.{p}"
    sig = hmac.new(JWT_SECRET.encode(), msg.encode(), hashlib.sha256).digest()
    s = base64.urlsafe_b64encode(sig).rstrip(b'=').decode()
    return f"{h}.{p}.{s}"

def decode_token(token: str) -> Optional[dict]:
    try:
        parts = token.split('.')
        if len(parts) != 3:
            return None

        h, p, s = parts

        # Verify signature
        msg = f"{h}.{p}"
        expected_sig = hmac.new(JWT_SECRET.encode(), msg.encode(), hashlib.sha256).digest()
        # Pad base64
        s_padded = s + '=' * (4 - len(s) % 4)
        actual_sig = base64.urlsafe_b64decode(s_padded)
        if not hmac.compare_digest(expected_sig, actual_sig):
            return None

        # Decode payload
        p_padded = p + '=' * (4 - len(p) % 4)
        payload = json.loads(base64.urlsafe_b64decode(p_padded))

        # Check expiry
        if payload.get('exp', 0) < time.time():
            return None

        return payload
    except Exception:
        return None

# –– Auth Dependency ––

async def get_current_user_id(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> str:
    if not credentials:
        raise HTTPException(status_code=401, detail="Authentication required")

    payload = decode_token(credentials.credentials)
    if not payload or not payload.get('sub'):
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    # The account must still exist and the token must not have been revoked
    # (password change bumps token_version; account deletion removes the user).
    db: AsyncIOMotorDatabase = request.app.state.db
    # Project 'id' too: users created before token_version existed would
    # otherwise come back as {} and look like a missing account.
    user = await db.users.find_one({'id': payload['sub']}, {'_id': 0, 'id': 1, 'token_version': 1})
    if user is None or int(user.get('token_version', 0)) != int(payload.get('ver', 0)):
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    return payload['sub']

def user_to_dict(user: dict) -> dict:
    """Public-facing user payload. NOTE: 'id' is included for the auth flow
    (token stores it as 'sub') but the front-end should NOT display it to the
    user — it's a backend identifier, not a feature."""
    return {
        'id': user['id'],
        'first_name': user.get('first_name') or '',
        # No longer collected; kept (empty) so older builds don't break.
        'last_name': '',
        'email': user['email'],
        'phone': None,
        'phone_country_code': None,
        'referral_code': user.get('referral_code'),
        'remember_me': bool(user.get('remember_me', True)),
        'preferences': user.get('preferences') or {},
        'created_at': user['created_at'],
        'is_verified': bool(user.get('is_verified', False)),
    }


def _generate_referral_code(first_name: str = "") -> str:
    """Short, human-friendly, unique-ish referral code.
    Format: 4 letters from name + 4 random digits. Verified for uniqueness
    by the caller via the users index."""
    import secrets, string
    base = ''.join(c for c in (first_name or '').upper() if c.isalpha())[:4]
    while len(base) < 4:
        base += secrets.choice(string.ascii_uppercase)
    digits = f"{secrets.randbelow(10000):04d}"
    return f"{base}{digits}"

# –– Routes ––

def _hash_code(code: str) -> str:
    return hashlib.sha256(code.encode()).hexdigest()


def _dev_code(code: str) -> Optional[str]:
    """In dev mode (no Resend key) the code is returned so the developer can
    finish the flow without a real inbox. Never in production."""
    return code if (not EMAIL_ENABLED and not IS_PRODUCTION) else None


# –– Verification codes ––
# Registration of an email nobody has verified yet can happen more than once
# (the same person retrying, or someone else typing that address). Each
# registration keeps its OWN code and password in `pending_registrations`:
#
#     {code_hash, password_hash | None, first_name, expires, created_at}
#
# Rules (R2-01, pending-registration takeover):
#   • verify-email with {code, password} (current app): the code must be one
#     of the live codes AND the password must be the one registered with that
#     code. A code issued without a password binding (see resend) accepts the
#     password typed with it: only the inbox owner has that code.
#   • verify-email with {code} only (old builds): if every live code belongs
#     to ONE registration, its password is applied (unchanged behaviour). With
#     several registrations nobody can tell whose password to apply, so the
#     email is marked verified, NO registrant's password is applied (the
#     account gets an unusable random one) and the answer says
#     requires_password_reset: the inbox owner sets a password through
#     "Forgot password" (another code to the same inbox).
#   • resend-code never re-binds a code to another registrant's password: with
#     {password} it binds to the registration of that password; without one it
#     binds to the single registration if there is exactly one, else to none.

def _pending_entry(code: str, password_hash: Optional[str], first_name: str, now: float) -> dict:
    return {
        'code_hash': _hash_code(code),
        'password_hash': password_hash,
        'first_name': first_name,
        'expires': now + VERIFICATION_CODE_TTL_SECONDS,
        'created_at': now,
    }


def _live_pending(user: dict, now: Optional[float] = None) -> list:
    now = time.time() if now is None else now
    return [e for e in (user.get('pending_registrations') or []) if e.get('expires', 0) >= now]


def _registrants(entries: list) -> set:
    """Distinct registrations among pending entries. Entries re-issued for the
    same registration copy its password hash; PBKDF2 hashes are salted, so two
    separate registrations never share one (even with the same password)."""
    return {e.get('password_hash') for e in entries if e.get('password_hash')}


async def _issue_new_verification_code(db: AsyncIOMotorDatabase, user: dict,
                                       password_hash: Optional[str],
                                       first_name: Optional[str] = None) -> dict:
    """Generate a fresh code bound to `password_hash` (None = unbound),
    persist it, email it in the background. Returns {'dev_code'} in dev mode."""
    pending = _live_pending(user)
    code = generate_verification_code()
    now = time.time()
    pending = (pending + [_pending_entry(code, password_hash, first_name or '', now)])
    pending = pending[-MAX_PENDING_REGISTRATIONS:]
    await db.users.update_one(
        {'id': user['id']},
        {'$set': {
            'pending_registrations': pending,
            'verification_code_expires': now + VERIFICATION_CODE_TTL_SECONDS,
            'verification_attempts': 0,
            'verification_sent_at': now,
            'updated_at': now,
         },
         # Codes from before this scheme were stored in clear; drop them.
         '$unset': {'verification_code': ''}}
    )
    send_in_background(send_verification_email, user['email'], code,
                       first_name or user.get('first_name', ''), lang=current_lang(),
                       log_ref=f"user {user['id']}")
    return {'dev_code': _dev_code(code)}


@auth_router.post("/register")
async def register(request: Request, data: RegisterRequest):
    """
    Create a new account in 'pending verification' state and email a 6-digit code.
    NOTE: This does NOT issue a JWT — the user must verify their email first.
    `last_name` / `phone` from older builds are accepted and ignored (data
    minimisation: the account is email + password + first name + plan).
    """
    db: AsyncIOMotorDatabase = request.app.state.db

    first_name = data.first_name.strip()
    email = data.email.strip().lower()
    password = data.password

    await _limit(request, 'register_ip', client_ip(request))
    await _limit(request, 'register_email', email)

    if not first_name:
        return _error(422, 'invalid_name', msg('First name required'))
    bad = _invalid_name(first_name)
    if bad:
        return _error(422, 'invalid_name', bad)

    response = {
        'success': True,
        'requires_verification': True,
        'email': email,
        'message': msg('Verification code sent to your email'),
    }

    # If an account exists, behavior depends on its verification state
    existing = await db.users.find_one({'email': email}, {'_id': 0})
    if existing:
        if existing.get('is_verified'):
            return {'success': False, 'code': 'email_registered', 'error': msg('Email already registered')}
        # Unverified account → a new code bound to THIS registration's
        # password and name. The account's current password is left alone
        # (see "Verification codes" above).
        sent = await _issue_new_verification_code(db, existing, await ahash_password(password),
                                                  first_name)
        if sent.get('dev_code'):
            response['dev_code'] = sent['dev_code']
        return response

    # Fresh account
    user_id = str(uuid.uuid4())
    now = time.time()
    pw_hash = await ahash_password(password)

    user_doc = {
        'id': user_id,
        'first_name': first_name,
        'email': email,
        'password_hash': pw_hash,
        'is_verified': False,
        'referral_code': _generate_referral_code(first_name),
        'invited_by_user_id': None,
        'remember_me': True,
        'preferences': {
            'language': 'en',
            'theme':    'dark',
            'notifications_enabled': True,
        },
        'created_at': now,
        'updated_at': now,
    }
    for attempt in range(5):
        try:
            await db.users.insert_one(dict(user_doc))
            break
        except DuplicateKeyError as e:
            if 'referral_code' in str((e.details or {}).get('keyPattern', {})) and attempt < 4:
                # Referral codes are NAME+4 digits: common first names collide
                # (this used to answer 500). Draw another one.
                user_doc['referral_code'] = _generate_referral_code(first_name if attempt < 2 else '')
                continue
            # Two registrations of the same new email at once: the other one won.
            existing = await db.users.find_one({'email': email}, {'_id': 0})
            if not existing or existing.get('is_verified'):
                return {'success': False, 'code': 'email_registered', 'error': msg('Email already registered')}
            user_doc = existing
            break

    sent = await _issue_new_verification_code(db, user_doc, pw_hash, first_name)
    if sent.get('dev_code'):
        response['dev_code'] = sent['dev_code']
    return response


@auth_router.post("/verify-email")
async def verify_email(request: Request, data: VerifyEmailRequest):
    """Verify email with the 6-digit code (+ the password typed at sign-up,
    current app); on success returns a JWT. See "Verification codes" above."""
    db: AsyncIOMotorDatabase = request.app.state.db

    email = data.email.strip().lower()
    code = data.code.strip()
    password = data.password or None

    await _limit(request, 'verify_ip', client_ip(request))
    await _limit(request, 'verify_email', email)

    user = await db.users.find_one({'email': email}, {'_id': 0})
    if not user:
        return {'success': False, 'code': 'invalid_code', 'error': msg('Invalid email or code')}

    if user.get('is_verified'):
        # Never issue a token here: without checking a code this would let
        # anyone who knows the email sign in as that user. Send them to login.
        return {
            'success': False,
            'already_verified': True,
            'code': 'already_verified',
            'error': msg('This email is already verified. Please sign in.'),
        }

    now = time.time()
    pending = user.get('pending_registrations') or []
    legacy_code = user.get('verification_code')     # issued before per-code passwords
    attempts = int(user.get('verification_attempts', 0))

    if not pending and not legacy_code:
        return {'success': False, 'code': 'no_active_code',
                'error': msg('No active code. Please request a new one.')}

    if attempts >= MAX_VERIFICATION_ATTEMPTS:
        return {
            'success': False,
            'code': 'too_many_attempts',
            'error': msg('Too many wrong attempts. Please request a new code.'),
            'requires_resend': True,
        }

    live = _live_pending(user, now)
    legacy_live = bool(legacy_code) and user.get('verification_code_expires', 0) >= now
    if not live and not legacy_live:
        return {
            'success': False,
            'code': 'code_expired',
            'error': msg('Code expired. Please request a new one.'),
            'requires_resend': True,
        }

    # Constant-time compare against every live code (no early exit).
    entered = _hash_code(code)
    match = None
    for e in live:
        if hmac.compare_digest(e['code_hash'], entered):
            match = e
    legacy_match = legacy_live and hmac.compare_digest(str(legacy_code), code)

    # The code must belong to the password typed with it (current app).
    if match and password and match.get('password_hash'):
        if not await averify_password(password, match['password_hash']):
            match = None
    if legacy_match and password and not await averify_password(password, user.get('password_hash', '')):
        legacy_match = False

    if not match and not legacy_match:
        await db.users.update_one(
            {'id': user['id']},
            {'$inc': {'verification_attempts': 1},
             '$set': {'updated_at': now}}
        )
        return {'success': False, 'code': 'invalid_code', 'error': msg('Invalid code')}

    requires_reset = False
    update_set = {'is_verified': True, 'verified_at': now, 'updated_at': now}
    if match:
        if password and not match.get('password_hash'):
            # Unbound code (resend during an ambiguous sign-up): the inbox
            # owner's own password, typed with the code, becomes the account's.
            update_set['password_hash'] = await ahash_password(password)
        elif password or len(_registrants(live)) <= 1:
            # Pair checked above, or only one registration exists.
            if match.get('password_hash'):
                update_set['password_hash'] = match['password_hash']
            else:
                requires_reset = True
        else:
            # Old build, several registrations: whose password? Nobody's.
            requires_reset = True
        if match.get('first_name'):
            update_set['first_name'] = match['first_name']
    if requires_reset:
        update_set['password_hash'] = await ahash_password(secrets.token_urlsafe(32))
        update_set['password_reset_required'] = True
    await db.users.update_one(
        {'id': user['id'], 'is_verified': {'$ne': True}},
        {'$set': update_set,
         '$unset': {
            'verification_code': '',
            'verification_code_expires': '',
            'verification_attempts': '',
            'pending_registrations': '',
         }}
    )
    user.update(update_set)
    if requires_reset:
        logger.info("Email verified with ambiguous pending registrations; reset required: user %s",
                    user['id'])
        return {
            'success': True,
            'verified': True,
            'requires_password_reset': True,
            'email': email,
            'message': msg('Your email is verified. For your security, please set a new '
                           'password with “Forgot password”.'),
        }
    token = create_token(user['id'], user.get('token_version', 0))
    return {
        'success': True,
        'verified': True,
        'token': token,
        'user': user_to_dict(user),
    }


@auth_router.post("/resend-code")
async def resend_verification_code(request: Request, data: ResendCodeRequest):
    """Resend a verification code (with a small cooldown to discourage abuse).
    Optional `password`: binds the new code to the registration of that
    password (current app). Never re-binds to another registrant's password."""
    db: AsyncIOMotorDatabase = request.app.state.db

    email = data.email.strip().lower()
    await _limit(request, 'resend_ip', client_ip(request))
    await _limit(request, 'resend_email', email)
    user = await db.users.find_one({'email': email}, {'_id': 0})

    # Generic response so we don't leak which emails are registered.
    generic_ok = {
        'success': True,
        'message': msg('If an account with that email exists, a new code was sent.'),
    }

    if not user or user.get('is_verified'):
        return generic_ok

    last_sent = float(user.get('verification_sent_at') or 0)
    if last_sent and (time.time() - last_sent) < RESEND_COOLDOWN_SECONDS:
        wait = int(RESEND_COOLDOWN_SECONDS - (time.time() - last_sent))
        return {
            'success': False,
            'error': msg('Please wait {wait}s before requesting another code.', wait=wait),
            'cooldown_seconds': wait,
        }

    live = _live_pending(user)
    bound, first_name = None, ''
    if data.password:
        for e in reversed(live):
            if e.get('password_hash') and await averify_password(data.password, e['password_hash']):
                bound, first_name = e['password_hash'], e.get('first_name', '')
                break
    if bound is None:
        regs = _registrants(live)
        if not live and user.get('password_hash'):
            regs = {user['password_hash']}          # all codes expired: the account's own
        if len(regs) == 1:
            bound = next(iter(regs))
            first_name = next((e.get('first_name', '') for e in live
                               if e.get('password_hash') == bound), user.get('first_name', ''))
        # else: several registrations, unbound code (verify needs a password
        # typed with it, or ends in a password reset).
    sent = await _issue_new_verification_code(db, user, bound, first_name or user.get('first_name', ''))
    response = dict(generic_ok)
    if sent.get('dev_code'):
        response['dev_code'] = sent['dev_code']
    return response


# –– Password reset ––
# 1) POST /forgot-password {email}            → emails a 6-digit code (15 min)
# 2) POST /reset-password  {email, code, new_password}
#                                             → sets the password, signs out every
#                                               other session, returns a token
# The code is stored only as a SHA-256 hash, attempts per code are capped and
# both steps are rate limited. /forgot-password answers the same way whether
# or not the email has an account, and without waiting for the email
# provider (sent in the background), so neither the answer nor its timing
# reveals who has an account.


@auth_router.post("/forgot-password")
async def forgot_password(request: Request, data: ForgotPasswordRequest):
    db: AsyncIOMotorDatabase = request.app.state.db
    email = data.email.strip().lower()

    await _limit(request, 'forgot_ip', client_ip(request))
    await _limit(request, 'forgot_email', email)

    generic = {
        'success': True,
        'message': msg('If an account exists for that email, we sent a reset code to it.'),
    }

    user = await db.users.find_one({'email': email}, {'_id': 0})
    if not user:
        return generic

    last_sent = float(user.get('reset_sent_at') or 0)
    if last_sent and (time.time() - last_sent) < RESEND_COOLDOWN_SECONDS:
        return generic   # a code was just sent; same answer, no new email

    code = generate_verification_code()
    now = time.time()
    await db.users.update_one(
        {'id': user['id']},
        {'$set': {
            'reset_code_hash': _hash_code(code),
            'reset_code_expires': now + VERIFICATION_CODE_TTL_SECONDS,
            'reset_attempts': 0,
            'reset_sent_at': now,
        }}
    )
    send_in_background(send_password_reset_email, user['email'], code, user.get('first_name', ''),
                       lang=current_lang(), log_ref=f"user {user['id']}")

    response = dict(generic)
    if _dev_code(code):
        response['dev_code'] = code   # local dev / tests only
    return response


@auth_router.post("/reset-password")
async def reset_password(request: Request, data: ResetPasswordRequest):
    db: AsyncIOMotorDatabase = request.app.state.db
    email = data.email.strip().lower()
    code = data.code.strip()

    await _limit(request, 'reset_ip', client_ip(request))
    await _limit(request, 'reset_email', email)

    invalid = {'success': False, 'code': 'invalid_code',
               'error': msg('Invalid or expired code. Please request a new one.')}

    user = await db.users.find_one({'email': email}, {'_id': 0})
    if not user or not user.get('reset_code_hash'):
        return invalid
    if user.get('reset_code_expires', 0) < time.time():
        return invalid
    if int(user.get('reset_attempts', 0)) >= MAX_VERIFICATION_ATTEMPTS:
        return {**invalid, 'requires_resend': True}

    if not hmac.compare_digest(user['reset_code_hash'], _hash_code(code)):
        await db.users.update_one({'id': user['id']}, {'$inc': {'reset_attempts': 1}})
        return invalid

    # Code is right: new password, revoke every existing session, burn the code.
    # Receiving the code also proves the person owns this inbox.
    new_version = int(user.get('token_version', 0)) + 1
    await db.users.update_one(
        {'id': user['id']},
        {'$set': {
            'password_hash': await ahash_password(data.new_password),
            'token_version': new_version,
            'is_verified': True,
            'updated_at': time.time(),
         },
         '$unset': {
            'reset_code_hash': '', 'reset_code_expires': '',
            'reset_attempts': '', 'reset_sent_at': '', 'password_reset_required': '',
            'verification_code': '', 'verification_code_expires': '',
            'verification_attempts': '', 'pending_registrations': '',
         }}
    )
    user.update({'token_version': new_version, 'is_verified': True})
    return {
        'success': True,
        'token': create_token(user['id'], new_version),
        'user': user_to_dict(user),
    }


@auth_router.post("/login")
async def login(request: Request, data: LoginRequest):
    db: AsyncIOMotorDatabase = request.app.state.db

    email = data.email.strip().lower()
    password = data.password

    await _limit(request, 'login_ip', client_ip(request))
    await _limit(request, 'login_email', email)

    user = await db.users.find_one({'email': email}, {'_id': 0})

    if not user:
        await averify_password(password, _DUMMY_HASH)   # same work as a real check
        return _error(401, 'invalid_credentials', msg('Invalid email or password'))
    pending_match = None
    if not await averify_password(password, user.get('password_hash', '')):
        # Not verified yet: the password of any pending registration also
        # gets a fresh code (bound to that same password).
        if not user.get('is_verified'):
            pending_match = next(
                (e for e in reversed(user.get('pending_registrations') or [])
                 if verify_password(password, e.get('password_hash', ''))), None)
        if not pending_match:
            return _error(401, 'invalid_credentials', msg('Invalid email or password'))

    # Transparently upgrade old, weaker password hashes.
    if not pending_match and needs_rehash(user.get('password_hash', '')):
        await db.users.update_one(
            {'id': user['id']},
            {'$set': {'password_hash': await ahash_password(password), 'updated_at': time.time()}},
        )

    # Block unverified accounts entirely. We auto-resend a fresh code so the
    # user can finish onboarding right away.
    if not user.get('is_verified'):
        # Only auto-resend if last code is older than the cooldown, otherwise
        # just tell them to check their inbox.
        last_sent = float(user.get('verification_sent_at') or 0)
        if (time.time() - last_sent) >= RESEND_COOLDOWN_SECONDS:
            # Bound to the password just proven (never another registrant's).
            entry = pending_match or {}
            await _issue_new_verification_code(
                db, user, entry.get('password_hash') or user.get('password_hash') or None,
                entry.get('first_name') or user.get('first_name', ''))
        return {
            'success': False,
            'code': 'verification_required',   # 200 kept: the app switches to the code screen
            'requires_verification': True,
            'email': email,
            'error': msg('Please verify your email to continue. We sent you a new code.'),
        }

    token = create_token(user['id'], user.get('token_version', 0))

    return {
        'success': True,
        'token': token,
        'user': user_to_dict(user)
    }

@auth_router.get("/profile")
async def get_profile(request: Request, user_id: str = Depends(get_current_user_id)):
    db: AsyncIOMotorDatabase = request.app.state.db
    
    user = await db.users.find_one({'id': user_id}, {'_id': 0})
    if not user:
        return {'success': False, 'error': msg('User not found')}
    
    return {'success': True, 'user': user_to_dict(user)}

@auth_router.put("/profile")
async def update_profile(
    request: Request,
    data: ProfileUpdateRequest,
    user_id: str = Depends(get_current_user_id)
):
    db: AsyncIOMotorDatabase = request.app.state.db

    user = await db.users.find_one({'id': user_id}, {'_id': 0})
    if not user:
        return {'success': False, 'error': msg('User not found')}

    # The email is only ever changed through /change-email (a code sent to the
    # new address proves it's yours). The app sends the whole form, so the
    # unchanged email is simply ignored.
    if data.email and data.email.strip().lower() != user['email']:
        return {
            'success': False,
            'code': 'email_change_requires_verification',
            'error': msg("To change your email address, use “Change email”: "
                         "we'll send a confirmation code to the new address."),
        }

    first_name = (data.first_name.strip() if data.first_name else user.get('first_name', ''))
    bad = _invalid_name(first_name) if data.first_name else None
    if bad:
        return {'success': False, 'code': 'invalid_input', 'error': bad}

    update_set = {
        'first_name': first_name,
        'updated_at': time.time(),
    }
    # last_name / phone / phone_country_code are ignored (not collected).
    if data.remember_me is not None:
        update_set['remember_me'] = bool(data.remember_me)
    if data.preferences is not None:
        # Merge into existing preferences (don't blow them away)
        merged = {**(user.get('preferences') or {}), **data.preferences}
        if len(merged) > MAX_PREFERENCE_KEYS or len(json.dumps(merged)) > MAX_PREFERENCES_BYTES:
            return {'success': False, 'code': 'invalid_input',
                    'error': msg("Some of the details you entered aren't valid. Please check them and try again.")}
        update_set['preferences'] = merged

    await db.users.update_one(
        {'id': user_id},
        {'$set': update_set},
    )

    updated = await db.users.find_one({'id': user_id}, {'_id': 0})
    return {'success': True, 'user': user_to_dict(updated)}


# –– Email change ––
# 1) POST /change-email/request {new_email, password}
#       → password re-checked, 6-digit code sent to the NEW address (15 min)
# 2) POST /change-email/confirm {code}
#       → email swapped, every other session signed out (token_version + 1),
#         this device gets a new token, the OLD address gets a notice.
# Same safeguards as the password reset: hashed code, attempt cap, cooldown,
# rate limits.

@auth_router.post("/change-email/request")
async def change_email_request(
    request: Request,
    data: ChangeEmailRequest,
    user_id: str = Depends(get_current_user_id),
):
    db: AsyncIOMotorDatabase = request.app.state.db
    new_email = data.new_email.strip().lower()

    await _limit(request, 'change_email_user', user_id)
    await _limit(request, 'change_email_target', new_email)

    user = await db.users.find_one({'id': user_id}, {'_id': 0})
    if not user:
        return {'success': False, 'error': msg('User not found')}
    if not await averify_password(data.password, user.get('password_hash', '')):
        return {'success': False, 'error': msg('Current password is incorrect')}
    if new_email == user['email']:
        return {'success': False, 'error': msg("That's already your email address.")}
    if await db.users.find_one({'email': new_email}, {'_id': 0, 'id': 1}):
        return {'success': False, 'error': msg('Email already in use')}

    pending = user.get('email_change') or {}
    last_sent = float(pending.get('sent_at') or 0)
    if last_sent and (time.time() - last_sent) < RESEND_COOLDOWN_SECONDS:
        wait = int(RESEND_COOLDOWN_SECONDS - (time.time() - last_sent))
        return {
            'success': False,
            'error': msg('Please wait {wait}s before requesting another code.', wait=wait),
            'cooldown_seconds': wait,
        }

    code = generate_verification_code()
    now = time.time()
    await db.users.update_one(
        {'id': user_id},
        {'$set': {'email_change': {
            'new_email': new_email,
            'code_hash': _hash_code(code),
            'expires': now + VERIFICATION_CODE_TTL_SECONDS,
            'attempts': 0,
            'sent_at': now,
        }}},
    )
    send_in_background(send_verification_email, new_email, code, user.get('first_name', ''),
                       kind='change', lang=current_lang(), log_ref=f"user {user_id} (new email)")
    response = {
        'success': True,
        'new_email': new_email,
        'expires_in': VERIFICATION_CODE_TTL_SECONDS,
        'message': msg('We sent a confirmation code to your new email address.'),
    }
    if _dev_code(code):
        response['dev_code'] = code
    return response


@auth_router.post("/change-email/confirm")
async def change_email_confirm(
    request: Request,
    data: ChangeEmailConfirmRequest,
    user_id: str = Depends(get_current_user_id),
):
    db: AsyncIOMotorDatabase = request.app.state.db
    await _limit(request, 'change_email_confirm', user_id)

    user = await db.users.find_one({'id': user_id}, {'_id': 0})
    if not user:
        return {'success': False, 'error': msg('User not found')}
    pending = user.get('email_change') or {}
    if not pending.get('code_hash'):
        return {'success': False, 'error': msg('No email change is pending. Please start again.')}
    invalid = {'success': False, 'code': 'invalid_code',
               'error': msg('Invalid or expired code. Please request a new one.')}
    if pending.get('expires', 0) < time.time():
        return {**invalid, 'requires_resend': True}
    if int(pending.get('attempts', 0)) >= MAX_VERIFICATION_ATTEMPTS:
        return {**invalid, 'requires_resend': True}
    if not hmac.compare_digest(pending['code_hash'], _hash_code(data.code.strip())):
        await db.users.update_one({'id': user_id}, {'$inc': {'email_change.attempts': 1}})
        return invalid

    old_email = user['email']
    new_email = pending['new_email']
    new_version = int(user.get('token_version', 0)) + 1
    try:
        res = await db.users.update_one(
            {'id': user_id, 'email_change.code_hash': pending['code_hash']},
            {'$set': {
                'email': new_email,
                'token_version': new_version,
                'email_changed_at': time.time(),
                'updated_at': time.time(),
             },
             '$unset': {'email_change': ''}},
        )
    except DuplicateKeyError:   # someone registered that address meanwhile
        await db.users.update_one({'id': user_id}, {'$unset': {'email_change': ''}})
        return {'success': False, 'error': msg('Email already in use')}
    if res.matched_count == 0:  # a parallel confirm already used this code
        return invalid

    send_in_background(send_email_changed_notice, old_email, new_email, user.get('first_name', ''),
                       lang=current_lang(), log_ref=f"user {user_id} (old email)")
    logger.info("Email changed for user %s", user_id)
    user.update({'email': new_email, 'token_version': new_version})
    return {
        'success': True,
        'message': msg('Your email address has been updated.'),
        'token': create_token(user_id, new_version),
        'user': user_to_dict(user),
    }

@auth_router.post("/change-password")
async def change_password(
    request: Request, 
    data: ChangePasswordRequest, 
    user_id: str = Depends(get_current_user_id)
):
    db: AsyncIOMotorDatabase = request.app.state.db

    await _limit(request, 'change_password', user_id)

    user = await db.users.find_one({'id': user_id}, {'_id': 0})
    if not user:
        return {'success': False, 'error': msg('User not found')}
    
    if not await averify_password(data.current_password, user.get('password_hash', '')):
        return _error(403, 'password_incorrect', msg('Current password is incorrect'))
    
    # Bumping token_version signs out every other session (e.g. a stolen
    # token); this device gets a fresh token so it stays signed in.
    new_version = int(user.get('token_version', 0)) + 1
    await db.users.update_one(
        {'id': user_id},
        {'$set': {
            'password_hash': await ahash_password(data.new_password),
            'token_version': new_version,
            'updated_at': time.time()
        }}
    )

    return {
        'success': True,
        'message': msg('Password changed successfully'),
        'token': create_token(user_id, new_version),
    }

@auth_router.get("/profile-stats")
async def profile_stats(
    request: Request,
    user_id: str = Depends(get_current_user_id),
    persons: Optional[int] = Query(None, ge=0, le=10_000),
    with_birth: Optional[int] = Query(None, ge=0, le=10_000),
):
    """Profile completion percentage + breakdown of which fields are filled.

    Profiles live on the device now: the current app passes its own counts
    (?persons=<saved profiles>&with_birth=<profiles with full birth data>).
    Without them (older builds) the server copies are counted. Phone and last
    name are no longer collected, so they don't count."""
    db: AsyncIOMotorDatabase = request.app.state.db
    user = await db.users.find_one({'id': user_id}, {'_id': 0, 'is_verified': 1, 'first_name': 1})
    if not user:
        return {'success': False, 'error': msg('User not found')}

    if persons is None:
        persons_count = await db.persons.count_documents({'user_id': user_id})
        person_with_full_birth = await db.persons.count_documents({
            'user_id': user_id,
            'birth_date': {'$exists': True, '$ne': None},
            'birth_lat': {'$exists': True, '$ne': None},
            'birth_lon': {'$exists': True, '$ne': None},
            'birth_time': {'$exists': True, '$ne': None},
        })
    else:
        persons_count = persons
        person_with_full_birth = min(with_birth or 0, persons)

    # Each item is worth a chunk; total = 100
    items = [
        {'key': 'verified',     'label': msg('Email verified'),       'done': bool(user.get('is_verified')),       'weight': 25},
        {'key': 'name',         'label': msg('First name'),           'done': bool(user.get('first_name')),        'weight': 25},
        {'key': 'person',       'label': msg('At least one person'),  'done': persons_count > 0,                   'weight': 25},
        {'key': 'birth_data',   'label': msg('Birth data complete'),  'done': person_with_full_birth > 0,          'weight': 25},
    ]
    total = sum(item['weight'] for item in items if item['done'])
    return {
        'success': True,
        'completion': total,           # 0–100, a machine value: show done/total, not "%"
        'done_count': sum(1 for item in items if item['done']),
        'total_count': len(items),
        'items': items,
        'persons_count': persons_count,
    }


# ─── Legacy password-less delete (F2) ──────────────────────────────
# App builds up to TestFlight build 2 send DELETE /api/auth/account WITHOUT a
# body and sign out whatever the answer is, so a 422 password_required left
# the account in place while the user believed it was erased (App Store
# 5.1.1(v), GDPR art. 17). Rule:
#   * a request WITH an X-App-Version header (every build from build 3 on;
#     AuthContext.authFetch sends it) must carry the current password;
#   * a request WITHOUT it (legacy build) is accepted without a password only
#     if its bearer token is fresh (issued in the last LEGACY_DELETE_FRESH_S
#     seconds, i.e. the person signed in just now) and only until
#     LEGACY_DELETE_UNTIL. A stale token keeps the 422 (sign in, try again).
# REMOVE this exception (and the constants) after LEGACY_DELETE_UNTIL:
# TestFlight builds expire 90 days after upload, so build 2 is gone by then.
APP_VERSION_HEADER = "X-App-Version"
LEGACY_DELETE_FRESH_S = 30 * 60
LEGACY_DELETE_UNTIL = datetime(2027, 3, 31, tzinfo=timezone.utc)


def _legacy_passwordless_delete_ok(request: Request) -> bool:
    if (request.headers.get(APP_VERSION_HEADER) or "").strip():
        return False
    if datetime.now(timezone.utc) >= LEGACY_DELETE_UNTIL:
        return False
    auth = request.headers.get("authorization") or ""
    payload = decode_token(auth[7:].strip()) if auth.lower().startswith("bearer ") else None
    iat = (payload or {}).get("iat")
    return isinstance(iat, (int, float)) and 0 <= time.time() - iat <= LEGACY_DELETE_FRESH_S


@auth_router.delete("/account")
async def delete_account(
    request: Request,
    data: Optional[DeleteAccountRequest] = None,
    user_id: str = Depends(get_current_user_id),
):
    """Erase the account. Body: {"password": "<current password>"} — a stolen
    or left-open session alone can't destroy the account."""
    db: AsyncIOMotorDatabase = request.app.state.db
    await _limit(request, 'delete_account', user_id)

    user = await db.users.find_one({'id': user_id}, {'_id': 0})
    if not user:
        return {'success': False, 'error': msg('User not found')}
    password = (data.password if data else None) or ''
    # 403/422, never 401: the app signs out on a 401, and a mistyped password
    # must leave the user signed in.
    legacy = not password and _legacy_passwordless_delete_ok(request)
    if legacy:
        logger.info("Account delete without password (legacy build, fresh token)")
    elif not password:
        return _error(422, 'password_required',
                      msg('Please enter your password to delete your account.'))
    elif not await averify_password(password, user.get('password_hash', '')):
        return _error(403, 'password_incorrect', msg('Current password is incorrect'))

    # Erase everything tied to the account (App Store 5.1.1(v), GDPR/KVKK
    # right to erasure). The user row goes last, so a failure part-way leaves
    # an account the person can still sign in to and delete again.
    for collection in ('persons', 'readings', 'subscriptions', 'daily_usage', 'reading_passes',
                       'rc_webhook_events'):
        await db[collection].delete_many({'user_id': user_id})
    await db.rc_webhook_events.delete_many({'app_user_id': user_id})
    # Rate-limit counters keyed by this email / user id (stored hashed).
    keys = '|'.join([_hash_key(user['email']), _hash_key(user_id)])
    scopes = '|'.join(_EMAIL_SCOPES + _USER_SCOPES)
    await db.rate_limits.delete_many({'_id': {'$regex': f'^({scopes}):({keys}):'}})
    await db.idempotency_keys.delete_many({'_id': {'$regex': f'^oracle:{re.escape(user_id)}:'}})
    await db.oracle_quick_cards.delete_many({'_id': {'$regex': f'^oracle_quick:{re.escape(user_id)}:'}})
    await db.users.delete_one({'id': user_id})
    logger.info("Account deleted: user %s", user_id)

    return {
        'success': True,
        'message': msg('Account deleted'),
        # Deleting the account does not cancel an App Store subscription:
        # Apple bills it, so only the user can cancel it in Settings.
        'subscription_note': msg('If you subscribed through the App Store, cancel the '
                                 'subscription in Settings → your name → Subscriptions. '
                                 'Deleting your account does not cancel it.'),
    }


# –– Data export (GDPR art. 20 / KVKK art. 11: data portability) ––

_EXPORT_USER_FIELDS = (
    'id', 'first_name', 'email',
    'referral_code', 'remember_me', 'preferences', 'is_verified', 'verified_at',
    'created_at', 'updated_at', 'email_changed_at', 'credit_timezone',
)


@auth_router.get("/export")
async def export_my_data(request: Request, user_id: str = Depends(get_current_user_id)):
    """Everything stored about the signed-in user, as JSON: profile, saved
    persons and pets, reading journal, plan. Secrets (password hash, codes,
    token version) are never included."""
    db: AsyncIOMotorDatabase = request.app.state.db
    await _limit(request, 'export', user_id)

    user = await db.users.find_one({'id': user_id}, {'_id': 0})
    if not user:
        return {'success': False, 'error': msg('User not found')}

    persons = await db.persons.find({'user_id': user_id}, {'_id': 0, 'user_id': 0}) \
        .sort('created_at', 1).to_list(length=None)
    readings = await db.readings.find({'user_id': user_id}, {'_id': 0, 'user_id': 0}) \
        .sort('created_at', -1).to_list(length=None)
    sub = await db.subscriptions.find_one({'user_id': user_id}, {'_id': 0, 'user_id': 0})
    usage = await db.daily_usage.find(
        {'user_id': user_id}, {'_id': 0, 'day': 1, 'used': 1,
                               'ad_bonus_claimed': 1, 'free_oracle_used': 1}).to_list(length=None)

    return {
        'success': True,
        'exported_at': datetime.now(timezone.utc).isoformat(),
        'format_version': 1,
        'user': {k: user.get(k) for k in _EXPORT_USER_FIELDS if k in user},
        'persons': persons,
        'readings': readings,
        'subscription': sub,
        'daily_usage': usage,
    }
