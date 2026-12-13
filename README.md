# Jätskiauto for Home Assistant

<img src="custom_components/jatskiauto/brand/icon.png" alt="Jätskiauto" width="96" align="right">

[![Validate](https://github.com/PilcQ/ha-jatskiauto/actions/workflows/validate.yml/badge.svg)](https://github.com/PilcQ/ha-jatskiauto/actions/workflows/validate.yml)
[![Tests](https://github.com/PilcQ/ha-jatskiauto/actions/workflows/tests.yml/badge.svg)](https://github.com/PilcQ/ha-jatskiauto/actions/workflows/tests.yml)

Näyttää, milloin Jätskiauto seuraavan kerran pysähtyy valitsemallasi pysäkillä.
*Shows when the Jätskiauto ice cream truck next stops at your chosen stop (Finland).*

> **Epävirallinen / Unofficial.** Tämä on yhteisön tekemä integraatio, eikä se ole
> Jätskiauton virallinen tuote. Tiedot luetaan jatskiauto.comin julkisesta
> reitti-PDF:stä, ja integraatio voi lakata toimimasta, jos PDF:n muoto muuttuu.
> *This is a community project, not affiliated with or endorsed by Jätskiauto.*

## Mitä integraatio tekee

1. Hakee postinumerosi reitti-PDF:n osoitteesta `https://www.jatskiauto.com/reitti/{postinumero}`.
2. Lukee PDF:stä reitit, käyntipäivät ja pysäkkien kellonajat.
3. Luo valitsemallesi pysäkille kaksi sensoria: seuraavan käynnin aikaleiman ja luettavan tilannetekstin.
4. Jos auto ei liikennöi pysäkillä kuluvana kuukautena, päivän ja kellonajan sijasta kerrotaan "Ei liikennöi tässä kuussa".

## Asennus

### Marketplace (Home Assistant 2026.11+)

Kunnes integraatio on oletuskatalogissa, lisää se custom-repositoryna:

1. **Asetukset → Marketplace → ⋮ → Custom repositories**
2. Repository: `https://github.com/PilcQ/ha-jatskiauto`, tyyppi **Integration**
3. Asenna **Jätskiauto** ja käynnistä Home Assistant uudelleen.

### Käsin

Kopioi `custom_components/jatskiauto` Home Assistantin `config/custom_components/`-kansioon ja käynnistä uudelleen.

## Käyttöönotto

**Asetukset → Laitteet ja palvelut → Lisää integraatio → Jätskiauto**

1. Syötä postinumero – reitti haetaan ja pysäkit listataan.
2. Valitse pysäkki pudotusvalikosta.

Jokainen pysäkki on oma integraatiomerkintänsä ja oma laitteensa. Lisää useampi pysäkki toistamalla vaiheet.

Päivitysväli (1–48 h, oletus 12 h) muutetaan integraation **Asetukset**-painikkeesta.

## Sensorit

| Entiteetti | Tila |
|---|---|
| `sensor.jatskiauto_<pysäkki>_seuraava_kaynti` | Seuraavan käynnin aikaleima (`device_class: timestamp`). Tuntematon, jos auto ei liikennöi tässä kuussa tai tulevia käyntejä ei ole. |
| `sensor.jatskiauto_<pysäkki>_tilanne` | Teksti: `14.04. klo 15:50`, `Ei liikennöi tässä kuussa` tai `Ei tulevia aikoja` |

Liikennöintipäivät luetaan PDF:n reittipäivistä. Auto katsotaan liikennöiväksi kuluvana kuukautena, jos pysäkin reitillä on yksikin päivä tässä kuussa (myös jo mennyt päivä). Silloin näytetään seuraava käynti, vaikka se osuisi ensi kuulle.

Aikaleimasensorin attribuutit:

| Attribuutti | Esimerkki |
|---|---|
| `summary` | `14.04. klo 15:50` / `Ei liikennöi tässä kuussa` / `Ei tulevia aikoja` |
| `operating_this_month` | `true` / `false` |
| `postal_code` | `11710` |
| `next_1_datetime`, `next_2_datetime` | `2026-04-14T15:50:00+03:00` |
| `next_1_date`, `next_2_date` | `14.04.2026` |
| `next_1_time`, `next_2_time` | `15:50` |
| `next_1_stop`, `next_2_stop` | `Eprantie 2` |
| `next_1_route`, `next_2_route` | `REITTI 12` |

Pysäkki haetaan ensin tarkalla nimellä ja sitten osittaisella osumalla. Pysäkkilistassa näkyvät vain reitit, joiden otsikossa on syöttämäsi postinumero. Kauden vuosi luetaan PDF:n ensimmäiseltä riviltä (esim. `ESJ141_2026`); jos sitä ei löydy, vuosi päätellään (lähin ±6 kk päähän tästä päivästä).

## Esimerkkiautomaatio

Ilmoitus puhelimeen 15 minuuttia ennen kuin auto saapuu:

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

## Päivitys vanhasta YAML-versiosta

Versiosta 1.0.0 alkaen YAML-konfiguraatiota ei enää tueta. Poista vanha `sensors/jatskiauto.yaml` (tai `platform: jatskiauto` -rivit) ja lisää pysäkit käyttöliittymästä.

## Kehitys

```bash
pip install -r requirements_test.txt
pytest
```

Testit ajavat parserin synteettistä reittitekstiä ja -PDF:ää vastaan, joten Home Assistantia ei tarvitse asentaa. Taustatiedot ja tekniset päätökset: [docs/siirtodokumentti.md](docs/siirtodokumentti.md).

## Lisenssi

[MIT](LICENSE)
