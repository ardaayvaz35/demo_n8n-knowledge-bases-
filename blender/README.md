# Antik Roma — İmparatorluk Forumları ve Kolezyum (MS ~315)

Vittoriano terasından gün batımında çekilmiş fotoğraftaki manzaranın, harabeler
yerine yapıların **sağlam olduğu antik Roma dönemindeki hâli** — Blender'da
tamamen prosedürel (Python) olarak kurulur.

![Render](render_antik_roma.jpg)

## Fotoğraftaki yerlerin antik karşılıkları

| Bugün (fotoğraf) | Antik dönemde (sahnede) |
|---|---|
| Sol öndeki 3 sütun | Venus Genetrix Tapınağı, Caesar Forumu'nun sütunlu galerileri |
| Sağdaki tuğla kalıntılar | Caesar Forumu'nun dükkânları (tabernae) |
| Santi Luca e Martina kilisesi | Curia Iulia ve Secretarium Senatus, Septimius Severus Takı |
| Via dei Fori Imperiali (yol) | Augustus, Nerva Forumları ve Barış Tapınağı (yol henüz yok) |
| Ortadaki harabe alan | Forum Romanum: bazilikalar, Castor, Divus Iulius, Vesta tapınakları |
| Ufuktaki Kolezyum | Tam hâliyle Kolezyum (velarium direkleri, heykeller), Neron Kolosu, Meta Sudans, Constantinus Takı |
| Sağdaki tepe | Palatinus sarayları (Domus Flavia / Augustana), Aqua Claudia su kemerleri |
| Uzaktaki dağlar | Alban Tepeleri |
| Sığırcık sürüsü | Animasyonlu sürü (bükülen, dönen bulut) |

## Çalıştırma

**Blender arayüzünden:** Scripting sekmesi → `antik_roma_forum.py` dosyasını aç → **Run Script**.
Sahne ~1-2 saniyede kurulur; kamera `Kamera_Vittoriano`, render motoru Cycles.

**Komut satırından:**

```bash
# tek kare (1500x2000)
blender -b -P antik_roma_forum.py -- --render roma.png --samples 64
# hızlı önizleme (%40 çözünürlük)
blender -b -P antik_roma_forum.py -- --render onizleme.png --samples 16 --res 40
# .blend olarak kaydet ve arayüzde düzenle
blender -b -P antik_roma_forum.py -- --save antik_roma.blend
# 240 karelik animasyon: kamera Forum'a doğru süzülür, sürü kıvrılır
blender -b -P antik_roma_forum.py -- --animation kareler/roma_ --samples 32
```

## Ayarlanabilir şeyler (betikte)

- `HAZE_DIST` — atmosfer pusunun yoğunluğu
- `build_world()` — gökyüzü renk geçişi (gün batımı)
- `build_lights()` — güneşin yönü/rengi
- `build_camera()` — kamera konumları ve animasyon anahtarları
- `city()` — insula (apartman) yoğunluğu ve yükseklikleri

Not: Bu, arkeolojik verilere dayalı yaklaşık/temsili bir rekonstrüksiyondur;
yapıların konum ve ölçüleri kabaca gerçeğe uygundur, detaylar stilize edilmiştir.
Blender 5.1 ile test edildi (4.2+ ile de çalışması beklenir).
