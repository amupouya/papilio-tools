from collections.abc import Sequence
from gettext import NullTranslations, translation
from pathlib import Path


def load(
    directory: str | Path,
    /,
    *,
    domain: str,
    languages: str | Sequence[str],
    fallback: bool = False,
) -> NullTranslations:
    """Load gettext catalogs in the caller's preferred order."""
    preferred = (languages,) if isinstance(languages, str) else languages
    names = [language.replace("-", "_") for language in preferred]
    return translation(
        domain,
        localedir=directory,
        languages=names,
        fallback=fallback,
    )
