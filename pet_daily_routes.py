"""
POST /api/pet/daily — the free daily pet card (pet_daily.py).

No login, no reading pass, nothing stored; an IP rate limit (same counters
as the other public endpoints). The server includes `pet_daily_router`
under the /api prefix.
"""

from datetime import date as _date, datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

import pet_daily
import pet_i18n as pi
from i18n import current_lang
from pet_synastry import (PetInputError, get_breeds_for_pet_type, normalize_birth,
                          birth_astrology, parse_adoption)
from pet_synastry_routes import PetRequestError, _breed, _err, _fail, _pet_type
from security import client_ip, enforce_rate_limit

DAILY_RATE_LIMIT = (240, 10 * 60)     # per IP per 10 minutes


async def daily_rate_limit(request: Request) -> None:
    db = getattr(request.app.state, "db", None)
    if db is not None:
        await enforce_rate_limit(db, "pet_daily_ip", client_ip(request), *DAILY_RATE_LIMIT)


class DailyPet(BaseModel):
    pet_type: str
    breed: str
    birth_date: Optional[str] = None            # 'YYYY-MM-DD' | 'YYYY-MM' | 'YYYY'
    birth_date_precision: Optional[str] = None  # exact | month | season | year | unknown
    birth_season: Optional[str] = None
    adoption_date: Optional[str] = None


class DailyRequest(BaseModel):
    pet: DailyPet
    date: Optional[str] = None                  # local date 'YYYY-MM-DD'; default: today at tz_offset
    tz_offset: Optional[float] = 0.0            # hours east of UTC


pet_daily_router = APIRouter(prefix="/pet", tags=["pet-daily"])


@pet_daily_router.post("/daily", dependencies=[Depends(daily_rate_limit)])
async def daily_card(request: DailyRequest):
    try:
        lang = current_lang()
        p = request.pet
        pet_type = _pet_type(p.pet_type)
        breed = _breed(pet_type, p.breed)
        tz = float(request.tz_offset or 0.0)
        if not -14 <= tz <= 14:
            raise PetRequestError(422, pi.say(lang, 'err_date_format'))
        if request.date:
            try:
                day = _date.fromisoformat(request.date.strip())
            except ValueError:
                raise PetInputError('err_date_format', "We couldn't read that date.")
            if not 1900 <= day.year <= 2100:
                raise PetInputError('err_date_format', "We couldn't read that date.")
        else:
            day = (datetime.now(timezone.utc) + timedelta(hours=tz)).date()
        birth = normalize_birth(birth_date=p.birth_date, precision=p.birth_date_precision, season=p.birth_season)
        parse_adoption(p.adoption_date, birth)          # validated; the card itself doesn't use it
        astro = birth_astrology(birth, tz)
        key = "|".join(str(x) for x in (birth['precision'], birth['start'], birth['end'], p.adoption_date or ""))
        c = pet_daily.card(pet_type=pet_type, breed=breed, breed_data=get_breeds_for_pet_type(pet_type)[breed],
                           sun_signs=astro['sun_signs'], day=day, tz_offset=tz, lang=lang, key=key)
        return {"success": True, "pet_type": pet_type, "breed": breed,
                "breed_display_name": pi.breed_name(lang, pet_type, breed), **c}
    except Exception as e:
        return _fail("Pet daily card", e)
