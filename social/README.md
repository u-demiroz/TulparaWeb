# Tulpara Studio sosyal medya sistemi

Her uygulamanın kendi hesabı var; içerik üretimi ve paylaşım tek yerden yönetilir.

- `brands.json`: her markanın öncelik sırası, durumu (aktif / bekliyor), hesap kimlikleri, renkleri, kitlesi ve içerik kuralları.
- `queue.json`: paylaşım kuyruğu (tarih, saat, açıklama metni, durum).
- `posts/<marka>/<id>.json`: gönderinin slayt içeriği.
- `gen.py`: slaytları marka renkleriyle 1080x1350 görsele çevirir. `python3 social/gen.py social/posts/<marka>/<id>.json`
- Görseller: `<marka>/ig/<id>/<id>-<n>.jpg` (Instagram bu adreslerden çeker).

Öncelik sırası: BetaNatura, Aero Comply, After Text, FluentAir, TrivAir. 101 Tabela şimdilik arka planda.
Günlük "Sosyal medya turu" görevi zamanı gelen gönderiyi yayınlar ve kuyrukta 7 günden az içerik kalan aktif markaya yeni içerik üretir.
