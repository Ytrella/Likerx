"""Network-free source semantics experiment; see REPORT.md. Use -I -B."""
from pathlib import Path
from importlib import import_module
import sys, json, tempfile, hashlib

ROOT = Path(__file__).resolve().parent
UPSTREAM = Path(sys.argv[1]).resolve()
REV = "5678f5371670cb3a89d5ebac499f131789803e36"

def deny(event, args):
    if event.startswith(("socket.", "subprocess.")) or event == "os.system":
        raise RuntimeError("This experiment must not use sockets or external programs")
sys.addaudithook(deny)
locked = json.loads((ROOT / "upstream-files.json").read_text())
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    # Make a minimal import tree; no extra upstream files are on sys.path.
    for name, expected in locked.items():
        data = (UPSTREAM / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError("Unexpected contents: " + name)
        out = tmp / name
        out.parent.mkdir(exist_ok=True, parents=True)
        out.write_bytes(data)
    sys.path.insert(0, str(tmp))
    Source = import_module("tiktok_dl.sources.export").TikTokExportSource
    dedupe = import_module("tiktok_dl.sources.base").dedupe
    Category = import_module("tiktok_dl.models").VideoCategory
    categories = (Category.LIKES, Category.FAVORITES)
    def url(i):
        return "https://www.tiktokv.com/share/video/7770000000000000%03d/" % i
    def record(i):
        return {"Link":url(i), "Date":"2024-01-01 00:00:00"}
    def observations(likes, favs, reverse=False):
        groups = [("Like List",{"ItemFavoriteList":list(map(record,likes))}),
                  ("Favorite Videos",{"FavoriteVideoList":list(map(record,favs))})]
        if reverse: groups.reverse()
        p = tmp / "fixture.json"
        p.write_text(json.dumps({"Likes and Favorites":dict(groups)}))
        return list(Source(p, categories).videos())
    def pairs(obs):
        return {(v.key, v.category.value) for v in obs}
    a = observations(range(1,9), [8,9,10])
    b = observations(range(1,9), [8,9,10,1])
    r = observations(range(1,9), [8,9,10], reverse=True)
    p = tmp / "fixture.txt"
    p.write_text("Like List\nDate: 2024-01-01\nLink: "+url(1)
                 +"\nComments\nDate: 2024-01-01\nVideo Link: "+url(2)+"\n")
    text_obs = list(Source(p, categories).videos())
    drift = pairs(dedupe(r)) ^ pairs(dedupe(a))
    gained = pairs(b) - pairs(a)
    assert len(a)==11 and len(b)==12 and len(dedupe(a))==len(dedupe(b))==10
    assert gained=={(a[0].key, "favorites")} and pairs(dedupe(a))==pairs(dedupe(b))
    assert len(drift)==2 and pairs(a)==pairs(r)
    assert [v.category.value for v in text_obs]==["likes","likes"]
    print(json.dumps({
        "revision":REV, "scope":"offline synthetic parser characterization only",
        "unique_posts_a_b":[len(dedupe(a)),len(dedupe(b))],
        "positive_memberships_a_b":[len(pairs(a)),len(pairs(b))],
        "new_favorite_memberships":len(gained),
        "new_rows_after_flat_dedupe":len(pairs(dedupe(b))-pairs(dedupe(a))),
        "changed_first_winner_ids_if_groups_reordered":len({i for i,t in drift}),
        "txt_expected_likes":1,"txt_emitted_likes":len(text_obs),
        "txt_spurious_likes":len(text_obs)-1,
        "assertions":"pass","tiktok_requests":0,"account_sessions":0
    }, indent=2))
