// Tests for the dashboard card logic. Run: node --test tests/card.test.mjs
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

globalThis.HTMLElement = class {};
globalThis.window = globalThis;
globalThis.customElements = { get: () => undefined, define: () => {} };
globalThis.document = { querySelector: () => null };

const source = readFileSync(
  new URL("../custom_components/jatskiauto/frontend/jatskiauto-card.js", import.meta.url),
);
const { describeStop, daysBetween, normalizeEntities, pictureFor, sortStops, textsFor } = await import(
  `data:text/javascript;base64,${source.toString("base64")}`
);

const sensor = (attributes = {}, state = "2027-04-14T12:35:00+00:00") => ({
  entity_id: "sensor.test",
  state,
  attributes: {
    operating_this_month: true,
    stop_name: "Eprantie 2",
    next_1_stop: "Eprantie 2",
    next_1_datetime: "2027-04-14T15:35:00+03:00",
    next_2_datetime: "2027-05-12T15:35:00+03:00",
    ...attributes,
  },
});
const at = (now, stateObj = sensor(), language = "fi") =>
  describeStop(stateObj, {
    now: new Date(now),
    timeZone: "Europe/Helsinki",
    t: textsFor(language),
    highlightMinutes: 30,
  });

test("today shows time, countdown and the following visit", () => {
  const info = at("2027-04-14T14:50:00+03:00");
  assert.equal(info.headline, "Tänään 15:35");
  assert.equal(info.detail, "Saapuu 45 min päästä");
  assert.equal(info.footer, "Sitten ke 12.5. klo 15:35");
  assert.equal(info.highlight, false);
});

test("highlight starts at the configured minutes", () => {
  assert.equal(at("2027-04-14T15:04:00+03:00").highlight, false);
  assert.equal(at("2027-04-14T15:05:00+03:00").highlight, true);
});

test("countdown over an hour", () => {
  assert.equal(at("2027-04-14T13:20:00+03:00").detail, "Saapuu 2 h 15 min päästä");
  assert.equal(at("2027-04-14T13:35:00+03:00").detail, "Saapuu 2 h päästä");
});

test("tomorrow and later", () => {
  assert.equal(at("2027-04-13T23:59:00+03:00").headline, "Huomenna 15:35");
  const info = at("2027-04-08T12:00:00+03:00");
  assert.equal(info.headline, "6 päivän päästä");
  assert.equal(info.detail, "ke 14.4. klo 15:35");
});

test("at the stop, then moves on without a sensor update", () => {
  assert.equal(at("2027-04-14T15:35:00+03:00").kind, "now");
  assert.equal(at("2027-04-14T15:44:00+03:00").kind, "now");
  assert.equal(at("2027-04-14T15:49:59+03:00").kind, "now");
  const after = at("2027-04-14T15:50:00+03:00");
  assert.equal(after.headline, "28 päivän päästä");
  assert.equal(after.footer, "");
});

test("winter, summer break and resuming date", () => {
  const empty = { operating_this_month: false, next_1_datetime: undefined, next_2_datetime: undefined };
  const winter = at("2026-12-15T12:00:00+02:00", sensor(empty, "unknown"));
  assert.equal(winter.headline, "Talvitauolla");
  assert.equal(winter.detail, "Ei liikennöi tässä kuussa");
  assert.equal(winter.footer, "Palataan keväällä");
  const summer = at("2027-07-01T12:00:00+03:00", sensor(empty, "unknown"));
  assert.equal(summer.headline, "Tauolla");
  assert.equal(summer.footer, "");
  const march = at("2027-03-20T12:00:00+02:00", sensor({ operating_this_month: false }, "unknown"));
  assert.equal(march.footer, "Jatkuu ke 14.4. klo 15:35");
});

test("no visits left and unavailable", () => {
  const none = { next_1_datetime: undefined, next_2_datetime: undefined };
  assert.equal(at("2027-09-20T12:00:00+03:00", sensor(none, "unknown")).kind, "none");
  assert.equal(at("2027-04-14T12:00:00+03:00", sensor({}, "unavailable")).kind, "unavailable");
});

test("English texts", () => {
  assert.equal(at("2027-04-14T14:50:00+03:00", sensor(), "en").headline, "Today 15:35");
});

test("days are calendar days across a DST change", () => {
  assert.equal(
    daysBetween(
      new Date("2027-03-27T23:30:00+02:00"),
      new Date("2027-03-29T00:30:00+03:00"),
      "Europe/Helsinki",
    ),
    2,
  );
});

test("soonest stop first, stops without visits keep their order", () => {
  const stops = [
    { id: "a", when: null },
    { id: "b", when: new Date(2000) },
    { id: "c", when: null },
    { id: "d", when: new Date(1000) },
  ];
  assert.deepEqual(sortStops(stops).map((s) => s.id), ["d", "b", "a", "c"]);
});

test("config formats", () => {
  assert.deepEqual(normalizeEntities({ entity: "sensor.a" }), [{ entity: "sensor.a", name: undefined }]);
  assert.deepEqual(normalizeEntities({ entities: [{ entity: "sensor.a", name: "Koti" }] }), [
    { entity: "sensor.a", name: "Koti" },
  ]);
  assert.throws(() => normalizeEntities({ entities: [{}] }));
});

test("picture follows the state", () => {
  const empty = { operating_this_month: false, next_1_datetime: undefined, next_2_datetime: undefined };
  const none = { ...empty, operating_this_month: true };
  assert.equal(pictureFor(at("2027-04-14T14:50:00+03:00")), "tanaan");
  assert.equal(pictureFor(at("2027-04-14T15:40:00+03:00")), "tanaan");
  assert.equal(pictureFor(at("2027-04-13T12:00:00+03:00")), "tulossa");
  assert.equal(pictureFor(at("2026-12-22T12:00:00+02:00", sensor(empty, "unknown"))), "talvitauko");
  assert.equal(pictureFor(at("2026-10-30T12:00:00+02:00", sensor(none, "unknown"))), "talvitauko");
  assert.equal(pictureFor(at("2027-07-01T12:00:00+03:00", sensor(empty, "unknown"))), "tulossa");
});

test("a visit lasts as long in the card as in the integration", () => {
  const python = readFileSync(
    new URL("../custom_components/jatskiauto/const.py", import.meta.url),
    "utf8",
  );
  const [, integration] = python.match(/^VISIT_DURATION = timedelta\(minutes=(\d+)\)/m);
  const [, card] = source.toString().match(/^const AT_STOP_MINUTES = (\d+);/m);
  assert.equal(card, integration);
});
