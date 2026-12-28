"""Refresh songs.json from an Apple Music playlist (address in PLAYLIST_URL). Keeps the old list if anything looks wrong."""
import json, os, re, sys, urllib.request

UA = {"User-Agent": "Mozilla/5.0"}
get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30).read().decode()

page = get(os.environ["PLAYLIST_URL"])
ids = list(dict.fromkeys(a or b for a, b in re.findall(
    r'music\.apple\.com/[a-z]{2}/(?:song/[^"\\/]*/(\d+)|album/[^"\\]*?\?i=(\d+))', page)))
count = re.search(r'"trackCount":(\d+)', page)
count = int(count[1]) if count else None
if not ids:
    sys.exit("no songs found on the playlist page: keeping the old list")
if count and len(ids) < min(count, 100) * 0.8:
    sys.exit(f"found only {len(ids)} of {count} songs: keeping the old list")

found = {}
for country in ("mn", "us"):  # some songs have a clip in one store only
    left = [i for i in ids if i not in found]
    for k in range(0, len(left), 50):
        data = json.loads(get(f"https://itunes.apple.com/lookup?id={','.join(left[k:k+50])}&country={country}"))
        for r in data["results"]:
            if r.get("previewUrl"):
                found[str(r["trackId"])] = dict(t=r["trackName"], a=r["artistName"],
                    c=r["artworkUrl100"].replace("100x100", "300x300"), p=r["previewUrl"])
songs = [found[i] for i in ids if i in found]
if len(songs) < len(ids) * 0.5:
    sys.exit(f"clips for only {len(songs)} of {len(ids)} songs: keeping the old list")

old = json.load(open("songs.json")) if os.path.exists("songs.json") else []
name = lambda s: f"{s['t']} - {s['a']}"
for s in songs:
    if name(s) not in map(name, old): print("added:", name(s))
for s in old:
    if name(s) not in map(name, songs): print("removed:", name(s))
json.dump(songs, open("songs.json", "w"), ensure_ascii=False, indent=1)
print(len(songs), "songs,", len(ids) - len(songs), "without a clip")
