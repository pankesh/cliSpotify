"""
Spotify search via the Web API (requires authentication).
"""

from cli_anything.spotify.core.auth import get_client


def _track_dict(item: dict) -> dict:
    return {
        "id": item["id"],
        "uri": item["uri"],
        "name": item["name"],
        "artist": ", ".join(a["name"] for a in item.get("artists", [])),
        "album": item.get("album", {}).get("name", ""),
        "duration_ms": item.get("duration_ms", 0),
        "popularity": item.get("popularity", 0),
        "explicit": item.get("explicit", False),
    }


def _artist_dict(item: dict) -> dict:
    return {
        "id": item["id"],
        "uri": item["uri"],
        "name": item["name"],
        "genres": item.get("genres", []),
        "popularity": item.get("popularity", 0),
        "followers": item.get("followers", {}).get("total", 0),
    }


def _album_dict(item: dict) -> dict:
    return {
        "id": item["id"],
        "uri": item["uri"],
        "name": item["name"],
        "artist": ", ".join(a["name"] for a in item.get("artists", [])),
        "release_date": item.get("release_date", ""),
        "total_tracks": item.get("total_tracks", 0),
        "album_type": item.get("album_type", ""),
    }


def _playlist_dict(item: dict) -> dict:
    return {
        "id": item["id"],
        "uri": item["uri"],
        "name": item["name"],
        "owner": item.get("owner", {}).get("display_name", ""),
        "total_tracks": item.get("tracks", {}).get("total", 0),
        "public": item.get("public"),
        "description": item.get("description", ""),
    }


def search_tracks(query: str, limit: int = 10) -> list:
    sp = get_client()
    results = sp.search(q=query, type="track", limit=limit)
    return [_track_dict(t) for t in results.get("tracks", {}).get("items", [])]


def search_artists(query: str, limit: int = 10) -> list:
    sp = get_client()
    results = sp.search(q=query, type="artist", limit=limit)
    return [_artist_dict(a) for a in results.get("artists", {}).get("items", [])]


def search_albums(query: str, limit: int = 10) -> list:
    sp = get_client()
    results = sp.search(q=query, type="album", limit=limit)
    return [_album_dict(a) for a in results.get("albums", {}).get("items", [])]


def search_playlists(query: str, limit: int = 10) -> list:
    sp = get_client()
    results = sp.search(q=query, type="playlist", limit=limit)
    return [_playlist_dict(p) for p in results.get("playlists", {}).get("items", [])]


def search_all(query: str, limit: int = 5) -> dict:
    """Search across all types simultaneously."""
    sp = get_client()
    results = sp.search(q=query, type="track,artist,album,playlist", limit=limit)
    return {
        "tracks": [_track_dict(t) for t in results.get("tracks", {}).get("items", [])],
        "artists": [_artist_dict(a) for a in results.get("artists", {}).get("items", [])],
        "albums": [_album_dict(a) for a in results.get("albums", {}).get("items", [])],
        "playlists": [_playlist_dict(p) for p in results.get("playlists", {}).get("items", [])],
    }


def get_recommendations(
    seed_tracks: list = None,
    seed_artists: list = None,
    seed_genres: list = None,
    limit: int = 10,
    **audio_features,
) -> list:
    """
    Get track recommendations based on seeds.
    audio_features: target_energy, target_valence, target_tempo, etc.
    """
    seed_tracks = seed_tracks or []
    seed_artists = seed_artists or []
    seed_genres = seed_genres or []
    if not (seed_tracks or seed_artists or seed_genres):
        raise ValueError("At least one seed (--track, --artist, or --genre) is required.")
    sp = get_client()
    kwargs = {"limit": limit}
    if seed_tracks:
        kwargs["seed_tracks"] = seed_tracks[:5]
    if seed_artists:
        kwargs["seed_artists"] = seed_artists[:5]
    if seed_genres:
        kwargs["seed_genres"] = seed_genres[:5]
    kwargs.update(audio_features)
    results = sp.recommendations(**kwargs)
    return [_track_dict(t) for t in results.get("tracks", [])]
