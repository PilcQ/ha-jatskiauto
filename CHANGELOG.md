# Muutosloki

## 1.0.1 – 2026-12-13

- Selkeämmät virheet asennuksessa: yhteysvirhe (`cannot_connect`) ja lukukelvoton vastaus (`invalid_response`) erotellaan, ja tarkka syy kirjataan Home Assistantin lokiin.
- Reitin haussa selainmainen User-Agent ja `Accept: application/pdf`.
- Jos PDF:stä ei löydy reittejä, lokiin kirjataan alku puretusta tekstistä vianetsintää varten.

## 1.0.0 – 2026-12-13

- Asennus käyttöliittymästä (config flow): postinumero → pysäkki pudotusvalikosta. Yksi merkintä per pysäkki.
- YAML-konfiguraatio poistettu.
- Sensori on nyt aikaleima (`device_class: timestamp`), nimi "Seuraava käynti", oma laite per pysäkki. Vanha tekstitila on attribuutissa `summary`.
- Uusi "Tilanne"-sensori. Jos auto ei liikennöi pysäkillä kuluvana kuukautena, päivän ja kellonajan sijasta näytetään "Ei liikennöi tässä kuussa" ja aikaleimasensori on tyhjä (attribuutti `operating_this_month`).
- Päivitysväli asetuksena (1–48 h, oletus 12 h).
- Pysäkin haku: tarkka osuma ensin, sitten osittainen. Vuosiluku päätellään ±6 kk ikkunassa.
- Suomen- ja englanninkieliset käännökset, brand-ikonit, Marketplace/HACS-tuki (`hacs.json`), CI (hassfest, hacs/action, pytest).
