# Pet & Astrology Codex — Database Schema

MongoDB document collections, designed with relational principles
(close to 3NF — embedded objects only used where they're a single
unit of access, not denormalized state).

## Tables / Collections

### `users` (PK: `id`)

```
id                     str   unique     # uuid4, internal — NEVER shown in UI
email                  str   unique     # lowercase, indexed
first_name             str
password_hash          str              # pbkdf2-sha256 (600k) with random salt
# last_name / phone / phone_country_code: NO LONGER STORED (data minimisation,
# removed from existing rows at startup by maintenance.minimise_accounts)
password_reset_required bool?           # verified with ambiguous sign-ups (R2-01)
persons_migrated_at    float?           # app moved people/pets to the phone
readings_migrated_at   float?           # app moved the Oracle journal to the phone
referral_code          str   unique     # auto-generated on register
invited_by_user_id     str?  FK → users.id, nullable
remember_me            bool  default true
preferences            obj              # {language, theme, notifications_enabled}
is_verified            bool  default false
verification_code      str?  TTL field  # 6-digit, expires after 15 min
verification_code_expires float
verification_attempts  int
verification_sent_at   float
verified_at            float?
created_at             float
updated_at             float
```

Indexes: `email` unique, `id` unique, `referral_code` unique (sparse).

---

### `persons` (PK: `id`, FK: `user_id` → `users.id`) — being retired

Profiles live on the user's phone (owner decision). This collection only holds
copies made by older builds: the new app reads them once (GET /api/persons or
/export), then calls DELETE /api/persons, which deletes them and sets
`users.persons_migrated_at`. 30 days later any copy re-created by an old build
is purged at every maintenance run (maintenance.py). `readings` (Oracle
journal) follows the same pattern with `readings_migrated_at`.

```
id                     str   unique
user_id                str   FK
name                   str
chart_type             str              # 'human' | 'pet'
pet_type               str?             # 'cat' | 'dog' | ... (nullable for humans)
breed                  str?             # nullable
birth_date             str              # YYYY-MM-DD
birth_time             str              # HH:MM
birth_lat              float
birth_lon              float
birth_location_name    str
timezone               str              # e.g. 'UTC+3'
created_at             float
updated_at             float
```

Indexes: `(user_id, updated_at desc)`, `id` unique.

---

### `subscriptions` (PK: `id`, FK: `user_id` → `users.id`, 1:1 with users)

```
id                         str   unique
user_id                    str   FK unique   # only one subscription per user
plan_id                    str               # 'free' | 'premium' | 'pro' (hidden legacy "Basic")
status                     str               # 'active' | 'trialing' | 'grace_period' | 'billing_issue'
                                             # | 'expired' | 'refunded' | 'cancelled' | 'transferred' | 'past_due'
paid_source                str?              # 'revenuecat' | 'stripe' | null — a real purchase
billing_period             str?              # 'monthly' | 'yearly'
product_id                 str?              # 'premium_monthly' | 'premium_yearly'
is_trial                   bool
current_period_start       float?            # unix seconds
current_period_end         float?            # expiry of the paid period
grace_period_end           float?            # store billing grace period (access until then)
billing_issue              bool
cancel_at_period_end       bool              # auto-renewal off (will_renew = not this)
cancel_reason              str?              # RevenueCat cancel_reason
paused / auto_resume_at    bool / float?     # Google Play pause
pending_product_id         str?              # PRODUCT_CHANGE taking effect at next renewal
pending_billing_period     str?
store                      str?              # 'app_store' | 'play_store' | 'stripe' | …
management_url             str?              # from RevenueCat REST sync
trial_converted_at         float?
rc_app_user_id             str?              # = user_id (the app logs in to RevenueCat with it)
rc_environment             str?              # 'SANDBOX' | 'PRODUCTION'
rc_original_transaction_id str?
rc_transaction_id          str?
rc_last_event / _ms / _id  str/int/str       # last applied webhook (ordering guard)
rc_last_synced_at          float?            # last REST sync
rc_needs_sync              bool              # TRANSFER we couldn't resolve
stripe_customer_id         str?
stripe_subscription_id     str?
free_mode                  bool              # plan came from FREE_MODE, not a purchase
test_plan                  bool              # QA plan switch
usage                      obj               # embedded {YYYY-MM: {feature: count}} — denormalized for read perf
created_at / updated_at    float
```

Indexes: `user_id` unique, `stripe_subscription_id` sparse, `stripe_customer_id` sparse, `rc_app_user_id` sparse.

### `rc_webhook_events` (PK: `_id` = RevenueCat event id)

```
_id                 str        # event id (retries reuse it → idempotency)
type                str
app_user_id         str?
user_id             str?       # our user, once resolved
event_timestamp_ms  int?
environment         str?
status              str        # 'processing' | 'done'
result              str        # 'granted' | 'revoked' | 'stale' | 'duplicate' | 'unknown_user' | …
received_at         datetime
expires_at          datetime   # TTL: deleted after 90 days
```

Indexes: `expires_at` TTL, `user_id` sparse. Erased with the account.

**Note on usage**: this is the one denormalization we keep — counters are
accessed and incremented as a single document, so embedding wins over a
separate `usage_events` table. If we ever need event history, we'll add
`usage_events` as a child collection.

---

### `readings` (PK: `id`, FK: `user_id` → `users.id`)

```
id                     str   unique
user_id                str   FK
question               str
spread                 str               # 'single' | 'three_card' | 'compass' | 'mirror' | 'deep'
spread_label           str
anchor_kin             int?
drawn_for_day          str               # YYYY-MM-DD (idempotency key with user_id+question+spread)
mode                   str               # 'stateless' | 'random'
cards                  array             # embedded card snapshots
created_at             float
```

Indexes: `(user_id, created_at desc)`, `id` unique.

Idempotency: insertion is `find-then-create` keyed by `(user_id, question, drawn_for_day, spread)` so re-asking the same question on the same day re-uses the same row.

---

### Retention and anonymous statistics

```
users (unverified)     deleted 7 days after sign-up if never verified (maintenance.py)
oracle_quick_cards     _id oracle_quick:<user>:<day>:<unlock>, the free card of a day; TTL 2 days
event_counts           _id day|event|lang|app_version: {n, installs}; TTL 25 months; no ids
event_installs         _id day|hmac(salt_of_day, event|install_id); TTL 2 days
analytics_salts        _id day: random salt; TTL 2 days (after that hashes are unlinkable)
```

## Future tables (planned, not yet created)

### `referral_invitations` (PK: `id`)

```
id                  str  unique
inviter_user_id     str  FK → users.id
invitee_email       str
invitee_user_id     str?  FK → users.id (set on signup)
status              str   # 'sent' | 'registered' | 'rewarded'
points_awarded      int
created_at          float
completed_at        float?
```

### `referral_rewards` (PK: `id`)

```
id                       str  unique
user_id                  str  FK → users.id
source_invitation_id     str  FK → referral_invitations.id
points                   int
awarded_at               float
```

---

## 3NF compliance summary

| Rule | Status | Notes |
|------|--------|-------|
| 1NF (atomic values) | ✓ | All scalar columns are atomic. |
| 2NF (full key dep.) | ✓ | Every non-key field depends on the whole `id`. |
| 3NF (no transitive dep.) | ✓ | No non-key → non-key dependencies. |
| Embedded objects | Allowed where single-write/read access | `subscriptions.usage`, `readings.cards`, `users.preferences` |

**Trade-off**: MongoDB's strength is embedding for performance. We follow strict
3NF for *cross-entity* relationships (users / persons / subscriptions / readings
/ referrals are separate tables linked by FK), but allow embedded sub-objects
for *single-entity* internal state (preferences, usage counters, card snapshots
inside a reading).

This is the same pattern Stripe, GitHub, and most modern document-DB-backed apps
use. Strict-strict 3NF (every counter as its own table) would hurt performance
without practical benefit at our scale.
