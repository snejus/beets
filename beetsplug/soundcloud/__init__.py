"""Add public SoundCloud track and release matches to the autotagger."""

from __future__ import annotations

import re
import urllib
from datetime import datetime
from functools import cached_property
from typing import TYPE_CHECKING, ClassVar

import confuse

from beets import config
from beets.autotag import AlbumInfo, TrackInfo
from beets.dbcore import types
from beets.metadata_plugins import IDResponse, SearchApiMetadataSourcePlugin

from .api import SoundCloudAPI
from .title import parse_title

SINGLE_TRACK_MAX_LENGTH = 2000

if TYPE_CHECKING:
    from collections.abc import Sequence

    from beets.library import Item
    from beets.metadata_plugins import QueryType, SearchParams

    from .api_types import (
        SoundCloudPlaylist,
        SoundCloudResource,
        SoundCloudResourceBase,
        SoundCloudTrack,
    )

GENRE_SPLIT_PAT = re.compile(r"[,;] | (?=[A-Z])")


class SoundCloudSearchResult(IDResponse):
    pass


class SoundCloudPlugin(SearchApiMetadataSourcePlugin[SoundCloudSearchResult]):
    item_types: ClassVar[dict[str, types.Type]] = {
        "soundcloud_track_urn": types.STRING,
        "soundcloud_artist_urn": types.STRING,
    }
    album_types: ClassVar[dict[str, types.Type]] = {
        "soundcloud_playlist_urn": types.STRING,
        "soundcloud_artist_urn": types.STRING,
    }

    def __init__(self) -> None:
        super().__init__()
        self.config.add(
            {
                "client_id": "",
                "client_secret": "",
                "tokenfile": "soundcloud_token.json",
            }
        )
        self.config["client_id"].redact = True
        self.config["client_secret"].redact = True

    def _tokenfile(self) -> str:
        return self.config["tokenfile"].get(confuse.Filename(in_app_dir=True))

    @cached_property
    def api(self) -> SoundCloudAPI:
        return SoundCloudAPI(
            self.config["client_id"].as_str(),
            self.config["client_secret"].as_str(),
            self._tokenfile(),
        )

    def get_search_query_with_filters(
        self,
        query_type: QueryType,
        _items: Sequence[Item],
        artist: str,
        name: str,
        va_likely: bool,
    ) -> tuple[str, dict[str, str]]:
        if query_type == "album" and va_likely:
            return name, {}
        return " ".join(filter(None, (artist, name))), {}

    def get_search_response(
        self, params: SearchParams
    ) -> list[SoundCloudSearchResult]:
        resources: Sequence[SoundCloudResource]
        if params.query_type == "track":
            resources = self.api.search_tracks(params.query, params.limit)
        else:
            resources = self.api.search_playlists(
                params.query, params.limit, playlist_type="album"
            )
        return [
            SoundCloudSearchResult(id=resource["urn"])
            for resource in resources
            if resource.get("urn")
        ]

    @staticmethod
    def _genres(resource: SoundCloudResourceBase) -> list[str] | None:
        genre = resource.get("genre")
        return (
            GENRE_SPLIT_PAT.split(genre.replace("\\", ""))
            if isinstance(genre, str) and genre
            else None
        )

    @staticmethod
    def _release_date(resource: SoundCloudResourceBase) -> tuple[int, int, int]:
        date_str = resource["created_at"]
        date = datetime.strptime(date_str, "%Y/%m/%d %H:%M:%S %z")
        return date.year, date.month, date.day

    @staticmethod
    def _artist(track: SoundCloudTrack) -> tuple[str | None, str | None]:
        user = track.get("user") or {}
        credit = track.get("metadata_artist")
        uploader_urn = user.get("urn")
        if credit:
            return credit, uploader_urn
        return user.get("username"), uploader_urn

    def _track_info(
        self,
        track: SoundCloudTrack,
        *,
        index: int | None = None,
        total: int | None = None,
        album: str | None = None,
    ) -> TrackInfo:
        artist, artist_urn = self._artist(track)
        parsed = parse_title(track.get("title") or "")
        if parsed.artist:
            artist = parsed.artist
        urn = track["urn"]
        duration = track.get("duration")
        bpm = track.get("bpm")
        year, month, day = self._release_date(track)
        albumtype = None
        albumtypes = None
        if index is None and duration is not None:
            length = round(duration / 1000) - 1
            albumtype = (
                "single" if length < SINGLE_TRACK_MAX_LENGTH else "broadcast"
            )
            albumtypes = [albumtype]
            if albumtype == "broadcast":
                albumtypes.append("dj-mix")
            if parsed.live:
                albumtypes.append("live")
        url = (
            urllib.parse.urlsplit(str(track.get("permalink_url")))
            ._replace(query="")
            .geturl()
        )
        return TrackInfo(
            title=parsed.title,
            track_id=url,
            soundcloud_track_urn=urn,
            artist=artist,
            artist_id="/".join(url.split("/")[:-1]),
            soundcloud_artist_urn=artist_urn,
            album=album or parsed.album or track.get("release"),
            albumtype=albumtype,
            albumtypes=albumtypes,
            albumstatus="Bootleg",
            length=duration / 1000 if duration is not None else None,
            index=index if index is not None else parsed.index,
            medium=1 if index is not None or parsed.index is not None else None,
            medium_index=index if index is not None else parsed.index,
            medium_total=total,
            year=year,
            month=month,
            day=day,
            genres=self._genres(track),
            label=track["metadata_artist"],
            isrc=track.get("isrc"),
            bpm=str(bpm) if bpm is not None else None,
            initial_key=track.get("key_signature"),
            cover_art_url=track.get("artwork_url"),
            data_source=self.data_source,
            data_url=url,
            media="Digital Media",
        )

    def track_for_id(self, track_id: str) -> TrackInfo | None:
        if track := self.api.get_track(track_id):
            return self._track_info(track)
        return None

    def _album_info(self, playlist: SoundCloudPlaylist) -> AlbumInfo:
        track_data = playlist.get("tracks") or []
        total = len(track_data)
        tracks: list[TrackInfo] = []
        artist_credits: dict[str, str] = {}
        for index, raw_track in enumerate(track_data, start=1):
            track = self._track_info(
                raw_track, index=index, total=total, album=playlist.get("title")
            )
            tracks.append(track)
            if track.artist:
                artist_credits.setdefault(track.artist.casefold(), track.artist)

        user = playlist.get("user") or {}
        uploader_urn = user.get("urn")
        va = len(artist_credits) > 1
        artist: str | None
        if va:
            artist = config["va_name"].as_str()
        elif artist_credits:
            artist = next(iter(artist_credits.values()))
        else:
            artist = user.get("username")

        urn = playlist["urn"]
        playlist_type = playlist.get("playlist_type") or "playlist"
        year, month, day = self._release_date(playlist)
        url = (
            urllib.parse.urlsplit(str(playlist.get("permalink_url")))
            ._replace(query="")
            .geturl()
        )
        return AlbumInfo(
            album=playlist.get("title"),
            album_id=url,
            soundcloud_playlist_urn=urn,
            artist=artist,
            artist_id="/".join(url.split("/")[:-2]),
            soundcloud_artist_urn=uploader_urn,
            tracks=tracks,
            va=va,
            albumtype=playlist_type,
            albumtypes=[playlist_type],
            barcode=playlist.get("ean"),
            year=year,
            month=month,
            day=day,
            genres=self._genres(playlist),
            label=playlist.get("label_name"),
            mediums=1,
            cover_art_url=playlist.get("artwork_url"),
            data_source=self.data_source,
            data_url=url,
            media="Digital Media",
        )

    def album_for_id(self, album_id: str) -> AlbumInfo | None:
        if playlist := self.api.get_playlist(album_id):
            return self._album_info(playlist)
        return None
