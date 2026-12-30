"""Final E2E round 5: Czech "ty" register, wavespell genitive, lists with one
"or", lowercase breed names mid-sentence, small Czech wording fixes."""
import ast
import glob
import json
import os
import re

import mayan_i18n as mi
import pet_daily
import pet_i18n as pi

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CZ = re.compile(r"[áéíóúýěčřšžůťďňÁÉÍÚŮĚČŘŠŽ]")
# 2nd-person plural imperative: -te/-jte/-ěte after a consonant (indicative
# plurals end in -íte/-áte/-ete). Known non-imperatives listed.
IMPERATIVE = re.compile(r"(\w+?)(?<![íáeé])te\b")
NOT_IMPERATIVE = {"jste", "roste", "čte", "vyčte", "dítěte", "white"}  # "West highland white teriér"
EXTRA_IMPERATIVES = {"zakončete"}


def _czech_strings():
    for path in glob.glob(os.path.join(ROOT, "*.py")):
        tree = ast.parse(open(path, encoding="utf-8").read())
        docs = {id(n.body[0].value) for n in ast.walk(tree)
                if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef))
                and n.body and isinstance(n.body[0], ast.Expr)}
        for node in ast.walk(tree):
            if id(node) in docs:
                continue
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and CZ.search(node.value):
                yield os.path.basename(path), node.value
    for path in glob.glob(os.path.join(ROOT, "locales", "cs", "*.json")):
        def walk(x):
            if isinstance(x, str):
                yield x
            elif isinstance(x, dict):
                for v in x.values():
                    yield from walk(v)
            elif isinstance(x, list):
                for v in x:
                    yield from walk(v)
        for s in walk(json.load(open(path, encoding="utf-8"))):
            yield os.path.basename(path), s


def test_czech_uses_ty_imperatives():
    bad = []
    for where, s in _czech_strings():
        text = re.sub(r"\{\w+\}", "", s)
        for m in IMPERATIVE.finditer(text):
            w = m.group(0).lower()
            if w not in NOT_IMPERATIVE:
                bad.append(f"{where}: {w}: {s[:70]}")
        for w in EXTRA_IMPERATIVES:
            if re.search(rf"\b{w}\b", text, re.I):
                bad.append(f"{where}: {w}: {s[:70]}")
    assert bad == []


def test_czech_wavespell_is_genitive():
    assert mi.wave_name("cs", 12) == "Vlna Žlutého Člověka"
    assert mi.wave_name("cs", 3) == "Vlna Modré Noci"
    assert mi.wave_name("cs", 18) == "Vlna Bílého Zrcadla"
    assert len(mi.DS["cs"]["waveSeals"]) == 20
    # other languages keep the nominative seal name
    assert "Wavespell" in mi.wave_name("en", 12)


def test_occult_gift_lowercase_i():
    src = open(os.path.join(ROOT, "mayan_i18n.py"), encoding="utf-8").read()
    assert "tón I opačná" not in src


def test_or_list_one_or_before_last():
    assert pet_daily.or_list("cs", ["Voda", "Oheň", "Země", "Vzduch"]) == "Voda, Oheň, Země nebo Vzduch"
    assert pet_daily.or_list("cs", ["Země", "Vzduch"]) == "Země nebo Vzduch"
    assert pet_daily.or_list("zh", ["水", "火", "土"]) == "水、火或土"
    assert pet_daily.or_list("hi", ["जल", "अग्नि", "पृथ्वी"]) == "जल, अग्नि या पृथ्वी"


def test_czech_breed_inline_lowercase():
    assert pi.inline_breed("cs", pi.breed_name("cs", "dog", "German Shepherd")) == "německý ovčák"
    assert pi.inline_breed("cs", "Jack Russell teriér") == "Jack Russell teriér"
    assert pi.inline_breed("en", "German Shepherd") == "German Shepherd"
    # the display name itself (pickers, lists) stays capitalised
    assert pi.breed_name("cs", "dog", "German Shepherd") == "Německý ovčák"


def test_czech_wording_fixes():
    def load(name):
        return json.load(open(os.path.join(ROOT, "locales", "cs", name), encoding="utf-8"))
    decans = json.dumps(load("egyptian_data.DECANS.json"), ensure_ascii=False)
    assert "mnohokrát nechal odejít staré já" in decans
    assert "S každým koncem byl víc sám sebou" in decans
    assert "bez hamižnosti" in load("life_cycles.JUPITER_PHASE.json")["voice"]
    tones = json.dumps(load("mayan_data.GALACTIC_TONES.json"), ensure_ascii=False)
    assert "Projevení." not in tones
    assert "Kiny brány" in json.dumps(load("mayan_data.CHROMATIC_MEANINGS.json"), ensure_ascii=False)
    sabian = open(os.path.join(ROOT, "sabian.py"), encoding="utf-8").read()
    assert "Elsie Wheeler," not in sabian.split('"cs"', 1)[1].split('"hi"', 1)[0]
