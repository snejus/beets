"""Extract track credits and mix series metadata from SoundCloud titles."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class ParsedTitle:
    title: str
    artist: str | None = None
    album: str | None = None
    index: int | None = None


_DELIMITER = r"(?:[-&|x:@]|w/|__)"
_SPACED_DELIMITER = rf" {_DELIMITER} "
_INDEX = r"(?P<index>[\d.]+\b)"
_FULL_INDEX = rf"[\[# 0]+{_INDEX}\]?"
_ARTIST = r"(?P<artist>.+?)"
_ALBUM = r"#*(?P<album>.+?)"
_TITLE = r"(?P<title>.+?)"

# These forms follow beetcamp's SoundCloud mix and podcast title parser.
_SERIES_PATTERNS = tuple(
    re.compile(pattern)
    for pattern in (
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
        rf"^{_ALBUM}{_FULL_INDEX}{_SPACED_DELIMITER}{_ARTIST}$",
        # Axxidcast w/ Gutkein - Live 09.04.2021
        rf"^{_ALBUM}{_SPACED_DELIMITER}{_ARTIST}{_SPACED_DELIMITER}{_TITLE}$",
        # CRUDE MIX 94 - GINA
        rf"^{_ALBUM} {_FULL_INDEX}{_SPACED_DELIMITER}{_ARTIST}$",
        # FALLEN SHRINE - SACHSENTRANCE PODCAST #037
        rf"^{_ARTIST}{_SPACED_DELIMITER}{_ALBUM} {_FULL_INDEX}$",
        # PURE Guest.041 Kineta
        rf"^{_ALBUM} Guest[.]{_FULL_INDEX} {_ARTIST}$",
        # PARALLAX14: DJ VALENTIMES @ Desert Mix
        rf"^{_ALBUM}(?P<index>[\d.]+\b){_DELIMITER} {_ARTIST}{_SPACED_DELIMITER}{_TITLE}$",
    )
)
_GENERIC_CREDIT = re.compile(r"^(.+?) - (.+)$")
_LIVE_MARKER = re.compile(r" [^ ]*live[^ ]*", re.IGNORECASE)


def parse_title(title: str) -> ParsedTitle:
    """Parse a title while keeping unrecognised titles intact."""
    clean_title = _LIVE_MARKER.sub("", title)
    for pattern in _SERIES_PATTERNS:
        if match := pattern.fullmatch(clean_title):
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
            return ParsedTitle(
                title=parsed_title.strip() if parsed_title else clean_title,
                artist=artist,
                album=album.strip() if album else None,
                index=index,
            )

    if match := _GENERIC_CREDIT.fullmatch(clean_title):
        return ParsedTitle(title=match[2].strip(), artist=match[1].strip())
    return ParsedTitle(title=clean_title)
