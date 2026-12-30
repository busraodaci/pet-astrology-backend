"""
Persons (saved people and pets) — SERVER COPIES, being retired.

Owner decision (privacy by design, GDPR art. 5(1)(c) / 25): people's and
pets' profiles live ONLY on the user's phone. The compute endpoints take the
birth data in the request body and store nothing. This router stays for the
one-time migration of the new app and for older installed builds:

GET    /api/persons              - List the server copies (migration read)
GET    /api/persons/export       - Same data as a portable export
GET    /api/persons/{person_id}  - Get single person
POST   /api/persons              - DEPRECATED (old builds): create; answer has deprecated: true
PUT    /api/persons/{person_id}  - DEPRECATED (old builds): update; deprecated: true
DELETE /api/persons/{person_id}  - Delete one server copy
DELETE /api/persons              - Delete ALL server copies of this user and record
                                   users.persons_migrated_at (the app migrated)

Retention: 30 days after persons_migrated_at, any server copy of that user
(e.g. re-created by an old build still installed on another device) is purged
by the background job in maintenance.py.

Each person stores: name, birth_date, birth_time, birth location (lat/lon/name),
timezone info. Belongs to a user via user_id.

Uses MongoDB for storage, same auth dependency as auth_routes.py.
"""

import asyncio
import logging
import re
import time
import uuid
from datetime import date as date_cls, datetime, timedelta
from typing import Literal, Optional, List

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field, field_validator, model_validator
from motor.motor_asyncio import AsyncIOMotorDatabase

# Import auth dependency from auth_routes
from auth_routes import get_current_user_id
from astro_calculator import get_timezone_for_location
from api_messages import msg

# Router
persons_router = APIRouter(prefix="/persons", tags=["persons"])


# –– Pydantic Models ––

# Limits: generous for real data, small enough that the collection can't be
# used as free storage. A violation answers 422 with a localized `error`
# (see server.validation_error_handler).
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d(:[0-5]\d)?$")


def _check_date(v: Optional[str]) -> Optional[str]:
    if v is None or v == "":
        return v
    if not _DATE_RE.match(v):
        raise ValueError("birth_date must be YYYY-MM-DD")
    d = date_cls.fromisoformat(v)            # rejects 2023-02-30
    if not (1800 <= d.year <= 2200):
        raise ValueError("birth_date out of range")
    return v


def _check_time(v: Optional[str]) -> Optional[str]:
    if v is None or v == "":
        return v
    if not _TIME_RE.match(v):
        raise ValueError("birth_time must be HH:MM")
    return v


class _PersonFields(BaseModel):
    chart_type: Optional[Literal["human", "pet"]] = None
    pet_type: Optional[str] = Field(None, max_length=30)        # 'cat' | 'dog' | ...
    breed: Optional[str] = Field(None, max_length=100)          # free text, when pet
    birth_date: Optional[str] = Field(None, max_length=10)      # "1993-10-12"
    birth_time: Optional[str] = Field(None, max_length=8)       # "04:35"
    birth_lat: Optional[float] = Field(None, ge=-90, le=90)
    birth_lon: Optional[float] = Field(None, ge=-180, le=180)
    birth_location_name: Optional[str] = Field(None, max_length=200)  # "Darıca, Kocaeli, Turkey"
    timezone: Optional[str] = Field(None, max_length=64)        # "UTC+3"
    timezone_offset: Optional[float] = Field(None, ge=-14, le=14)   # 3.0
    # "This profile is me" (the app's own profile). Stored so a later export
    # to the phone keeps the flag (D7).
    is_self: Optional[bool] = None

    _date = field_validator("birth_date")(_check_date)
    _time = field_validator("birth_time")(_check_time)


    @field_validator("chart_type", mode="before")
    @classmethod
    def _chart_type(cls, v):
        # Old builds send 'Human' / 'PET'; anything else is refused (422).
        return v.strip().lower() if isinstance(v, str) else v

    @model_validator(mode="after")
    def _pet_not_born_in_future(self):
        if self.chart_type == "pet" and self.birth_date:
            if date_cls.fromisoformat(self.birth_date) > date_cls.today() + timedelta(days=1):
                raise ValueError("birth_date is in the future")
        return self


class PersonCreate(_PersonFields):
    name: str = Field(..., min_length=1, max_length=200)
    chart_type: Optional[Literal["human", "pet"]] = "human"


class PersonUpdate(_PersonFields):
    name: Optional[str] = Field(None, max_length=200)


# –– Helpers ––

def person_to_dict(person: dict) -> dict:
    """Convert MongoDB document to API response dict (exclude _id)."""
    return {
        'id': person['id'],
        'name': person['name'],
        # Default to 'human' so legacy rows (created before chart_type
        # was a field) still render correctly in the new UI.
        'chart_type': person.get('chart_type') or 'human',
        'pet_type': person.get('pet_type'),
        'breed': person.get('breed'),
        'birth_date': person.get('birth_date'),
        'birth_time': person.get('birth_time'),
        'birth_lat': person.get('birth_lat'),
        'birth_lon': person.get('birth_lon'),
        'birth_location_name': person.get('birth_location_name'),
        'timezone': person.get('timezone'),
        'timezone_offset': person.get('timezone_offset'),
        # Fields of the on-phone profile shape (frontend lib/localStore.js),
        # so the one-time move to the phone keeps them (D7).
        'is_self': bool(person.get('is_self')),
        # Unknown birth time = no time stored (the app sends null / "").
        'birth_time_known': bool(person.get('birth_time')),
        'created_at': person.get('created_at'),
        'updated_at': person.get('updated_at'),
    }


def _mark_self(persons: list, first_name: str) -> list:
    """Old builds had no "this is me" flag. If no exported profile carries
    it, the one human profile named like the account (the app's onboarding
    creates "me" with the account's first name) is marked, so it arrives on
    the phone as the user's own profile. Ambiguous → nothing is marked."""
    if any(p['is_self'] for p in persons) or not first_name:
        return persons
    name = first_name.strip().casefold()
    hits = [p for p in persons if p['chart_type'] == 'human'
            and (p.get('name') or '').strip().casefold() == name]
    if len(hits) == 1:
        hits[0]['is_self'] = True
    return persons


# –– Timezone resolution ––
# A person's UTC offset at birth depends on place AND date (daylight saving,
# historical changes: Istanbul was UTC+2 in 1975 winter, UTC+3 from 2016).
# The app detects it in the background when a city is picked, but a person
# saved before that answer arrived ended up with no timezone, and the natal
# chart form then opened with an empty timezone. The server now fills it in.

logger = logging.getLogger(__name__)
_TZ_RE = re.compile(r"^UTC([+-])(\d{1,2})(?::(\d{2}))?$")


def _tz_offset(tz: str) -> Optional[float]:
    m = _TZ_RE.match(tz or "")
    if not m:
        return None
    hours = int(m.group(2)) + (int(m.group(3) or 0) / 60)
    return -hours if m.group(1) == "-" else hours


def _compute_timezone(doc: dict) -> Optional[dict]:
    """{'timezone', 'timezone_offset'} for a person with place + date, else None."""
    lat, lon, date = doc.get('birth_lat'), doc.get('birth_lon'), doc.get('birth_date')
    if lat is None or lon is None or not date:
        return None
    try:
        when = datetime.fromisoformat(f"{date}T{doc.get('birth_time') or '12:00'}")
        tz = get_timezone_for_location(float(lat), float(lon), when)
    except Exception as e:  # bad date/time strings shouldn't break saving
        # No birth data in logs: only the error type.
        logger.warning("Timezone lookup failed for person %s: %s", doc.get('id'), type(e).__name__)
        return None
    offset = _tz_offset(tz)
    return {'timezone': tz, 'timezone_offset': offset} if offset is not None else None


async def _compute_timezone_async(doc: dict) -> Optional[dict]:
    """_compute_timezone in a worker thread: the polygon lookup blocks."""
    return await asyncio.to_thread(_compute_timezone, doc)


async def _heal_missing_timezone(db: AsyncIOMotorDatabase, doc: dict) -> dict:
    """Fill in and persist the timezone of a person saved without one."""
    if doc.get('timezone'):
        return doc
    tz = await _compute_timezone_async(doc)
    if tz:
        await db.persons.update_one({'id': doc['id'], 'user_id': doc['user_id']}, {'$set': tz})
        doc = {**doc, **tz}
    return doc


def _mark_deprecated(response: Response) -> None:
    """RFC 9745 Deprecation header: server-side profiles are being retired."""
    response.headers["Deprecation"] = "true"
    response.headers["Link"] = '</api/persons/export>; rel="alternate"'


# –– Routes ––

@persons_router.get("")
async def list_persons(
    request: Request,
    user_id: str = Depends(get_current_user_id)
):
    """List all persons belonging to the current user, newest first."""
    db: AsyncIOMotorDatabase = request.app.state.db
    
    cursor = db.persons.find(
        {'user_id': user_id},
        {'_id': 0}
    ).sort('updated_at', -1)
    
    persons = []
    async for doc in cursor:
        doc = await _heal_missing_timezone(db, doc)
        persons.append(person_to_dict(doc))
    
    return {'success': True, 'persons': persons}


@persons_router.get("/export")
async def export_persons(
    request: Request,
    user_id: str = Depends(get_current_user_id)
):
    """Every server copy of this user's people and pets, for the app's one-time
    migration to on-device storage (and data portability, GDPR art. 20)."""
    db: AsyncIOMotorDatabase = request.app.state.db
    docs = await db.persons.find({'user_id': user_id}, {'_id': 0}) \
        .sort('created_at', 1).to_list(length=None)
    user = await db.users.find_one({'id': user_id},
                                   {'_id': 0, 'persons_migrated_at': 1, 'first_name': 1}) or {}
    return {
        'success': True,
        'exported_at': datetime.now().astimezone().isoformat(),
        'format_version': 1,
        'persons': _mark_self([person_to_dict(d) for d in docs], user.get('first_name') or ''),
        'migrated_at': user.get('persons_migrated_at'),
    }


@persons_router.delete("")
async def delete_all_persons(
    request: Request,
    user_id: str = Depends(get_current_user_id)
):
    """Delete every server copy of this user's people and pets (the app keeps
    them on the phone now) and record the migration time."""
    db: AsyncIOMotorDatabase = request.app.state.db
    res = await db.persons.delete_many({'user_id': user_id})
    now = time.time()
    await db.users.update_one({'id': user_id, 'persons_migrated_at': {'$exists': False}},
                              {'$set': {'persons_migrated_at': now}})
    return {'success': True, 'deleted': res.deleted_count,
            'message': msg('Your saved profiles were removed from our server. '
                           'They stay on this phone.')}


@persons_router.get("/{person_id}")
async def get_person(
    person_id: str,
    request: Request,
    user_id: str = Depends(get_current_user_id)
):
    """Get a single person by ID (must belong to current user)."""
    db: AsyncIOMotorDatabase = request.app.state.db
    
    person = await db.persons.find_one(
        {'id': person_id, 'user_id': user_id},
        {'_id': 0}
    )
    if not person:
        return {'success': False, 'error': msg('Person not found')}
    
    person = await _heal_missing_timezone(db, person)
    return {'success': True, 'person': person_to_dict(person)}


@persons_router.post("")
async def create_person(
    data: PersonCreate,
    request: Request,
    response: Response,
    user_id: str = Depends(get_current_user_id)
):
    """Create a new person with birth data.

    No quota: profiles live on the phone with no limit (older builds only).
    """
    db: AsyncIOMotorDatabase = request.app.state.db

    name = data.name.strip()
    if not name:
        return {'success': False, 'error': msg('Name is required')}

    # No saved-person quota any more: people and pets live on the phone with
    # no limit (D13); this endpoint only serves older builds.

    person_id = str(uuid.uuid4())
    now = time.time()
    
    chart_type = data.chart_type or 'human'

    person_doc = {
        'id': person_id,
        'user_id': user_id,
        'name': name,
        'chart_type': chart_type,
        'pet_type': (data.pet_type or '').lower() or None,
        'breed': data.breed,
        'birth_date': data.birth_date,
        'birth_time': data.birth_time,
        'birth_lat': data.birth_lat,
        'birth_lon': data.birth_lon,
        'birth_location_name': data.birth_location_name,
        'timezone': data.timezone,
        'timezone_offset': data.timezone_offset,
        'created_at': now,
        'updated_at': now,
    }
    if data.is_self:
        person_doc['is_self'] = True
    
    if not person_doc['timezone']:
        person_doc.update(await _compute_timezone_async(person_doc) or {})

    await db.persons.insert_one(person_doc)

    _mark_deprecated(response)
    return {'success': True, 'deprecated': True, 'person': person_to_dict(person_doc)}


@persons_router.put("/{person_id}")
async def update_person(
    person_id: str,
    data: PersonUpdate,
    request: Request,
    response: Response,
    user_id: str = Depends(get_current_user_id)
):
    """Update an existing person (must belong to current user)."""
    db: AsyncIOMotorDatabase = request.app.state.db
    
    existing = await db.persons.find_one(
        {'id': person_id, 'user_id': user_id},
        {'_id': 0}
    )
    if not existing:
        return {'success': False, 'error': msg('Person not found')}
    
    # Build update dict — only update fields that were provided
    update_fields = {'updated_at': time.time()}
    
    if data.name is not None:
        name = data.name.strip()
        if not name:
            return {'success': False, 'error': msg('Name cannot be empty')}
        update_fields['name'] = name
    
    if data.chart_type is not None:
        update_fields['chart_type'] = data.chart_type
    if data.pet_type is not None:
        update_fields['pet_type'] = (data.pet_type or '').lower() or None
    if data.breed is not None:
        update_fields['breed'] = data.breed
    if data.birth_date is not None:
        update_fields['birth_date'] = data.birth_date
    # An explicit null clears the time ("time unknown", e.g. pets).
    if data.birth_time is not None or 'birth_time' in data.model_fields_set:
        update_fields['birth_time'] = data.birth_time or None
    if data.birth_lat is not None:
        update_fields['birth_lat'] = data.birth_lat
    if data.birth_lon is not None:
        update_fields['birth_lon'] = data.birth_lon
    if data.birth_location_name is not None:
        update_fields['birth_location_name'] = data.birth_location_name
    if data.timezone is not None:
        update_fields['timezone'] = data.timezone
    if data.timezone_offset is not None:
        update_fields['timezone_offset'] = data.timezone_offset
    if data.is_self is not None:
        update_fields['is_self'] = bool(data.is_self)

    place_or_date_changed = any(
        k in update_fields and update_fields[k] != existing.get(k)
        for k in ('birth_lat', 'birth_lon', 'birth_date', 'birth_time')
    )
    if 'timezone' not in update_fields and (place_or_date_changed or not existing.get('timezone')):
        tz = await _compute_timezone_async({**existing, **update_fields})
        if tz:
            update_fields.update(tz)

    await db.persons.update_one(
        {'id': person_id, 'user_id': user_id},
        {'$set': update_fields}
    )
    
    updated = await db.persons.find_one(
        {'id': person_id, 'user_id': user_id},
        {'_id': 0}
    )
    _mark_deprecated(response)
    return {'success': True, 'deprecated': True, 'person': person_to_dict(updated)}


@persons_router.delete("/{person_id}")
async def delete_person(
    person_id: str,
    request: Request,
    user_id: str = Depends(get_current_user_id)
):
    """Delete a person (must belong to current user)."""
    db: AsyncIOMotorDatabase = request.app.state.db
    
    existing = await db.persons.find_one(
        {'id': person_id, 'user_id': user_id},
        {'_id': 0, 'name': 1}
    )
    if not existing:
        return {'success': False, 'error': msg('Person not found')}
    
    await db.persons.delete_one({'id': person_id, 'user_id': user_id})
    
    return {'success': True, 'message': msg('Person {name} deleted', name=existing.get("name", ""))}
