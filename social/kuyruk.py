#!/usr/bin/env python3
"""Paylaşım kuyruğu: mükerrer paylaşımı önler, yayın geçmişini kaydeder.

Her değişiklik origin/social-assets'in son hâli üzerine yapılır ve push ile kesinleşir. İki görev aynı gönderiyi
aynı anda alamaz: ikinci push reddedilir, durum yeniden okunur ve gönderi artık "hazir" olmadığı için komut durur.

  python3 social/kuyruk.py liste <marka>                         zamanı gelenler ve yarım kalanlar
  python3 social/kuyruk.py sahiplen <marka> <id>                 paylaşmadan HEMEN ÖNCE (çıkış 0 = paylaşabilirsin)
  python3 social/kuyruk.py yayinda <marka> <id> <yayin_id> [link]
  python3 social/kuyruk.py hata <marka> <id> "<kısa neden>"      paylaşılmadığı doğrulandıysa
  python3 social/kuyruk.py kontrol                               kuyruk sağlığı
"""
import collections
import datetime as dt
import json
import pathlib
import subprocess
import sys
import time
from zoneinfo import ZoneInfo

KOK = pathlib.Path(__file__).resolve().parent.parent
DAL = "social-assets"
KUYRUK = KOK / "social/queue.json"
GECMIS = KOK / "social/gecmis.jsonl"
MARKALAR = KOK / "social/brands.json"
YASAK = {"17841475233757895", "17841438765085614"}  # Güçlü F1, Hookah Map
EN_COK_DENEME = 3


def git(*a, kontrol=True):
    r = subprocess.run(["git", "-C", str(KOK), *a], capture_output=True, text=True)
    if kontrol and r.returncode:
        sys.exit(f"git {a[0]} başarısız: {r.stderr.strip()[:300]}")
    return r


def simdi():
    return dt.datetime.now(ZoneInfo("Europe/Istanbul"))


def oku():
    return json.loads(KUYRUK.read_text(encoding="utf-8"))


def bul(veri, marka, kimlik):
    for p in veri["posts"]:
        if p["brand"] == marka and p["id"] == kimlik:
            return p
    sys.exit(f"{marka}/{kimlik} kuyrukta yok.")


def esitle():
    if git("status", "--porcelain", "--untracked-files=no").stdout.strip():
        sys.exit("Önce kaydedilmemiş değişiklikleri commit'le ve push'la.")
    git("fetch", "-q", "origin", DAL)
    if git("log", "--oneline", f"origin/{DAL}..HEAD").stdout.strip():
        sys.exit("Push edilmemiş commit var; önce `git pull --rebase` ve `git push` yap.")
    git("reset", "-q", "--hard", f"origin/{DAL}")


def uygula(degistir, mesaj, gecmis=None):
    for i in range(5):
        esitle()
        veri = oku()
        satir = degistir(veri)
        KUYRUK.write_text(json.dumps(veri, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if gecmis:
            with GECMIS.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"zaman": simdi().isoformat(timespec="seconds"), **gecmis, **(satir or {})}, ensure_ascii=False) + "\n")
        git("add", "social/queue.json", *(["social/gecmis.jsonl"] if gecmis else []))
        git("commit", "-q", "-m", mesaj)
        if git("push", "-q", "origin", f"HEAD:{DAL}", kontrol=False).returncode == 0:
            return
        git("reset", "-q", "--hard", f"origin/{DAL}")
        time.sleep(1 + i)
    sys.exit("Push 5 denemede yapılamadı; değişiklik kaydedilmedi.")


def liste(marka):
    esitle()
    n = simdi()
    for p in sorted(oku()["posts"], key=lambda x: (x["date"], x["time"])):
        if p["brand"] != marka or p["date"] > n.date().isoformat():
            continue
        if p["status"] == "hazir":
            print(json.dumps({"yapilacak": "paylas", **p}, ensure_ascii=False))
        elif p["status"] == "yayinlaniyor":
            print(json.dumps({"yapilacak": "once_hesapta_ara", **p}, ensure_ascii=False))
        elif p["status"] == "hata" and p.get("deneme", 0) < EN_COK_DENEME:
            print(json.dumps({"yapilacak": "once_hesapta_ara_sonra_yeniden_dene", **p}, ensure_ascii=False))


def sahiplen(marka, kimlik):
    sayfa = json.loads(MARKALAR.read_text(encoding="utf-8"))[marka].get("instagram", {}).get("page_id")
    if sayfa in YASAK:
        sys.exit("Bu hesaba paylaşım yasak.")

    def d(veri):
        p = bul(veri, marka, kimlik)
        if p.get("yayin_id"):
            sys.exit(f"DUR: {marka}/{kimlik} zaten yayında ({p['yayin_id']}).")
        if p["status"] not in ("hazir", "hata"):
            sys.exit(f"DUR: {marka}/{kimlik} durumu '{p['status']}'.")
        if p.get("deneme", 0) >= EN_COK_DENEME:
            sys.exit(f"DUR: {marka}/{kimlik} {EN_COK_DENEME} kez denendi, elle bakılmalı.")
        if p["date"] > simdi().date().isoformat():
            sys.exit(f"DUR: {marka}/{kimlik} tarihi gelmedi ({p['date']}).")
        p["status"] = "yayinlaniyor"
        p["deneme"] = p.get("deneme", 0) + 1
        p["sahiplenme"] = simdi().isoformat(timespec="seconds")

    uygula(d, f"{marka} {kimlik}: paylaşım başladı")
    print("TAMAM: şimdi paylaş.")


def yayinda(marka, kimlik, yayin_id, link=""):
    def d(veri):
        p = bul(veri, marka, kimlik)
        if p.get("yayin_id"):
            sys.exit(f"DUR: {marka}/{kimlik} için zaten yayın kaydı var ({p['yayin_id']}).")
        if any(str(x.get("yayin_id")) == yayin_id for x in veri["posts"]):
            sys.exit(f"DUR: {yayin_id} başka bir gönderiye kayıtlı.")
        p.update(status="yayinda", yayin_id=yayin_id, yayin_tarihi=simdi().strftime("%Y-%m-%dT%H:%M"))
        if link:
            p["permalink"] = link
        p.pop("sahiplenme", None)
        p.pop("hata", None)
        return {"kanal": p.get("channel", "instagram")}

    uygula(d, f"{marka} {kimlik} yayında", {"olay": "yayinda", "marka": marka, "id": kimlik, "yayin_id": yayin_id, "link": link})
    print("Kaydedildi.")


def hata(marka, kimlik, neden):
    def d(veri):
        p = bul(veri, marka, kimlik)
        if p.get("yayin_id"):
            sys.exit("DUR: gönderi yayında görünüyor, hata yazılmaz.")
        p.update(status="hata", hata=neden[:300])
        p.pop("sahiplenme", None)
        return {"kanal": p.get("channel", "instagram"), "deneme": p.get("deneme", 0)}

    uygula(d, f"{marka} {kimlik}: paylaşım hatası", {"olay": "hata", "marka": marka, "id": kimlik, "neden": neden[:300]})
    print("Hata kaydedildi.")


def kontrol():
    veri, markalar, sorun = oku()["posts"], json.loads(MARKALAR.read_text(encoding="utf-8")), []
    bugun = simdi().date().isoformat()
    for k, n in collections.Counter((p["brand"], p["id"]) for p in veri).items():
        if n > 1:
            sorun.append(f"aynı kod {n} kez: {k}")
    for k, n in collections.Counter(str(p["yayin_id"]) for p in veri if p.get("yayin_id")).items():
        if n > 1:
            sorun.append(f"aynı yayın kimliği {n} kez: {k}")
    for k, n in collections.Counter((p["brand"], p.get("channel", "instagram"), p["caption"].strip()) for p in veri if p["status"] != "iptal").items():
        if n > 1:
            sorun.append(f"aynı metin {n} kez: {k[0]} {k[1]}")
    for p in veri:
        ad = f"{p['brand']}/{p['id']}"
        if p["brand"] not in markalar:
            sorun.append(f"tanımsız marka: {ad}")
        if p["status"] == "yayinda" and not p.get("yayin_id"):
            sorun.append(f"yayın kimliği yok: {ad}")
        if p["status"] != "hazir":
            continue
        if p["date"] < bugun:
            sorun.append(f"tarihi geçmiş, yayınlanmamış: {ad} {p['date']}")
        klasor = KOK / p["brand"] / "ig" / p["id"]
        yollar = [KOK / p["li_image"]] if p.get("li_image") else [klasor / f"{p['id']}-{i}.jpg" for i in range(1, p["slides"] + 1)]
        sorun += [f"görsel yok: {ad} {y.name}" for y in yollar if not y.exists()]
    for m in markalar:
        g = sorted(p["date"] for p in veri if p["brand"] == m and p["status"] == "hazir")
        if g:
            print(f"{m}: {len(g)} hazır, son tarih {g[-1]}")
    print("\n".join("SORUN " + s for s in sorun) or "Sorun yok.")
    return 1 if sorun else 0


if __name__ == "__main__":
    komut = {"liste": liste, "sahiplen": sahiplen, "yayinda": yayinda, "hata": hata, "kontrol": kontrol}.get(sys.argv[1] if len(sys.argv) > 1 else "")
    if not komut:
        sys.exit(__doc__)
    sys.exit(komut(*sys.argv[2:]) or 0)
