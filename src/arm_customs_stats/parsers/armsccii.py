from __future__ import annotations

import re

_MAPPING = dict(zip(
    (chr(i) for i in range(0xA1, 0x100)),
    "\ue000և։)(»«—.՝,-֊…՜՛՞ԱաԲբԳգԴդԵեԶզԷէԸըԹթԺժԻիԼլԽխԾծԿկՀհՁձՂղՃճՄմՅյՆնՇշՈոՉչՊպՋջՌռՍսՎվՏտՐրՑցՒւՓփՔքՕօՖֆ՚'",
))
_TRANSLATION = str.maketrans(_MAPPING)
_ARMENIAN = re.compile(r"[Ա-Ֆա-ֆ]")
_CYRILLIC = re.compile(r"[Ѐ-ӿ]")


def _fix_repetition(text: str) -> str:
    if re.search(r"([Ա-Ֆա-ֆ])\1{3,}", text):
        return re.sub(r"(.)\1{3,}", r"\1", text)
    return text


def decode_cp1251(value) -> str | None:
    if value is None:
        return None
    text = re.sub(r"[\t\r\n ]+", " ", str(value).replace("\xa0", " ")).strip()
    if not text:
        return None

    def decode_run(match) -> str:
        try:
            return match.group().encode("latin1").decode("cp1251")
        except (UnicodeEncodeError, UnicodeDecodeError):
            return match.group()

    decoded = re.sub(r"[\x80-\xff]+", decode_run, text)
    return decoded if _CYRILLIC.search(decoded) else text


def decode_text(value, lang: str = "hy") -> str | None:
    return decode_cp1251(value) if lang == "ru" else decode_legacy(value)


def decode_legacy(value) -> str | None:
    if value is None:
        return None
    text = re.sub(r"[\t\r\n ]+", " ", str(value).replace("\xa0", " ")).strip()
    if not text:
        return None
    if _CYRILLIC.search(text) or not any(ch in _MAPPING for ch in text):
        return _fix_repetition(text)
    decoded = text.translate(_TRANSLATION)
    if not _ARMENIAN.search(decoded):
        return _fix_repetition(text)
    decoded = re.sub(r"(?<=[Ա-Ֆա-ֆ])—(?=[Ա-Ֆա-ֆ])", "և", decoded)
    return _fix_repetition(decoded)
