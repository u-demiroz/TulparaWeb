"""Runway ile video üretir. social/video/istekler/*.json dosyalarını okur;
videosu henüz olmayan her istek için Runway API'yi çağırır, sonucu
<marka>/video/<id>.mp4 olarak kaydeder. Anahtar RUNWAYML_API_SECRET ortam
değişkeninden gelir (GitHub Actions sırrı)."""
import json, os, sys, time, glob, urllib.request

API = "https://api.dev.runwayml.com"
KEY = os.environ.get("RUNWAYML_API_SECRET")
if not KEY:
    sys.exit("RUNWAYML_API_SECRET tanımlı değil")
HDR = {"Authorization": f"Bearer {KEY}", "X-Runway-Version": "2024-11-06",
       "Content-Type": "application/json"}

def req(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(API + path, data=data, method=method, headers=HDR)
    try:
        with urllib.request.urlopen(r, timeout=60) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{e.code} {e.read().decode()[:500]}")

ozet = []
for f in sorted(glob.glob("social/video/istekler/*.json")):
    q = json.load(open(f))
    out = f"{q['marka']}/video/{q['id']}.mp4"
    log = f"social/video/sonuclar/{q['id']}.json"
    if os.path.exists(out) or os.path.exists(log):
        continue
    os.makedirs(os.path.dirname(out), exist_ok=True)
    os.makedirs("social/video/sonuclar", exist_ok=True)
    try:
        t = req("POST", q["endpoint"], q["body"])
        tid = t["id"]
        for _ in range(120):
            time.sleep(10)
            s = req("GET", f"/v1/tasks/{tid}")
            if s["status"] in ("SUCCEEDED", "FAILED", "CANCELLED"):
                break
        if s["status"] == "SUCCEEDED":
            urllib.request.urlretrieve(s["output"][0], out)
            sonuc = {"durum": "tamam", "gorev": tid, "dosya": out,
                     "tahmini_kredi": t.get("estimatedCost", {}).get("credits")}
        else:
            sonuc = {"durum": "hata", "gorev": tid, "ayrinti": s}
    except Exception as e:
        sonuc = {"durum": "hata", "ayrinti": str(e)}
    json.dump(sonuc, open(log, "w"), ensure_ascii=False, indent=2)
    ozet.append(f"{q['id']}: {sonuc['durum']}")
print("\n".join(ozet) or "Yeni istek yok")
