/* Festtilstand: the sidebar panel and the dashboard card. Plain custom elements, no build step. */
const VERSION = "0.3.0";

const TEXT = {
  da: {
    title: "Festtilstand",
    party: "Festtilstand",
    lights: "Temalys",
    on: "til",
    off: "fra",
    themes: "Tema",
    groupParty: "Fest",
    groupCozy: "Hygge",
    stopMusic: "Stop musikken",
    speakers: "Højttalere",
    silent: "svarer ikke",
    group: "gruppe",
    noSpeakers: "Der er ingen højttalere at vælge. Festtilstand bruger afspillerne fra Music Assistant.",
    pickSpeakers: "Tryk på de højttalere, der skal spille med.",
    noLights: "Temalys har ingen lamper endnu. Vælg dem under Indstillinger.",
    settings: "Indstillinger",
    now: "Nu spiller",
    nothing: "Der spilles ikke noget. Vælg et tema, eller ønsk et nummer.",
    next: "Næste",
    queue: "Kø",
    queueEmpty: "Der er ikke flere numre i køen.",
    wishTag: "Ønske",
    more: "og {n} til",
    showAll: "Vis hele køen",
    showLess: "Vis færre",
    jukebox: "Jukeboks",
    jukeboxOff: "Jukeboksen åbner, når festtilstand er slået til.",
    search: "Skriv et nummer eller en kunstner",
    go: "Søg",
    searching: "Søger …",
    noResults: "Ingen numre fundet.",
    wish: "Ønsk",
    playNext: "Spil som næste",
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
    scan: "Ønsk et nummer",
    scanHint: "Scan koden med kameraet",
    partyOff: "Festen er ikke i gang",
    silence: "Der spilles ikke noget lige nu",
  },
  en: {
    title: "Party mode",
    party: "Party mode",
    lights: "Theme lights",
    on: "on",
    off: "off",
    themes: "Theme",
    groupParty: "Party",
    groupCozy: "Cozy",
    stopMusic: "Stop the music",
    speakers: "Speakers",
    silent: "not answering",
    group: "group",
    noSpeakers: "There are no speakers to choose. Festtilstand uses the players from Music Assistant.",
    pickSpeakers: "Press the speakers that are to play.",
    noLights: "The theme lights have no lamps yet. Choose them under Settings.",
    settings: "Settings",
    now: "Now playing",
    nothing: "Nothing is playing. Choose a theme, or wish a song.",
    next: "Next",
    queue: "Queue",
    queueEmpty: "There are no more songs in the queue.",
    wishTag: "Wish",
    more: "and {n} more",
    showAll: "Show the whole queue",
    showLess: "Show fewer",
    jukebox: "Jukebox",
    jukeboxOff: "The jukebox opens when party mode is on.",
    search: "Type a song or an artist",
    go: "Search",
    searching: "Searching …",
    noResults: "No songs found.",
    wish: "Wish",
    playNext: "Play next",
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
    scan: "Wish a song",
    scanHint: "Scan the code with your camera",
    partyOff: "The party has not started",
    silence: "Nothing is playing right now",
  },
};

const SECTIONS = ["head", "themes", "speakers", "now", "jukebox"];
const DISPLAY = ["dnow", "dside"];
const VIEWS = ["page", "display"];
const GROUPS = [
  ["party", "groupParty"],
  ["cozy", "groupCozy"],
];
const SOUNDING = ["playing", "paused", "buffering"];
const SETTINGS_PATH = "/config/integrations/integration/festtilstand";
const QUEUE_SHORT = 6;
const ESCAPES = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (c) => ESCAPES[c]);

function gradient(colors, shade = 0.25) {
  const list = (Array.isArray(colors) && colors.length ? colors : [[120, 120, 120]]).map(
    (c) => `rgb(${Number(c[0]) || 0}, ${Number(c[1]) || 0}, ${Number(c[2]) || 0})`
  );
  if (list.length === 1) list.push(list[0]);
  return `linear-gradient(rgba(0,0,0,${shade}), rgba(0,0,0,${shade})), linear-gradient(135deg, ${list.join(", ")})`;
}

function clock(seconds) {
  const whole = Math.max(0, Math.floor(seconds));
  return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, "0")}`;
}

/* A QR code from rows of 0 and 1. Always black on white with a white edge, so cameras can read it. */
function qrSvg(rows, label) {
  const size = rows.length;
  const edge = 3;
  let path = "";
  rows.forEach((row, y) => {
    for (let x = 0; x < size; x += 1) {
      if (row[x] !== "1") continue;
      let width = 1;
      while (x + width < size && row[x + width] === "1") width += 1;
      path += `M${x + edge} ${y + edge}h${width}v1h-${width}z`;
      x += width;
    }
  });
  const box = size + 2 * edge;
  return `<svg class="qr" viewBox="0 0 ${box} ${box}" shape-rendering="crispEdges" role="img" aria-label="${esc(label)}">
    <rect width="${box}" height="${box}" fill="#fff"/><path d="${path}" fill="#000"/></svg>`;
}

const STYLE = `
  :host { display: block; color: var(--primary-text-color); font-family: var(--ha-font-family-body, Roboto, sans-serif); }
  [hidden] { display: none !important; }
  .page { min-height: 100vh; background: var(--primary-background-color); }
  header { display: flex; align-items: center; gap: 4px; height: 56px; padding: 0 8px;
    background: var(--app-header-background-color, var(--primary-color)); color: var(--app-header-text-color, #fff); }
  header h1 { margin: 0; font-size: 1.25rem; font-weight: 400; }
  .wrap { display: grid; gap: 16px; padding: 16px; max-width: 1100px; margin: 0 auto; box-sizing: border-box; }
  section { background: var(--card-background-color, #fff); border: 1px solid var(--divider-color, rgba(0,0,0,.12));
    border-radius: var(--ha-card-border-radius, 12px); padding: 16px; }
  .card section { border: 0; padding: 0; background: none; }
  h2 { margin: 0 0 12px; font-size: .85rem; font-weight: 600; letter-spacing: .08em; text-transform: uppercase;
    color: var(--secondary-text-color); }
  h3 { margin: 16px 0 8px; font-size: 1rem; font-weight: 600; }
  h2 + h3 { margin-top: 0; }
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
  .below { margin-top: 12px; display: flex; flex-wrap: wrap; gap: 8px; }
  .spks { display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 10px 16px; align-items: start; }
  .spk { display: grid; grid-template-columns: 1fr 3.2em; align-items: center; gap: 2px 8px; }
  .chip { grid-column: 1 / -1; min-height: 48px; padding: 0 16px; border-radius: 24px; text-align: left; overflow: hidden;
    text-overflow: ellipsis; white-space: nowrap; background: var(--secondary-background-color, #e5e5e5); }
  .chip small { opacity: .7; }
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
  ol { list-style: none; margin: 0; padding: 0; }
  .qi { display: grid; grid-template-columns: 1.6em 40px 1fr auto; align-items: center; gap: 10px; padding: 6px 0;
    border-bottom: 1px solid var(--divider-color, rgba(0,0,0,.12)); }
  .qi .no { text-align: right; color: var(--secondary-text-color); font-variant-numeric: tabular-nums; }
  .qi img, .qi .noimg { width: 40px; height: 40px; border-radius: 6px; object-fit: cover;
    background: var(--secondary-background-color, #e5e5e5); }
  .tag { padding: 2px 10px; border-radius: 12px; font-size: .8rem; font-weight: 600; white-space: nowrap;
    background: var(--primary-color); color: var(--text-primary-color, #fff); }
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
  .hint + .spks, .row + .hint { margin-top: 12px; }
  ol + .hint { margin-top: 8px; }
  #results .hint { padding-top: 12px; }
  .lock { flex: 0 1 auto; font-size: 1rem; font-weight: 500; }
  #pin { position: fixed; inset: 0; z-index: 20; display: flex; align-items: center; justify-content: center;
    background: rgba(0,0,0,.6); }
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
    .res { grid-template-columns: 48px 1fr; }
    .acts { grid-column: 1 / -1; }
    .acts button { flex: 1; }
  }

  /* The display: made to be read from across the room. Always dark, whatever the theme of Home Assistant. */
  .display { container-type: inline-size; position: relative; overflow: hidden; box-sizing: border-box;
    min-height: 420px; height: 100%; color: #fff; background: #0c0c14; border-radius: inherit; }
  .display.full { position: fixed; inset: 0; z-index: 1000; border-radius: 0; }
  .display .glow { position: absolute; inset: 0; opacity: .38; }
  .display .in { position: relative; display: grid; grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr);
    gap: 4cqw; height: 100%; min-height: inherit; padding: 4cqw; box-sizing: border-box; align-items: center; }
  .dnow { display: grid; gap: 2.4cqw; min-width: 0; }
  .dtheme { justify-self: start; padding: .3em .9em; border-radius: 2em; background: rgba(255,255,255,.16);
    font-size: clamp(.9rem, 1.8cqw, 2rem); font-weight: 600; }
  .dart { width: min(30cqw, 40vh); aspect-ratio: 1; border-radius: 1.6cqw; object-fit: cover;
    background: rgba(255,255,255,.08); box-shadow: 0 1.2cqw 4cqw rgba(0,0,0,.5);
    display: flex; align-items: center; justify-content: center; font-size: min(14cqw, 20vh); }
  .dsong { font-size: clamp(1.4rem, 4.4cqw, 5rem); font-weight: 700; line-height: 1.1;
    display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
  .dartist { font-size: clamp(1rem, 2.6cqw, 3rem); opacity: .8; }
  .dbar { height: max(6px, .6cqw); border-radius: 1cqw; background: rgba(255,255,255,.2); overflow: hidden; }
  .dbar span { display: block; height: 100%; width: 0; border-radius: inherit; background: #fff; transition: width 1s linear; }
  .dtime { display: flex; justify-content: space-between; margin-top: .4em; font-size: clamp(.8rem, 1.5cqw, 1.6rem);
    opacity: .7; font-variant-numeric: tabular-nums; }
  .dside { display: grid; gap: 2.4cqw; min-width: 0; align-content: center; }
  .display h2 { margin: 0 0 .6em; color: rgba(255,255,255,.7); font-size: clamp(.8rem, 1.5cqw, 1.6rem); }
  .display .qi { grid-template-columns: 1.6em clamp(36px, 4.4cqw, 76px) 1fr auto; gap: 1.2cqw; padding: .9cqw 0;
    border-color: rgba(255,255,255,.14); font-size: clamp(.95rem, 1.9cqw, 2.1rem); }
  .display .qi img, .display .qi .noimg { width: 100%; height: auto; aspect-ratio: 1; background: rgba(255,255,255,.1); }
  .display .dim, .display .qi .no, .display .hint { color: rgba(255,255,255,.65); }
  .display .hint { font-size: clamp(.95rem, 1.9cqw, 2.1rem); }
  .display .tag { background: #fff; color: #111; font-size: .7em; }
  .dqr { display: flex; align-items: center; gap: 2cqw; padding: 1.6cqw; border-radius: 1.6cqw; background: rgba(255,255,255,.1); }
  .qr { flex: none; width: clamp(96px, 13cqw, 240px); height: auto; border-radius: .8cqw; }
  .dqr b { display: block; font-size: clamp(1.1rem, 2.4cqw, 2.6rem); }
  .dqr span { display: block; font-size: clamp(.85rem, 1.6cqw, 1.7rem); opacity: .8; }
  .dqr small { display: block; margin-top: .4em; font-size: clamp(.7rem, 1.1cqw, 1.2rem); opacity: .6; word-break: break-all; }
  .didle { text-align: center; justify-items: center; }
  .didle .dart { background: none; box-shadow: none; }
  @container (max-width: 700px) {
    .display .in { grid-template-columns: 1fr; gap: 6cqw; padding: 6cqw; }
    .dart { width: min(56cqw, 40vh); }
    .dsong { font-size: clamp(1.4rem, 7cqw, 3rem); }
    .dartist { font-size: clamp(1rem, 4.4cqw, 2rem); }
    .display .qi { font-size: clamp(.95rem, 3.6cqw, 1.4rem); grid-template-columns: 1.6em 44px 1fr auto; gap: 10px; }
    .display .hint, .dqr span { font-size: clamp(.9rem, 3.4cqw, 1.3rem); }
    .dqr b { font-size: clamp(1.1rem, 4.6cqw, 1.7rem); }
    .dqr small { font-size: .75rem; }
    .qr { width: clamp(96px, 26cqw, 180px); }
  }
`;

class FestView extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._view = "page";
    this._full = false;
    this._showQr = true;
    this._html = {};
    this._seen = [];
    this._hide = new Set();
    this._results = null;
    this._searching = false;
    this._q = null;
    this._queueKey = "";
    this._queueAll = false;
    this._qr = null;
    this._now = null;
    this._dragging = false;
    this._ready = false;
    this._listening = false;
    this._code = null;
    this._until = 0;
    this._pending = null;
    this._ticks = 0;
  }

  disconnectedCallback() {
    clearInterval(this._timer);
    this._timer = null;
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
      this._listen();
      this._build();
      this._ready = true;
    }
    if (!this._timer) this._timer = setInterval(() => this._tick(), 1000);
    if (this._hass) this._refresh();
  }

  /* Changes between the page and the display. */
  _setView(view, full = false) {
    if (view === this._view && full === this._full) return;
    this._view = view;
    this._full = full;
    if (!this._ready) return;
    this._build();
    if (this._hass) this._refresh(true);
  }

  _t(key) {
    const language = String((this._hass && this._hass.language) || "en");
    return (language.startsWith("da") ? TEXT.da : TEXT.en)[key];
  }

  _frame(inner) {
    return inner;
  }

  _build() {
    this._html = {};
    this._seen = [];
    if (this._view === "display") {
      this.shadowRoot.innerHTML = `<style>${STYLE}</style>${this._frame(
        `<div class="display${this._full ? " full" : ""}"><div class="glow" id="glow"></div>
          <div class="in"><div class="dnow" id="dnow"></div><div class="dside" id="dside"></div></div></div>`,
        true
      )}`;
      return;
    }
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
    this.shadowRoot.innerHTML = `<style>${STYLE}</style>${this._frame(sections.join(""), false)}${pin}<div id="toast"></div>`;
  }

  /* The listeners sit on the shadow root, so they live on when the content is built again. */
  _listen() {
    if (this._listening) return;
    this._listening = true;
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
    const out = { party: null, lights: null, theme: null, registry: hass.entities };
    const candidates = hass.entities
      ? Object.keys(hass.entities).filter((id) => hass.entities[id].platform === "festtilstand")
      : Object.keys(hass.states).filter((id) => /^(switch|select)\.festtilstand/.test(id));
    for (const id of candidates) {
      const state = hass.states[id];
      if (!state) continue;
      const attrs = state.attributes;
      if (id.startsWith("select.")) out.theme = id;
      else if (Array.isArray(attrs.lights)) out.lights = id;
      else if (Array.isArray(attrs.players)) out.party = id;
    }
    this._cache = out;
    return out;
  }

  /* The speakers the page offers. With none chosen in the settings: every Music Assistant player that answers. */
  _speakers(party) {
    const states = this._hass.states;
    const selected = party.attributes.selected || [];
    let ids = party.attributes.speakers || [];
    if (party.attributes.speakers_auto) {
      const name = (id) => String(states[id].attributes.friendly_name || id).toLowerCase();
      const group = (id) => (states[id].attributes.mass_player_type === "group" ? 1 : 0);
      const found = Object.keys(states)
        .filter((id) => id.startsWith("media_player.") && states[id].attributes.mass_player_type)
        .sort((a, b) => group(a) - group(b) || name(a).localeCompare(name(b)));
      ids = found.concat(selected.filter((id) => !found.includes(id)));
    }
    return ids.map((id) => ({ id, player: states[id] || null, on: selected.includes(id) }));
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
    const display = this._view === "display";
    if (!party) {
      this._now = null;
      const names = display ? DISPLAY : SECTIONS;
      this._set(names[0], `<p class="hint">${esc(this._t("missing"))}</p>`);
      for (const name of names.slice(1)) this._set(name, "");
      return;
    }
    const theme = hass.states[ids.theme];
    const lights = hass.states[ids.lights];
    const leader = party.attributes.leader ? hass.states[party.attributes.leader] : null;
    const speakers = this._speakers(party);
    const watch = [party, theme, lights, leader, hass.language, ...speakers.map((speaker) => speaker.player)];
    if (!force && watch.length === this._seen.length && watch.every((item, i) => item === this._seen[i])) return;
    this._seen = watch;

    const on = party.state === "on";
    this._now = { on, leader, party };
    if (display) {
      const chosen = theme ? (theme.attributes.themes || []).find((t) => t.id === theme.attributes.theme_id) : null;
      this.shadowRoot.getElementById("glow").style.background = gradient(chosen && chosen.colors, 0);
      this._set("dnow", this._displayNowHtml(on, leader, chosen));
      this._set("dside", this._displaySideHtml(on));
      this._progress();
      if (on && this._showQr && this._qr === null) this._loadQr();
    } else {
      this._set("head", this._headHtml(on, lights));
      this._set("themes", this._themesHtml(theme));
      if (!this._dragging) this._set("speakers", this._speakersHtml(speakers, party.attributes.speakers_auto));
      this._set("now", on ? this._nowHtml(leader, speakers.some((speaker) => speaker.on)) : "");
      this._set("jukebox", this._jukeboxHtml(on));
      if (on) this._renderResults();
    }
    this._loadQueue(on, leader, party);
  }

  _headHtml(on, lights) {
    const lit = lights && lights.state === "on";
    const state = (flag) => esc(this._t(flag ? "on" : "off"));
    const open = this._unlocked();
    const lock = this._locked().length
      ? `<button class="big lock" data-act="lock">${open ? "🔓" : "🔒"} ${esc(this._t(open ? "unlocked" : "locked"))}</button>`
      : "";
    const admin = this._hass.user && this._hass.user.is_admin;
    const settings = admin ? `<button class="big lock" data-act="settings">⚙ ${esc(this._t("settings"))}</button>` : "";
    const lamps = lights && Array.isArray(lights.attributes.lights) && lights.attributes.lights.length > 0;
    const hint = lights && !lamps ? `<p class="hint">${esc(this._t("noLights"))}</p>` : "";
    return `<div class="row">
      <button class="big ${on ? "on" : ""}" data-act="party" aria-pressed="${on}">🎉 ${esc(this._t("party"))}: ${state(on)}${this._mark("party")}</button>
      <button class="big ${lit ? "on" : ""}" data-act="lights" aria-pressed="${lit}" ${lamps ? "" : "disabled"}>💡 ${esc(this._t("lights"))}: ${state(lit)}${this._mark("lights")}</button>
      ${lock}${settings}
    </div>${hint}`;
  }

  /* A small lock after the name of something that needs the code right now. */
  _mark(action) {
    return this._needsCode(action) ? " 🔒" : "";
  }

  _themesHtml(theme) {
    if (!theme) return "";
    const active = theme.attributes.theme_id;
    const button = (t) => `<button class="theme ${t.id === active ? "active" : ""}" data-act="theme" data-id="${esc(t.id)}"
        aria-pressed="${t.id === active}" style="background: ${esc(gradient(t.colors))}">
        <span class="ico">${esc(t.icon || "🎉")}</span><span>${esc(t.name)}</span></button>`;
    const all = theme.attributes.themes || [];
    const known = GROUPS.map(([id]) => id);
    const parts = GROUPS.map(([id, label]) => [
      label,
      all.filter((t) => (known.includes(t.group) ? t.group : known[0]) === id),
    ]).filter(([, list]) => list.length);
    const lists =
      parts.length > 1
        ? parts.map(([label, list]) => `<h3>${esc(this._t(label))}</h3><div class="themes">${list.map(button).join("")}</div>`)
        : [`<div class="themes">${all.map(button).join("")}</div>`];
    const stop = active
      ? `<div class="below"><button class="small" data-act="stopmusic">⏹ ${esc(this._t("stopMusic"))}</button></div>`
      : "";
    return `<h2>${esc(this._t("themes"))}${this._mark("theme")}</h2>${lists.join("")}${stop}`;
  }

  _speakersHtml(speakers, auto) {
    const title = `<h2>${esc(this._t("speakers"))}${this._mark("speakers")}</h2>`;
    const fixed = this._needsCode("volume") ? "disabled" : "";
    if (!speakers.length) return `${title}<p class="hint">${esc(this._t("noSpeakers"))}</p>`;
    const rows = speakers.map(({ id, player, on }) => {
      const name = (player && player.attributes.friendly_name) || id;
      const gone = !player || player.state === "unavailable";
      const group = player && player.attributes.mass_player_type === "group";
      const level = player && typeof player.attributes.volume_level === "number" ? player.attributes.volume_level : null;
      const percent = level === null ? null : Math.round(level * 100);
      const slider =
        on && percent !== null
          ? `<input type="range" min="0" max="100" step="1" value="${percent}" data-player="${esc(id)}"
              aria-label="${esc(this._t("volume"))} ${esc(name)}" ${fixed}><span class="pct">${percent} %</span>`
          : "";
      const note = gone ? this._t("silent") : group ? this._t("group") : "";
      return `<div class="spk">
        <button class="chip ${on ? "on" : ""}" data-act="speaker" data-id="${esc(id)}" aria-pressed="${on}"
          ${gone && !on ? "disabled" : ""}>${group ? "👥" : "🔊"} ${esc(name)}${note ? ` <small>· ${esc(note)}</small>` : ""}</button>
        ${slider}</div>`;
    });
    const hint =
      auto && !speakers.some((speaker) => speaker.on) ? `<p class="hint">${esc(this._t("pickSpeakers"))}</p>` : "";
    return `${title}${hint}<div class="spks">${rows.join("")}</div>`;
  }

  /* The coming songs. Without the whole queue from Music Assistant only the next one is known. */
  _coming() {
    const q = this._q;
    if (!q) return { items: [], more: 0 };
    if (Array.isArray(q.items)) return { items: q.items, more: Number(q.more) || 0 };
    const next = q.queue && q.queue.next_item;
    return { items: next && next.name ? [{ name: next.name, artist: "", image: null, wish: false }] : [], more: 0 };
  }

  _queueHtml(limit) {
    const { items, more } = this._coming();
    const rows = items.slice(0, limit).map(
      (item, i) => `<li class="qi"><span class="no">${i + 1}</span>
        ${item.image ? `<img alt="" loading="lazy" src="${esc(item.image)}">` : `<span class="noimg"></span>`}
        <div class="meta"><div class="line">${esc(item.name)}</div><div class="line dim">${esc(item.artist)}</div></div>
        ${item.wish ? `<span class="tag">${esc(this._t("wishTag"))}</span>` : "<span></span>"}</li>`
    );
    return { rows: rows.join(""), rest: Math.max(0, items.length - limit) + more, count: items.length };
  }

  _nowHtml(leader, hasSpeakers) {
    const title = `<h2>${esc(this._t("now"))}</h2>`;
    const attrs = leader ? leader.attributes : {};
    const clear = hasSpeakers
      ? `<button class="small" data-act="clear">🗑 ${esc(this._t("clearQueue"))}${this._mark("queue")}</button>`
      : "";
    if (!leader || !attrs.media_title || !SOUNDING.includes(leader.state)) {
      return `${title}<p class="hint">${esc(this._t("nothing"))}</p>${clear ? `<div class="below">${clear}</div>` : ""}`;
    }
    const picture = attrs.entity_picture || attrs.entity_picture_local;
    const art = picture ? `<img class="art" alt="" src="${esc(this._hass.hassUrl ? this._hass.hassUrl(picture) : picture)}">` : "";
    const wished = this._q && this._q.current_wish ? ` <span class="tag">${esc(this._t("wishTag"))}</span>` : "";
    const queue = this._queueHtml(this._queueAll ? 50 : QUEUE_SHORT);
    const rest = queue.rest ? `<p class="hint">${esc(this._t("more").replace("{n}", queue.rest))}</p>` : "";
    const toggle =
      queue.count > QUEUE_SHORT
        ? `<button class="small" data-act="morequeue">${esc(this._t(this._queueAll ? "showLess" : "showAll"))}</button>`
        : "";
    const list = queue.count ? `<ol>${queue.rows}</ol>${rest}` : `<p class="hint">${esc(this._t("queueEmpty"))}</p>`;
    return `${title}<div class="now">${art}
      <div class="meta">
        <div class="line song">${esc(attrs.media_title)}</div>
        <div class="line dim">${esc(attrs.media_artist || "")}${wished}</div>
      </div>
      <div class="ctl">
        <button data-act="prev" aria-label="${esc(this._t("previous"))}">⏮</button>
        <button data-act="toggle" aria-label="${esc(this._t("playPause"))}">${leader.state === "playing" ? "⏸" : "▶"}</button>
        <button data-act="next" aria-label="${esc(this._t("skip"))}">⏭</button>
      </div></div>
      <h3>${esc(this._t("queue"))}</h3>${list}
      <div class="below">${toggle}${clear}</div>`;
  }

  /* The search field is only rendered once, so it keeps its text and focus. */
  _jukeboxHtml(on) {
    const title = `<h2>${esc(this._t("jukebox"))}</h2>`;
    if (!on) return `${title}<p class="hint">${esc(this._t("jukeboxOff"))}</p>`;
    return `${title}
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
      const jump = this._mark("queue");
      html = this._results
        .map((track) => {
          const artists = (track.artists || []).map((a) => a.name).join(", ");
          const image = track.image || (track.album && track.album.image);
          const name = track.version ? `${track.name} (${track.version})` : track.name;
          return `<div class="res">
            ${image ? `<img alt="" loading="lazy" src="${esc(image)}">` : `<span class="noimg"></span>`}
            <div class="meta"><div class="line">${esc(name)}</div><div class="line dim">${esc(artists)}</div></div>
            <div class="acts">
              <button class="small on" data-act="wish" data-pos="wish" data-uri="${esc(track.uri)}">${esc(this._t("wish"))}</button>
              <button class="small" data-act="wish" data-pos="next" data-uri="${esc(track.uri)}">${esc(this._t("playNext"))}${jump}</button>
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

  /* ----- the display ----- */

  _displayNowHtml(on, leader, theme) {
    const badge = theme ? `<div class="dtheme">${esc(theme.icon || "🎉")} ${esc(theme.name)}</div>` : "";
    const attrs = leader ? leader.attributes : {};
    if (!on || !leader || !attrs.media_title || !SOUNDING.includes(leader.state)) {
      return `<div class="dnow didle">${badge}<div class="dart">🎉</div>
        <div class="dsong">${esc(this._t("title"))}</div>
        <div class="dartist">${esc(this._t(on ? "silence" : "partyOff"))}</div></div>`;
    }
    const picture = attrs.entity_picture || attrs.entity_picture_local;
    const art = picture
      ? `<img class="dart" alt="" src="${esc(this._hass.hassUrl ? this._hass.hassUrl(picture) : picture)}">`
      : `<div class="dart">${esc((theme && theme.icon) || "🎵")}</div>`;
    const wished = this._q && this._q.current_wish ? ` <span class="tag">${esc(this._t("wishTag"))}</span>` : "";
    return `${badge}${art}
      <div><div class="dsong">${esc(attrs.media_title)}</div>
      <div class="dartist">${esc(attrs.media_artist || "")}${wished}</div></div>
      <div><div class="dbar"><span id="dbar"></span></div>
      <div class="dtime"><span id="dpos"></span><span id="ddur"></span></div></div>`;
  }

  _displaySideHtml(on) {
    if (!on) return "";
    const queue = this._queueHtml(5);
    const rest = queue.rest ? `<p class="hint">${esc(this._t("more").replace("{n}", queue.rest))}</p>` : "";
    const list = queue.count ? `<ol>${queue.rows}</ol>${rest}` : `<p class="hint">${esc(this._t("queueEmpty"))}</p>`;
    const code =
      this._showQr && this._qr && this._qr.rows.length
        ? `<div class="dqr">${qrSvg(this._qr.rows, this._t("scan"))}
            <div><b>${esc(this._t("scan"))}</b><span>${esc(this._t("scanHint"))}</span><small>${esc(this._qr.url)}</small></div></div>`
        : "";
    return `<div><h2>${esc(this._t("queue"))}</h2>${list}</div>${code}`;
  }

  /* Moves the bar under the song once a second. */
  _progress() {
    const root = this.shadowRoot;
    const bar = root.getElementById("dbar");
    const leader = this._now && this._now.leader;
    if (!bar || !leader) return;
    const attrs = leader.attributes;
    const length = Number(attrs.media_duration) || 0;
    let at = Number(attrs.media_position) || 0;
    if (leader.state === "playing" && attrs.media_position_updated_at) {
      at += (Date.now() - Date.parse(attrs.media_position_updated_at)) / 1000;
    }
    at = Math.max(0, length ? Math.min(at, length) : at);
    bar.style.width = length ? `${((100 * at) / length).toFixed(1)}%` : "0";
    root.getElementById("dpos").textContent = clock(at);
    root.getElementById("ddur").textContent = length ? clock(length) : "";
  }

  _tick() {
    if (!this._hass || !this._now) return;
    this._ticks += 1;
    if (this._view === "display") this._progress();
    // The queue can also be changed from Music Assistant itself, so it is fetched now and then.
    if (this._ticks % 30 === 0 && this._now.on) this._loadQueue(true, this._now.leader, this._now.party, true);
  }

  async _loadQr() {
    this._qr = { url: "", rows: [] };
    try {
      const own = /^https?:/.test(location.protocol) ? `${location.origin}/festtilstand` : undefined;
      const answer = await this._ask("qr", own ? { url: own } : {});
      if (answer.response && answer.response.url) this._qr = answer.response;
    } catch (err) {
      /* no code is shown */
    }
    if (this._hass) this._refresh(true);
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
      case "speaker": {
        const turnOn = el.getAttribute("aria-pressed") !== "true";
        this._guard(["speakers"], () => this._send("set_speaker", { speaker: data.id, on: turnOn }));
        break;
      }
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
          if (await this._send("clear_queue")) this._toast(this._t("cleared"));
        });
        break;
      case "morequeue":
        this._queueAll = !this._queueAll;
        this._refresh(true);
        break;
      case "wish":
        // A wish is open to everybody; playing a song in front of the wishes can be locked.
        this._guard(data.pos === "wish" ? [] : ["queue"], () => this._wish(data.uri, data.pos));
        break;
      case "settings":
        history.pushState(null, "", SETTINGS_PATH);
        window.dispatchEvent(new CustomEvent("location-changed", { bubbles: true, composed: true }));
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
    if (await this._send("request", { media_id: uri, media_type: "track", position })) this._toast(this._t("added"));
  }

  /* Asks for the queue when the song changes, or when the integration says the queue has changed. */
  async _loadQueue(on, leader, party, force = false) {
    const key =
      on && leader
        ? `${leader.entity_id}|${leader.state}|${leader.attributes.media_content_id}|${party.attributes.queue_rev}`
        : "";
    if (!force && key === this._queueKey) return;
    this._queueKey = key;
    if (!key) {
      if (this._q !== null) {
        this._q = null;
        this._refresh(true);
      }
      return;
    }
    let answer = null;
    try {
      answer = (await this._ask("queue", {})).response || null;
    } catch (err) {
      /* the page shows what it already knows */
    }
    if (key !== this._queueKey) return;
    this._q = answer;
    if (this._hass) this._refresh(true);
  }

  _toast(message) {
    const toast = this.shadowRoot.getElementById("toast");
    if (!toast) return;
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

  /* /festtilstand/display shows the display on the whole screen. */
  set route(value) {
    const display = Boolean(value && /^\/display/.test(value.path || ""));
    this._setView(display ? "display" : "page", display);
    this._menu();
  }

  set panel(value) {}

  set hass(hass) {
    super.hass = hass;
    this._menu();
  }

  get hass() {
    return this._hass;
  }

  _frame(inner, display) {
    if (display) return inner;
    return `<div class="page"><header><span id="menu"></span><h1>Festtilstand</h1></header><div class="wrap">${inner}</div></div>`;
  }

  _menu() {
    if (!this._ready) return;
    const holder = this.shadowRoot.getElementById("menu");
    if (!holder) return;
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
    const view = (config && config.view) || "page";
    if (!VIEWS.includes(view)) throw new Error(`view must be one of: ${VIEWS.join(", ")}`);
    this._hide = new Set(hide);
    this._showQr = !config || config.qr !== false;
    if (view !== this._view) {
      this._setView(view);
      return;
    }
    if (this._ready && view === "page") {
      for (const name of SECTIONS) {
        const section = this.shadowRoot.getElementById(name);
        section.hidden = this._hide.has(name) || !section.innerHTML;
      }
    }
    if (this._ready && this._hass) this._refresh(true);
  }

  getCardSize() {
    return this._view === "display" ? 7 : 8;
  }

  getGridOptions() {
    return { columns: "full", min_columns: 6 };
  }

  static getStubConfig() {
    return { hide: [] };
  }

  _frame(inner, display) {
    return display ? `<ha-card>${inner}</ha-card>` : `<ha-card><div class="wrap card">${inner}</div></ha-card>`;
  }
}

if (!customElements.get("festtilstand-panel")) customElements.define("festtilstand-panel", FesttilstandPanel);
if (!customElements.get("festtilstand-card")) {
  customElements.define("festtilstand-card", FesttilstandCard);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "festtilstand-card",
    name: "Festtilstand",
    description: "Party mode: themes, speakers, theme lights and a jukebox. With view: display it is a big now-playing screen.",
  });
}
console.info(`%c FESTTILSTAND %c ${VERSION} `, "background:#c2185b;color:#fff", "background:#333;color:#fff");
