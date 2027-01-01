# Jätskiauto – HA-integraatio: siirtodokumentti

Projekti koskee Jätskiauto-integraatiota ja sen julkaisua Home Assistant Marketplaceen.
Repo: https://github.com/PilcQ/ha-jatskiauto

## Versio 1.0.0 (13.12.2026): yleiskäyttöinen

- Asennus UI:sta (config_flow): 1) postinumero → reitti haetaan ja pysäkit listataan, 2) pysäkki valitaan pudotusvalikosta. Yksi config entry per pysäkki, unique_id `{postinumero}_{pysäkki}`.
- YAML-konfiguraatio poistui (vanha `sensors/jatskiauto.yaml` pitää poistaa päivitettäessä).
- Asennusikkunan alkuteksti selittää, mitä integraatio tekee, ja kertoo, että se on yhteisön tekemä eikä Jätskiauton virallinen (fi + en käännökset).
- Sensori: aikaleima (device_class timestamp), nimi "Seuraava käynti", oma laite per pysäkki (entry_type service). Vanha tekstitila siirtyi attribuuttiin `summary`; `next_{1,2}_*` -attribuutit säilyivät.
- Kuukausiliikennöinti: jos pysäkin reittipäivissä ei ole yhtään päivää kuluvalla kuukaudella, "Tilanne"-sensori näyttää "Ei liikennöi tässä kuussa", aikaleimasensori on tyhjä ja `operating_this_month` = false. Sensorit vaihtuvat kuun vaihtuessa ajastimella, ilman uutta hakua.
- Päivitysväli on asetus (options flow, `OptionsFlowWithReload`, 1–48 h, oletus 12 h).
- Pysäkin haku: ensin tarkka osuma, sitten osittainen. Vuosiluku päätellään (±6 kk tästä päivästä).
- Repossa: README (selitys + epävirallisuus + esimerkkiautomaatio), CHANGELOG, hacs.json, MIT-lisenssi, brand-ikonit, GitHub Actions (hassfest, hacs/action, pytest), testit (14 kpl, menevät läpi synteettisellä tekstillä ja PDF:llä).
- v1.0.1: parseri testattu oikealla PDF:llä (ESJ141_2026, postinumero 11710): 3 reittiä, 11710:lle 57 pysäkkiä, Eprantie 2 ke klo 15:35. Kauden vuosi luetaan PDF:n 1. riviltä. Rivin yli jakautuvat päivät ja `Lähtöaika`-rivit käsitellään. Pysäkkilista suodatetaan reitin postinumeroilla.
- v1.0.0:n asennus HA:ssa antoi `cannot_connect` ilman syytä lokissa; v1.0.1 kirjaa syyn. HA pitää käynnistää uudelleen asennuksen jälkeen (muuten käännökset näkyvät avaimina).

## Rakenne (custom_components/jatskiauto/)

| Tiedosto | Sisältö |
|---|---|
| `__init__.py` | `async_setup_entry` / `async_unload_entry`, coordinator `entry.runtime_data`:ssa |
| `const.py` | domain, conf-avaimet, päivitysvälin oletus ja rajat, reitti-URL |
| `api.py` | PDF:n haku (HA:n aiohttp-sessio) ja tekstiksi purku executorissa |
| `parser.py` | puhdas Python: `parse_schedule_text()`, `list_stops()`, `match_stops()`, `infer_date()`, `get_visits()`, `routes_to_storage()`, `routes_from_storage()`, `format_visit()` |
| `coordinator.py` | `DataUpdateCoordinator`, päivitysväli optioista, viimeisin reitti levyllä (`.storage/jatskiauto.<entry_id>`), uusintayritykset 15 min alkaen |
| `config_flow.py` | config flow (user → stop, reconfigure → stop) ja options flow |
| `diagnostics.py` | vianmääritystiedot ilman postinumeroa, pysäkkiä ja reittiä |
| `entity.py` | entiteettien yhteinen pohja: laite, unique_id, attribuutio |
| `calendar.py` | kalenteri ("Aikataulu"): kaikki kauden käynnit, kesto 15 min |
| `binary_sensor.py` | "Tulossa tänään" ja "Saapuu pian"; oma ajastin seuraavaan tilanvaihtoon |
| `sensor.py` | aikaleimasensori ("Seuraava käynti") ja tekstisensori ("Tilanne") |
| `frontend/jatskiauto-card.js` | kojelautakortti; `__init__.py` (`async_setup`) tarjoilee ja lataa sen osoitteesta `/jatskiauto/jatskiauto-card.js?v=<versio>` |
| `frontend/images/*.webp` | kortin kuvat: `tanaan`, `tulossa` ja `talvitauko` (1000 × 500 px), osoitteessa `/jatskiauto/images/` |
| `manifest.json`, `translations/` | metatiedot ja käännökset |
| `brand/icon.png`, `brand/icon@2x.png` | 256×256 ja 512×512 |

## Toiminta

Integraatio hakee PDF-reittitiedoston osoitteesta `https://www.jatskiauto.com/reitti/{postinumero}`, purkaa sen tekstiksi pypdf:llä, etsii valitun pysäkin ja palauttaa 2 seuraavaa pysähtymisaikaa.

## Tekniset päätökset

- PDF-parsinta: asiakasnakyma.jatskiauto.com on JS-SPA ilman julkista APIa.
- pypdf (puhdas Python), ei pdfplumber (C-riippuvuudet eivät asennu HA OS:ään).
- PDF-rakenne (oikea PDF): 1. rivi `ESJ141_2026` (aikataulu + kausi), sitten ohjeteksti. Reitti: `REITTI 11_206_23 KESKIVIIKKO`, rivi postinumeroita `11100, 11190, 11710, 11910`, päivät `Ke 15.04, Ke 13.05, ..., Ke` + `02.09.` (voi jakautua riveille), `Jäätelöauto: <puh>`, alueotsikot `KUMELA (11910)`, pysäkkirivit `15:35 Eprantie 2`, lopuksi `21:00 Lähtöaika`. Pysäkki käydään jokaisena reitin päivänä.
- Ei autentikaatiota, ei tiedossa olevaa rate-limitiä.
- parser.py ei tuo Home Assistantia, joten testit ajetaan ilman HA:ta.

## Tunnetut ongelmat

- Parseri testattu vain 01750-alueen datalla (alkuperäinen YAML-versio) ja synteettisellä datalla (v1.0.0).
- Epävarmaa: erikoisreitit / juhlapyhäpoikkeukset; useita reittejä samalle pysäkille (tuettu: käynnit yhdistetään ja järjestetään).

## Seuraavat askeleet

- [x] Päivitysväli asetukseksi (options flow)
- [x] config_flow (UI-konfigurointi)
- [x] GitHub-repo ja CI
- [ ] Testaa v1.0.0 omassa HA:ssa oikealla PDF:llä (asenna custom-repositoryna)
- [ ] Testaa muilla postinumeroilla
- [x] Tagatut GitHub-releaset, zip liitteenä (v1.1.1 alkaen)
- [ ] Marketplace-oletuskatalogi (hacs/default PR), jos toimii pidemmällä aikavälillä

## Marketplace-julkaisu (HA 2026.11+)

HACS korvautui HA 2026.11:ssä sisäänrakennetulla Marketplacella (Asetukset > Marketplace). Sama katalogi (hacs/default), sama `hacs.json` ja sama hakemistorakenne, joten julkaisuvaatimukset ovat käytännössä samat kuin HACS:ssä.

- `hacs.json` repon juuressa on pakollinen.
- Marketplace tarjoaa vain GitHub-releaseja (ei oletushaaraa) → tee tagatut releaset; `version` manifest.jsonissa pitää vastata tagia.
- `manifest.json`: `version`, `issue_tracker`, `codeowners`, `documentation` (kunnossa).
- Brändi-ikoni integraation sisällä: `custom_components/jatskiauto/brand/` (kunnossa).
- Yksi integraatio per repo (kunnossa).
- CI: `hassfest` + `hacs/action` (kunnossa). hacs/action vaatii lisäksi repolle kuvauksen ja topicit GitHubissa.
- Ennen oletuskatalogiin pääsyä käyttäjät lisäävät repon kohdasta Asetukset > Marketplace > Add from link (`PilcQ/ha-jatskiauto`), sitten Install. HACS:n "Custom repositories" -valikkoa ei enää ole.

### Releasen teko

1. Päivitä `version` manifest.jsoniin ja CHANGELOG.md.
2. Vie muutokset main-haaraan. `release.yml` ajaa testit ja julkaisee releasen, jonka liitteenä on `jatskiauto.zip` (`zip_release` hacs.jsonissa). Marketplacen latausmäärä lasketaan tästä tiedostosta, ja ilman sitä asennus ei onnistu.
