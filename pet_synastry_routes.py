"""
Pet Synastry API Routes - FastAPI
Supports cats, dogs, and future pet types
Includes breed database, birth month influences, and full synastry calculations

Errors: every pet error is a 4xx with a localized `error` (invalid input 422,
unknown breed 422 with `suggestions` + `mixed_breed`, unknown pet type 422);
an unexpected failure is a 500 with a localized message (detail in the log).
"""

from datetime import datetime
from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse

from api_messages import is_input_error
from reading_pass import PassRoute, require_reading_pass, subjects_pet_chart, subjects_pet_synastry
from security import client_ip, enforce_rate_limit
from pydantic import BaseModel, Field, field_validator

from birth_validation import past_birth_date, valid_birth_date
from typing import Optional
import logging

from i18n import current_lang
import pet_i18n as pi
import pet_model as pm
from pet_i18n import tx

from pet_synastry import (
    breakdown_texts,
    energy_tier,
    score_basis_notes,
    calculate_complete_pet_synastry,
    calculate_pet_chart,
    get_available_breeds,
    get_breed_details,
    get_birth_month_influence,
    get_breeds_for_pet_type,
    get_element_for_sign,
    PET_TYPES,
    CAT_BREEDS,
    DOG_BREEDS,
    PetInputError,
    pet_compatibility_inputs,
    resolve_breed,
    search_breeds,
    sign_relation,
    sun_element_text,
    normalize_birth,
    birth_astrology,
    certainty_notes,
    _generate_summary,
)

logger = logging.getLogger(__name__)

# Public (no login, no credit): IP rate limit, same counters as the auth limits.
QUICK_COMPAT_RATE_LIMIT = (120, 10 * 60)   # per IP per 10 minutes
SIGNS = pm.SIGNS


class PetRequestError(Exception):
    """A 4xx answer with a localized message and optional extra fields."""

    def __init__(self, status: int, error: str, **extra):
        super().__init__(error)
        self.status, self.error, self.extra = status, error, extra


def _err(status: int, error: str, **extra) -> JSONResponse:
    if status == 422:
        extra.setdefault("code", "invalid_input")
    return JSONResponse(status_code=status, content={"success": False, "error": error, **extra})


def _fail(where: str, e: Exception) -> JSONResponse:
    """Localized message for the user; the detail stays in the log."""
    lang = current_lang()
    if isinstance(e, PetRequestError):
        return _err(e.status, e.error, **e.extra)
    if isinstance(e, PetInputError):
        return _err(422, e.message(lang))
    # Log the exception TYPE only: messages can contain birth data.
    if is_input_error(e):
        logger.warning("%s: invalid input (%s)", where, type(e).__name__)
        return _err(422, pi.say(lang, 'err_date_format'))
    logger.error("%s failed (%s)", where, type(e).__name__)
    return _err(500, pi.say(lang, 'err_internal'), code="internal_error")


# Create router for pet synastry endpoints
pet_synastry_router = APIRouter(prefix="/astrology/pet", tags=["pet-synastry"], route_class=PassRoute)


# Pydantic Models
class OwnerData(BaseModel):
    birth_date: str  # YYYY-MM-DD: a real, past day (B3-07, shared validator)
    birth_time: Optional[str] = None  # HH:MM; unknown → no owner Ascendant, owner Moon only if certain
    latitude: float = Field(ge=-90, le=90, allow_inf_nan=False)
    longitude: float = Field(ge=-180, le=180, allow_inf_nan=False)
    timezone_offset: float = Field(ge=-14, le=14, allow_inf_nan=False)

    _date = field_validator("birth_date")(lambda v: past_birth_date(valid_birth_date(v, exact=True)))


class PetBirthFields(BaseModel):
    """Old requests send birth_year/birth_month[/birth_day]; new ones may send
    birth_date ('YYYY-MM-DD' | 'YYYY-MM' | 'YYYY') + birth_date_precision
    (exact | month | season | year | unknown), birth_season and adoption_date."""
    birth_month: Optional[int] = None
    birth_year: Optional[int] = None
    birth_day: Optional[int] = None   # unknown → no Moon, Sun may be two signs
    birth_date: Optional[str] = None
    birth_date_precision: Optional[str] = None
    birth_season: Optional[str] = None
    adoption_date: Optional[str] = None
    latitude: Optional[float] = Field(0.0, ge=-90, le=90, allow_inf_nan=False)
    longitude: Optional[float] = Field(0.0, ge=-180, le=180, allow_inf_nan=False)
    timezone_offset: Optional[float] = Field(0.0, ge=-14, le=14, allow_inf_nan=False)


class PetData(PetBirthFields):
    pet_type: str  # 'cat' or 'dog'
    breed: str


class PetSynastryRequest(BaseModel):
    owner: OwnerData
    pet: PetData


class QuickCompatibilityRequest(BaseModel):
    pet_type: str  # 'cat' or 'dog'
    owner_sun_sign: str
    pet_breed: str
    pet_birth_month: Optional[int] = None
    pet_birth_year: Optional[int] = None
    owner_birth_date: Optional[str] = None   # YYYY-MM-DD → adds the Chinese-zodiac part
    # Optional extras: with the same data the full synastry has, the quick
    # check returns the same score (same pet_model.compatibility call).
    pet_birth_day: Optional[int] = None
    pet_timezone_offset: Optional[float] = 0.0
    owner_moon_sign: Optional[str] = None
    pet_birth_date: Optional[str] = None
    pet_birth_date_precision: Optional[str] = None
    pet_birth_season: Optional[str] = None


class PetChartRequest(PetBirthFields):
    pet_type: str  # 'cat' or 'dog'
    breed: str


def _pet_type(pet_type: str) -> str:
    t = (pet_type or '').strip().lower()
    if t not in PET_TYPES:
        raise PetRequestError(422, pi.say(current_lang(), 'err_type', t=pet_type))
    return t


def _breed(pet_type: str, text: str) -> str:
    """Breed id from an id, a localized name or a synonym; else a 422 with
    the closest matches and the mixed-breed option."""
    bid = resolve_breed(pet_type, text)
    if bid:
        return bid
    lang = current_lang()
    sugg = search_breeds(pet_type, text, 3)
    mixed = pi.MIXED_BREED[pet_type]
    names = [pi.breed_name(lang, pet_type, b) for b in sugg]
    if sugg:
        msg = pi.say(lang, 'err_breed_suggest', breed=text, suggestions=pi.join_list(lang, names),
                     mixed=pi.breed_name(lang, pet_type, mixed))
    else:
        msg = pi.say(lang, 'err_breed_mixed', breed=text, mixed=pi.breed_name(lang, pet_type, mixed))
    raise PetRequestError(
        422, msg, code="unknown_breed",
        suggestions=[{"name": b, "display_name": n} for b, n in zip(sugg, names)],
        mixed_breed={"name": mixed, "display_name": pi.breed_name(lang, pet_type, mixed)},
        available_breeds=list(get_breeds_for_pet_type(pet_type).keys()))


def _sign(text: str) -> str:
    s = next((x for x in SIGNS if x.lower() == (text or '').strip().lower()), None)
    if not s:
        raise PetRequestError(422, pi.say(current_lang(), 'err_sign', sign=text))
    return s


# Routes

@pet_synastry_router.get("/types")
async def get_pet_types():
    """Get list of supported pet types."""
    return {
        "success": True,
        "pet_types": PET_TYPES,
        "counts": {
            "cat": len(CAT_BREEDS),
            "dog": len(DOG_BREEDS)
        }
    }


@pet_synastry_router.get("/breeds/{pet_type}")
async def get_breeds(pet_type: str, q: Optional[str] = Query(None, max_length=80)):
    """All breeds of a pet type (`name` = English id, `display_name` in the
    request language, `aliases` = search synonyms). With `q`, only matches,
    best first (any language, accents/case folded, close spellings)."""
    try:
        pet_type = _pet_type(pet_type)
        breeds = get_available_breeds(pet_type)
        if q:
            order = {b: i for i, b in enumerate(search_breeds(pet_type, q, 20))}
            breeds = sorted((b for b in breeds if b['name'] in order), key=lambda b: order[b['name']])
        return {"success": True, "pet_type": pet_type, "breeds": breeds, "count": len(breeds)}
    except Exception as e:
        return _fail("Fetching breeds", e)


# `:path` so names with a slash ("Unknown / Stray") match; plain names still do.
@pet_synastry_router.get("/breeds/{pet_type}/{breed_name:path}")
async def get_breed_info(pet_type: str, breed_name: str):
    """Get detailed information about a specific breed."""
    try:
        pet_type = _pet_type(pet_type)
        breed_name = breed_name.replace('+', ' ').replace('%20', ' ')
        return {"success": True, "breed": get_breed_details(pet_type, _breed(pet_type, breed_name))}
    except Exception as e:
        return _fail("Fetching breed", e)


@pet_synastry_router.get("/birth-month/{month}")
async def get_month_influence(month: int):
    """Get astrological influence for a birth month."""
    if month < 1 or month > 12:
        return _err(422, tx(current_lang(), 'err_month', "Month must be 1-12"))
    try:
        return {"success": True, "month": month, "influence": get_birth_month_influence(month)}
    except Exception as e:
        return _fail("Month influence", e)


def _chart_kwargs(r: PetBirthFields) -> dict:
    return dict(birth_month=r.birth_month, birth_year=r.birth_year, birth_day=r.birth_day or None,
                birth_date=r.birth_date, birth_date_precision=r.birth_date_precision,
                birth_season=r.birth_season, adoption_date=r.adoption_date)


_CHART_FIELDS = ('pet_type', 'breed', 'breed_display_name', 'birth_month', 'birth_year', 'birth_day',
                 'birth_date_precision', 'birth_season', 'birth_window',
                 'sun_sign', 'sun_signs', 'sun_certain', 'sun_elements', 'moon_sign', 'moon_certain',
                 'chinese_zodiac', 'temperament_element', 'temperament_text', 'breed_element',
                 'dominant_element', 'element_balance', 'energy_level', 'energy_source', 'adjusted_energy',
                 'combined_traits', 'ruling_planet', 'needs', 'dislikes', 'month_influence',
                 'certainty', 'gotcha_day')


@pet_synastry_router.post("/chart", dependencies=[Depends(require_reading_pass("pet_synastry", subjects=subjects_pet_chart))])
async def calculate_pet_natal_chart(request: PetChartRequest):
    """
    A pet's chart from what is known: exact day, month, season, year or
    nothing (breed temperament only), plus an optional gotcha-day chart.
    """
    try:
        pet_type = _pet_type(request.pet_type)
        breed = _breed(pet_type, request.breed)
        chart = calculate_pet_chart(
            pet_type=pet_type, breed=breed,
            birth_location_lat=request.latitude or 0.0,
            birth_location_lon=request.longitude or 0.0,
            timezone_offset=request.timezone_offset or 0.0,
            **_chart_kwargs(request))
        out = {k: chart[k] for k in _CHART_FIELDS}
        out['compatible_owner_signs'] = chart['compatible_signs']
        # Never contains the pet's own possible Sun signs; positive wording in the app.
        out['growth_owner_signs'] = chart['growth_signs']
        out['challenging_owner_signs'] = chart['growth_signs']     # old builds
        out['planets'] = {k: {'sign': v['sign'], 'degree': v['degree'], 'retrograde': v.get('retrograde', False)}
                          for k, v in chart['planets'].items()}
        return {"success": True, "chart": out}
    except Exception as e:
        return _fail("Pet chart", e)


@pet_synastry_router.post("/synastry", dependencies=[Depends(require_reading_pass("pet_synastry", subjects=subjects_pet_synastry))])
async def calculate_synastry(request: PetSynastryRequest):
    """Calculate complete pet-owner synastry with planetary aspects."""
    try:
        od, pd = request.owner, request.pet
        pet_type = _pet_type(pd.pet_type)
        try:
            owner_birth = datetime.strptime(od.birth_date, '%Y-%m-%d')
        except ValueError:
            raise PetRequestError(422, tx(current_lang(), 'err_date', "Invalid birth_date format. Use YYYY-MM-DD"))
        breed = _breed(pet_type, pd.breed)
        kw = _chart_kwargs(pd)
        result = calculate_complete_pet_synastry(
            pet_type=pet_type,
            owner_birth_date=owner_birth,
            owner_birth_time=od.birth_time,
            owner_latitude=od.latitude,
            owner_longitude=od.longitude,
            owner_timezone_offset=od.timezone_offset,
            pet_breed=breed,
            pet_birth_month=kw['birth_month'], pet_birth_year=kw['birth_year'],
            pet_birth_day=kw['birth_day'],
            pet_birth_lat=pd.latitude or 0.0,
            pet_birth_lon=pd.longitude or 0.0,
            pet_timezone_offset=pd.timezone_offset or 0.0,
            pet_birth_date=kw['birth_date'], pet_birth_date_precision=kw['birth_date_precision'],
            pet_birth_season=kw['birth_season'], pet_adoption_date=kw['adoption_date'],
        )
        syn = result['synastry']
        return {
            "success": True,
            "pet_type": pet_type,
            # harmony index 60–100 (scoring.py); raw_score is the 0–100 model value
            "compatibility_score": syn['compatibility_score'],
            "raw_score": syn['raw_score'],
            "band": syn['band'],
            "score_scale": syn['score_scale'],
            "explanation": syn['explanation'],
            "breed_only": syn['breed_only'],      # app chip; score capped at 85
            "certainty": syn['certainty'],
            "owner_chart": result['owner_chart'],
            "pet_chart": result['pet_chart'],
            "synastry": syn
        }
    except Exception as e:
        return _fail("Pet synastry", e)


@pet_synastry_router.post("/quick-compatibility")
async def quick_compatibility_check(request: QuickCompatibilityRequest, http_request: Request):
    """Quick compatibility check based on sun sign and breed."""
    await enforce_rate_limit(http_request.app.state.db, "quick_compat_ip", client_ip(http_request),
                             *QUICK_COMPAT_RATE_LIMIT)
    try:
        lang = current_lang()
        pet_type = _pet_type(request.pet_type)
        owner_sign = _sign(request.owner_sun_sign)
        if request.owner_birth_date:
            try:
                ob = datetime.strptime(request.owner_birth_date.strip()[:10], '%Y-%m-%d').date()
            except ValueError:
                raise PetRequestError(422, pi.say(lang, 'err_date_format'))
            if not 1900 <= ob.year <= datetime.now().year or ob > datetime.now().date():
                raise PetRequestError(422, pi.say(lang, 'err_date_format'))
        breed = _breed(pet_type, request.pet_breed)
        bd = get_breeds_for_pet_type(pet_type)[breed]

        # Same inputs → same call as the full synastry (pet_compatibility_inputs);
        # with fewer known inputs, fewer components ('used' lists them).
        owner_moon = next((s for s in SIGNS if s.lower() == (request.owner_moon_sign or '').lower()), None)
        birth = normalize_birth(birth_date=request.pet_birth_date, birth_year=request.pet_birth_year,
                                birth_month=request.pet_birth_month, birth_day=request.pet_birth_day or None,
                                precision=request.pet_birth_date_precision, season=request.pet_birth_season)
        tz = request.pet_timezone_offset or 0.0
        inputs = pet_compatibility_inputs(pet_type=pet_type, breed=breed, owner_sun=owner_sign,
                                          owner_moon=owner_moon, owner_birth_date=request.owner_birth_date,
                                          pet_birth=birth, pet_timezone_offset=tz)
        result = pm.compatibility(**inputs)
        astro = birth_astrology(birth, tz)
        pet_suns = inputs['pet_suns']

        owner_el = get_element_for_sign(owner_sign)
        temperament_el = bd['element_affinity']
        sun_part = result['components'].get('sun_element')
        if len(pet_suns) == 1:
            # The pet's Sun element is known: the same element pair as the full synastry.
            basis, pet_el = 'sun', pm.ELEMENT[pet_suns[0]]
            el_compat = round(sun_part['score'] / 100, 2)
        else:
            basis, pet_el = 'temperament', temperament_el
            el_compat = round(pm.element_harmony(owner_el, temperament_el) / 100, 2)
        relation = sign_relation(owner_sign, bd, pet_suns)

        sign_disp = pi.sign_name(lang, owner_sign)
        breed_disp = pi.breed_name(lang, pet_type, breed)
        breed_inline = pi.inline_breed(lang, breed_disp)   # mid-sentence form (cs lowercase)
        tips = []
        if relation == 'natural':
            tips.append(pi.say(lang, 'tip_compat', sign=sign_disp, breed=breed_inline))
        elif relation == 'growth':
            tips.append(pi.say(lang, 'tip_growth', sign=sign_disp, breed=breed_inline))
        if energy_tier(bd['energy_level']) == 'active':
            if pet_type == 'dog':
                tips.append(tx(lang, 'tip_energy_dog', "High-energy breed: a long walk or a run most days suits it."))
            else:
                tips.append(tx(lang, 'tip_energy_cat', "High-energy breed: a few short, lively games a day suit it."))
        if bd['independence'] <= 2:
            tips.append(tx(lang, 'tip_attention', "A people breed: happiest when someone is around."))
        if bd['grooming_needs'] >= 4:
            tips.append(tx(lang, 'tip_grooming', "A coat that likes regular brushing: ten quiet minutes together."))
        if bd.get('vocalization', 3) >= 4:
            if pet_type == 'cat':
                tips.append(tx(lang, 'tip_vocal_cat', "A talkative breed: expect conversations."))
            else:
                tips.append(tx(lang, 'tip_vocal_dog', "A vocal breed: there will be a lot to hear."))
        if pet_type == 'dog' and bd.get('trainability', 3) >= 4:
            tips.append(tx(lang, 'tip_train', "Quick to learn: little tricks are a favourite game."))

        return {
            "success": True,
            "pet_type": pet_type,
            "compatibility": {
                "score": result['score'],               # harmony index 60–100 (scoring.py)
                "raw_score": result['raw_score'],
                "band": result['band'],
                "score_scale": result['score_scale'],
                "used": result['used'],
                "level": result['level'].capitalize(),  # Excellent | Good | Moderate, for older builds
                "breed": breed,
                "breed_display_name": breed_disp,
                "element_match": f"{owner_el}-{pet_el}",
                "element_basis": basis,                 # 'sun' (pet Sun certain) | 'temperament'
                "element_compatibility": el_compat,
                "owner_element": owner_el,
                "pet_sun_signs": pet_suns,
                "pet_sun_elements": list(dict.fromkeys(pm.ELEMENT[s] for s in pet_suns)),
                "temperament_element": temperament_el,
                "temperament_text": pi.say(lang, 'temperament', pet_type, element=temperament_el),
                "sun_element_text": sun_element_text(owner_el, pet_suns, pet_type, lang),
                "relation": relation,
                "relation_text": pi.say(lang, 'rel_' + relation, sign=sign_disp),
                "is_compatible_sign": relation == 'natural',
                "is_growth_sign": relation == 'growth',
                "is_challenging_sign": relation == 'growth',
                "breed_description": get_breed_details(pet_type, breed)['description'],
                "quick_tips": tips,
                "summary": _generate_summary(result['score'], pet_type),
                "score_breakdown": result['components'],
                "score_breakdown_text": breakdown_texts(result['components'], bd, lang),
                "explanation": result['explanation'],
                "breed_only": bool(result.get('breed_only')),   # app chip; capped at 85
                "certainty": certainty_notes(birth, astro, pet_type, lang, has_adoption=True)
                             + score_basis_notes(result, pet_type, lang),
            }
        }
    except Exception as e:
        return _fail("Quick compatibility", e)


# The old /astrology/cat/* routes (cat-only page, untyped `dict` bodies that
# answered 500 on bad input) were removed: no app build calls them since that
# page was dropped. /astrology/pet/* covers cats (pet_type="cat").
