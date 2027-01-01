# Jätskiauto for Home Assistant

<img src="custom_components/jatskiauto/brand/icon.png" alt="Jätskiauto" width="96" align="right">

[![Validate](https://github.com/PilcQ/ha-jatskiauto/actions/workflows/validate.yml/badge.svg)](https://github.com/PilcQ/ha-jatskiauto/actions/workflows/validate.yml)
[![Tests](https://github.com/PilcQ/ha-jatskiauto/actions/workflows/tests.yml/badge.svg)](https://github.com/PilcQ/ha-jatskiauto/actions/workflows/tests.yml)
[![Marketplace](https://img.shields.io/badge/Marketplace-Default-41BDF5?logo=home-assistant&logoColor=white)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=PilcQ&repository=ha-jatskiauto&category=integration)
[![GitHub Release](https://img.shields.io/github/v/release/PilcQ/ha-jatskiauto)](https://github.com/PilcQ/ha-jatskiauto/releases/latest)
[![License: MIT](https://img.shields.io/github/license/PilcQ/ha-jatskiauto)](LICENSE)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2026.11%2B-41BDF5?logo=home-assistant&logoColor=white)](https://www.home-assistant.io/)
[![Asennuksia](https://img.shields.io/badge/dynamic/json?color=41BDF5&logo=home-assistant&logoColor=white&label=asennuksia&cacheSeconds=15600&url=https://analytics.home-assistant.io/custom_integrations.json&query=$.jatskiauto.total)](https://analytics.home-assistant.io/)
[![Last commit](https://img.shields.io/github/last-commit/PilcQ/ha-jatskiauto)](https://github.com/PilcQ/ha-jatskiauto/commits/main)
[![Issues](https://img.shields.io/github/issues/PilcQ/ha-jatskiauto)](https://github.com/PilcQ/ha-jatskiauto/issues)
[![Stars](https://img.shields.io/github/stars/PilcQ/ha-jatskiauto?style=flat)](https://github.com/PilcQ/ha-jatskiauto/stargazers)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-pilcq-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/pilcq)

Näyttää, milloin Jätskiauto seuraavan kerran pysähtyy valitsemallasi pysäkillä.
*Shows when the Jätskiauto ice cream truck next stops at your chosen stop (Finland).*

> **Epävirallinen / Unofficial.** Tämä on yhteisön tekemä integraatio, eikä se ole
> Jätskiauton virallinen tuote. Tiedot luetaan jatskiauto.comin julkisesta
> reitti-PDF:stä, ja integraatio voi lakata toimimasta, jos PDF:n muoto muuttuu.
> *This is a community project, not affiliated with or endorsed by Jätskiauto.*

> 🌐 **Esittely kuvien kanssa:** [mitä integraatio tekee ja miten saat sen käyttöön](https://www.kulppalabs.fi/home-assistant/jatskiauto/) (Kulppa Labs)

## Mitä integraatio tekee

1. Hakee postinumerosi reitti-PDF:n osoitteesta `https://www.jatskiauto.com/reitti/{postinumero}`.
2. Lukee PDF:stä reitit, käyntipäivät ja pysäkkien kellonajat.
3. Luo valitsemallesi pysäkille sensorit (seuraavan käynnin aikaleima ja luettava tilanneteksti), kalenterin kauden käynneistä sekä binäärisensorit **Tulossa tänään** ja **Saapuu pian**.
4. Jos auto ei liikennöi pysäkillä kuluvana kuukautena, päivän ja kellonajan sijasta kerrotaan "Ei liikennöi tässä kuussa".
5. Tuo kojelaudalle valmiin [Jätskiauto-kortin](#kortti).

## Asennus

### Marketplace (Home Assistant 2026.11+)

[![Avaa Jätskiauto Marketplacessa](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=PilcQ&repository=ha-jatskiauto&category=integration)

Integraatio on Home Assistantin sisäänrakennetun Marketplacen oletuskatalogissa, joten repoa ei tarvitse lisätä itse. Integraatio vaatii Home Assistantin version 2026.11 tai uudemman.

1. Napsauta yllä olevaa painiketta, tai avaa **Asetukset → Marketplace** ja hae **Jätskiauto**.
2. Valitse **Install**, tarkista versio ja valitse uudelleen **Install**.
3. Asetussivu avautuu yleensä heti asennuksen jälkeen (ks. [Käyttöönotto](#käyttöönotto)). Jos Home Assistant pyytää uudelleenkäynnistystä, se onnistuu korjausilmoituksesta kohdassa **Asetukset → Järjestelmä → Korjaukset**.

Jos lisäsit integraation aiemmin linkillä, sitä ei tarvitse asentaa uudelleen. Päivitykset tulevat Marketplacen kautta GitHub-releaseista (`jatskiauto.zip`).

### Käsin

Kopioi `custom_components/jatskiauto` Home Assistantin `config/custom_components/`-kansioon ja käynnistä uudelleen.

## Käyttöönotto

**Asetukset → Laitteet ja palvelut → Lisää integraatio → Jätskiauto**

[![Lisää integraatio Home Assistantiin](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start?domain=jatskiauto)

1. Syötä postinumero – reitti haetaan ja pysäkit listataan.
2. Valitse pysäkki pudotusvalikosta.

Jokainen pysäkki on oma integraatiomerkintänsä ja oma laitteensa. Lisää useampi pysäkki toistamalla vaiheet.

Päivitysväli (1–48 h, oletus 12 h) muutetaan integraatiomerkinnän **Määrittele**-painikkeesta.

Reitti haetaan taustalla, joten haku ei hidasta Home Assistantin käynnistystä. Viimeksi haettu reitti tallennetaan levylle. Jos haku epäonnistuu, käytössä pysyy viimeksi haettu reitti, ja uusi haku yritetään 15 minuutin päästä ja sen jälkeen harvemmin.

Pysäkin tai postinumeron voi vaihtaa integraatiomerkinnän valikosta (⋮) kohdasta **Uudelleenmääritä**. Entiteettien tunnukset säilyvät, joten automaatiot ja kojelaudat toimivat edelleen. Tunnuksessa voi siksi näkyä vanhan pysäkin nimi.

## Sensorit

| Entiteetti | Tila |
|---|---|
| `sensor.jatskiauto_<pysäkki>_seuraava_kaynti` | Seuraavan käynnin aikaleima (`device_class: timestamp`). Tuntematon, jos auto ei liikennöi tässä kuussa tai tulevia käyntejä ei ole. |
| `sensor.jatskiauto_<pysäkki>_tilanne` | Teksti: `14.04. klo 15:50`, `Ei liikennöi tässä kuussa` tai `Ei tulevia aikoja` |

Liikennöintipäivät luetaan PDF:n reittipäivistä. Auto katsotaan liikennöiväksi kuluvana kuukautena, jos pysäkin reitillä on yksikin päivä tässä kuussa (myös jo mennyt päivä). Silloin näytetään seuraava käynti, vaikka se osuisi ensi kuulle.

Sensorit näyttävät meneillään olevan käynnin sen loppuun asti ja vaihtuvat sitten heti seuraavaan käyntiin päivitysvälistä riippumatta. Käynnin oletetaan kestävän 15 minuuttia, ja kortti käyttää samaa aikaa.

Aikaleimasensorin attribuutit:

| Attribuutti | Esimerkki |
|---|---|
| `summary` | `14.04. klo 15:50` / `Ei liikennöi tässä kuussa` / `Ei tulevia aikoja` |
| `operating_this_month` | `true` / `false` |
| `postal_code` | `11710` |
| `stop_name` | `Eprantie 2` |
| `next_1_datetime`, `next_2_datetime` | `2026-04-14T15:50:00+03:00` |
| `next_1_date`, `next_2_date` | `14.04.2026` |
| `next_1_time`, `next_2_time` | `15:50` |
| `next_1_stop`, `next_2_stop` | `Eprantie 2` |
| `next_1_route`, `next_2_route` | `REITTI 12` |

Pysäkki haetaan ensin tarkalla nimellä ja sitten osittaisella osumalla. Pysäkkilistassa näkyvät vain reitit, joiden otsikossa on syöttämäsi postinumero. Kauden vuosi luetaan PDF:n ensimmäiseltä riviltä (esim. `ESJ141_2026`); jos sitä ei löydy, vuosi päätellään (lähin ±6 kk päähän tästä päivästä).

### Kalenteri ja binäärisensorit

| Entiteetti | Tila |
|---|---|
| `calendar.jatskiauto_<pysäkki>_aikataulu` | Kaikki PDF:n käynnit pysäkillä. Päällä käynnin ajan. |
| `binary_sensor.jatskiauto_<pysäkki>_tulossa_tanaan` | Päällä keskiyöstä päivän viimeisen käynnin loppuun. |
| `binary_sensor.jatskiauto_<pysäkki>_saapuu_pian` | Päällä 30 minuuttia ennen käyntiä ja käynnin ajan. |

PDF:ssä on vain käynnin alkamisaika, joten käynnin oletetaan kestävän 15 minuuttia. Binäärisensorit vaihtuvat ajallaan päivitysvälistä riippumatta. Ne perustuvat aikatauluun, eivät auton todelliseen sijaintiin.

Uudet entiteetit tulevat nykyisille pysäkeille, kun päivität integraation versioon 1.4.0 ja käynnistät Home Assistantin uudelleen. Pysäkkiä ei tarvitse lisätä uudelleen.

#### Kalenterin käyttö

Käynnit näkyvät Home Assistantin sivupalkin **Kalenteri**-näkymässä. Valitse siellä pysäkkisi **Aikataulu**-kalenteri. Kalenteria voi vain lukea, eikä siihen voi lisätä omia tapahtumia.

Kalenterin saa myös kojelaudalle: **Muokkaa → Lisää kortti → Kalenteri**, tai YAML-muodossa:

```yaml
type: calendar
initial_view: dayGridMonth
entities:
  - calendar.jatskiauto_eprantie_2_aikataulu
```

#### Binäärisensorien käyttö

Binäärisensoreita voi käyttää automaatioiden laukaisimina ja ehtoina sekä kojelaudan korttien näkyvyysehtoina. Tämä kortti näkyy vain, kun auto on tulossa puolen tunnin sisällä tai on pysäkillä:

```yaml
type: tile
entity: binary_sensor.jatskiauto_eprantie_2_saapuu_pian
visibility:
  - condition: state
    entity: binary_sensor.jatskiauto_eprantie_2_saapuu_pian
    state: "on"
```

Vaihda esimerkkeihin oman pysäkkisi entiteetit. Tunnukset löytyvät kohdasta **Asetukset → Laitteet ja palvelut → Jätskiauto**. Jos Home Assistantin kieli on englanti, tunnusten loput ovat `schedule`, `coming_today` ja `arriving_soon`.

## Kortti

Integraation mukana tulee kojelautakortti, jonka kuva ja tekstit muuttuvat tilanteen mukaan. Korttia ei tarvitse asentaa erikseen eikä lisätä kojelaudan resursseihin.

| Tänään | Tulossa | Talvitauolla |
|:---:|:---:|:---:|
| <img src="https://raw.githubusercontent.com/PilcQ/ha-jatskiauto/main/docs/images/kortti-tanaan.png" alt="Vaaleanpunainen jäätelöauto ja nuotteja. Tänään 15:35, saapuu 45 min päästä" width="240"> | <img src="https://raw.githubusercontent.com/PilcQ/ha-jatskiauto/main/docs/images/kortti-tulossa.png" alt="Sininen jäätelöauto ja reitti karttamerkille. 6 päivän päästä, ke 14.4. klo 15:35" width="240"> | <img src="https://raw.githubusercontent.com/PilcQ/ha-jatskiauto/main/docs/images/kortti-talvitauko.png" alt="Luminen, nukkuva jäätelöauto. Talvitauolla, ei liikennöi tässä kuussa" width="240"> |
| Vaaleanpunainen auto soittaa tunnusmusiikkia: auto tulee tänään. Kortti näyttää kellonajan ja laskee minuutteja saapumiseen. Viimeisen puolen tunnin ajan kortilla on korostusreunus. | Sininen auto on matkalla: seuraava käynti on tiedossa. Kortti näyttää, montako päivää käyntiin on, sekä päivän ja kellonajan. Alarivillä on sitä seuraava käynti. | Auto nukkuu lumen alla: se ei liikennöi pysäkillä tässä kuussa (loka–maaliskuu). Jos seuraava käynti on jo tiedossa, alarivillä lukee, milloin liikennöinti jatkuu. |

Jos aikataulua ei saada haettua, tai auto on tauolla tai käynnit loppuvat huhti–syyskuussa, kuva on harmaa. Kuvat tulevat integraation mukana, eikä niitä haeta verkosta.

Kuvien ajat ovat esimerkkejä. Laskuri perustuu aikatauluun, ei auton todelliseen sijaintiin, joten auto voi tulla etuajassa tai myöhässä.

### Kortin lisääminen

1. Avaa kojelauta ja valitse **Muokkaa → Lisää kortti**.
2. Hae **Jätskiauto**. Jos kortti ei näy listassa heti asennuksen tai päivityksen jälkeen, käynnistä Home Assistant uudelleen ja päivitä selain (Ctrl+F5).
3. Valitse yksi tai useampi pysäkki. Lähin käynti näytetään isona ja muut pysäkit riveinä sen alla.

Kortin napautus avaa sensorin tiedot. Kortti on suomeksi tai englanniksi käyttäjän kieliasetuksen mukaan.

Sama YAML-muodossa:

```yaml
type: custom:jatskiauto-card
entities:
  - sensor.jatskiauto_eprantie_2_seuraava_kaynti
```

| Asetus | Oletus | Selitys |
|---|---|---|
| `entities` | – | Yksi tai useampi **Seuraava käynti** -sensori. Oma nimi pysäkille (vain YAML): `- entity: sensor...` ja `name: Koti`. |
| `title` | – | Kortin otsikko |
| `highlight_minutes` | `30` | Kuinka monta minuuttia ennen saapumista kortti korostetaan |
| `show_image` | `true` | Näytä tilanteen mukaan vaihtuva kuva |
| `show_next` | `true` | Näytä alarivi (sitä seuraava käynti tai tauon lisätieto) |

## Ilmoitus ennen auton tuloa

Blueprint lähettää puhelimeen ilmoituksen valittu aika ennen kuin auto tulee pysäkillesi, oletuksena 15 minuuttia ennen.

[![Tuo blueprint Home Assistantiin](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FPilcQ%2Fha-jatskiauto%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fjatskiauto%2Fjatskiauto_tulossa.yaml)

Tuo blueprint, valitse **Luo automaatio**, valitse pysäkkisi **Seuraava käynti** -sensori ja puhelin, ja tallenna.
Blueprint: [`jatskiauto_tulossa.yaml`](blueprints/automation/jatskiauto/jatskiauto_tulossa.yaml)

### Oma automaatio

Sama YAML-muodossa, jos haluat muokata sitä itse:

```yaml
automation:
  - alias: "Jätskiauto tulossa"
    triggers:
      - trigger: time
        at:
          entity_id: sensor.jatskiauto_eprantie_2_seuraava_kaynti
          offset: "-00:15:00"
    actions:
      - action: notify.mobile_app_puhelin
        data:
          title: "🍦 Jätskiauto tulossa!"
          message: >-
            Jätskiauto pysähtyy
            {{ state_attr('sensor.jatskiauto_eprantie_2_seuraava_kaynti', 'next_1_stop') }}
            klo {{ state_attr('sensor.jatskiauto_eprantie_2_seuraava_kaynti', 'next_1_time') }}.
```

## Ilmoitus auton tulopäivän aamuna

Toinen blueprint lähettää puhelimeen ilmoituksen valittuun aikaan, oletuksena klo 8.00, vain niinä päivinä, joina auto tulee pysäkillesi. Ilmoituksessa on pysäkki ja kellonaika, esimerkiksi "Eprantie 2 klo 16:05".

[![Tuo blueprint Home Assistantiin](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FPilcQ%2Fha-jatskiauto%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fjatskiauto%2Fjatskiauto_tanaan.yaml)

Tuo blueprint, valitse **Luo automaatio**, valitse pysäkkisi **Aikataulu**-kalenteri, puhelin ja kellonaika, ja tallenna. Tarvitset integraation version 1.4.0 tai uudemman.
Blueprint: [`jatskiauto_tanaan.yaml`](blueprints/automation/jatskiauto/jatskiauto_tanaan.yaml)

Voit käyttää molempia blueprinteja yhtä aikaa. Myöhempi ilmoitus korvaa puhelimessa aamun ilmoituksen.

Sama YAML-muodossa, jos haluat muokata sitä itse:

```yaml
automation:
  - alias: "Jätskiauto tulee tänään"
    triggers:
      - trigger: time
        at: "08:00:00"
    conditions:
      - condition: state
        entity_id: binary_sensor.jatskiauto_eprantie_2_tulossa_tanaan
        state: "on"
    actions:
      - action: notify.mobile_app_puhelin
        data:
          title: "🍦 Jätskiauto tulee tänään!"
          message: >-
            {{ state_attr('calendar.jatskiauto_eprantie_2_aikataulu', 'location') }}
            klo {{ (state_attr('calendar.jatskiauto_eprantie_2_aikataulu', 'start_time') | as_datetime).strftime('%H:%M') }}
```

## Vianetsintä

| Ongelma | Mitä tehdä |
|---|---|
| "Reitin haku epäonnistui" | Tarkista verkkoyhteys ja se, että `https://www.jatskiauto.com/reitti/{postinumero}` avautuu selaimessa. |
| "Reitti haettiin, mutta sitä ei saatu luettua" | PDF:n muoto on voinut muuttua. [Ilmoita ongelmasta](https://github.com/PilcQ/ha-jatskiauto/issues). |
| Entiteetit ovat "Ei käytettävissä" | Reittiä ei ole saatu haettua vielä kertaakaan. Haku yritetään uudelleen itsestään. Syy näkyy Home Assistantin lokissa. |
| Aikataulu näyttää vanhalta | Uusin haku on voinut epäonnistua, jolloin käytössä on viimeksi haettu reitti. Hakuaika näkyy diagnostiikassa (`route_fetched_at`). |
| Seuraava käynti on "Tuntematon" | Auto ei liikennöi pysäkillä kuluvana kuukautena. Tämä on normaalia kauden ulkopuolella. |
| Kalenteri on tyhjä | Kausi on ohi, eikä uuden kauden reittiä ole vielä julkaistu. Käynnit tulevat kalenteriin, kun uusi PDF on haettu. |
| Kalenteri tai binäärisensorit puuttuvat päivityksen jälkeen | Käynnistä Home Assistant uudelleen ja tarkista, että integraation versio on vähintään 1.4.0. |
| Kortti ei näy, tai siinä on vanha kuva | Päivitä selain tyhjentäen välimuisti (Ctrl+F5) tai käynnistä mobiilisovellus uudelleen. |

Vianmääritystiedot saa integraatiomerkinnän valikosta (⋮) kohdasta **Lataa diagnostiikka**. Postinumeroa, pysäkkiä tai reittiä niissä ei ole, mutta tulevat käyntiajat ovat.

## Poistaminen

1. Poista Jätskiauto-kortit kojelaudoilta.
2. **Asetukset → Laitteet ja palvelut → Jätskiauto**: poista jokainen pysäkki valikosta (⋮) kohdasta **Poista**. Myös levylle tallennettu reitti poistuu.
3. Poista integraatio Marketplacesta. Jos asensit sen käsin, poista kansio `config/custom_components/jatskiauto`.
4. Käynnistä Home Assistant uudelleen.

## Päivitys vanhasta YAML-versiosta

Versiosta 1.0.0 alkaen YAML-konfiguraatiota ei enää tueta. Poista vanha `sensors/jatskiauto.yaml` (tai `platform: jatskiauto` -rivit) ja lisää pysäkit käyttöliittymästä.

## Kehitys

```bash
pip install -r requirements_test.txt
pytest
node --test tests/card.test.mjs
```

Testit vaativat Python 3.14:n. Ne käyttävät synteettistä reittitekstiä ja -PDF:ää eivätkä ota yhteyttä jatskiauto.comiin. Home Assistant asentuu testiriippuvuuksien mukana, mutta kortin latauksen testiin tarvitaan lisäksi `home-assistant-frontend` (katso [tests.yml](.github/workflows/tests.yml)). Taustatiedot ja tekniset päätökset: [docs/siirtodokumentti.md](docs/siirtodokumentti.md).

### Uuden version julkaisu

1. Lisää `CHANGELOG.md`-tiedostoon osio `## X.Y.Z – VVVV-KK-PP`.
2. Nosta `version` tiedostossa `custom_components/jatskiauto/manifest.json`.
3. Vie muutokset main-haaraan. Release-työnkulku ajaa testit ja julkaisee releasen `vX.Y.Z`, jonka kuvaus tulee muutoslokista ja jonka liitteenä on `jatskiauto.zip`. Marketplace asentaa integraation zipistä, joten älä tee releasea käsin ilman sitä.

## Lisenssi

[MIT](LICENSE)

## Tue kehitystä / Support

Lisää integraatioita ja puhelinsovelluksia: [Kulppa Labs](https://www.kulppalabs.fi/home-assistant/).

Ongelmat ja toiveet: [GitHub Issues](https://github.com/PilcQ/ha-jatskiauto/issues). / *Problems and ideas: [GitHub Issues](https://github.com/PilcQ/ha-jatskiauto/issues).*

Jos integraatiosta on iloa, voit tarjota kahvit / *If you find this useful, you can buy me a coffee:*

<a href="https://buymeacoffee.com/pilcq"><img src="https://img.buymeacoffee.com/button-api/?text=Buy%20me%20a%20coffee&emoji=%E2%98%95&slug=pilcq&button_colour=FFDD00&font_colour=000000&font_family=Cookie&outline_colour=000000&coffee_colour=ffffff" alt="Buy Me a Coffee" height="40"></a>
