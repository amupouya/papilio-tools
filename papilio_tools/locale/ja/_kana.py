from jaconv import h2z, hira2kata, kata2hira, z2h


def to_hiragana(value: str, /) -> str:
    return kata2hira(value)


def to_katakana(value: str, /) -> str:
    return hira2kata(value)


def to_full_width(
    value: str, /, *, kana: bool = True, ascii: bool = False, digits: bool = False
) -> str:
    return h2z(value, kana=kana, ascii=ascii, digit=digits)


def to_half_width(
    value: str, /, *, kana: bool = True, ascii: bool = False, digits: bool = False
) -> str:
    return z2h(value, kana=kana, ascii=ascii, digit=digits)
