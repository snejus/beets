"""Describe the shape of the SoundCloud API responses the plugin reads.

The API omits or nulls most fields depending on the endpoint and on the
uploader's plan, so every key is optional and nullable wherever the sample
payloads show a null.
"""

from __future__ import annotations

from typing import Literal, TypedDict


class SoundCloudProduct(TypedDict, total=False):
    id: str
    name: str


class SoundCloudSubscription(TypedDict, total=False):
    product: SoundCloudProduct


class SoundCloudUser(TypedDict, total=False):
    avatar_url: str
    city: str | None
    comments_count: int
    country: str | None
    created_at: str
    description: str | None
    discogs_name: str | None
    first_name: str | None
    followers_count: int
    followings_count: int
    full_name: str
    id: int
    kind: Literal["user"]
    last_modified: str
    last_name: str | None
    likes_count: int
    myspace_name: str | None
    online: bool
    permalink: str
    permalink_url: str
    plan: str
    playlist_count: int
    public_favorites_count: int
    reposts_count: int
    station_urn: str | None
    subscriptions: list[SoundCloudSubscription]
    track_count: int
    uri: str
    urn: str
    username: str
    website: str | None
    website_title: str | None


class SoundCloudResourceBase(TypedDict, total=False):
    """Collect the keys SoundCloud returns for both tracks and playlists."""

    artwork_url: str | None
    created_at: str
    description: str | None
    downloadable: bool | None
    duration: int
    embeddable_by: str
    genre: str | None
    id: int
    label_name: str | None
    license: str
    permalink_url: str
    purchase_title: str | None
    purchase_url: str | None
    release: str | None
    release_day: int | None
    release_month: int | None
    release_year: int | None
    sharing: str
    streamable: bool
    tag_list: str
    title: str
    uri: str
    urn: str
    user: SoundCloudUser


class SoundCloudTrack(SoundCloudResourceBase, total=False):
    access: str
    available_country_codes: list[str] | None
    bpm: float | None
    comment_count: int | None
    commentable: bool
    download_count: int | None
    download_url: str | None
    favoritings_count: int | None
    isrc: str | None
    key_signature: str | None
    kind: Literal["track"]
    metadata_artist: str | None
    playback_count: int | None
    policy: str | None
    reposts_count: int | None
    reveal_comments: bool
    reveal_stats: bool
    secret_uri: str | None
    station_urn: str | None
    stream_url: str
    user_favorite: bool | None
    user_playback_count: int | None
    waveform_url: str


class SoundCloudPlaylist(SoundCloudResourceBase, total=False):
    ean: str | None
    kind: Literal["playlist"]
    label: SoundCloudUser | None
    label_id: int | None
    last_modified: str
    likes_count: int
    permalink: str
    playlist_type: str | None
    repost_count: int
    tags: str
    track_count: int
    tracks: list[SoundCloudTrack]
    tracks_uri: str
    type: str | None
    user_id: int
    user_urn: str


SoundCloudResource = SoundCloudTrack | SoundCloudPlaylist


class SoundCloudCollection(TypedDict, total=False):
    collection: list[SoundCloudResource]
    next_href: str | None


class SoundCloudToken(TypedDict, total=False):
    access_token: str
    expires_at: float
    expires_in: int
    refresh_token: str
    scope: str
    token_type: str
