"""Speech normalization for narration v3 (2026-12-11).

Turns a finished narration script into exactly what the narrator should say, before it reaches the TTS
engine. The phonemizer under Kokoro reads "$1" as "dollar one", "1997" as "nineteen hundred ninety seven"
and "CO2" as "co two"; this layer fixes those cases and anything in pronunciations.json.

    from normalize import normalize
    spoken, changes = normalize("A barrel holds 42 gallons, so $1 is about 2.4 cents.")

Rules (in order): production annotations removed -> dictionary terms (acronyms, formulas, names) ->
currency -> percentages and ranges -> multipliers -> fractions -> decades/years -> ordinals ->
units after numbers -> large and decimal numbers -> symbols -> whitespace.
Everything is deterministic and logged in `changes`, so QA can show what the narrator was given.
"""
import json, os, re
from num2words import num2words

HERE = os.path.dirname(os.path.abspath(__file__))
_DICT = None

def load_dict(path=None):
    global _DICT
    if _DICT is None or path:
        p = path or os.path.join(HERE, "pronunciations.json")
        _DICT = json.load(open(p))["entries"]
    return _DICT

def _num(x):
    """Cardinal words for an int or decimal string: '2.4' -> 'two point four', '1,500' -> 'one thousand five hundred'."""
    s = str(x).replace(",", "")
    if "." in s:
        a, b = s.split(".", 1)
        head = num2words(int(a)).replace(",", "") if a else "zero"
        return head + " point " + " ".join(num2words(int(d)) for d in b)
    return num2words(int(s)).replace(",", "")

SCALE = {"k": "thousand", "K": "thousand", "m": "million", "M": "million", "mn": "million",
         "b": "billion", "B": "billion", "bn": "billion", "t": "trillion", "T": "trillion",
         "thousand": "thousand", "million": "million", "billion": "billion", "trillion": "trillion"}

def _money(sym, amount, scale, cents_word=True):
    unit = {"$": ("dollar", "dollars"), "€": ("euro", "euros"), "£": ("pound", "pounds")}[sym]
    a = amount.replace(",", "")
    if scale:
        return f"{_num(a)} {SCALE[scale]} {unit[1]}"
    if "." in a:
        d, c = a.split(".", 1)
        c = (c + "0")[:2]
        d_i, c_i = int(d or 0), int(c)
        if d_i == 0:
            return f"{num2words(c_i)} cent{'s' if c_i != 1 else ''}"
        if c_i == 0:
            return f"{num2words(d_i)} {unit[0] if d_i == 1 else unit[1]}"
        # $3.20 reads the way people say prices: "three twenty"; keep "dollars" only for $1.05-style small sums
        if d_i < 10 and cents_word:
            return f"{num2words(d_i)} {unit[0] if d_i == 1 else unit[1]} and {num2words(c_i)} cents"
        return f"{num2words(d_i)} {unit[1]} {num2words(c_i)}"
    n = int(a)
    return f"{num2words(n)} {unit[0] if n == 1 else unit[1]}"

def _year(y):
    y = int(y)
    if 2000 <= y <= 2009:
        return num2words(y)
    return num2words(y, to="year")

def normalize(text, dict_path=None, keep_annotations=False):
    changes = []
    D = load_dict(dict_path)
    def sub(pat, fn, s, flags=0, why=""):
        def rep(m):
            out = fn(m)
            if out != m.group(0):
                changes.append((m.group(0), out, why))
            return out
        return re.sub(pat, rep, s, flags=flags)

    s = text
    if not keep_annotations:
        # production notes never reach the engine: [inhale], {emphasis}, <break>, (beat), stage directions
        s = sub(r"\[[^\]]*\]|\{[^}]*\}|<[^>]+>|\((?:beat|pause|emphasis|whisper)[^)]*\)", lambda m: " ", s, why="annotation")
    s = s.replace("—", ", ").replace("–", " to ").replace("…", ".").replace("...", ".")
    s = re.sub(r"\s+,", ",", s)

    # dictionary terms (longest first, whole word, case-sensitive); units only directly after a number
    terms = sorted(D, key=len, reverse=True)
    for t in terms:
        e = D[t]
        if e.get("unit"):
            pat = r"(?<=\d)\s?" + re.escape(t) + r"(?![A-Za-z0-9])"
            s = sub(pat, lambda m, e=e: " " + e["say"], s, why="unit")
        else:
            pat = r"(?<![A-Za-z0-9])" + re.escape(t) + r"(?![A-Za-z0-9])"
            if t == "US":
                pat = r"(?<![A-Za-z0-9])US(?![A-Za-z0-9])"
            s = sub(pat, lambda m, e=e: e["say"], s, why="dictionary")

    s = sub(r"(?<![\w])-([$€£]\d)", lambda m: "minus " + m.group(1), s, why="negative")
    # currency: $1.5T, $3 billion, $3.20, 2.4¢
    s = sub(r"([$€£])(\d[\d,]*(?:\.\d+)?)\s?(trillion|billion|million|thousand|bn|mn|[kKmMbBtT])?(?![A-Za-z])",
            lambda m: _money(m.group(1), m.group(2), m.group(3)), s, why="currency")
    s = sub(r"(\d+(?:\.\d+)?)\s?¢", lambda m: f"{_num(m.group(1))} cent{'s' if m.group(1) != '1' else ''}", s, why="currency")
    # percentage ranges and percentages: 4.00-4.25%, 2.7%
    s = sub(r"(\d+(?:\.\d+)?)\s?[-–]\s?(\d+(?:\.\d+)?)\s?%",
            lambda m: f"{_num(m.group(1).rstrip('0').rstrip('.') if '.' in m.group(1) else m.group(1))} to "
                      f"{_num(m.group(2).rstrip('0').rstrip('.') if '.' in m.group(2) else m.group(2))} percent", s, why="percent")
    s = sub(r"(\d+(?:\.\d+)?)\s?%", lambda m: f"{_num(m.group(1))} percent", s, why="percent")
    # multipliers: 3.5x, 10x, 2x
    def mult(m):
        v = m.group(1)
        if v == "2": return "twice"
        if v.endswith(".5"): return f"{num2words(int(v[:-2]))} and a half times"
        return f"{_num(v)} times"
    s = sub(r"(?<![\w.])(\d+(?:\.\d+)?)[x×](?![A-Za-z0-9])", mult, s, why="multiplier")
    # simple fractions
    FR = {"1/2": "one half", "1/3": "one third", "2/3": "two thirds", "1/4": "one quarter", "3/4": "three quarters",
          "1/5": "one fifth", "1/10": "one tenth"}
    s = sub(r"(?<![\d/])(\d+/\d+)(?![\d/])", lambda m: FR.get(m.group(1), m.group(1).replace("/", " over ")), s, why="fraction")
    # decades and years
    s = sub(r"(?<!\d)(1[0-9]|20)00s(?![A-Za-z])", lambda m: f"{num2words(int(m.group(1)))} hundreds", s, why="century")
    s = sub(r"(?<!\d)(1[0-9]|20)([1-9]0)s(?![A-Za-z])", lambda m: num2words(int(m.group(1) + m.group(2)), to="year") + "s"
            .replace("tys", "ties"), s, why="decade")
    s = s.replace("tys ", "ties ").replace("tys,", "ties,").replace("tys.", "ties.")
    s = sub(r"(?<![\d,.$])(1[1-9]\d\d|20\d\d)(?!\d|[,.]\d|%|\s?(?:gallons|miles|people|dollars|tons|barrels|feet|meters|kilometers))",
            lambda m: _year(m.group(1)), s, why="year")
    # ordinals
    s = sub(r"(?<!\d)(\d+)(st|nd|rd|th)(?![A-Za-z])", lambda m: num2words(int(m.group(1)), to="ordinal"), s, why="ordinal")
    # remaining numbers: 1,500,000 / 2.4 / 42 / 1.5 million
    s = sub(r"(?<![\w.])-(?=\d)", lambda m: "minus ", s, why="negative")
    s = sub(r"(?<![\w.])(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)(?:\s?(trillion|billion|million|thousand))?(?![\d])",
            lambda m: _num(m.group(1)) + (f" {m.group(2)}" if m.group(2) else ""), s, why="number")
    # symbols
    SYM = {"&": " and ", "+": " plus ", "=": " equals ", "≈": " about ", "~": " about ", "→": " to ", "#": " number ",
           "@": " at ", "°": " degrees", "/": " per "}
    for k, v in SYM.items():
        if k in s:
            changes.append((k, v.strip(), "symbol"))
            s = s.replace(k, v)
    s = re.sub(r"\s+([,.;:?!])", r"\1", s)
    s = re.sub(r"\s{2,}", " ", s).strip()
    return s, changes

LEFTOVER = re.compile(r"[0-9$%€£¢&@#/=+~≈→×]|\b[A-Z]{2,}\b")

def leftovers(spoken):
    """Anything that still looks unspeakable (digits, symbols, all-caps runs not in the dictionary)."""
    D = load_dict()
    says = set(w for e in D.values() for w in e["say"].split())
    bad = []
    for m in LEFTOVER.finditer(spoken):
        tok = m.group(0)
        if tok.isalpha() and tok in says:
            continue
        bad.append(tok)
    return bad

if __name__ == "__main__":
    import sys
    tests = sys.argv[1:] or [
        "A barrel holds 42 gallons, so every $1 on crude is about 2.4¢ a gallon.",
        "In April 2020, the U.S. saw oil at -$37. GDP grew 2.7% and the Fed set 4.00-4.25%.",
        "The 1800s, the 1990s, 2026, CO2, U-235, 5 km, 3.5x, 1/3, $1.5T, $3.20, the 3rd time, 1,500,000 people.",
    ]
    for t in tests:
        out, ch = normalize(t)
        print(t, "\n  ->", out, "\n  leftovers:", leftovers(out))
