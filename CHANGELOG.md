# Muutosloki

## 1.0.0 – 2026-12-13

- Asennus käyttöliittymästä (config flow): postinumero → pysäkki pudotusvalikosta. Yksi merkintä per pysäkki.
- YAML-konfiguraatio poistettu.
- Sensori on nyt aikaleima (`device_class: timestamp`), nimi "Seuraava käynti", oma laite per pysäkki. Vanha tekstitila on attribuutissa `summary`.
- Päivitysväli asetuksena (1–48 h, oletus 12 h).
- Pysäkin haku: tarkka osuma ensin, sitten osittainen. Vuosiluku päätellään ±6 kk ikkunassa.
- Suomen- ja englanninkieliset käännökset, brand-ikonit, Marketplace/HACS-tuki (`hacs.json`), CI (hassfest, hacs/action, pytest).
