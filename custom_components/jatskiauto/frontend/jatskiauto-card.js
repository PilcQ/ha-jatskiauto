/**
 * Jätskiauto card for Home Assistant dashboards.
 *
 * Served and loaded by the jatskiauto integration, no separate install needed.
 * Unofficial community project. The truck drawing is original artwork.
 */

const CARD_TYPE = "jatskiauto-card";
const MINUTE = 60 * 1000;
// The truck counts as "at the stop" for this long after the scheduled time.
const AT_STOP_MINUTES = 10;
const DEFAULT_HIGHLIGHT_MINUTES = 30;

const TEXTS = {
  fi: {
    locale: "fi-FI",
    title: "Jätskiauto",
    today: (time) => `Tänään ${time}`,
    tomorrow: (time) => `Huomenna ${time}`,
    inDays: (days) => `${days} päivän päästä`,
    now: "Nyt pysäkillä",
    nowDetail: (time) => `Aikataulun mukaan klo ${time}`,
    arrivesIn: (left) => `Saapuu ${left} päästä`,
    hours: (h) => `${h} h`,
    minutes: (m) => `${m} min`,
    dateTime: (date, time) => `${date} klo ${time}`,
    then: (when) => `Sitten ${when}`,
    winter: "Talvitauolla",
    pause: "Tauolla",
    notThisMonth: "Ei liikennöi tässä kuussa",
    backInSpring: "Palataan keväällä",
    continues: (when) => `Jatkuu ${when}`,
    none: "Ei tulevia aikoja",
    noneDetail: "Reitillä ei ole enää käyntejä",
    unavailable: "Ei tietoa",
    unavailableDetail: "Aikataulua ei saatu haettua",
    missing: (id) => `Entiteettiä ei löydy: ${id}`,
    noEntities: "Valitse pysäkki kortin asetuksista",
    form: {
      entities: "Pysäkit",
      title: "Otsikko",
      highlight_minutes: "Korosta ennen saapumista",
      show_image: "Näytä kuva",
      show_next: "Näytä seuraava käynti",
    },
    entitiesHelp: "Valitse Seuraava käynti -sensorit. Lähin käynti näytetään isona.",
  },
  en: {
    locale: "en-GB",
    title: "Jätskiauto",
    today: (time) => `Today ${time}`,
    tomorrow: (time) => `Tomorrow ${time}`,
    inDays: (days) => `In ${days} days`,
    now: "At the stop now",
    nowDetail: (time) => `Scheduled for ${time}`,
    arrivesIn: (left) => `Arrives in ${left}`,
    hours: (h) => `${h} h`,
    minutes: (m) => `${m} min`,
    dateTime: (date, time) => `${date} at ${time}`,
    then: (when) => `Then ${when}`,
    winter: "On winter break",
    pause: "On a break",
    notThisMonth: "Not running this month",
    backInSpring: "Back in spring",
    continues: (when) => `Resumes ${when}`,
    none: "No upcoming visits",
    noneDetail: "The route has no visits left",
    unavailable: "No data",
    unavailableDetail: "The schedule could not be loaded",
    missing: (id) => `Entity not found: ${id}`,
    noEntities: "Choose a stop in the card settings",
    form: {
      entities: "Stops",
      title: "Title",
      highlight_minutes: "Highlight before arrival",
      show_image: "Show picture",
      show_next: "Show the following visit",
    },
    entitiesHelp: "Choose Next visit sensors. The soonest visit is shown large.",
  },
};

export const textsFor = (language) =>
  String(language || "").toLowerCase().startsWith("fi") ? TEXTS.fi : TEXTS.en;

/** Calendar date parts of an instant in the given time zone. */
const zonedDate = (date, timeZone) => {
  const parts = {};
  for (const { type, value } of new Intl.DateTimeFormat("en-US", {
    timeZone,
    year: "numeric",
    month: "numeric",
    day: "numeric",
  }).formatToParts(date)) {
    parts[type] = Number(value);
  }
  return parts;
};

/** Number of calendar days between two instants, independent of DST changes. */
export const daysBetween = (from, to, timeZone) => {
  const a = zonedDate(from, timeZone);
  const b = zonedDate(to, timeZone);
  return Math.round(
    (Date.UTC(b.year, b.month - 1, b.day) - Date.UTC(a.year, a.month - 1, a.day)) / 86400000,
  );
};

const formatTime = (date, timeZone) =>
  new Intl.DateTimeFormat("en-GB", {
    timeZone,
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  }).format(date);

const formatDate = (date, t, timeZone) => {
  const weekday = new Intl.DateTimeFormat(t.locale, { timeZone, weekday: "short" }).format(date);
  const { day, month } = zonedDate(date, timeZone);
  return `${weekday} ${day}.${month}.`;
};

const formatWhen = (date, t, timeZone) =>
  t.dateTime(formatDate(date, t, timeZone), formatTime(date, timeZone));

const formatLeft = (minutes, t) => {
  if (minutes < 60) return t.minutes(minutes);
  const rest = minutes % 60;
  const hours = t.hours(Math.floor(minutes / 60));
  return rest ? `${hours} ${t.minutes(rest)}` : hours;
};

/**
 * Turn a "next visit" sensor into what the card shows.
 *
 * kind: now | today | upcoming | paused | none | unavailable
 * The sensor updates every few hours, so visits that have already passed are
 * skipped here instead of waiting for the next update.
 */
export const describeStop = (stateObj, { now, timeZone, t, highlightMinutes }) => {
  const attrs = stateObj.attributes || {};
  const stop = attrs.next_1_stop || attrs.stop_name || attrs.friendly_name || stateObj.entity_id;
  const base = { stop, when: null, highlight: false, footer: "" };

  if (stateObj.state === "unavailable") {
    return {
      ...base,
      kind: "unavailable",
      headline: t.unavailable,
      detail: t.unavailableDetail,
    };
  }

  const visits = [attrs.next_1_datetime, attrs.next_2_datetime]
    .filter(Boolean)
    .map((value) => new Date(value))
    .filter((date) => now - date < AT_STOP_MINUTES * MINUTE);
  const [next, following] = visits;

  if (attrs.operating_this_month === false) {
    const month = zonedDate(now, timeZone).month;
    const winter = month >= 10 || month <= 3;
    let footer = winter ? t.backInSpring : "";
    if (next) footer = t.continues(formatWhen(next, t, timeZone));
    return {
      ...base,
      kind: "paused",
      winter,
      headline: winter ? t.winter : t.pause,
      detail: t.notThisMonth,
      footer,
    };
  }

  if (!next) {
    return { ...base, kind: "none", headline: t.none, detail: t.noneDetail };
  }

  const time = formatTime(next, timeZone);
  const footer = following ? t.then(formatWhen(following, t, timeZone)) : "";
  const minutes = Math.ceil((next - now) / MINUTE);

  if (minutes <= 0) {
    return {
      ...base,
      kind: "now",
      when: next,
      highlight: true,
      headline: t.now,
      detail: t.nowDetail(time),
      footer,
    };
  }

  const days = daysBetween(now, next, timeZone);
  if (days === 0) {
    return {
      ...base,
      kind: "today",
      when: next,
      highlight: minutes <= highlightMinutes,
      headline: t.today(time),
      detail: t.arrivesIn(formatLeft(minutes, t)),
      footer,
    };
  }
  return {
    ...base,
    kind: "upcoming",
    when: next,
    headline: days === 1 ? t.tomorrow(time) : t.inDays(days),
    detail: formatWhen(next, t, timeZone),
    footer,
  };
};

/** Soonest visit first; stops without a visit last, in configured order. */
export const sortStops = (stops) =>
  stops
    .map((stop, index) => ({ stop, index }))
    .sort((a, b) => (a.stop.when ?? Infinity) - (b.stop.when ?? Infinity) || a.index - b.index)
    .map(({ stop }) => stop);

/** Accept `entity`, or `entities` as ids or `{ entity, name }` objects. */
export const normalizeEntities = (config) => {
  const list = config.entities ?? (config.entity ? [config.entity] : []);
  if (!Array.isArray(list)) throw new Error("jatskiauto-card: entities must be a list");
  return list.map((item) => {
    const row = typeof item === "string" ? { entity: item } : item;
    if (!row || typeof row.entity !== "string") {
      throw new Error("jatskiauto-card: each stop needs an entity");
    }
    return { entity: row.entity, name: row.name };
  });
};

const isNextVisitSensor = (hass, entityId) =>
  entityId.startsWith("sensor.") &&
  hass.entities?.[entityId]?.platform === "jatskiauto" &&
  hass.states[entityId]?.attributes.device_class === "timestamp";

const VAN = `
<svg viewBox="0 0 130 76" aria-hidden="true">
  <rect x="8" y="18" width="80" height="44" rx="5" fill="#FBEAF0" stroke="#993556"/>
  <path d="M88 30h18l14 16v16H88z" fill="#ED93B1" stroke="#993556"/>
  <path d="M94 35h10l9 11H94z" fill="#E6F1FB" stroke="#993556"/>
  <rect x="20" y="28" width="36" height="17" rx="2" fill="#E6F1FB" stroke="#993556"/>
  <path d="M16 22h44v6H16z" fill="#D4537E"/>
  <path d="M66 38h14l-7 17z" fill="#EF9F27"/>
  <circle cx="73" cy="34" r="7" fill="#D4537E"/>
  <circle cx="30" cy="63" r="9" fill="#444"/><circle cx="30" cy="63" r="3.5" fill="#D1D1D1"/>
  <circle cx="100" cy="63" r="9" fill="#444"/><circle cx="100" cy="63" r="3.5" fill="#D1D1D1"/>
</svg>`;

const STYLE = `
  :host { display: block; height: 100%; }
  ha-card { height: 100%; overflow: hidden; display: flex; flex-direction: column;
    box-sizing: border-box; color: var(--primary-text-color); }
  ha-card.highlight { border-color: #d4537e; box-shadow: 0 0 0 2px #d4537e; }
  .title { padding: 12px 16px; font-size: 16px; font-weight: 500; }
  .picture { display: flex; justify-content: center; align-items: flex-end; height: 92px;
    flex: none; background: #b5d4f4; }
  .picture svg { width: 130px; height: 76px; }
  .today .picture, .now .picture { background: #f4c0d1; }
  .paused .picture, .none .picture, .unavailable .picture { background: #d1d1d1; }
  .paused .picture svg, .none .picture svg, .unavailable .picture svg { opacity: 0.5; }
  .hero, .row { cursor: pointer; }
  .hero:focus-visible, .row:focus-visible { outline: 2px solid var(--primary-color);
    outline-offset: -2px; }
  .body { padding: 14px 16px; }
  .muted { font-size: 14px; line-height: 1.5; color: var(--secondary-text-color); }
  .headline { font-size: 22px; line-height: 1.4; font-weight: 500; }
  .footer, .row { display: flex; align-items: center; gap: 8px; padding: 10px 16px;
    border-top: 1px solid var(--divider-color); font-size: 14px;
    color: var(--secondary-text-color); }
  .footer ha-icon { --mdc-icon-size: 18px; flex: none; }
  .row .name { flex: 1; min-width: 0; color: var(--primary-text-color); }
  .row .value { text-align: right; }
  .message { padding: 16px; }
`;

const element = (tag, className, text) => {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
};

class JatskiautoCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
  }

  static getStubConfig(hass) {
    const entity = Object.keys(hass.states).find((id) => isNextVisitSensor(hass, id));
    return { entities: entity ? [entity] : [] };
  }

  static getConfigForm() {
    const language =
      document.querySelector("home-assistant")?.hass?.locale?.language ?? navigator.language;
    const t = textsFor(language);
    return {
      schema: [
        {
          name: "entities",
          required: true,
          selector: {
            entity: {
              multiple: true,
              filter: { integration: "jatskiauto", device_class: "timestamp" },
            },
          },
        },
        { name: "title", selector: { text: {} } },
        {
          name: "highlight_minutes",
          default: DEFAULT_HIGHLIGHT_MINUTES,
          selector: { number: { min: 0, max: 120, step: 5, unit_of_measurement: "min" } },
        },
        { name: "show_image", default: true, selector: { boolean: {} } },
        { name: "show_next", default: true, selector: { boolean: {} } },
      ],
      computeLabel: (schema) => t.form[schema.name] ?? schema.name,
      computeHelper: (schema) => (schema.name === "entities" ? t.entitiesHelp : undefined),
      // The visual editor only handles plain entity ids.
      assertConfig: (config) => {
        if (config.entity || config.entities?.some((item) => typeof item !== "string")) {
          throw new Error("Use the YAML editor for this configuration");
        }
      },
    };
  }

  setConfig(config) {
    this._stops = normalizeEntities(config);
    this._config = {
      highlight_minutes: DEFAULT_HIGHLIGHT_MINUTES,
      show_image: true,
      show_next: true,
      ...config,
    };
    this._signature = undefined;
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  connectedCallback() {
    this._render();
    this._timer = setInterval(() => this._render(), 15 * 1000);
  }

  disconnectedCallback() {
    clearInterval(this._timer);
  }

  getCardSize() {
    return 4 + Math.max(0, (this._stops?.length ?? 1) - 1);
  }

  getGridOptions() {
    return { columns: 6, min_columns: 6, rows: "auto" };
  }

  _render() {
    if (!this._hass || !this._config) return;
    const hass = this._hass;
    const t = textsFor(hass.locale?.language ?? hass.language);
    const options = {
      now: new Date(),
      timeZone: hass.config.time_zone,
      t,
      highlightMinutes: Number(this._config.highlight_minutes),
    };
    const stops = sortStops(
      this._stops.map(({ entity, name }) => {
        const stateObj = hass.states[entity];
        const info = stateObj
          ? describeStop(stateObj, options)
          : {
              kind: "unavailable",
              when: null,
              stop: entity,
              headline: t.unavailable,
              detail: t.missing(entity),
              footer: "",
            };
        return { ...info, entity, stop: name || info.stop };
      }),
    );

    // hass changes many times a minute; only touch the DOM when the text does.
    const signature = JSON.stringify([t.locale, stops]);
    if (signature === this._signature) return;
    this._signature = signature;

    const style = element("style", "", STYLE);
    const card = document.createElement("ha-card");
    if (this._config.title) card.append(element("div", "title", this._config.title));
    if (stops.length) {
      const [hero, ...others] = stops;
      card.classList.toggle("highlight", Boolean(hero.highlight));
      card.append(this._hero(hero));
      for (const stop of others) card.append(this._row(stop));
    } else {
      card.append(element("div", "message", t.noEntities));
    }
    this.shadowRoot.replaceChildren(style, card);
  }

  _hero(stop) {
    const hero = element("div", `hero ${stop.kind}`);
    if (this._config.show_image) {
      const picture = element("div", "picture");
      picture.innerHTML = VAN;
      hero.append(picture);
    }
    const body = element("div", "body");
    body.append(
      element("div", "muted", stop.stop),
      element("div", "headline", stop.headline),
      element("div", "muted", stop.detail),
    );
    hero.append(body);
    if (this._config.show_next && stop.footer) {
      const footer = element("div", "footer");
      const icon = document.createElement("ha-icon");
      icon.setAttribute("icon", stop.winter ? "mdi:snowflake" : "mdi:calendar");
      footer.append(icon, element("span", "", stop.footer));
      hero.append(footer);
    }
    return this._clickable(hero, stop.entity);
  }

  _row(stop) {
    const row = element("div", "row");
    const value = stop.kind === "upcoming" ? stop.detail : stop.headline;
    row.append(element("span", "name", stop.stop), element("span", "value", value));
    return this._clickable(row, stop.entity);
  }

  _clickable(node, entityId) {
    const open = () =>
      this.dispatchEvent(
        new CustomEvent("hass-more-info", { bubbles: true, composed: true, detail: { entityId } }),
      );
    node.tabIndex = 0;
    node.setAttribute("role", "button");
    node.addEventListener("click", open);
    node.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        open();
      }
    });
    return node;
  }
}

if (!customElements.get(CARD_TYPE)) {
  customElements.define(CARD_TYPE, JatskiautoCard);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: CARD_TYPE,
    name: "Jätskiauto",
    description: "Näyttää, milloin jätskiauto tulee pysäkillesi. / Next ice cream truck visit.",
    preview: true,
    documentationURL: "https://github.com/PilcQ/ha-jatskiauto#kortti",
  });
}
