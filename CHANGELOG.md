# Muutosloki

## 1.5.0 – 2027-01-01

- Home Assistantin käynnistys ei enää odota jatskiauto.com-palvelinta. Viimeksi haettu reitti tallennetaan levylle ja näytetään heti, ja uusi haetaan taustalla.
- Jos haku epäonnistuu, sensorit, kalenteri ja kortti näyttävät viimeksi haetun reitin. Aiemmin ne menivät tilaan "Ei käytettävissä" jopa 48 tunniksi.
- Epäonnistunut haku yritetään uudelleen 15 minuutin päästä, sitten harvemmin. Aiemmin uutta yritystä odotettiin koko päivitysväli.
- PDF:n lukemiselle on aikaraja ja kokoraja, ja pypdf-kirjastosta vaaditaan versio, jossa tunnetut jumit on korjattu.
- **Tilanne** ja **Seuraava käynti** vaihtuvat heti kuukauden vaihtuessa eivätkä vasta seuraavassa haussa.
- *Home Assistant no longer waits for the server when it starts. The last route is saved on disk, shown at once and kept when a fetch fails. Failed fetches are retried sooner, and reading the PDF has time and size limits.*

Päivityksen jälkeen ensimmäinen käynnistys hakee reitin vielä kerran ennen kuin tiedot näkyvät.

[☕ Buy me a coffee](https://www.buymeacoffee.com/pilcq)

## 1.4.6 – 2026-12-31

- Kortti näyttää käynnin nyt 15 minuuttia alkamisajasta, kuten sensorit, kalenteri ja binäärisensorit. Aiemmin kortti siirtyi seuraavaan käyntiin jo 10 minuutin kohdalla.
- *The card now shows a visit for 15 minutes after its start, like the sensors, the calendar and the binary sensors. It used to move on after 10 minutes.*

[☕ Buy me a coffee](https://www.buymeacoffee.com/pilcq)

## 1.4.5 – 2026-12-31

- Integraatio on nyt Home Assistantin Marketplacen oletuskatalogissa, joten sen löytää haulla **Jätskiauto**. README:n asennusohje on päivitetty.
- Korjaus: **Seuraava käynti**- ja **Tilanne**-sensorit vaihtuvat seuraavaan käyntiin heti, kun käynti päättyy (15 minuuttia alkamisajasta). Aiemmin mennyt käynti saattoi näkyä seuraavaan reitin hakuun asti.
- Sensorit näyttävät nyt meneillään olevan käynnin sen loppuun asti, kuten kalenteri ja binäärisensorit.
- *The integration is now in the default catalog of the Home Assistant Marketplace. The **Next visit** and **Status** sensors now move on as soon as a visit ends (15 minutes after its start) instead of waiting for the next route fetch.*

[☕ Buy me a coffee](https://www.buymeacoffee.com/pilcq)

## 1.4.4 – 2026-12-29

- Lokiin ja virheilmoituksiin ei enää kirjoiteta postinumeroa eikä reittikaavion tekstiä.
- The log and error messages no longer contain your postal code or the route timetable text.

[☕ Buy me a coffee](https://www.buymeacoffee.com/pilcq)

## 1.4.3 – 2026-12-23

- Kortin tilalla saattoi näkyä virhe "Custom element doesn't exist", kun Home Assistant avattiin. Kortti odottaa nyt, että Home Assistant on valmis.

## 1.4.2 – 2026-12-23

- README: linkki kuvalliseen esittelyyn [Kulppa Labsin sivuilla](https://www.kulppalabs.fi/home-assistant/jatskiauto/).
- Integraatio itse toimii kuten ennen.

## 1.4.1 – 2026-12-22

- Uusi blueprint: ilmoitus puhelimeen valittuun aikaan, esimerkiksi aamulla klo 8, niinä päivinä, joina auto tulee pysäkille. Sen saa käyttöön README:n tuontipainikkeesta.
- Integraatio toimii kuten ennenkin.

## 1.4.0 – 2026-12-22

- Uusi kalenteri **Aikataulu**: kaikki PDF:n käynnit pysäkillä. Käynnin oletetaan kestävän 15 minuuttia, koska PDF:ssä on vain alkamisaika.
- Uudet binäärisensorit: **Tulossa tänään** on päällä keskiyöstä päivän viimeisen käynnin loppuun ja **Saapuu pian** 30 minuuttia ennen käyntiä ja käynnin ajan. Ne vaihtuvat ajallaan päivitysvälistä riippumatta.
- Uudet entiteetit tulevat nykyisille pysäkeille päivityksen jälkeen, eikä integraatiota tarvitse lisätä uudelleen.
- README: ohjeet kalenterin ja binäärisensorien käyttöön.
- Nykyiset sensorit, kortti ja blueprint toimivat kuten ennenkin.

## 1.3.1 – 2026-12-22

- Uusi kuvake, joka on samaa tyyliä kuin kortin kuvat.
- Integraatio toimii kuten ennenkin.

## 1.3.0 – 2026-12-22

- Kojelautakortissa on uudet kuvat: oma kuva, kun auto tulee tänään, kun seuraava käynti on tiedossa ja kun on talvitauko.
- Kuva täyttää nyt kortin koko leveyden. Kuvan voi edelleen piilottaa kortin asetuksista.
- README: uudet kuvat ja selitykset kortin tiloista.
- Sensorit ja asetukset toimivat kuten ennenkin.

## 1.2.1 – 2026-12-18

- Uusi blueprint: ilmoitus puhelimeen valittu aika ennen kuin auto tulee pysäkille. Sen saa käyttöön README:n tuontipainikkeesta ilman YAML:ia.
- Integraatio toimii kuten ennenkin.

## 1.2.0 – 2026-12-17

- Pysäkin ja postinumeron voi vaihtaa lisäämättä integraatiota uudelleen: integraatiomerkinnän valikosta **Uudelleenmääritä**. Entiteettien tunnukset säilyvät, joten automaatiot ja kojelaudat toimivat edelleen.
- Vianmääritystiedot voi ladata integraatiosivulta. Postinumeroa, pysäkkiä tai reittiä niissä ei ole.
- README: vianetsintä, poisto-ohje ja linkki ongelmista ilmoittamiseen.
- Asennus, pysäkin vaihto, asetukset, sensorit ja kortin lataus testataan nyt Home Assistantissa. Tarpeeton `strings.json` poistettu.

## 1.1.1 – 2026-12-16

- Releasen mukana on nyt `jatskiauto.zip`, josta Marketplace asentaa integraation. Näin Marketplacen latausmäärä päivittyy. Kojelautakortti on paketissa mukana. Ei toiminnallisia muutoksia.

## 1.1.0 – 2026-12-15

- Uusi kojelautakortti `custom:jatskiauto-card`, joka tulee integraation mukana ilman erillistä asennusta. Tilat: tänään (minuuttilaskuri ja korostus), tulossa ja talvitauolla. Visuaalinen muokkain, usean pysäkin tuki, suomi ja englanti.
- Kortti siirtyy seuraavaan käyntiin heti edellisen mentyä, vaikka sensori päivittyisi vasta myöhemmin.
- Aikaleimasensorilla on uusi attribuutti `stop_name`.
- README: kortin kuvat, selitykset ja asetukset.

## 1.0.3 – 2026-12-14

- README: asennusohje päivitetty Home Assistantin Marketplacelle (HA 2026.11+): **Asetukset → Marketplace → Add from link** HACS:n custom repositories -valikon sijaan. HACS-badge vaihdettu Marketplace-badgeksi ja lisätty "Lisää integraatio" -painike. Ei toiminnallisia muutoksia.

## 1.0.2 – 2026-12-13

- README: tilabadget (Validate, Tests ym.) ja Buy Me a Coffee -linkki; lisätty `FUNDING.yml`. Ei toiminnallisia muutoksia.

## 1.0.1 – 2026-12-13

- Parseri testattu oikealla jatskiauto.com-PDF:llä (11710): rivin yli jakautuvat päivämäärät (`Ma` / `24.08.`) luetaan oikein, ja `Lähtöaika`-rivi ei enää näy pysäkkinä.
- Kauden vuosi luetaan PDF:stä (esim. `ESJ141_2026`), joten päättyneen kauden päiviä ei siirretä seuraavalle vuodelle. Talvella näytetään "Ei liikennöi tässä kuussa".
- Pysäkkilistassa näytetään vain reitit, jotka palvelevat syötettyä postinumeroa.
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
