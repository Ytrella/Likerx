#!/usr/bin/env python3
"""Real, fixed public-domain speech post only. No requests to TikTok, no cookies."""
import hashlib
import json
import pathlib
import subprocess
import tempfile
import time
import urllib.parse
import urllib.request

POST = "https://www.tiktok.com/@realdonaldtrump/video/7558116309083475230"
AGENT = "LikerxResearch/1.0 (public Wikimedia source validation)"
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

opener = urllib.request.build_opener(NoRedirect())
def request(url, headers=None):
    return opener.open(urllib.request.Request(url, headers={"User-Agent": AGENT, **(headers or {})}), timeout=30)

def api(params):
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({"action": "query", "format": "json", **params})
    t = time.monotonic()
    with request(url) as r:
        obj = json.load(r)
        print("metadata response", r.status, round(time.monotonic() - t, 3), "sec")
        return obj["query"]

def main():
    rows = api({"list":"exturlusage","euprop":"ids|title|url","eunamespace":6,"euprotocol":"https","euquery":POST.removeprefix("https://"),"eulimit":10})["exturlusage"]
    match = [i for i in rows if i["url"] == POST and i["ns"] == 6]
    assert len(match) == 1 and match[0]["pageid"] == 199396697
    page = api({"prop":"videoinfo","pageids":match[0]["pageid"],"viprop":"url|size|sha1|mime|extmetadata|derivatives"})["pages"][str(match[0]["pageid"])]
    v = page["videoinfo"][0]
    m = v["extmetadata"]
    assert m["LicenseShortName"]["value"] == "Public domain" and m["Copyrighted"]["value"] == "False" and POST in m["Credit"]["value"]
    assert v["mime"] == "video/webm" and v["size"] == 3600634 and v["sha1"] == "4f50d14df25ac8ec637c484ecc858def01b59ce6"
    parts = urllib.parse.urlsplit(v["url"])
    assert parts.scheme == "https" and parts.hostname == "upload.wikimedia.org" and parts.path == "/wikipedia/commons/a/af/I_SAVED_TIKTOK%21.webm"
    print("exact ID, page, license, mime", match[0]["pageid"], m["LicenseShortName"]["value"], v["mime"])
    t = time.monotonic()
    with request(v["url"]) as r:
        assert r.status == 200 and r.headers.get_content_type() == "video/webm"
        data = r.read(v["size"] + 1)
        print("file response",r.status,len(data),"bytes",round(time.monotonic()-t,3),"sec")
        assert len(data) == v["size"] and hashlib.sha1(data).hexdigest() == v["sha1"]
        print("sha1",v["sha1"],"sha256",hashlib.sha256(data).hexdigest())
        print("range advertised",r.headers.get("Accept-Ranges"))
    t = time.monotonic()
    with request(v["url"], {"Range":"bytes=0-4095"}) as r:
        b = r.read(4097)
        print("range",r.status,r.headers.get("Content-Range"),len(b),"bytes",round(time.monotonic()-t,3),"sec")
        assert r.status == 206 and r.headers.get("Content-Range") == f"bytes 0-4095/{len(data)}" and b == data[:4096]
    with tempfile.TemporaryDirectory(prefix="likerx-public-") as d:
        path = pathlib.Path(d) / "source.webm"
        path.write_bytes(data)
        subprocess.run(["ffprobe","-v","error","-show_entries","stream=codec_type,codec_name,width,height,avg_frame_rate","-show_entries","format=duration,size","-of","json",str(path)],check=True)
        subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(path),"-map","0:v:0","-f","null","-","-progress","pipe:1"],check=True,timeout=60)
    # Optional independent direct HTTPS decode used in the actual experiment:
    # ffmpeg -hide_banner -loglevel error -xerror -protocol_whitelist https,tls,tcp,crypto,httpproxy -rw_timeout 10000000 -user_agent 'LikerxResearch/1.0 (public Wikimedia source validation)' -i '<verified URL returned by API>' -t 3 -map 0:v:0 -f null - -progress pipe:1
if __name__ == "__main__":
    main()
