"""
Tone policy (owner rule A): no user-facing text, in any of the six
languages, makes health / medical / veterinary / diet claims, talks about
death or illness, calls anything "dangerous", or uses the
"challenging"-family words for a match or a bond.

Scanned: every JSON overlay under locales/ (all languages), the English
reading tables (scripts/i18n_extract.TABLES, through the same extractor the
translators use) and every string literal in the backend's Python modules
(docstrings, logging calls and identifier-like strings skipped).

• The pet side (pet_*.py, scoring.py, pet_daily.py, locales/*/pet_*.json)
  must be clean: test_pet_side_is_clean fails on any hit.
• Everything else must be clean too: test_other_modules_are_clean fails on
  any hit (docs/reviews/content_policy_violations.md is at 0 open).
"""
import ast
import json
import os
import re
import sys


HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # backend/
sys.path.insert(0, os.path.join(HERE, "scripts"))
REPORT = os.path.join(os.path.dirname(HERE), "docs", "reviews", "content_policy_violations.md")

FORBIDDEN = {
    "health": [
        # English
        r"\bhealth\w*", r"\bmedic\w*", r"\bvet\b", r"\bvets\b", r"\bveterinar\w*", r"\bdiagnos\w*",
        r"\bdiseases?\b", r"\billness\w*", r"\bsick\w*", r"\ballerg\w*", r"\bdeaths?\b", r"\bdie\b",
        r"\bdies\b", r"\bdying\b", r"\bmedication\w*", r"\bdiets?\b", r"\bdietary\b", r"\bdangerous\b",
        r"\bchronic\w*", r"\bimmun\w*", r"\bvitamin\w*", r"\bsymptom\w*",
        # Turkish
        r"\bsağlık\w*", r"\bsağlıklı\w*", r"\bveteriner\w*", r"\bhastalı\w*", r"\bhastalan\w*",
        r"\bilaç\w*", r"\bteşhis\w*", r"\bölüm\w*", r"\bdiyet\w*", r"\balerji\w*", r"\bbağışıklık\w*",
        r"\btehlikeli\w*", r"\bkronik\w*",
        # Russian
        r"здоров\w*", r"ветеринар\w*", r"болезн\w*", r"лекарств\w*", r"медицин\w*", r"диагноз\w*",
        r"смерт\w*", r"умира\w*", r"диет\w*", r"аллерг\w*", r"иммун\w*", r"витамин\w*", r"(?<!без)опасн\w*",
        r"хроническ\w*",
        # Chinese
        r"健康", r"兽医", r"疾病", r"生病", r"医疗", r"医学", r"诊断", r"死亡", r"节食", r"过敏", r"免疫",
        r"维生素", r"危险", r"慢性病", r"药物",
        # Czech
        r"\bzdrav\w*", r"\bveterin\w*", r"\bnemoc(?!nic)\w*", r"\bonemocn\w*", r"\blék\w*", r"\bmedicín\w*",
        r"\bdiagnó?z\w*", r"\bsmrt\w*", r"\bumír\w*", r"\bzemř\w*", r"\bdiet\w*", r"\balergi\w*",
        r"\bimunit\w*", r"\bvitamín\w*", r"\bnebezpeč\w*", r"\bchronick\w*",
        # Hindi (no \b: Devanagari vowel signs are not \w)
        r"स्वास्थ्य", r"पशु ?चिकित्सक", r"बीमार", r"रोग", r"दवा", r"दवाई", r"चिकित्सा", r"निदान", r"मृत्यु",
        r"मौत", r"डाइट", r"परहेज़", r"एलर्जी", r"प्रतिरक्षा", r"विटामिन", r"ख़?तरनाक", r"इलाज",
    ],
    "challenging": [
        r"\bchalleng\w*", r"\bdifficult\w*", r"\bincompatib\w*", r"\b(bad|poor|hard|tough) match\w*",
        r"\bzorlayıcı\w*", r"\bzorluk\w*", r"\buyumsuz\w*",
        r"\bвызов\w*", r"\bнесовместим\w*", r"\bнепрост\w*",
        r"挑战", r"不相容", r"困难",
        r"\bnáročn\w*", r"\bobtížn\w*", r"\bvýzv\w*", r"\bneslučiteln\w*", r"\bnekompatib\w*",
        r"चुनौती", r"कठिन", r"मुश्किल", r"असंगत",
    ],
}
_RX = [(fam, re.compile(p, re.IGNORECASE)) for fam, ps in FORBIDDEN.items() for p in ps]


def _allow():
    with open(os.path.join(os.path.dirname(__file__), "content_policy_allowlist.txt"), encoding="utf-8") as f:
        return [re.compile(l.strip(), re.IGNORECASE) for l in f
                if l.strip() and not l.lstrip().startswith("#")]


ALLOW = _allow()
PET_SIDE = re.compile(r"^(pet_[a-z_]+\.py|scoring\.py|locales/[a-z]+/pet_[^/]+\.json|en-table:pet_[a-z_]+\.\w+)$")


def hits_in(text):
    out = []
    for fam, rx in _RX:
        for m in rx.finditer(text):
            if any(a.search(text) for a in ALLOW):
                continue
            out.append((fam, m.group(0).lower()))
    return out


# ─── collectors: (source, text) ─────────────────────────────────────
def _json_strings(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from _json_strings(v, f"{path}/{k}")
    elif isinstance(o, list):
        for v in o:
            yield from _json_strings(v, path)
    elif isinstance(o, str):
        yield o


def locale_texts():
    root = os.path.join(HERE, "locales")
    for dirpath, _, files in os.walk(root):
        for fn in sorted(files):
            if fn.endswith(".json"):
                rel = os.path.relpath(os.path.join(dirpath, fn), HERE)
                with open(os.path.join(dirpath, fn), encoding="utf-8") as f:
                    for s in _json_strings(json.load(f)):
                        yield rel, s


def english_table_texts():
    import importlib
    import i18n_extract as ix
    for mod, tabs in ix.TABLES.items():
        m = importlib.import_module(mod)
        for t in tabs:
            for _, s in ix.leaves(ix.text_of(getattr(m, t))):
                yield f"en-table:{mod}.{t}", s


class _Strings(ast.NodeVisitor):
    """String literals of a module, minus docstrings and logging calls."""

    def __init__(self):
        self.out = []

    def _body(self, node):
        body = getattr(node, "body", [])
        if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant) \
                and isinstance(body[0].value.value, str):
            body[0].value._docstring = True

    def visit_Module(self, node):
        self._body(node); self.generic_visit(node)

    def visit_FunctionDef(self, node):
        self._body(node); self.generic_visit(node)

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_ClassDef(self, node):
        self._body(node); self.generic_visit(node)

    def visit_Call(self, node):
        f = node.func
        name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")
        owner = getattr(getattr(f, "value", None), "id", "")
        if owner in ("logger", "logging", "log") or name in ("compile", "search", "sub", "match", "findall"):
            return
        self.generic_visit(node)

    def visit_Constant(self, node):
        if isinstance(node.value, str) and not getattr(node, "_docstring", False):
            s = node.value
            if " " in s or any(ord(c) > 127 for c in s):
                self.out.append(s)


SKIP_PY = {"server.py", "security.py"}


def python_texts():
    for fn in sorted(os.listdir(HERE)):
        if not fn.endswith(".py") or fn in SKIP_PY:
            continue
        with open(os.path.join(HERE, fn), encoding="utf-8") as f:
            tree = ast.parse(f.read())
        v = _Strings()
        v.visit(tree)
        for s in v.out:
            yield fn, s


def all_hits():
    seen = set()
    for src, text in [*locale_texts(), *english_table_texts(), *python_texts()]:
        for fam, term in hits_in(text):
            key = (src, fam, term, text.strip()[:90])
            if key not in seen:
                seen.add(key)
                yield key


def _split():
    pet, other = [], []
    for h in all_hits():
        (pet if PET_SIDE.match(h[0]) else other).append(h)
    return pet, other


def test_pet_side_is_clean():
    pet, _ = _split()
    assert not pet, "\n".join(f"{s}: [{fam}] {t!r} in {txt!r}" for s, fam, t, txt in pet)


def test_daily_card_texts_clean():
    import pet_daily
    bad = [(t, hits_in(t)) for t in pet_daily.all_texts() if hits_in(t)]
    assert not bad, bad


def test_other_modules_are_clean():
    """Every hit outside the pet side fails too (the natal/readings backlog is at 0).
    Fix the wording, or add a justified line to content_policy_allowlist.txt."""
    _, other = _split()
    assert not other, "content-policy hits (see docs/reviews/content_policy_violations.md):\n" + \
        "\n".join(f"{s}: [{fam}] {t!r} in {txt!r}" for s, fam, t, txt in other)


def write_report():
    """python -c 'import tests_unit.test_content_policy as t; t.write_report()'  (from backend/)"""
    _, other = _split()
    groups = {}
    for s, fam, t, txt in other:
        groups.setdefault((s, fam, t), []).append(txt)
    owner = lambda s: ("natal / readings agent" if not s.startswith(("auth", "persons", "server", "email",
                                                                        "subscription", "credits", "api_messages"))
                       else "platform agent")
    lines = ["# Content-policy violations outside the pet side",
             "",
             "Generated by `backend/tests_unit/test_content_policy.py::write_report`. The test now FAILS on any",
             "hit (no xfail). Policy: no health / medical / veterinary / diet / death / illness / \"dangerous\"",
             "wording and no \"challenging\"-family words in user-facing text (all four languages).",
             "Fix the wording; add a precise, commented regex to tests_unit/content_policy_allowlist.txt only",
             "when rewording would lose established astrological meaning.",
             "",
             "| Source | Family | Term | Count | Example | Suggested owner |",
             "|---|---|---|---|---|---|"]
    for (s, fam, t), txts in sorted(groups.items()):
        ex = txts[0].replace("|", "/").replace("\n", " ")
        ex = ex[:110] + ("…" if len(ex) > 110 else "")
        lines.append(f"| `{s}` | {fam} | `{t}` | {len(txts)} | {ex} | {owner(s)} |")
    if not groups:
        lines.append("| — | — | — | 0 | none | — |")
    lines.append("")
    lines.append(f"Status: {len(groups)} open.")
    lines.append(f"Total: {sum(len(v) for v in groups.values())} strings, {len(groups)} source/term pairs.")
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
