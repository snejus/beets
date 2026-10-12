"""Extract track credits and mix series metadata from SoundCloud titles."""

from __future__ import annotations

import re
from dataclasses import dataclass
from string import capwords


@dataclass(frozen=True)
class ParsedTitle:
    title: str
    artist: str | None = None
    album: str | None = None
    index: int | None = None
    live: bool = False


_DELIMITER = r"(?:[-&|x:@]|w/|__)"
_SPACED_DELIMITER = rf" {_DELIMITER} "
_INDEX = r"(?P<index>[\d.]+\b)"
_FULL_INDEX = rf"[\[.# 0-]+{_INDEX}\]?"
_ARTIST = r"(?P<artist>.+?)"
_ALBUM = r"#*(?P<album>.+?)"
_TITLE = r"(?P<title>.+?)"

# These forms follow beetcamp's SoundCloud mix and podcast title parser.
_SERIES_PATTERNS = tuple(
    re.compile(pattern)
    for pattern in (
        # PURE Guest.041 Kineta
        rf"^(?P<title>(?P<album>PURE Guest){_FULL_INDEX}) {_ARTIST}$",
        # Giegling Mix 01 - DJ Dustin - Wild East
        rf"^{_ALBUM}{_FULL_INDEX}{_SPACED_DELIMITER}{_ARTIST}{_SPACED_DELIMITER}{_TITLE}$",
        # discast
        rf"^{_ALBUM}{_SPACED_DELIMITER}{_FULL_INDEX}{_SPACED_DELIMITER}{_ARTIST}{_DELIMITER}.*$",
        rf"^{_ALBUM}{_SPACED_DELIMITER}{_FULL_INDEX}{_SPACED_DELIMITER}{_ARTIST}$",
        # DISSENTIENT.SPACE
        rf"^{_FULL_INDEX}{_SPACED_DELIMITER}{_ARTIST}$",
        # Ismcast Presents 156 - Parfait
        # DUSKCAST 074 : SERŌ
        # POSSESSION PODCAST #233 - FRANCK
        # DETECT [41] - Arkadian
        # DRILLCAST010 - DJ Mantis
        rf"^(?P<title>{_ALBUM}{_FULL_INDEX}){_SPACED_DELIMITER}{_ARTIST}$",
        # Axxidcast w/ Gutkein - Live 09.04.2021
        rf"^{_ALBUM}{_SPACED_DELIMITER}{_ARTIST}{_SPACED_DELIMITER}{_TITLE}$",
        # CRUDE MIX 94 - GINA
        rf"^{_ALBUM} {_FULL_INDEX}{_SPACED_DELIMITER}{_ARTIST}$",
        # FALLEN SHRINE - SACHSENTRANCE PODCAST #037
        rf"^{_ARTIST}{_SPACED_DELIMITER}(?P<title>{_ALBUM} {_FULL_INDEX})$",
        # PARALLAX14: DJ VALENTIMES @ Desert Mix
        rf"^{_ALBUM}(?P<index>[\d.]+\b){_DELIMITER} {_ARTIST}{_SPACED_DELIMITER}{_TITLE}$",
        # examine-mix-129-w-dj-jackhammer-2025-11-26
        rf"^(?P<title>{_ALBUM}{_FULL_INDEX})-w-{_ARTIST}-20[0-9-]+$",
        # RA.1022 KAVARI
        rf"^(?P<title>{_ALBUM}{_FULL_INDEX}){_ARTIST}$",
    )
)
_GENERIC_CREDIT = re.compile(r"^(.+?) - (.+)$")
_LIVE_MARKER = re.compile(r"\blive\b", re.IGNORECASE)
_LIVE_REPL = re.compile(r"(?<!^)live\b[^ ]*", re.IGNORECASE)


def parse_title(title: str) -> ParsedTitle:
    """Parse a title while keeping unrecognised titles intact."""
    live = bool(_LIVE_MARKER.search(title))
    for pattern in _SERIES_PATTERNS:
        if match := pattern.fullmatch(title):
            parts = match.groupdict()
            index_text = parts.get("index")
            index = (
                int(index_text)
                if index_text and index_text.isdecimal()
                else None
            )
            album = parts.get("album")
            artist = parts["artist"].strip()
            parsed_title = parts.get("title")
            title = parsed_title.strip() if parsed_title else title
            if album == "examine-mix":
                album = "Examine Mix"
                artist = capwords(artist.replace("-", " "))
                title = f"{album} {index}"
            return ParsedTitle(
                title=_LIVE_REPL.sub("", title),
                artist=artist,
                album=album.strip() if album else None,
                index=index,
                live=live,
            )

    if match := _GENERIC_CREDIT.fullmatch(title):
        return ParsedTitle(
            title=match[2].strip(), artist=match[1].strip(), live=live
        )
    return ParsedTitle(title=title, live=live)
