/* Festtilstand: the sidebar panel and the dashboard card. Plain custom elements, no build step. */
const VERSION = "0.2.0";

const TEXT = {
  da: {
    title: "Festtilstand",
    party: "Festtilstand",
    lights: "Temalys",
    on: "til",
    off: "fra",
    themes: "Tema",
    stopMusic: "Stop musikken",
    speakers: "Højttalere",
    silent: "svarer ikke",
    noSpeakers: "Der er ikke valgt nogen højttalere endnu. Vælg dem under Indstillinger, Enheder og tjenester, Festtilstand, Konfigurer.",
    now: "Nu spiller",
    nothing: "Der spilles ikke noget. Vælg et tema.",
    next: "Næste",
    jukebox: "Jukeboks",
    search: "Søg efter et nummer",
    go: "Søg",
    searching: "Søger …",
    noResults: "Ingen numre fundet.",
    playNext: "Spil som næste",
    addQueue: "Bagerst i køen",
    added: "Lagt i køen",
    missing: "Festtilstand er ikke sat op endnu. Tilføj integrationen under Indstillinger, Enheder og tjenester.",
    error: "Det lykkedes ikke",
    volume: "Lydstyrke",
    previous: "Forrige",
    playPause: "Afspil eller pause",
    skip: "Næste nummer",
    clearQueue: "Tøm køen",
    cleared: "Køen er tømt",
    locked: "Låst – tryk for at låse op",
    unlocked: "Låst op – tryk for at låse",
    codeTitle: "Admin-kode",
    wrongCode: "Forkert kode",
    ok: "OK",
    cancel: "Annullér",
    erase: "Slet et tegn",
  },
  en: {
    title: "Party mode",
    party: "Party mode",
    lights: "Theme lights",
    on: "on",
    off: "off",
    themes: "Theme",
    stopMusic: "Stop the music",
    speakers: "Speakers",
    silent: "not answering",
    noSpeakers: "No speakers are chosen yet. Choose them under Settings, Devices & services, Festtilstand, Configure.",
    now: "Now playing",
    nothing: "Nothing is playing. Choose a theme.",
    next: "Next",
    jukebox: "Jukebox",
    search: "Search for a song",
    go: "Search",
    searching: "Searching …",
    noResults: "No songs found.",
    playNext: "Play next",
    addQueue: "End of the queue",
    added: "Added to the queue",
    missing: "Festtilstand is not set up yet. Add the integration under Settings, Devices & services.",
    error: "That did not work",
    volume: "Volume",
    previous: "Previous",
    playPause: "Play or pause",
    skip: "Next song",
    clearQueue: "Clear the queue",
    cleared: "The queue is empty",
    locked: "Locked – press to unlock",
    unlocked: "Unlocked – press to lock",
    codeTitle: "Admin code",
    wrongCode: "Wrong code",
    ok: "OK",
    cancel: "Cancel",
    erase: "Erase one character",
  },
};

const SECTIONS = ["head", "themes", "speakers", "now", "jukebox"];
const ESCAPES = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (c) => ESCAPES[c]);

function gradient(colors) {
  const list = (Array.isArray(colors) && colors.length ? colors : [[120, 120, 120]]).map(
    (c) => `rgb(${Number(c[0]) || 0}, ${Number(c[1]) || 0}, ${Number(c[2]) || 0})`
  );
  if (list.length === 1) list.push(list[0]);
  return `linear-gradient(rgba(0,0,0,.25), rgba(0,0,0,.25)), linear-gradient(135deg, ${list.join(", ")})`;
}

const STYLE = `
  :host { display: block; color: var(--primary-text-color); font-family: var(--ha-font-family-body, Roboto, sans-serif); }
  .page { min-height: 100vh; background: var(--primary-background-color); }
  header { display: flex; align-items: center; gap: 4px; height: 56px; padding: 0 8px;
    background: var(--app-header-background-color, var(--primary-color)); color: var(--app-header-text-color, #fff); }
  header h1 { margin: 0; font-size: 1.25rem; font-weight: 400; }
  .wrap { display: grid; gap: 16px; padding: 16px; max-width: 1100px; margin: 0 auto; box-sizing: border-box; }
  section { background: var(--card-background-color, #fff); border: 1px solid var(--divider-color, rgba(0,0,0,.12));
    border-radius: var(--ha-card-border-radius, 12px); padding: 16px; }
  .card section { border: 0; padding: 0; background: none; }
  section[hidden] { display: none; }
  h2 { margin: 0 0 12px; font-size: .85rem; font-weight: 600; letter-spacing: .08em; text-transform: uppercase;
    color: var(--secondary-text-color); }
  button { font: inherit; color: inherit; border: 0; cursor: pointer; -webkit-tap-highlight-color: transparent; }
  button:disabled { opacity: .45; cursor: default; }
  .row { display: flex; flex-wrap: wrap; gap: 12px; }
  .big { flex: 1 1 220px; min-height: 72px; padding: 0 20px; border-radius: 16px; font-size: 1.15rem; font-weight: 600;
    display: flex; align-items: center; justify-content: center; gap: 10px;
    background: var(--secondary-background-color, #e5e5e5); }
  button.on { background: var(--primary-color); color: var(--text-primary-color, #fff); }
  .themes { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 12px; }
  .theme { min-height: 110px; padding: 8px; border-radius: 16px; color: #fff; font-size: 1.05rem; font-weight: 700;
    text-shadow: 0 1px 3px rgba(0,0,0,.7); display: flex; flex-direction: column; align-items: center;
    justify-content: center; gap: 6px; opacity: .8; }
  .theme .ico { font-size: 2.2rem; line-height: 1; }
  .theme.active { opacity: 1; outline: 4px solid var(--primary-text-color); outline-offset: 2px; }
  .small { min-height: 44px; padding: 0 16px; border-radius: 22px; background: var(--secondary-background-color, #e5e5e5); }
  .below { margin-top: 12px; }
  .spk { display: grid; grid-template-columns: minmax(150px, 240px) 1fr 3.2em; align-items: center; gap: 12px; padding: 6px 0; }
  .chip { min-height: 48px; padding: 0 16px; border-radius: 24px; text-align: left; overflow: hidden; text-overflow: ellipsis;
    white-space: nowrap; background: var(--secondary-background-color, #e5e5e5); }
  .chip small { display: block; opacity: .7; }
  input[type=range] { width: 100%; height: 36px; margin: 0; accent-color: var(--primary-color); }
  .pct { text-align: right; color: var(--secondary-text-color); font-variant-numeric: tabular-nums; }
  .now { display: flex; flex-wrap: wrap; align-items: center; gap: 16px; }
  .art { width: 96px; height: 96px; border-radius: 12px; object-fit: cover; background: var(--secondary-background-color, #e5e5e5); }
  .meta { flex: 1 1 200px; min-width: 0; }
  .line { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .song { font-size: 1.25rem; font-weight: 600; }
  .dim { color: var(--secondary-text-color); }
  .ctl { display: flex; gap: 10px; }
  .ctl button { width: 56px; height: 56px; border-radius: 50%; font-size: 1.4rem; line-height: 1;
    background: var(--secondary-background-color, #e5e5e5); }
  form { display: flex; gap: 8px; }
  input[type=search] { flex: 1; min-width: 0; min-height: 48px; padding: 0 14px; border-radius: 12px; font: inherit;
    font-size: 1.05rem; color: inherit; background: var(--secondary-background-color, #e5e5e5);
    border: 1px solid var(--divider-color, rgba(0,0,0,.12)); }
  .res { display: grid; grid-template-columns: 48px 1fr auto; align-items: center; gap: 10px; padding: 8px 0;
    border-bottom: 1px solid var(--divider-color, rgba(0,0,0,.12)); }
  .acts { display: flex; gap: 8px; }
  .res img, .res .noimg { width: 48px; height: 48px; border-radius: 8px; object-fit: cover;
    background: var(--secondary-background-color, #e5e5e5); }
  .hint { margin: 0; color: var(--secondary-text-color); }
  #results .hint { padding-top: 12px; }
  .lock { flex: 0 1 auto; font-size: 1rem; font-weight: 500; }
  #pin { position: fixed; inset: 0; z-index: 20; display: flex; align-items: center; justify-content: center;
    background: rgba(0,0,0,.6); }
  #pin[hidden] { display: none; }
  .dialog { width: min(92vw, 320px); padding: 20px; border-radius: 20px; background: var(--card-background-color, #fff);
    display: grid; gap: 12px; }
  .dialog h3 { margin: 0; font-size: 1.2rem; font-weight: 600; }
  .dialog form { display: block; }
  #code { width: 100%; box-sizing: border-box; min-height: 52px; padding: 0 14px; border-radius: 12px; font: inherit;
    font-size: 1.5rem; letter-spacing: .3em; text-align: center; color: inherit;
    background: var(--secondary-background-color, #e5e5e5); border: 1px solid var(--divider-color, rgba(0,0,0,.12)); }
  .err { min-height: 1.3em; margin: 0; color: var(--error-color, #db4437); text-align: center; }
  .keys { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }
  .keys button { min-height: 60px; border-radius: 14px; font-size: 1.4rem;
    background: var(--secondary-background-color, #e5e5e5); }
  #toast { position: fixed; left: 50%; bottom: 24px; transform: translateX(-50%); max-width: 90vw; padding: 12px 20px;
    border-radius: 24px; background: var(--primary-text-color); color: var(--primary-background-color);
    opacity: 0; pointer-events: none; transition: opacity .2s; z-index: 10; }
  #toast.show { opacity: 1; }
  @media (max-width: 520px) {
    .spk { grid-template-columns: 1fr 3.2em; }
    .spk .chip { grid-column: 1 / -1; }
    .res { grid-template-columns: 48px 1fr; }
    .acts { grid-column: 1 / -1; }
    .acts button { flex: 1; }
  }
`;

class FestView extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._html = {};
    this._seen = [];
    this._hide = new Set();
    this._results = null;
    this._searching = false;
    this._queue = null;
    this._queueKey = "";
    this._dragging = false;
    this._ready = false;
    this._code = null;
    this._until = 0;
    this._pending = null;
  }

  disconnectedCallback() {
    this._lockNow();
  }

  set hass(hass) {
    this._hass = hass;
    if (this._ready) this._refresh();
  }

  get hass() {
    return this._hass;
  }

  connectedCallback() {
    if (!this._ready) {
      this._build();
      this._ready = true;
    }
    if (this._hass) this._refresh();
  }

  _t(key) {
    const language = String((this._hass && this._hass.language) || "en");
    return (language.startsWith("da") ? TEXT.da : TEXT.en)[key];
  }

  _frame(inner) {
    return inner;
  }

  _build() {
    const sections = SECTIONS.map((name) => `<section id="${name}"${this._hide.has(name) ? " hidden" : ""}></section>`);
    const keys = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "back", "0", "ok"].map((key) =>
      key === "ok"
        ? `<button type="submit" class="on" id="pinok"></button>`
        : `<button type="button" data-act="key" data-key="${key}">${key === "back" ? "⌫" : key}</button>`
    );
    const pin = `<div id="pin" hidden><div class="dialog" role="dialog" aria-modal="true" aria-labelledby="pintitle">
      <h3 id="pintitle"></h3>
      <form id="pinform">
        <input id="code" type="password" inputmode="numeric" autocomplete="off" aria-labelledby="pintitle">
        <p id="pinerr" class="err" role="alert"></p>
        <div class="keys">${keys.join("")}</div>
      </form>
      <button type="button" class="small" data-act="pin-cancel" id="pincancel"></button>
    </div></div>`;
    this.shadowRoot.innerHTML = `<style>${STYLE}</style>${this._frame(sections.join(""))}${pin}<div id="toast"></div>`;
    const root = this.shadowRoot;
    root.addEventListener("click", (ev) => this._click(ev));
    root.addEventListener("submit", (ev) => {
      ev.preventDefault();
      if (ev.target.id === "pinform") this._submitPin();
      else this._search(root.getElementById("q").value);
    });
    root.addEventListener("pointerdown", (ev) => {
      if (ev.target.matches && ev.target.matches("input[type=range]")) this._dragging = true;
    });
    root.addEventListener("input", (ev) => {
      if (!ev.target.matches("input[type=range]")) return;
      ev.target.parentElement.querySelector(".pct").textContent = `${ev.target.value} %`;
    });
    root.addEventListener("change", (ev) => {
      if (!ev.target.matches("input[type=range]")) return;
      this._dragging = false;
      this._send("set_volume", { speaker: ev.target.dataset.player, volume: Number(ev.target.value) });
    });
  }

  /* ----- the admin code ----- */

  _locked() {
    const ids = this._ids();
    const party = ids.party ? this._hass.states[ids.party] : null;
    return (party && party.attributes.locked) || [];
  }

  _unlocked() {
    return this._code !== null && Date.now() < this._until;
  }

  _needsCode(...actions) {
    if (this._unlocked()) return false;
    const locked = this._locked();
    return actions.some((action) => locked.includes(action));
  }

  /* Runs the action, after asking for the code when one of the actions is locked. */
  _guard(actions, run) {
    if (this._needsCode(...actions)) this._openPin(run);
    else run();
  }

  /* Calls one of the integration's services, with the code while the page is unlocked. */
  _send(service, data = {}) {
    return this._call("festtilstand", service, this._unlocked() ? { ...data, code: this._code } : data);
  }

  _openPin(run) {
    const root = this.shadowRoot;
    this._pending = run || null;
    root.getElementById("pintitle").textContent = this._t("codeTitle");
    root.getElementById("pinok").textContent = this._t("ok");
    root.getElementById("pincancel").textContent = this._t("cancel");
    root.querySelector('[data-key="back"]').setAttribute("aria-label", this._t("erase"));
    root.getElementById("pinerr").textContent = "";
    const input = root.getElementById("code");
    input.value = "";
    root.getElementById("pin").hidden = false;
    if (window.matchMedia("(pointer: fine)").matches) input.focus();
  }

  _closePin() {
    this.shadowRoot.getElementById("pin").hidden = true;
    this.shadowRoot.getElementById("code").value = "";
  }

  async _submitPin() {
    const root = this.shadowRoot;
    const input = root.getElementById("code");
    const code = input.value;
    if (!code) return;
    let message = this._t("wrongCode");
    try {
      const answer = await this._ask("unlock", { code });
      if (answer.response && answer.response.ok) {
        const minutes = Number(answer.response.minutes) || 5;
        this._code = code;
        this._until = Date.now() + minutes * 60000;
        clearTimeout(this._relock);
        this._relock = setTimeout(() => this._lockNow(), minutes * 60000);
        this._closePin();
        const run = this._pending;
        this._pending = null;
        this._refresh(true);
        if (run) run();
        return;
      }
    } catch (err) {
      message = await this._errorText(err);
    }
    input.value = "";
    root.getElementById("pinerr").textContent = message;
  }

  _lockNow() {
    clearTimeout(this._relock);
    this._code = null;
    this._until = 0;
    this._pending = null;
    if (this._ready && this._hass && this.isConnected) this._refresh(true);
  }

  async _errorText(err) {
    const hass = this._hass;
    if (err && err.translation_key && err.translation_domain && hass.loadBackendTranslation) {
      try {
        const localize = await hass.loadBackendTranslation("exceptions", err.translation_domain);
        const key = `component.${err.translation_domain}.exceptions.${err.translation_key}.message`;
        const text = localize(key, err.translation_placeholders || {});
        if (text) return text;
      } catch (ignored) {
        /* fall back to the message below */
      }
    }
    return (err && err.message) || String(err);
  }

  /* Finds the integration's entities by what they are, so renamed entities still work. */
  _ids() {
    const hass = this._hass;
    if (this._cache && this._cache.registry === hass.entities && hass.states[this._cache.party]) return this._cache;
    const out = { party: null, lights: null, theme: null, speakers: [], registry: hass.entities };
    const candidates = hass.entities
      ? Object.keys(hass.entities).filter((id) => hass.entities[id].platform === "festtilstand")
      : Object.keys(hass.states).filter((id) => /^(switch|select)\.festtilstand/.test(id));
    for (const id of candidates) {
      const state = hass.states[id];
      if (!state) continue;
      const attrs = state.attributes;
      if (id.startsWith("select.")) out.theme = id;
      else if (typeof attrs.player === "string") out.speakers.push(id);
      else if (Array.isArray(attrs.lights)) out.lights = id;
      else if (Array.isArray(attrs.players)) out.party = id;
    }
    this._cache = out;
    return out;
  }

  _set(name, html) {
    if (this._html[name] === html) return;
    this._html[name] = html;
    const section = this.shadowRoot.getElementById(name);
    section.innerHTML = html;
    section.hidden = this._hide.has(name) || html === "";
  }

  _refresh(force = false) {
    const hass = this._hass;
    const ids = this._ids();
    const party = ids.party ? hass.states[ids.party] : null;
    if (!party) {
      this._set("head", `<p class="hint">${esc(this._t("missing"))}</p>`);
      for (const name of SECTIONS.slice(1)) this._set(name, "");
      return;
    }
    const theme = hass.states[ids.theme];
    const lights = hass.states[ids.lights];
    const leader = party.attributes.leader ? hass.states[party.attributes.leader] : null;
    const order = party.attributes.speakers || [];
    const speakers = ids.speakers
      .map((id) => hass.states[id])
      .filter(Boolean)
      .sort((a, b) => order.indexOf(a.attributes.player) - order.indexOf(b.attributes.player));
    const watch = [party, theme, lights, leader, hass.language];
    for (const speaker of speakers) watch.push(speaker, hass.states[speaker.attributes.player]);
    if (!force && watch.length === this._seen.length && watch.every((item, i) => item === this._seen[i])) return;
    this._seen = watch;

    const on = party.state === "on";
    this._set("head", this._headHtml(on, lights));
    this._set("themes", this._themesHtml(theme));
    if (!this._dragging) this._set("speakers", this._speakersHtml(speakers));
    this._set("now", on ? this._nowHtml(leader, speakers.length > 0) : "");
    this._set("jukebox", on && speakers.length ? this._jukeboxHtml() : "");
    if (on && speakers.length) this._renderResults();
    this._loadQueue(on, leader);
  }

  _headHtml(on, lights) {
    const lit = lights && lights.state === "on";
    const state = (flag) => esc(this._t(flag ? "on" : "off"));
    const open = this._unlocked();
    const lock = this._locked().length
      ? `<button class="big lock" data-act="lock">${open ? "🔓" : "🔒"} ${esc(this._t(open ? "unlocked" : "locked"))}</button>`
      : "";
    return `<div class="row">
      <button class="big ${on ? "on" : ""}" data-act="party" aria-pressed="${on}">🎉 ${esc(this._t("party"))}: ${state(on)}${this._mark("party")}</button>
      <button class="big ${lit ? "on" : ""}" data-act="lights" aria-pressed="${lit}" ${lights ? "" : "disabled"}>💡 ${esc(this._t("lights"))}: ${state(lit)}${this._mark("lights")}</button>
      ${lock}
    </div>`;
  }

  /* A small lock after the name of something that needs the code right now. */
  _mark(action) {
    return this._needsCode(action) ? " 🔒" : "";
  }

  _themesHtml(theme) {
    if (!theme) return "";
    const active = theme.attributes.theme_id;
    const buttons = (theme.attributes.themes || []).map(
      (t) => `<button class="theme ${t.id === active ? "active" : ""}" data-act="theme" data-id="${esc(t.id)}"
        aria-pressed="${t.id === active}" style="background: ${esc(gradient(t.colors))}">
        <span class="ico">${esc(t.icon || "🎉")}</span><span>${esc(t.name)}</span></button>`
    );
    const stop = active
      ? `<div class="below"><button class="small" data-act="stopmusic">⏹ ${esc(this._t("stopMusic"))}</button></div>`
      : "";
    return `<h2>${esc(this._t("themes"))}${this._mark("theme")}</h2><div class="themes">${buttons.join("")}</div>${stop}`;
  }

  _speakersHtml(speakers) {
    const title = `<h2>${esc(this._t("speakers"))}${this._mark("speakers")}</h2>`;
    const fixed = this._needsCode("volume") ? "disabled" : "";
    if (!speakers.length) return `${title}<p class="hint">${esc(this._t("noSpeakers"))}</p>`;
    const rows = speakers.map((speaker) => {
      const player = this._hass.states[speaker.attributes.player];
      const name = (player && player.attributes.friendly_name) || speaker.attributes.player;
      const gone = speaker.state === "unavailable" || !player;
      const on = speaker.state === "on";
      const level = player && typeof player.attributes.volume_level === "number" ? player.attributes.volume_level : null;
      const percent = level === null ? null : Math.round(level * 100);
      const slider =
        on && percent !== null
          ? `<input type="range" min="0" max="100" step="1" value="${percent}" data-player="${esc(speaker.attributes.player)}"
              aria-label="${esc(this._t("volume"))} ${esc(name)}" ${fixed}><span class="pct">${percent} %</span>`
          : "<span></span><span></span>";
      return `<div class="spk">
        <button class="chip ${on ? "on" : ""}" data-act="speaker" data-id="${esc(speaker.entity_id)}" aria-pressed="${on}"
          ${gone ? "disabled" : ""}>🔊 ${esc(name)}${gone ? `<small>${esc(this._t("silent"))}</small>` : ""}</button>
        ${slider}</div>`;
    });
    return title + rows.join("");
  }

  _nowHtml(leader, hasSpeakers) {
    const title = `<h2>${esc(this._t("now"))}</h2>`;
    const attrs = leader ? leader.attributes : {};
    const clear = hasSpeakers
      ? `<div class="below"><button class="small" data-act="clear">🗑 ${esc(this._t("clearQueue"))}${this._mark("queue")}</button></div>`
      : "";
    if (!leader || !attrs.media_title || !["playing", "paused", "buffering"].includes(leader.state)) {
      return `${title}<p class="hint">${esc(this._t("nothing"))}</p>${clear}`;
    }
    const picture = attrs.entity_picture || attrs.entity_picture_local;
    const art = picture ? `<img class="art" alt="" src="${esc(this._hass.hassUrl ? this._hass.hassUrl(picture) : picture)}">` : "";
    const next = this._queue && this._queue.next_item && this._queue.next_item.name;
    return `${title}<div class="now">${art}
      <div class="meta">
        <div class="line song">${esc(attrs.media_title)}</div>
        <div class="line dim">${esc(attrs.media_artist || "")}</div>
        ${next ? `<div class="line dim">${esc(this._t("next"))}: ${esc(next)}</div>` : ""}
      </div>
      <div class="ctl">
        <button data-act="prev" aria-label="${esc(this._t("previous"))}">⏮</button>
        <button data-act="toggle" aria-label="${esc(this._t("playPause"))}">${leader.state === "playing" ? "⏸" : "▶"}</button>
        <button data-act="next" aria-label="${esc(this._t("skip"))}">⏭</button>
      </div></div>${clear}`;
  }

  /* Only rendered once, so the search field keeps its text and focus. */
  _jukeboxHtml() {
    return `<h2>${esc(this._t("jukebox"))}</h2>
      <form><input id="q" type="search" enterkeyhint="search" autocomplete="off" placeholder="${esc(this._t("search"))}"
        aria-label="${esc(this._t("search"))}"><button class="small" type="submit">${esc(this._t("go"))}</button></form>
      <div id="results"></div>`;
  }

  _renderResults() {
    const box = this.shadowRoot.getElementById("results");
    if (!box) return;
    let html = "";
    if (this._searching) html = `<p class="hint">${esc(this._t("searching"))}</p>`;
    else if (this._results && !this._results.length) html = `<p class="hint">${esc(this._t("noResults"))}</p>`;
    else if (this._results) {
      html = this._results
        .map((track) => {
          const artists = (track.artists || []).map((a) => a.name).join(", ");
          const image = track.image || (track.album && track.album.image);
          const name = track.version ? `${track.name} (${track.version})` : track.name;
          return `<div class="res">
            ${image ? `<img alt="" loading="lazy" src="${esc(image)}">` : `<span class="noimg"></span>`}
            <div class="meta"><div class="line">${esc(name)}</div><div class="line dim">${esc(artists)}</div></div>
            <div class="acts">
              <button class="small on" data-act="wish" data-pos="next" data-uri="${esc(track.uri)}">${esc(this._t("playNext"))}</button>
              <button class="small" data-act="wish" data-pos="add" data-uri="${esc(track.uri)}">${esc(this._t("addQueue"))}</button>
            </div>
          </div>`;
        })
        .join("");
    }
    if (box._html !== html) {
      box.innerHTML = html;
      box._html = html;
    }
  }

  _click(ev) {
    const el = ev.composedPath().find((node) => node.dataset && node.dataset.act);
    if (!el || el.disabled) return;
    const ids = this._ids();
    const states = this._hass.states;
    const data = el.dataset;
    const on = (entityId) => Boolean(states[entityId]) && states[entityId].state === "on";
    switch (data.act) {
      case "party":
        this._guard(["party"], () => this._send(on(ids.party) ? "stop" : "start"));
        break;
      case "lights":
        this._guard(["lights"], () => this._send("set_lights", { on: !on(ids.lights) }));
        break;
      case "speaker":
        this._guard(["speakers"], () =>
          this._send("set_speaker", { speaker: states[data.id].attributes.player, on: !on(data.id) })
        );
        break;
      case "theme":
        // Choosing a theme also switches party mode on.
        this._guard(on(ids.party) ? ["theme"] : ["theme", "party"], () => this._send("start", { theme: data.id }));
        break;
      case "stopmusic":
        this._guard(["theme"], () => this._send("stop_music"));
        break;
      case "prev":
        this._guard(["transport"], () => this._send("media", { command: "previous" }));
        break;
      case "toggle":
        this._guard(["transport"], () => this._send("media", { command: "play_pause" }));
        break;
      case "next":
        this._guard(["transport"], () => this._send("media", { command: "next" }));
        break;
      case "clear":
        this._guard(["queue"], async () => {
          if (await this._send("clear_queue")) {
            this._toast(this._t("cleared"));
            setTimeout(() => this._loadQueue(true, null, true), 1500);
          }
        });
        break;
      case "wish":
        this._wish(data.uri, data.pos);
        break;
      case "lock":
        if (this._unlocked()) this._lockNow();
        else this._openPin(null);
        break;
      case "key": {
        const input = this.shadowRoot.getElementById("code");
        input.value = data.key === "back" ? input.value.slice(0, -1) : input.value + data.key;
        break;
      }
      case "pin-cancel":
        this._pending = null;
        this._closePin();
        break;
      default:
        break;
    }
  }

  async _call(domain, service, data) {
    try {
      await this._hass.callService(domain, service, data);
      return true;
    } catch (err) {
      this._toast(`${this._t("error")}: ${await this._errorText(err)}`);
      return false;
    }
  }

  _ask(service, data) {
    return this._hass.callWS({
      type: "call_service",
      domain: "festtilstand",
      service,
      service_data: data,
      return_response: true,
    });
  }

  async _search(query) {
    if (!query.trim()) {
      this._results = null;
      this._renderResults();
      return;
    }
    this._searching = true;
    this._renderResults();
    try {
      const answer = await this._ask("search", { query: query.trim(), media_types: ["track"], limit: 12 });
      this._results = (answer.response && answer.response.tracks) || [];
    } catch (err) {
      this._results = [];
      this._toast(`${this._t("error")}: ${await this._errorText(err)}`);
    }
    this._searching = false;
    this._renderResults();
  }

  async _wish(uri, position) {
    if (await this._call("festtilstand", "request", { media_id: uri, media_type: "track", position })) {
      this._toast(this._t("added"));
      setTimeout(() => this._loadQueue(true, null, true), 1500);
    }
  }

  /* Asks for the queue when the song changes, to show what comes next. */
  async _loadQueue(on, leader, force = false) {
    const key = on && leader ? `${leader.entity_id}|${leader.state}|${leader.attributes.media_content_id}` : "";
    if (!force && key === this._queueKey) return;
    if (!force) this._queueKey = key;
    if (!this._queueKey) {
      this._queue = null;
      return;
    }
    try {
      const answer = await this._ask("queue", {});
      this._queue = (answer.response && answer.response.queue) || null;
    } catch (err) {
      this._queue = null;
    }
    if (this._hass) this._refresh(true);
  }

  _toast(message) {
    const toast = this.shadowRoot.getElementById("toast");
    toast.textContent = message;
    toast.classList.add("show");
    clearTimeout(this._toastTimer);
    this._toastTimer = setTimeout(() => toast.classList.remove("show"), 4000);
  }
}

class FesttilstandPanel extends FestView {
  set narrow(value) {
    this._narrow = value;
    this._menu();
  }

  set route(value) {}

  set panel(value) {}

  set hass(hass) {
    super.hass = hass;
    this._menu();
  }

  get hass() {
    return this._hass;
  }

  _frame(inner) {
    return `<div class="page"><header><span id="menu"></span><h1>Festtilstand</h1></header><div class="wrap">${inner}</div></div>`;
  }

  _menu() {
    if (!this._ready) return;
    const holder = this.shadowRoot.getElementById("menu");
    if (!holder.firstChild) holder.appendChild(document.createElement("ha-menu-button"));
    holder.firstChild.hass = this._hass;
    holder.firstChild.narrow = this._narrow;
  }

  connectedCallback() {
    super.connectedCallback();
    this._menu();
  }
}

class FesttilstandCard extends FestView {
  setConfig(config) {
    const hide = (config && config.hide) || [];
    if (!Array.isArray(hide) || hide.some((name) => !SECTIONS.includes(name))) {
      throw new Error(`hide must be a list with any of: ${SECTIONS.join(", ")}`);
    }
    this._hide = new Set(hide);
    if (this._ready) {
      for (const name of SECTIONS) {
        const section = this.shadowRoot.getElementById(name);
        section.hidden = this._hide.has(name) || !section.innerHTML;
      }
    }
  }

  getCardSize() {
    return 8;
  }

  getGridOptions() {
    return { columns: "full", min_columns: 6 };
  }

  static getStubConfig() {
    return { hide: [] };
  }

  _frame(inner) {
    return `<ha-card><div class="wrap card">${inner}</div></ha-card>`;
  }
}

if (!customElements.get("festtilstand-panel")) customElements.define("festtilstand-panel", FesttilstandPanel);
if (!customElements.get("festtilstand-card")) {
  customElements.define("festtilstand-card", FesttilstandCard);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "festtilstand-card",
    name: "Festtilstand",
    description: "Party mode: themes, speakers, theme lights and a jukebox.",
  });
}
console.info(`%c FESTTILSTAND %c ${VERSION} `, "background:#c2185b;color:#fff", "background:#333;color:#fff");
