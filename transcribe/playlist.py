"""Save a Spotify playlist's track list. Run from the repository root:

    uvx --from spotdl python transcribe/playlist.py https://open.spotify.com/playlist/... library/playlists/name.json
"""
import inspect
import json
import sys

from spotdl.types.playlist import Playlist
from spotdl.utils.config import DEFAULT_CONFIG
from spotdl.utils.spotify import SpotifyClient


def main(url, target):
    settings = dict(client_id=DEFAULT_CONFIG['client_id'], client_secret=DEFAULT_CONFIG['client_secret'],
                    user_auth=False, no_cache=True, headless=True, max_retries=3, use_cache_file=False)
    accepted = inspect.signature(SpotifyClient.init).parameters
    SpotifyClient.init(**{key: value for key, value in settings.items() if key in accepted})
    about, songs = Playlist.get_metadata(url)
    tracks = [dict(id=song.song_id, title=song.name, artist=', '.join(song.artists), seconds=song.duration,
                   album=getattr(song, 'album_name', None)) for song in songs]
    with open(target, 'w') as file:
        json.dump(dict(name=about['name'], id=url.split('/')[-1].split('?')[0], tracks=tracks), file, ensure_ascii=False, indent=1)
    print(about['name'], len(tracks), 'tracks')


if __name__ == '__main__':
    main(*sys.argv[1:])
