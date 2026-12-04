"""Arabic/English text normalisation and tokenisation shared by indexing and search."""
import re

_DIAC = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]")
_TATWEEL = "\u0640"
_AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
_TOKEN = re.compile(r"[\w]+", re.UNICODE)
STOP = set("في من على الى عن ان او ثم هل ما ماذا هو هي هذا هذه ذلك التي الذي و يا كل the a an of to in and or is are for on by with".split())


def normalize(text: str) -> str:
    t = (text or "").translate(_AR_DIGITS)
    t = _DIAC.sub("", t).replace(_TATWEEL, "")
    t = re.sub("[إأآٱ]", "ا", t)
    t = t.replace("ى", "ي").replace("ة", "ه").replace("ؤ", "و").replace("ئ", "ي")
    return t.lower()


def tokens(text: str):
    return [w for w in _TOKEN.findall(normalize(text)) if w not in STOP and len(w) > 1]


def strip_al(w: str) -> str:
    return w[2:] if w.startswith("ال") and len(w) > 4 else w


def terms(text: str):
    return [strip_al(w) for w in tokens(text)]
