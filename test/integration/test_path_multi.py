# Integration test for multi-waypoint path API
import pytest
import warnings
import requests
import time

BASE_URL = 'http://192.168.3.97:8000'
RETRIES = 3
RETRY_DELAY = 2


def get_with_retries(url, **kwargs):
    for attempt in range(1, RETRIES + 1):
        try:
            resp = requests.get(url, **kwargs)
            return resp
        except requests.RequestException:
            if attempt == RETRIES:
                raise
            time.sleep(RETRY_DELAY)


def find_song_id(artist, title):
    resp = get_with_retries(f"{BASE_URL}/api/search_tracks", params={"artist": artist, "title": title})
    assert resp.status_code == 200, f"Search failed: Status: {resp.status_code}, Body: {resp.text}"
    results = resp.json()
    for song in results:
        song_artist = song.get("author") or song.get("artist") or ""
        if song_artist.lower() == artist.lower() and song.get("title", "").lower() == title.lower():
            return song["item_id"]
    if results and "item_id" in results[0]:
        return results[0]["item_id"]
    pytest.fail(f"Could not find song id for {artist} - {title}. Response: {results}")


def test_multi_waypoint_path_and_playlist():
    # pick three distinct songs expected in the test collection
    s1 = find_song_id('Red Hot Chili Peppers', 'By the Way')
    s2 = find_song_id('Nirvana', 'Smells Like Teen Spirit')
    s3 = find_song_id('System of a Down', 'Attack')

    payload = {
        'waypoints': [
            {'type': 'song', 'id': s1},
            {'type': 'song', 'id': s2},
            {'type': 'song', 'id': s3},
        ],
        'max_steps': 25,
        'steps_mode': 'per_leg'
    }

    resp = requests.post(f'{BASE_URL}/api/find_path_multi', json=payload, timeout=120)
    assert resp.status_code == 200, f"Status: {resp.status_code}, Body: {resp.text}"
    data = resp.json()
    assert isinstance(data, dict) and 'path' in data, f"Unexpected response: {data}"
    path = data['path']
    assert isinstance(path, list) and path, f"No path returned: {data}"
    track_ids = [t['item_id'] for t in path if 'item_id' in t]
    assert track_ids

    pl_resp = requests.post(f'{BASE_URL}/api/create_playlist', json={'playlist_name': 'TestPathMulti', 'track_ids': track_ids}, timeout=120)
    assert pl_resp.status_code in (200,201), f"Create playlist failed: {pl_resp.status_code} {pl_resp.text}"
    pl_data = pl_resp.json()
    assert 'playlist_id' in pl_data or 'message' in pl_data


if __name__ == '__main__':
    import sys
    sys.exit(pytest.main(['-v', '-s', __file__]))
