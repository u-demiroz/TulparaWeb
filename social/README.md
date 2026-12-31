# Tulpara Studio sosyal medya sistemi

Her uygulamanın kendi hesabı var; içerik üretimi ve paylaşım tek yerden yönetilir.

- `brands.json`: her markanın öncelik sırası, durumu (aktif / bekliyor), hesap kimlikleri, renkleri, kitlesi ve içerik kuralları.
- `queue.json`: paylaşım kuyruğu (tarih, saat, açıklama metni, durum).
- `posts/<marka>/<id>.json`: gönderinin slayt içeriği.
- `gen.py`: slaytları marka renkleriyle 1080x1350 görsele çevirir. `python3 social/gen.py social/posts/<marka>/<id>.json`
- Görseller: `<marka>/ig/<id>/<id>-<n>.jpg` (Instagram bu adreslerden çeker).

Öncelik sırası: BetaNatura, Aero Comply, After Text, FluentAir, TrivAir. 101 Tabela şimdilik arka planda.
Her markanın kendi günlük görevi vardır (31 Ara 2026'dan beri); bir görev yalnızca kendi markasını paylaşır ve kuyrukta 7 günden az içerik kalınca yalnızca kendi markasına içerik üretir.

## Mükerrer paylaşımı önleme
Paylaşım yalnızca `social/kuyruk.py` ile yapılır: `liste` → `sahiplen` → paylaş → `yayinda` (ya da `hata`). `sahiplen` komutu "TAMAM" demeden paylaşım yapılmaz.
Kuyrukta `yayinlaniyor` ya da `hata` görünen gönderi önce hesabın son gönderilerinde aranır; oradaysa yalnızca `yayinda` kaydı yazılır.
Yayın geçmişi `social/gecmis.jsonl` dosyasındadır, yalnızca sona eklenir.

## LinkedIn (Avirule ve FluentAir)

27 Ara 2026'dan beri Avirule gönderileri LinkedIn'de **Tulpara Studio** şirket sayfasından paylaşılır (https://www.linkedin.com/company/tulparastudio/).
- Kuyrukta `"channel": "linkedin"` olan gönderi Instagram'a değil, Zapier `linkedin_create_company_update` ile paylaşılır: connection 02380d79-5f23-84d7-879c-ce57e4ccafd5, `company_id` 145644814 (Tulpara Studio), `comment` = caption, `image` = `li_image` adresi (https://raw.githubusercontent.com/u-demiroz/TulparaWeb/social-assets/<li_image>), `image_type` = `post_media`, `allow_reserved_characters` = false.
- LinkedIn tek görsel alır; `li_image`, karuselin ilk slaytının sayfa numarası ve "swipe" yazısı olmayan sürümüdür (`posts/aerocomply/<id>li.json`).
- GüçlüF1 sayfasına ve Uğur'un kişisel profiline asla paylaşım yapılmaz.
- Avirule haftada 1 (Salı), FluentAir haftada 1 (Perşembe; 27 Ara'dan beri, Uğur: LinkedIn'de pilot ve ATC çok).
- FluentAir LinkedIn gönderileri IG'de yayınlanmış karusellerin uyarlamasıdır: ilk slayt sayfa numarası olmadan (`fluentair/ig/<id>li/`), metin karuselin tamamını anlatır, emoji ve "link in bio" yok, link https://getfluentair.com.
