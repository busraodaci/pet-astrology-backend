"""
One score scale for every compatibility number the app shows.

Decided 2026-12-29 (owner): every compatibility score — pet ↔ owner (quick
check and full synastry) and human ↔ human synastry — is shown as a
"harmony index" from 60 to 100. A low match is presented as room to grow,
never as a failure, so nobody reads "23 %" and regrets their pet.

    raw      0–100   what each model computes (pet_model.compatibility,
                     astro_calculator.calculate_compatibility_score). Raw
                     keeps its full spread so the models stay honest and
                     testable; it is returned as `raw_score`.
    display  60–100  display(raw) = round(60 + 0.4 × raw). Linear, so it is
                     monotonic: a better raw match is never shown lower.
    band             server-owned key, chosen on the display scale:
                       ≥ 90 soulmates · ≥ 80 natural · ≥ 70 growing · else learning
                     (there is deliberately no 'challenging' band). The app
                     translates the key; the server never sends band labels.

`MODEL_VERSION` / `SCORE_SCALE` let the app (and saved readings) tell which
scale a number is on: responses carry `score_scale: "harmony-v2"`.
"""

from typing import Dict

SCORE_SCALE = "harmony-v2"
MODEL_VERSION = "2026.12-harmony-v2"

FLOOR = 60
SPAN = 40          # display = FLOOR + SPAN * raw / 100

BANDS = ("soulmates", "natural", "growing", "learning")   # best → gentlest
_THRESHOLDS = ((90, "soulmates"), (80, "natural"), (70, "growing"))

# `level` kept for app builds released before harmony-v2.
_LEGACY_LEVEL = {"soulmates": "excellent", "natural": "excellent",
                 "growing": "good", "learning": "moderate"}


def _clamp_raw(raw) -> float:
    try:
        r = float(raw)
    except (TypeError, ValueError):
        r = 0.0
    if r != r:          # NaN
        r = 0.0
    return max(0.0, min(100.0, r))


def display(raw) -> int:
    """Raw 0–100 → harmony index 60–100 (integer)."""
    # +1e-9 so x.5 always rounds up (Python's round() is banker's rounding).
    return int(FLOOR + SPAN * _clamp_raw(raw) / 100 + 0.5 + 1e-9)


def band(display_score) -> str:
    """Band key for a DISPLAY score (60–100)."""
    d = float(display_score)
    for threshold, key in _THRESHOLDS:
        if d >= threshold:
            return key
    return "learning"


def legacy_level(band_key: str) -> str:
    """'excellent' | 'good' | 'moderate' for older app builds (lower case)."""
    return _LEGACY_LEVEL.get(band_key, "moderate")


def harmony(raw) -> Dict:
    """Everything a response needs for one score."""
    d = display(raw)
    b = band(d)
    return {"score": d, "raw_score": round(_clamp_raw(raw), 1), "band": b,
            "level": legacy_level(b), "score_scale": SCORE_SCALE,
            "model_version": MODEL_VERSION}
