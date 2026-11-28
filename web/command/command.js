"use strict";

/* FloodLink Command: police flood dashboard.
   Left: the calls reaching this desk, classified from what the caller says.
   Right: the situation, distilled from those calls into a few key points.
   Map: every call in Bangkok on a lettered survey grid.
   Data: a simulated snapshot (scenario.json) and, when the FloodLink server runs, its live event stream. */

const $ = (id) => document.getElementById(id);
const params = new URLSearchParams(location.search);
const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;

const SEV_RANK = {critical: 0, high: 1, moderate: 2};
const SEV_LABEL = {critical: "Critical", high: "High", moderate: "Routine"};
const COLS = "ABCDEFGHJKLMNPQRSTUV"; // survey grids skip I and O
// FloodLink has two agencies (incidents.py AGENCY_LABELS): police 191 and the rescue center 199, which also handles fire.
const AGENCY = {police: "Police 191", rescue: "Rescue center 199"};
const AGENCY_SHORT = {police: "Police", rescue: "Rescue center"};
// Live is the default: the page waits for real calls from the naga server. The simulated demo runs only on request (?mode=replay).
// GitHub Pages has no naga server, so there the simulated data is the default and ?mode=live asks for the live screen.
const STATIC_SITE = location.hostname.endsWith("github.io");
const MODE = params.get("mode") === "replay" || params.get("feed") === "replay"
  || (STATIC_SITE && params.get("mode") !== "live") ? "replay" : "live";
const STYLES = {
  light: "https://basemaps.cartocdn.com/gl/positron-gl-style/style.json",
  night: "https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json",
};
const clockFmt = new Intl.DateTimeFormat("en-GB", {hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false, timeZone: "Asia/Bangkok"});
const hm = (t) => clockFmt.format(t).slice(0, 5);

// Verified landmarks only, most specific first. Thai names included for ?lang=th transcripts.
const GAZETTEER = [
  [/soi\s*23|sukhumvit\s*23|สุขุมวิท\s*23/i, "Sukhumvit Soi 23, near Asok", "Watthana", 13.7389, 100.5628],
  [/asok|asoke|อโศก/i, "Asok junction, Sukhumvit Rd", "Watthana", 13.7372, 100.5603],
  [/nana|sukhumvit\s*(soi\s*)?4\b/i, "Nana, Sukhumvit Soi 4", "Khlong Toei", 13.7405, 100.5550],
  [/phrom\s*phong|soi\s*24/i, "Sukhumvit Soi 24, Phrom Phong", "Khlong Toei", 13.7290, 100.5700],
  [/khlong\s*toei|klong\s*toey/i, "Khlong Toei market", "Khlong Toei", 13.7186, 100.5562],
  [/lumphini|rama\s*(4|iv)/i, "Rama 4 Rd near Lumphini", "Pathum Wan", 13.7255, 100.5450],
  [/ratchada|lat\s*phrao|ladprao/i, "Ratchada x Lat Phrao", "Chatuchak", 13.8066, 100.5740],
  [/victory\s*monument/i, "Victory Monument", "Ratchathewi", 13.7649, 100.5383],
  [/din\s*daeng/i, "Din Daeng", "Din Daeng", 13.7700, 100.5560],
  // Rajamangala National Stadium, also as speech-to-text spells it ("Ragamala", "Raja Mangala") and in Thai.
  [/r[ae]?[jgct]c?h?a?\s*-?\s*m[aeo]n?g?k?h?a?la|ราชมังคลา/i, "Rajamangala National Stadium", "Bang Kapi", 13.7554, 100.6222],
  [/ramkhamhaeng/i, "Ramkhamhaeng Rd", "Bang Kapi", 13.7545, 100.6170],
  [/on\s*nut/i, "On Nut", "Suan Luang", 13.7057, 100.6010],
  [/bang\s*na/i, "Bang Na", "Bang Na", 13.6683, 100.6040],
  [/silom/i, "Silom Rd", "Bang Rak", 13.7255, 100.5280],
  [/siam/i, "Siam", "Pathum Wan", 13.7456, 100.5341],
  [/chatuchak|mo\s*chit/i, "Chatuchak", "Chatuchak", 13.8010, 100.5500],
  [/don\s*mueang/i, "Don Mueang", "Don Mueang", 13.9060, 100.5990],
];

const state = {
  t0: Date.now(),
  grid: null,
  calls: [],
  byId: new Map(),
  incidents: {},
  selectedId: null,
  expandedId: null,
  userSelected: false,
  approved: new Map(),
  seenChips: new Map(),
  seenPoints: new Map(),
  fresh: new Map(),
  feed: "replay",
  theme: document.documentElement.dataset.theme || "light",
  mapReady: false,
  flownTo: new Set(),
};

let map;
let popup;
const pins = new Map();
const player = $("player");
let playingId = null;
let rafId = 0;

/* ---------------- helpers ---------------- */
const now = () => Date.now();
const arrived = (c) => c.time <= now();
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (ch) => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[ch]));
const plural = (n, one, many = one + "s") => `${n} ${n === 1 ? one : many}`;
function ago(ms) {
  const s = Math.max(0, Math.round((now() - ms) / 1000));
  if (s < 45) return "now";
  const m = Math.round(s / 60);
  return m < 60 ? `${m} min ago` : `${Math.floor(m / 60)} h ago`;
}
function fmtDur(s) {
  if (!Number.isFinite(s)) return "0:00";
  return `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
}
function css(name) { return getComputedStyle(document.documentElement).getPropertyValue(name).trim(); }
function remPx() { return parseFloat(getComputedStyle(document.documentElement).fontSize); }

/* ---------------- grid ---------------- */
function cellOf(lat, lng) {
  const g = state.grid;
  if (lat == null || lng == null) return null;
  const col = Math.floor((lng - g.west) / ((g.east - g.west) / g.cols));
  const row = Math.floor((g.north - lat) / ((g.north - g.south) / g.rows));
  if (col < 0 || col >= g.cols || row < 0 || row >= g.rows) return null;
  return COLS[col] + (row + 1);
}
function cellBounds(ref) {
  const g = state.grid;
  const col = COLS.indexOf(ref[0]);
  const row = Number(ref.slice(1)) - 1;
  const cw = (g.east - g.west) / g.cols;
  const ch = (g.north - g.south) / g.rows;
  return [[g.west + col * cw, g.north - (row + 1) * ch], [g.west + (col + 1) * cw, g.north - row * ch]];
}

/* ---------------- what the caller said ---------------- */
// A simulated desk call shows the lines said by now (all of them in the snapshot, whose calls are over).
function visibleLines(c) {
  if (c.source === "sim" && c.focus) return (c.transcript || []).filter((l) => (l.reveal ?? c.time + (l.show ?? l.t1) * 1000) <= now());
  return c.transcript || [];
}
function isLive(c) {
  if (c.source === "sim") return c.focus && now() < (c.endsAt ?? c.time + (c.live_for ?? c.duration) * 1000);
  return c.connected === true;
}
const clipReady = (c) => Boolean(c.clip) && !isLive(c);

const LEVELS = [
  [/\b(neck|chest)\b/i, "Chest-high", 4],
  [/\b(waist|hips?)\b/i, "Waist-high", 3],
  [/\bthighs?\b/i, "Thigh-high", 3],
  [/\babove (?:my |her |his |the )?knees?\b/i, "Above the knee", 2.5],
  [/\bknees?\b/i, "Knee-high", 2],
  [/\bshins?\b/i, "Shin-deep", 1.5],
  [/\bankles?\b/i, "Ankle-deep", 1],
];
const RELATIVES = /\b(?:with|and) (?:my )?(mother|mum|mom|father|dad|grandma|grandmother|grandpa|grandfather|husband|wife|son|daughter|baby|child|kids|children|neighbou?r|sister|brother)\b/gi;
const MAX_CHIPS = 4; // fewer, clearer labels: kind, where/who, water, injuries

// Clause-level patterns, so a negation or a doubt only applies to its own clause.
const clausesOf = (text) => String(text || "").split(/(?<=[.!?])\s+|[;:]\s*|,\s*(?=(?:and|but|so|because)\b)|\s+but\s+/i).map((s) => s.trim()).filter(Boolean);
const HURT = /\b(?:hurt|injur\w*|bleed\w*|blood|broken|unconscious|wounded)\b/i;
const UNSURE = /\b(?:don['’]?t know|do not know|didn['’]?t see|not sure|unsure|no idea|can['’]?t tell|cannot tell|not certain|maybe|might|may be|could be|possibly|whether)\b|\bif (?:she|he|they|anyone|anybody|someone|the \w+)(?:['’]s|['’]re| is| are)? (?:hurt|injured|ok|okay|alright|all right)\b/i;
const NEGATED = /\b(?:not|never|no|nobody|no[- ]one|none|nothing|unhurt|uninjured)\b|n['’]t\b|\b(?:nobody|no one)['’]s\b/i;
const THINGS_STUCK = /\b(?:cars?|vehicles?|bus(?:es)?|trucks?|taxis?|motorbikes?|bikes?|vans?|traffic|doors?|gates?|lifts?|elevators?|engines?)\s+(?:is|are|was|were|got|get|keep|['’]s)?\s*(?:still\s+|all\s+)?(?:stuck|stranded)\b/gi;
const TRAP = /\b(?:trapped|stranded|stuck)\b|\b(?:can(?:no|['’])?t|cannot|can not|couldn['’]?t|unable to)\s+(?:get|go|come|climb|walk|swim)\s+out\b|\b(?:can(?:no|['’])?t|cannot|couldn['’]?t)\s+(?:leave|escape|open the doors?)\b/i;
const NOT_TRAPPED = /\b(?:nobody|no[- ]one|not|isn['’]t|aren['’]t|wasn['’]t|weren['’]t)\b[^.]*\b(?:trapped|stuck|stranded)\b|\b(?:nobody|no one)['’]s (?:trapped|stuck)\b|\bcan (?:get|go) out\b/i;
const SELF = /\b(?:i|i['’]m|i am|we|we['’]re|we are|me|us|our)\b/i;
const IN_CAR = /\b(?:in|inside|into|out of)\s+(?:my|her|his|their|our|the|a|an)\s+(?:\w+\s+)?(?:car|taxi|vehicle|van|truck|pickup)\b|\b(?:my|her|his|our|their) (?:car|taxi|vehicle|van|truck) (?:is|has|got|was)\b[^.]*\b(?:stuck|trapped|can['’]?t get out|cannot get out)\b/i;
const IN_BUILDING = /\b(?:in|inside|into|out of)\s+(?:my|our|the|her|his|their|a|an)\s+(?:\w+\s+)?(?:house|home|room|flat|shop|shophouse|building|apartment|condo|bedroom|school|temple)\b|\bupstairs\b|\bground floor\b|\b(?:trapped|stuck) inside\b|\bstill inside\b|\bcoming in the door\b/i;
const STREET = /\b(?:outside|on the (?:street|road|soi|corner)|in the (?:street|road|soi)|whole (?:soi|street|road)|the (?:road|street|soi)|junction|intersection|crossroads|roundabout|from the road|i can see|passing by|walking past|driving past)\b/i;
const RISE = /\b(?:rising|rises|rose|going up|coming up|getting (?:higher|deeper)|coming in|higher now|deeper now)\b/i;
const NOT_RISING = /\b(?:not|isn['’]t|no longer|stopped|has stopped|not really)\b[^.]*\b(?:rising|going up|coming up|getting)\b/i;
const FAST = /\b(?:fast|quick(?:ly)?|rapid(?:ly)?)\b/i;
const ELDERLY = /\b(?:elderly|old (?:wo)?man|old lady|old (?:people|couple)|older (?:wo)?man|aged|senior|grand(?:ma|pa|mother|father|parents?)|granny|my (?:mother|father|mum|dad))\b/i;
const STALLING = /\b(?:cars?|vehicles?|bus(?:es)?|motorbikes?|taxis?|trucks?|engines?)\b[^.]*?\b(?:stall\w*|stuck|broke down|breaking down|died|dying|floating|cut(?:ting)? out)\b/i;
const MATCH_ASKED = /already (?:been )?reported|reported already|same (?:incident|flood|one|place)|calling about the/i;
const YES = /^\s*(?:yes|yeah|yep|yup|correct|right|exactly|that['’]s (?:the one|right|it|correct)|same|it is)\b/i;
const NO = /^\s*(?:no|nope|not that|this is (?:somewhere|something) else|different)\b/i;
const capital = (s) => s.charAt(0).toUpperCase() + s.slice(1);

// What the caller said about injuries: "none", "unknown" (explicit doubt), "injured", or null (not said yet).
// A doubt outranks "none" ("I'm not hurt. I don't know if she's hurt" is unknown); "injured" outranks both.
function injuryOf(lines) {
  const rank = {none: 1, unknown: 2, injured: 3};
  let out = null;
  const set = (v) => { if (!out || rank[v] > rank[out]) out = v; };
  lines.forEach((l, i) => {
    if (l.role !== "caller") return;
    const asked = lines.slice(0, i).reverse().find((x) => x.role !== "caller")?.text || "";
    if (/\b(?:hurt|injur|danger)/i.test(asked) && /^\s*(?:no|nope|nobody|no one|none)[\s.!,]*$/i.test(l.text)) set("none");
    if (/\b(?:hurt|injur)/i.test(asked) && !/trapped|danger/i.test(asked) && /^\s*(?:yes|yeah)[\s.!,]*$/i.test(l.text)) set("injured");
    for (const clause of clausesOf(l.text)) {
      if (!HURT.test(clause)) continue;
      set(UNSURE.test(clause) ? "unknown" : NEGATED.test(clause) ? "none" : "injured");
    }
  });
  return out;
}

// Deterministic, explainable classification of the caller's own words. The server's AI summary, when present, is shown alongside.
function classify(c) {
  const lines = visibleLines(c);
  const callerLines = lines.filter((l) => l.role === "caller");
  const said = callerLines.map((l) => l.text).join(" ");
  const r = {heard: Boolean(said), trapped: false, selfTrapped: false, inCar: false, inside: false, outside: false, witness: false,
    level: null, levelRank: 0, rising: false, fast: false, cannotWalk: false, elderly: false, child: false, who: null,
    injury: null, injured: false, notHurt: false, stalling: false, hazards: [], others: [], shouting: false,
    sameIncident: false, differentIncident: false};
  if (!said) return {...r, severity: "moderate", kind: null, chips: [], allChips: []};
  const clauses = callerLines.flatMap((l) => clausesOf(l.text));

  for (const clause of clauses) {
    const freed = clause.replace(THINGS_STUCK, " "); // "cars are stuck" is not a person trapped
    if (TRAP.test(freed) && !NOT_TRAPPED.test(clause)) {
      r.trapped = true;
      if (SELF.test(freed.replace(/\bmy (?:wife|husband|mother|father|mum|mom|dad|son|daughter|neighbou?r|grand\w+|kids?|children|baby|friend)\b/gi, ""))) r.selfTrapped = true;
    }
    if (RISE.test(clause) && !NOT_RISING.test(clause)) { r.rising = true; if (FAST.test(clause)) r.fast = true; }
  }
  r.inCar = IN_CAR.test(said);
  r.inside = !r.inCar && IN_BUILDING.test(said);
  r.outside = STREET.test(said) && !(r.inside && r.selfTrapped);
  r.witness = r.outside && !r.selfTrapped;
  for (const [rx, label, rank] of LEVELS) if (rx.test(said) && rank > r.levelRank) { r.level = label; r.levelRank = rank; }
  r.cannotWalk = /\b(?:can(?:no|['’])?t walk|cannot walk|unable to walk|wheelchair|bedridden)\b/i.test(said);
  r.elderly = r.cannotWalk || ELDERLY.test(said);
  r.child = /\b(?:child|children|kids?|baby|toddler|son|daughter)\b/i.test(said);
  if (r.elderly) r.who = /\b(?:woman|lady|grandma|grandmother|granny|mother|mum|mom)\b/i.test(said) ? "Elderly woman" : /\b(?:man|grandpa|grandfather|father|dad)\b/i.test(said) ? "Elderly man" : "Elderly person";
  else if (r.child) r.who = "Child";
  r.injury = injuryOf(lines);
  r.injured = r.injury === "injured";
  r.notHurt = r.injury === "none";
  r.stalling = STALLING.test(said);
  if (r.stalling) r.hazards.push("Cars stalling");
  if (/\b(?:cars?|vehicles?) (?:can(?:no|['’])?t|cannot|can not) (?:pass|get through)\b|\broad (?:is )?closed\b|\bimpassable\b/i.test(said)) r.hazards.push("Road impassable to cars");
  if (/\b(?:electric\w*|power line|live wire|wires?)\b/i.test(said)) r.hazards.push("Electrical hazard");
  if (/\b(?:current|swept|pulling)\b/i.test(said)) r.hazards.push("Strong current");
  r.shouting = /\b(?:shouting|calling for help|from the window|waving)\b/i.test(said);
  lines.forEach((l, i) => {
    if (l.role === "caller" || !MATCH_ASKED.test(l.text)) return;
    const answer = lines.slice(i + 1).find((x) => x.role === "caller")?.text || "";
    if (YES.test(answer)) r.sameIncident = true;
    else if (NO.test(answer)) r.differentIncident = true;
  });
  r.others = [...said.matchAll(RELATIVES)].map((m) => m[1].toLowerCase());

  const flood = r.level || r.rising || /\b(?:flood\w*|under ?water)\b/i.test(said);
  r.severity = r.trapped || r.injured || (r.shouting && r.rising) ? "critical" : (r.rising || r.levelRank >= 2 || r.hazards.length) ? "high" : "moderate";
  r.kind = r.trapped ? (r.selfTrapped && /\bwe\b/i.test(said) ? "People trapped" : "Person trapped") : r.injured ? "Injured" : r.shouting ? "People in danger" : flood ? "Flood report" : "Report";

  // In priority order; only the first MAX_CHIPS are shown.
  // A plain flood report reads blue (information); trapped or hurt keep the severity colour.
  const chips = [{label: r.kind, cls: r.kind === "Flood report" && r.severity !== "critical" ? "kind-flood" : `kind-${r.severity}`}];
  let whoShown = false;
  if (r.trapped && r.inCar) { chips.push({label: r.selfTrapped ? "Caller in a car" : `${r.who || "Someone"} in a car`, cls: "warn"}); whoShown = !r.selfTrapped && Boolean(r.who); }
  else if (r.trapped && r.inside) { chips.push({label: r.selfTrapped ? "Calling from inside" : `${r.who || "Someone"} inside a building`, cls: "warn"}); whoShown = !r.selfTrapped && Boolean(r.who); }
  else if (r.witness) chips.push({label: "Witness on the street"});
  if (r.cannotWalk) chips.push({label: "Someone cannot walk", cls: "warn"});
  else if (r.who && !whoShown) chips.push({label: r.who, cls: "warn"});
  const water = [r.level || (r.rising ? "water" : ""), r.rising ? (r.fast ? "rising fast" : "rising") : "", r.stalling ? "cars stalling" : ""].filter(Boolean).join(", ").replace(/^water, /, "water ");
  if (water) chips.push({label: capital(water), cls: "water"});
  if (r.injured && r.kind !== "Injured") chips.push({label: "Injured", cls: "warn"});
  else if (r.injury === "unknown" || (!r.injury && r.trapped)) chips.push({label: "Injuries unknown", cls: "warn"});
  else if (r.notHurt) chips.push({label: "Nobody hurt"});
  for (const h of r.hazards) if (h !== "Cars stalling") chips.push({label: h});
  if (r.shouting) chips.push({label: "People calling for help", cls: "warn"});
  if (r.sameIncident) chips.push({label: "Same incident"});
  return {...r, chips: chips.slice(0, MAX_CHIPS), allChips: chips};
}

/* ---------------- ingest ---------------- */
function addCall(call, announce) {
  call.ref = call.place?.lat != null ? cellOf(call.place.lat, call.place.lng) || "—" : "—";
  const existing = state.byId.get(call.id);
  if (existing) Object.assign(existing, call);
  else { state.calls.push(call); state.byId.set(call.id, call); }
  if (announce) {
    state.fresh.set(call.id, now());
    if (!call.focus) ripple(call);
    else if (!existing && typeof sound !== "undefined") sound.play("ring");
  }
}

function applyUpdate(update, at) {
  const inc = state.incidents[update.incident] ||= {title: update.incident, agencies: []};
  let line = inc.agencies.find((a) => a.agency === update.agency);
  if (!line) inc.agencies.push(line = {agency: update.agency, history: []});
  for (const key of ["status", "name", "eta", "reason", "requested_by", "transcript"]) if (key in update) line[key] = update[key];
  line.history ||= [];
  if (update.status && update.status !== line.history.at(-1)?.status) line.history.push({status: update.status, at: at ?? now()});
}

// Simulated data: scenario.json shown as a still snapshot taken just after its last event. Every call has been taken and
// every agency update applied, so the page opens with everything on the map and nothing plays, moves the camera or rings.
// The scenario's times (seconds from its start) are placed in the past; a responder's estimate still counts down in real time.
function loadSnapshot(scenario) {
  state.grid = scenario.grid;
  state.incidents = structuredClone(scenario.incidents);
  state.onDuty = structuredClone(scenario.on_duty || []);
  state.replayDesk = new Set(scenario.calls.filter((c) => c.focus).map((c) => c.incident));
  const live = scenario.calls.filter((c) => c.live);
  const end = Math.max(...live.map((c) => c.at + (c.live_for ?? c.duration)), ...scenario.updates.map((u) => u.at)) + 5;
  const past = (s) => state.t0 - (end - s) * 1000;
  for (const raw of scenario.calls) addCall({...raw, source: "sim", time: raw.live ? past(raw.at) : state.t0 + raw.at * 60_000});
  for (const update of [...scenario.updates].sort((a, b) => a.at - b.at)) applyUpdate(update, past(update.at));
}

function connectLive() {
  if (MODE !== "live") return;
  if (location.protocol === "file:") { setFeed("offline"); render(); return; }
  let source;
  try { source = new EventSource(params.get("events") || "/api/events?role=dashboard"); } catch { setFeed("offline"); render(); return; }
  let opened = false;
  source.onopen = () => { if (state.feed !== "live") { setFeed("live"); render(); } };
  source.onmessage = (event) => {
    let msg;
    try { msg = JSON.parse(event.data); } catch { return; }
    if (!opened) {
      opened = true;
      // Live calls replace the simulated desk calls and roster; simulated city context stays on the map.
      state.calls = state.calls.filter((c) => !(c.source === "sim" && c.focus));
      state.byId = new Map(state.calls.map((c) => [c.id, c]));
      for (const id of state.replayDesk || []) delete state.incidents[id];
      for (const [id, marker] of pins) { marker.remove(); pins.delete(id); }
      state.selectedId = null;
      state.onDuty = [];
    }
    if (state.feed !== "live") setFeed("live");
    if (msg.type === "snapshot") {
      // Sent on every (re)connect. A restarted server has fewer incidents: drop the ones it no longer has.
      const ids = new Set((msg.incidents || []).map((inc) => inc.id));
      for (const [id, inc] of Object.entries(state.incidents)) if (inc.live && !ids.has(id)) delete state.incidents[id];
      state.calls = state.calls.filter((c) => c.source !== "live" || ids.has(c.incident));
      state.byId = new Map(state.calls.map((c) => [c.id, c]));
      state.onDuty = msg.responders || [];
      (msg.incidents || []).forEach((inc) => ingestIncident(inc, false));
    }
    if (msg.type === "incident") ingestIncident(msg.incident, true);
    if (msg.type === "duty") state.onDuty = msg.responders || [];
    render();
  };
  source.onerror = () => {
    // Once connected, EventSource reconnects by itself. Before that (no server, or a static server answering 404), retry every few seconds.
    if (opened || source.readyState === EventSource.CONNECTING && state.feed === "live") { setFeed("live-lost"); return; }
    source.close();
    if (state.feed !== "offline") { setFeed("offline"); render(); }
    setTimeout(connectLive, 4000);
  };
}

function geocode(text) {
  for (const [rx, label, district, lat, lng] of GAZETTEER) if (rx.test(text || "")) return {label: text || label, district, lat, lng, precision: "landmark"};
  const found = text && looked.get(text.trim().toLowerCase());
  if (found) return {label: text, ...found};
  if (text) lookUp(text);
  return {label: text || "Location not given", district: "", lat: null, lng: null, precision: "unknown"};
}

// A place the landmark list does not know is looked up once in OpenStreetMap (Nominatim), inside the Bangkok map area
// only. The point is marked approximate; a name it cannot find stays off the map, as before.
const looked = new Map();
async function lookUp(text) {
  const key = text.trim().toLowerCase();
  if (looked.has(key) || location.protocol === "file:") return;
  looked.set(key, null);
  const g = state.grid || {west: 100.44, east: 100.80, north: 13.94, south: 13.64};
  const url = `https://nominatim.openstreetmap.org/search?format=json&limit=1&countrycodes=th&bounded=1&viewbox=${g.west},${g.north},${g.east},${g.south}&q=${encodeURIComponent(text)}`;
  try {
    const hit = (await (await fetch(url, {headers: {"Accept-Language": "en"}})).json())[0];
    if (!hit) return;
    const district = (hit.display_name || "").split(",").map((s) => s.trim()).find((s) => /^(?:Khet\s|เขต)/.test(s))?.replace(/^Khet\s|^เขต/, "") || "";
    looked.set(key, {district, lat: +hit.lat, lng: +hit.lon, precision: "approximate"});
  } catch { return; }
  // Put the incident's calls on the map now that the place is known.
  let moved = null;
  for (const c of state.calls) {
    if (c.source !== "live" || c.place?.lat != null || state.incidents[c.incident]?.location !== text) continue;
    Object.assign(c.place, geocode(text));
    c.ref = cellOf(c.place.lat, c.place.lng) || "—";
    moved = c.incident;
  }
  if (moved) { render(); flyToFocus(moved); }
}

// FloodLink incident JSON, as incidents.to_json writes it: reports[{call_id, reported_at, connected, transcript,
// caller_name, summary, injuries}] and assignments[{agency, status, dispatched_at, responder, eta_minutes, reason,
// requested_by, transcript}]. caller_name/summary/injuries per report are newer fields; older servers fall back to the incident's.
function ingestIncident(inc, announce) {
  const place = geocode(inc.location);
  const prev = state.incidents[inc.id];
  const reports = inc.reports || [];
  const lines = (list, callerRole) => (list || []).filter((l) => l.text).map((l) => ({role: l.role === callerRole ? callerRole : l.role === "caller" ? "caller" : "agent", text: maskNumbers(l.text), item_id: l.item_id}));
  state.incidents[inc.id] = {
    live: true, title: inc.location || inc.id, type: inc.type, location: inc.location, summary: inc.summary,
    injuries: inc.injuries, reports: reports.length, updated: Date.parse(inc.updated_at) || now(),
    agencies: (inc.assignments || []).map((a) => {
      const old = prev?.agencies?.find((x) => x.agency === a.agency);
      const dispatched = Date.parse(a.dispatched_at) || null;
      const history = old?.history ? [...old.history] : [];
      if (!old) {
        // Opened late: every dispatch starts ringing (or finds nobody on duty) at dispatched_at; later steps are timed on arrival.
        if (a.status !== "no_unit") history.push({status: "ringing", at: dispatched || now()});
        if (a.status !== "ringing") history.push({status: a.status, at: a.status === "no_unit" ? dispatched || now() : now()});
      } else if (old.status !== a.status) history.push({status: a.status, at: now()});
      return {agency: a.agency, status: a.status, name: a.responder || null, eta: a.eta_minutes ?? null, reason: a.reason || null,
        requested_by: a.requested_by || null, dispatched, transcript: lines(a.transcript, "responder"), history};
    }),
  };
  reports.forEach((report, index) => {
    const id = `${inc.id}·${report.call_id || index + 1}`;
    const known = state.byId.has(id);
    const transcript = lines(report.transcript, "caller");
    addCall({
      id, source: "live", focus: true, incident: inc.id, connected: report.connected !== false,
      time: Date.parse(report.reported_at) || now(),
      caller: {name: report.caller_name || nameFromTranscript(transcript) || `Caller ${index + 1}`, nameTh: "", phone: maskPhone(inc.callback_numbers?.[index])},
      // Same landmark for every report of an incident: the location stays as first reported (incidents.link_report).
      place: {...place},
      summary: report.summary || inc.summary, injuries: report.injuries || (reports.length === 1 ? inc.injuries : null) || null,
      transcript, clip: report.clip_url || null, duration: null, peaks: null,
    }, announce && !known);
    if (announce && !known) { if (!state.userSelected) state.selectedId = id; flyToFocus(inc.id); }
  });
}
// The caller's name from their answer to "Can I have your name…?", when the server has not stored one.
function nameFromTranscript(lines) {
  const i = lines.findIndex((l) => l.role === "agent" && /\bname\b|ชื่อ/i.test(l.text));
  const answer = i >= 0 ? lines.slice(i + 1).find((l) => l.role === "caller")?.text : "";
  const m = (answer || "").replace(/^\s*(?:my name is|my name['’]s|name is|i['’]m|i am|this is|it['’]s)\s+/i, "").match(/^\s*([\p{Lu}][\p{L}'’-]+|\p{Script=Thai}+)/u);
  const name = m?.[1].replace(/(?:ค่ะ|ครับ|คะ)$/u, "");
  return name && !/^(?:yes|no|yeah|sure|okay|ok|hello|hi|um|uh|sorry|please|the|it)$/i.test(name) ? name : null;
}
function maskPhone(phone) {
  const d = String(phone || "").replace(/\D/g, "");
  return d.length > 4 ? `${d.slice(0, 3)}-•••-${d.slice(-4)}` : "not given";
}
// Callback numbers stay masked on this page, also inside transcripts ("081 234 5678" -> "081 ••• 5678").
function maskNumbers(text) {
  return String(text).replace(/(?:\+66[\s-]?|\b0)\d(?:[\s-]?\d){7,8}\b/g, (m) => {
    const d = m.replace(/\D/g, "").replace(/^66/, "0");
    return `${d.slice(0, 3)} ••• ${d.slice(-4)}`;
  });
}
const FEED_LABEL = {live: "Live", "live-lost": "Reconnecting…", connecting: "Connecting…", offline: "Server offline"};
function setFeed(feed) {
  state.feed = feed;
  $("feed-status").dataset.feed = feed === "live-lost" ? "lost" : feed;
  $("feed-label").textContent = FEED_LABEL[feed] || "Simulated";
}

/* ---------------- derived ---------------- */
const focusCalls = () => state.calls.filter((c) => c.focus && arrived(c)).sort((a, b) => b.time - a.time);
const cityCalls = () => state.calls.filter((c) => arrived(c) && c.time >= now() - 3_600_000);
function squares(calls) {
  const by = new Map();
  for (const c of calls) {
    if (c.ref === "—") continue;
    const s = by.get(c.ref) || {ref: c.ref, count: 0, critical: 0, districts: new Set()};
    s.count++;
    if (severityOf(c) === "critical") s.critical++;
    if (c.place?.district) s.districts.add(c.place.district);
    by.set(c.ref, s);
  }
  return [...by.values()].sort((a, b) => b.count - a.count || b.critical - a.critical);
}
function severityOf(c) {
  if (!c.focus) return c.severity;
  const k = classify(c);
  return k.heard ? k.severity : "moderate";
}

/* ---------------- render ---------------- */
function render() {
  renderCalls();
  renderEarlier();
  renderSituation();
  renderStrip();
  renderMap();
}

// One primary label (kind, coloured by severity), then at most three calm facts: people first, then water, then the rest.
// "Same incident" is left out here because the card footer already says the call is linked.
const CHIP_ORDER = (chip) => (chip.cls === "warn" ? 0 : chip.cls === "water" ? 1 : 2);
function chipHTML(c, k) {
  const seen = state.seenChips.get(c.id) || new Set();
  const [primary, ...rest] = k.chips;
  const facts = rest.filter((chip) => !/^same incident$/i.test(chip.label)).sort((a, b) => CHIP_ORDER(a) - CHIP_ORDER(b)).slice(0, 3);
  const html = (primary ? [primary, ...facts] : []).map((chip) => {
    const fresh = !seen.has(chip.label);
    seen.add(chip.label);
    return `<span class="chip ${chip.cls || ""}${fresh ? " is-new" : ""}">${esc(chip.label)}</span>`;
  }).join("");
  state.seenChips.set(c.id, seen);
  return html || '<span class="chip pending">Listening…</span>';
}

function renderCalls() {
  const calls = focusCalls();
  $("calls-empty").hidden = calls.length > 0;
  const list = $("call-list");
  if (!calls.find((c) => c.id === state.selectedId)) state.selectedId = calls[0]?.id || null;
  // The list is rebuilt on every update; remember what had keyboard focus so it survives the rebuild.
  const active = document.activeElement;
  const focusRow = list.contains(active) ? active.closest(".call")?.dataset.id : null;
  const focusPart = !focusRow ? null : active.classList.contains("call") ? ".call" : active.id ? `#${active.id}` : active.classList.contains("mini-play") ? ".mini-play" : null;
  const linesScroll = {id: $("ev-lines")?.dataset.for, top: $("ev-lines")?.scrollTop || 0};
  list.replaceChildren(...calls.map((c) => {
    const k = classify(c);
    const live = isLive(c);
    const lines = visibleLines(c);
    const lastCaller = [...lines].reverse().find((l) => l.role === "caller");
    const linked = state.calls.filter((x) => x.focus && x.incident === c.incident && arrived(x)).length;
    const li = document.createElement("li");
    li.className = "call";
    li.dataset.id = c.id;
    li.dataset.sev = k.heard ? k.severity : "moderate";
    li.tabIndex = 0;
    li.setAttribute("aria-current", String(c.id === state.selectedId));
    li.setAttribute("aria-expanded", String(c.id === state.expandedId));
    if (now() - (state.fresh.get(c.id) || 0) < 900) li.classList.add("is-new");
    const elapsed = Math.max(0, (now() - c.time) / 1000);
    const playing = playingId === c.id && !player.paused;
    // The card shows the agent's summary of the call (report_incident), not the transcript; the transcript opens on tap.
    const summary = callSummary(c, lines);
    li.innerHTML = `
      <div class="call-top">
        <span class="ref-badge">${esc(c.ref)}</span>
        <div class="call-who"><div class="call-name">${esc(c.caller.name)}</div>${c.caller.nameTh ? `<div class="call-name-th" lang="th">${esc(c.caller.nameTh)}</div>` : ""}</div>
        ${live ? `<span class="live-badge" data-live-since="${c.time}">${fmtDur(elapsed)}</span>` : `<span class="call-when" data-ago="${c.time}">${ago(c.time)}</span>`}
      </div>
      <div class="chips">${chipHTML(c, k)}</div>
      ${summary ? `<p class="summary">${esc(summary)}</p>` : `<p class="summary pending">${live ? "Listening. The agent summarises the call when it files the report." : "No summary for this call."}</p>`}
      <div class="call-foot">
        <span class="call-place">${linked > 1 ? `<b>Same incident</b> · ${linked} calls` : esc((c.place?.label || "Location not given").replace(/^House on /, ""))}</span>
        <span class="call-actions"><button type="button" class="transcript-btn" aria-expanded="${c.id === state.expandedId}">${c.id === state.expandedId ? "Hide transcript" : "Transcript"}</button>
        ${clipReady(c) ? `<button type="button" class="mini-play" aria-pressed="${playing}" aria-label="${playing ? "Pause" : "Play"} call from ${esc(c.caller.name)}"><svg><use href="#i-${playing ? "pause" : "play"}"/></svg>${fmtDur(c.duration)}</button>` : ""}</span>
      </div>
      ${c.id === state.expandedId ? detailHTML(c) : ""}`;
    return li;
  }));
  if ($("ev-lines") && $("ev-lines").dataset.for === linesScroll.id) $("ev-lines").scrollTop = linesScroll.top;
  if (focusRow && focusPart) {
    const row = list.querySelector(`.call[data-id="${CSS.escape(focusRow)}"]`);
    (focusPart === ".call" ? row : row?.querySelector(focusPart))?.focus({preventScroll: true});
  }
  for (const c of calls) if (clipReady(c)) prefetchClip(c);
  fitSummaries(list);
  drawWave();
  syncAudioUI();
}

// The agent's summary always fits its two lines: a slightly smaller size first, then whole clauses dropped from the end,
// so the card never shows a cut-off sentence. The full summary stays in the transcript view and the tooltip.
function fitSummaries(list) {
  for (const el of list.querySelectorAll(".summary:not(.pending)")) {
    const full = el.textContent;
    const over = () => el.scrollHeight > el.clientHeight + 1;
    if (!over()) continue;
    el.title = full;
    el.classList.add("tight");
    if (!over()) continue;
    const parts = full.split(/(?<=[.;])\s+/);
    while (parts.length > 1 && over()) {
      parts.pop();
      el.textContent = parts.join(" ").replace(/;$/, ".");
    }
    if (over()) {
      // One long clause: keep whole words up to the last comma or word that fits.
      const words = el.textContent.split(" ");
      while (words.length > 4 && over()) {
        words.pop();
        el.textContent = words.join(" ").replace(/[,;:]$/, "") + "…";
      }
    }
  }
}

// The agent's one-line summary for this caller. Live: the server's per-report summary from report_incident.
// Replay: shown from the moment the agent files the report in the scripted call (the alert or the link), as on the server.
function callSummary(c, lines) {
  if (c.source !== "sim") return c.summary || null;
  const filed = lines.some((l) => l.role === "agent" && /being alerted|already on the way|already being arranged|details were (?:added|passed)/i.test(l.text));
  return filed || !isLive(c) ? c.summary : null;
}

function detailHTML(c) {
  const lines = visibleLines(c);
  const wave = clipReady(c) && c.peaks
    ? `<div class="wave-row"><button type="button" class="play" id="ev-play" aria-label="Play call"><svg><use href="#i-play"/></svg></button><canvas class="wave" id="ev-wave" role="img" aria-label="Call recording. Click to seek."></canvas><span class="clip-time" id="ev-time">0:00 / ${fmtDur(c.duration)}</span></div>`
    : "";
  const rows = lines.map((l) => `<button type="button" class="line ${l.role}" ${clipReady(c) && l.t0 != null ? `data-t0="${l.t0}" data-t1="${l.t1}"` : "disabled"}><span class="who">${l.role === "caller" ? "Caller" : "Agent"}</span><span>${esc(l.text)}</span></button>`).join("");
  const note = c.caller.phone ? `callback ${esc(c.caller.phone)}` : "";
  return `<div class="call-detail">${wave}<div class="lines" id="ev-lines" data-for="${esc(c.id)}">${rows || '<p class="fine">The transcript appears as the caller speaks.</p>'}</div>
    ${note ? `<p class="fine detail-note">${note.charAt(0).toUpperCase() + note.slice(1)}</p>` : ""}</div>`;
}

function renderEarlier() {
  const calls = state.calls.filter((c) => !c.focus && arrived(c)).sort((a, b) => b.time - a.time);
  $("earlier-count").textContent = calls.length;
  $("earlier-list").replaceChildren(...calls.map((c) => {
    const li = document.createElement("li");
    li.innerHTML = `<button type="button" class="earlier-item" data-goto="${c.id}" data-sev="${c.severity}"><span class="ref">${esc(c.ref)}</span><span>${esc(c.summary)}</span></button>`;
    return li;
  }));
}

/* ----- situation: distilled from the desk's calls ----- */
function incidentFacts(id) {
  const calls = state.calls.filter((c) => c.focus && c.incident === id && arrived(c)).sort((a, b) => a.time - b.time);
  const ks = calls.map((c) => ({c, k: classify(c)})).filter((x) => x.k.heard);
  const any = (key) => ks.some((x) => x.k[key]);
  const best = ks.reduce((m, x) => (x.k.levelRank > (m?.k.levelRank || 0) ? x : m), null);
  const insideCaller = ks.find((x) => x.k.trapped && x.k.inside);
  const others = new Set(ks.flatMap((x) => x.k.others));
  const peopleCount = insideCaller ? 1 + others.size : null;
  const severity = ks.reduce((s, x) => (SEV_RANK[x.k.severity] < SEV_RANK[s] ? x.k.severity : s), "moderate");
  // A few facts read straight from the callers' words. Unknown stays unknown: "I don't know if she's hurt" is not "injured",
  // and "nobody's hurt" from a caller who did not report the trapped person does not clear the trapped person.
  const said = (x) => visibleLines(x.c).filter((l) => l.role === "caller").map((l) => l.text).join(" ");
  const trappedKs = ks.filter((x) => x.k.trapped);
  const trappedSaid = trappedKs.map(said).join(" ");
  const saysUnknown = (x) => x.k.injuryUnknown || /\b(?:don(?:'|’)?t|do not|not sure|no idea)\b[^.?!]*\b(?:hurt|injur\w*)/i.test(said(x));
  const saysNotHurt = (x) => x.k.notHurt || /\b(?:not hurt|(?:nobody|no one|no-one)(?:'s|’s| is| was)? (?:hurt|injured)|no injur)/i.test(said(x));
  const injuryUnknown = ks.some(saysUnknown);
  const injured = ks.some((x) => x.k.injured && !saysNotHurt(x) && !saysUnknown(x));
  const notHurt = !injured && !injuryUnknown && (trappedKs.length ? trappedKs.some(saysNotHurt) : ks.some(saysNotHurt));
  const inCar = /\b(?:car|vehicle|taxi|van)\b/i.test(trappedSaid);
  const gender = /\b(?:woman|lady|grandma|grandmother|mother|mum|mom|she)\b/i.test(trappedSaid) ? "woman" : /\b(?:old man|grandpa|grandfather|father|dad|he)\b/i.test(trappedSaid) ? "man" : "";
  // Critical only for a reason the panel can name: someone trapped, injured, or calling for help as water rises.
  const critical = any("trapped") || injured || (any("shouting") && any("rising"));
  return {
    calls, ks, severity: severity === "critical" && !critical ? "high" : severity, injuryUnknown, inCar, gender,
    trapped: any("trapped"), shouting: any("shouting"), injured, notHurt,
    cannotWalk: any("cannotWalk"), elderly: any("elderly"), child: any("child"),
    level: best?.k.level || null, rising: any("rising"), fast: any("fast"),
    waterInside: ks.some((x) => x.k.inside && (x.k.level || x.k.rising)), waterStreet: ks.some((x) => x.k.outside && (x.k.level || x.k.rising)),
    nInside: ks.filter((x) => x.k.inside && !x.k.outside).length, nStreet: ks.filter((x) => x.k.outside).length,
    hazards: [...new Set(ks.flatMap((x) => x.k.hazards))], peopleCount,
    linkedConfirmed: any("sameIncident"),
  };
}

// Who is in danger, in plain words: "Elderly woman", "2 people", "Person".
function trappedWho(f) {
  if (f.peopleCount > 1) return plural(f.peopleCount, "person", "people");
  if (f.elderly) return f.gender ? `Elderly ${f.gender}` : "Elderly person";
  if (f.child) return "Child";
  return f.gender === "woman" ? "Woman" : f.gender === "man" ? "Man" : "Person";
}
const trappedWhere = (f) => (f.inCar ? " in a car" : f.nInside || f.waterInside ? " in a house" : " by floodwater");

function headline(f) {
  if (f.trapped) return `${trappedWho(f)} trapped${trappedWhere(f)}`;
  if (f.injured) return "Injured person in floodwater";
  if (f.shouting) return "Flooding, people may be in danger";
  if (f.level || f.rising) return "Street flooding";
  return "Call in progress";
}

const injuryText = (f) => (f.injured ? "Someone is injured" : f.notHurt ? "Nobody reported hurt" : "Injuries unknown");

// At most three short points: people, water, callers. Hazards ride along as the water point's detail.
function keyPoints(f) {
  const kp = [];
  if (f.trapped || f.shouting || f.injured || f.notHurt || f.injuryUnknown) {
    const detail = [f.cannotWalk ? "One cannot walk" : "", f.child && f.peopleCount > 1 ? "A child is there" : "", f.shouting ? "A neighbour sees them calling for help" : ""].filter(Boolean).join(". ");
    kp.push({cls: f.injured || f.injuryUnknown ? "people" : "", b: injuryText(f), s: detail});
  }
  if (f.level || f.rising) {
    const where = [f.waterInside ? "inside the house" : "", f.waterStreet ? "on the street" : ""].filter(Boolean).join(" and ");
    kp.push({cls: "water", b: [f.level || "Water", f.rising ? (f.fast ? "and rising fast" : "and rising") : ""].filter(Boolean).join(" "), s: f.hazards.join(" · ") || (where ? `Reported ${where}` : "")});
  } else if (f.hazards.length) {
    kp.push({cls: "hazard", b: f.hazards[0], s: f.hazards.slice(1).join(" · ")});
  }
  if (f.calls.length) {
    const names = f.calls.map((c) => c.caller?.name?.split(" ")[0]).filter(Boolean);
    const list = names.length > 1 ? `${names.slice(0, -1).join(", ")} and ${names.at(-1)}` : names[0] || "";
    kp.push({cls: "callers", b: f.calls.length > 1 ? `${f.calls.length} callers, same incident` : "1 caller so far", s: list});
  }
  return kp.slice(0, 3);
}

function responseSteps(id, f) {
  const inc = state.incidents[id] || {agencies: []};
  const police = inc.agencies.find((a) => a.agency === "police");
  const escalation = inc.agencies.find((a) => a.requested_by);
  const at = (line, ...statuses) => line?.history?.find((h) => statuses.includes(h.status))?.at;
  const first = (line) => line?.history?.[0]?.at;
  const eta = (line) => (line.eta != null ? `about ${line.eta} min (their estimate)` : "no arrival time given");
  const done = [], pending = [];
  // Police: the first agency for a flood.
  if (!police) pending.push({state: "todo", b: "Police alerted", s: ""});
  else if (police.status === "no_unit") done.push({state: "bad", b: "No police officer on duty", s: "Nobody was rung", t: first(police)});
  else {
    done.push({state: "done", b: "Police alerted", s: police.status === "ringing" ? "Phone ringing" : "", t: at(police, "ringing") || first(police)});
    if (police.status === "unanswered") done.push({state: "bad", b: "Police did not answer", s: "Not re-dispatched automatically", t: at(police, "unanswered")});
    else if (police.status === "declined") done.push({state: "bad", b: "Police declined", s: police.reason || "No reason given", t: at(police, "declined")});
    else if (["in_briefing", "accepted", "handed_over"].includes(police.status)) done.push({state: "done", b: "Officer briefed", s: police.name || "", t: at(police, "in_briefing") || at(police, "accepted") || at(police, "handed_over")});
    else pending.push({state: "todo", b: "Officer briefed", s: ""});
    if (police.status === "accepted") done.push({state: "done", b: "Police on the way", s: [police.name, eta(police)].filter(Boolean).join(" · "), t: at(police, "accepted")});
    // The officer passed the incident to the rescue center instead of attending (status handed_over on main).
    if (police.status === "handed_over") done.push({state: "done", b: "Handed over to the Rescue center", s: police.name || "", t: at(police, "handed_over")});
  }
  // A second agency, rung only because a responder asked for it.
  if (escalation) {
    const name = agencyName(escalation.agency);
    const by = escalation.requested_by;
    done.push({state: "done", b: `${name} requested`, s: `By ${by.name || "the officer"}${by.reason ? `: “${by.reason}”` : ""}`, t: at(escalation, "ringing") || first(escalation)});
    if (escalation.status === "declined") done.push({state: "bad", b: `${name} declined`, s: escalation.reason || "No reason given", t: at(escalation, "declined")});
    else if (escalation.status === "unanswered") done.push({state: "bad", b: `${name} did not answer`, s: "Not re-dispatched automatically", t: at(escalation, "unanswered")});
    else if (escalation.status === "no_unit") done.push({state: "bad", b: `Nobody on duty at the ${name.toLowerCase()}`, s: "Nobody was rung", t: at(escalation, "no_unit")});
    else if (escalation.status === "accepted") {
      const acceptedAt = at(escalation, "accepted");
      const due = acceptedAt && escalation.eta != null ? acceptedAt + escalation.eta * 60_000 : null;
      done.push({state: "done", b: `${name} on the way`, s: [escalation.name, eta(escalation)].filter(Boolean).join(" · "), t: acceptedAt, key: true, due});
    }
    else pending.push({state: "now", b: escalation.status === "in_briefing" ? `${name} being briefed` : `${name} answering`, s: escalation.status === "in_briefing" ? escalation.name || "" : "Phone ringing"});
  } else if (police && !["no_unit", "unanswered", "declined"].includes(police.status)) {
    pending.push({state: "todo", b: "Rescue center", s: "Rung only if the officer asks for it", optional: true});
  }
  // Finished steps in the order they happened, then what is still open.
  done.sort((a, b) => (a.t ?? Infinity) - (b.t ?? Infinity));
  if (!pending.some((s) => s.state === "now")) {
    const next = pending.find((s) => !s.optional);
    if (next) next.state = "now";
  }
  return [...done, ...pending];
}
function agencyName(agency) {
  return {police: "Police", rescue: "Rescue center", fire: "Rescue center", ambulance: "Ambulance"}[agency] || agency;
}

function unknowns(f) {
  const u = [];
  if (f.trapped && !f.peopleCount && !f.elderly && !f.child) u.push("How many people");
  if (f.shouting && !f.trapped) u.push("How many people inside");
  u.push(f.nInside || f.waterInside ? "Exact house number" : "Exact position");
  if (!f.level) u.push("Water depth");
  return u;
}

function publicMessage(f, place) {
  if (!f.level && !f.rising) return null;
  const where = (place?.label || "the area").replace(/^House on /, "");
  const depth = f.level ? ` ${f.level.toLowerCase()}` : "";
  return `Avoid ${where}: the road is flooded${depth}${f.rising ? " and rising" : ""}. If you are trapped, move to higher ground and call 191.`;
}

function renderSituation() {
  const body = $("situation-body");
  const calls = focusCalls();
  if (!calls.length) { body.innerHTML = idleHTML(); return; }
  // The panel is rebuilt on every update; keep keyboard focus on the public-message controls if it was there.
  const a = body.contains(document.activeElement) ? document.activeElement : null;
  const refocus = a?.matches("[data-approve]") ? "[data-approve]" : a?.matches("summary") ? "details.public summary" : null;
  const ids = [...new Set(calls.map((c) => c.incident))];
  const ranked = ids.map((id) => ({id, f: incidentFacts(id)})).sort((a, b) => SEV_RANK[a.f.severity] - SEV_RANK[b.f.severity]);
  const {id, f} = ranked[0];
  const place = f.calls[0]?.place;
  const street = f.calls.find((c) => /street|soi/i.test(c.place?.label || "") && !/^House/.test(c.place.label))?.place || place;
  const kp = keyPoints(f);
  const steps = responseSteps(id, f);
  const msg = publicMessage(f, street);
  const approved = state.approved.get(id);
  const seen = state.seenPoints.get(id) || new Set();
  const kpHTML = kp.map((p) => {
    const fresh = !seen.has(p.b);
    seen.add(p.b);
    return `<div class="kp ${p.cls}${fresh ? " is-new" : ""}"><b>${esc(p.b)}</b>${p.s ? `<span>${esc(p.s)}</span>` : ""}</div>`;
  }).join("");
  state.seenPoints.set(id, seen);
  const sevWord = f.ks.length ? SEV_LABEL[f.severity] : "New call";
  const accepted = steps.some((s) => / on the way$/.test(s.b));
  const unknown = f.ks.length ? unknowns(f) : [];
  body.innerHTML = `
    <div class="sit-head">
      <p class="sit-meta"><span class="sev ${f.ks.length ? f.severity : ""}">${esc(sevWord)}</span><span>Square ${esc(f.calls[0]?.ref || "—")}</span><span>Since ${hm(f.calls[0].time)}</span></p>
      <p class="sit-title">${esc(headline(f))}</p>
      <p class="sit-where">${esc((street?.label || "Location not given").replace(/^House on /, ""))}${street?.district ? ` · ${esc(street.district)}` : ""}</p>
    </div>
    <div class="keypoints">${kpHTML || '<p class="fine">Key points appear as callers describe the situation.</p>'}</div>
    <section class="sit-section"><h3>Response</h3><div class="steps">${steps.map(stepHTML).join("")}</div>
      ${accepted ? '<p class="fine">Accepted is not arrived.</p>' : ""}</section>
    ${unknown.length ? `<p class="unknowns"><span>Not known yet:</span> ${esc(unknown.join(" · "))}</p>` : ""}
    ${msg ? `<details class="public" ${publicOpen ? "open" : ""}><summary><span>Public message</span><span class="public-state${approved ? " is-approved" : ""}">${approved ? `<svg><use href="#i-check"/></svg>Approved ${hm(approved)}` : "Draft"}</span></summary>
      <p class="public-text">${esc(msg)}</p>
      <div class="public-foot"><span class="fine">${approved ? "Not broadcast in this demo." : "Needs officer approval."}</span>
      <button type="button" class="btn" data-approve="${esc(id)}" aria-pressed="${Boolean(approved)}">${approved ? "Undo approval" : "Approve"}</button></div></details>` : ""}
    ${ranked.length > 1 ? `<section class="sit-section"><h3>Also on this desk</h3>${ranked.slice(1).map((x) => `<p class="fine"><b>${esc(headline(x.f))}</b> · ${esc(x.f.calls[0]?.place?.label || "")}</p>`).join("")}</section>` : ""}
    <p class="ai-foot">AI summary. Check it against the calls.</p>`;
  if (refocus) body.querySelector(refocus)?.focus({preventScroll: true});
}
let publicOpen = false;

// Time left on the responder's own estimate. At zero it says so, and never claims the unit arrived.
function countdown(due) {
  const left = due - now();
  if (left <= 0) return "Estimate reached · arrival not confirmed";
  return `${Math.floor(left / 60000)}:${String(Math.floor((left % 60000) / 1000)).padStart(2, "0")} left on their estimate`;
}

function stepHTML(s) {
  return `<div class="step ${s.state}${s.key ? " key" : ""}"><span class="step-dot" aria-hidden="true">${s.state === "done" ? '<svg><use href="#i-check"/></svg>' : ""}</span>
    <div class="step-text"><b>${esc(s.b)}</b>${s.s ? `<span>${esc(s.s)}</span>` : ""}${s.due ? `<span class="countdown" data-due="${s.due}">${countdown(s.due)}</span>` : ""}</div>${s.t ? `<time>${hm(s.t)}</time>` : "<span></span>"}</div>`;
}

function offlineHTML() {
  const connecting = state.feed === "connecting";
  return `<div class="sit-head"><p class="sit-meta"><span class="sev">${connecting ? "Connecting" : "Offline"}</span></p>
    <p class="sit-title">${connecting ? "Connecting to the naga server" : "Waiting for the naga server"}</p>
    <p class="sit-where">Live calls appear here once the server is running.</p></div>
    <section class="sit-section"><h3>To go live</h3><div class="keypoints">
      <div class="kp"><b>Start the server</b><span>uv run python -m codex_hack</span></div>
      <div class="kp"><b>Open this page from it</b><span>http://localhost:8000/web/command/</span></div>
    </div></section>
    <p class="idle-line">This page retries on its own. To show the full app without calls, choose <b>Simulated data</b> at the top.</p>`;
}

function idleHTML() {
  if (MODE === "live" && (state.feed === "offline" || state.feed === "connecting")) return offlineHTML();
  const calls = cityCalls();
  const top = squares(calls)[0];
  const duty = Array.isArray(state.onDuty) ? state.onDuty : null;
  return `<div class="sit-head"><p class="sit-meta"><span class="sev">Quiet</span></p>
    <p class="sit-title">No calls on this desk</p><p class="sit-where">When a call comes in, its summary appears here.</p></div>
    ${duty ? `<section class="sit-section"><h3>On duty</h3><div class="keypoints duty">${duty.length ? duty.map((d) => `<div class="kp"><b>${esc(d.name)}</b><span>${esc(agencyName(d.agency))}</span></div>`).join("") : '<div class="kp"><b>Nobody on duty yet</b></div>'}</div></section>` : ""}
    ${duty ? "" : `<p class="idle-line">Bangkok, last 60 min: <b>${calls.length}</b> calls${top ? `, most in square <b>${esc(top.ref)}</b>` : ""}.</p>`}`;
}

/* ----- bottom strip ----- */
function renderStrip() {
  const calls = cityCalls();
  $("city-calls").textContent = calls.length;
  $("city-critical").textContent = calls.filter((c) => severityOf(c) === "critical").length;
  const bins = Array.from({length: 30}, () => ({critical: 0, high: 0, moderate: 0, total: 0}));
  for (const c of calls) {
    const i = 29 - Math.floor((now() - c.time) / 120_000);
    if (i < 0 || i > 29) continue;
    bins[i][severityOf(c)]++;
    bins[i].total++;
  }
  const max = Math.max(2, ...bins.map((b) => b.total));
  $("histogram").replaceChildren(...bins.map((b) => {
    const el = document.createElement("div");
    el.className = "bin";
    for (const sev of ["moderate", "high", "critical"]) if (b[sev]) {
      const seg = document.createElement("i");
      seg.className = `b-${sev}`;
      seg.style.height = `${(b[sev] / max) * 100}%`;
      el.append(seg);
    }
    return el;
  }));
  $("histogram").setAttribute("aria-label", `Calls per two minutes, last hour: ${calls.length} in total`);
  const focusRefs = new Set(focusCalls().map((c) => c.ref));
  const top = squares(calls).slice(0, 3);
  // Rebuild the chips only when they change, so a click is never lost to a re-render.
  const key = top.map((s) => `${s.ref}:${s.count}:${focusRefs.has(s.ref)}`).join(",");
  if ($("rank-list").dataset.key === key) return;
  $("rank-list").dataset.key = key;
  $("rank-list").replaceChildren(...top.map((s) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = `rank-chip${focusRefs.has(s.ref) ? " is-focus" : ""}`;
    b.dataset.ref = s.ref;
    b.title = `Square ${s.ref}: ${[...s.districts].join(", ")}`;
    b.setAttribute("aria-label", `Square ${s.ref}, ${plural(s.count, "call")}. Show on map`);
    b.innerHTML = `${s.ref}<small>${s.count}</small>`;
    return b;
  }));
}

/* ---------------- audio ---------------- */
// Clips are fetched once into blob URLs as soon as they are ready. A blob is always seekable, even from a static
// server that ignores HTTP Range requests (python -m http.server does), and it is ready before the officer clicks,
// so play() still runs inside the click.
const clipBlobs = new Map();
function prefetchClip(c) {
  if (!c?.clip || clipBlobs.has(c.clip)) return;
  clipBlobs.set(c.clip, null);
  fetch(c.clip).then((r) => (r.ok ? r.blob() : Promise.reject(r.status)))
    .then((b) => clipBlobs.set(c.clip, URL.createObjectURL(b)))
    .catch(() => clipBlobs.delete(c.clip));
}
const clipSrc = (c) => clipBlobs.get(c.clip) || c.clip;
function playCall(id) {
  const c = state.byId.get(id);
  if (!c || !clipReady(c)) return;
  if (playingId === id && !player.paused) { player.pause(); return; }
  if (playingId !== id) { player.src = clipSrc(c); playingId = id; }
  player.play().catch(() => {});
}
function seekTo(id, t) {
  const c = state.byId.get(id);
  if (!c || !clipReady(c)) return;
  const src = clipSrc(c);
  if (playingId !== id || (src.startsWith("blob:") && player.src !== src)) { player.src = src; playingId = id; }
  if (player.readyState >= 1) { player.currentTime = t; player.play().catch(() => {}); return; }
  // preload="none": metadata only arrives once playback starts, so start it and seek as soon as the duration is known.
  player.addEventListener("loadedmetadata", () => { player.currentTime = t; }, {once: true});
  player.play().catch(() => {});
}
function syncAudioUI() {
  const c = state.byId.get(state.expandedId);
  const mine = c && playingId === c.id;
  const on = mine && !player.paused;
  const btn = $("ev-play");
  if (btn && btn.dataset.on !== String(on)) {
    btn.dataset.on = String(on);
    btn.innerHTML = `<svg><use href="#i-${on ? "pause" : "play"}"/></svg>`;
    btn.setAttribute("aria-label", on ? "Pause call" : "Play call");
  }
  if ($("ev-time") && c) $("ev-time").textContent = `${fmtDur(mine ? player.currentTime : 0)} / ${fmtDur(c.duration)}`;
  const t = mine ? player.currentTime : -1;
  for (const line of document.querySelectorAll("#ev-lines .line[data-t0]")) {
    const active = t >= +line.dataset.t0 && t < +line.dataset.t1 + .3;
    if (active && on && !line.classList.contains("is-active")) {
      // Keep the spoken line in view inside the transcript box without scrolling the page.
      const box = $("ev-lines");
      if (line.offsetTop < box.scrollTop || line.offsetTop + line.offsetHeight > box.scrollTop + box.clientHeight) box.scrollTop = line.offsetTop - box.clientHeight / 3;
    }
    line.classList.toggle("is-active", active);
  }
  // Mini play buttons live on call cards and in map popups (data-play); both show the same play/pause state.
  for (const b of document.querySelectorAll(".mini-play")) {
    const id = b.dataset.play || b.closest(".call")?.dataset.id;
    const playingThis = id != null && id === playingId && !player.paused;
    b.setAttribute("aria-pressed", String(playingThis));
    b.querySelector("use").setAttribute("href", `#i-${playingThis ? "pause" : "play"}`);
  }
  drawWave();
}
function tick() { syncAudioUI(); if (!player.paused) rafId = requestAnimationFrame(tick); }
player.addEventListener("play", () => { cancelAnimationFrame(rafId); tick(); });
player.addEventListener("pause", syncAudioUI);
player.addEventListener("ended", syncAudioUI);
function drawWave() {
  const canvas = $("ev-wave");
  const c = state.byId.get(state.expandedId);
  if (!canvas || !c?.peaks) return;
  const dpr = devicePixelRatio || 1;
  const w = canvas.clientWidth, h = canvas.clientHeight;
  if (!w) return;
  if (canvas.width !== Math.round(w * dpr)) { canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr); }
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, w, h);
  const progress = playingId === c.id ? player.currentTime / (c.duration || 1) : 0;
  const n = c.peaks.length, step = w / n;
  const lines = c.transcript || [];
  const played = css("--primary"), callerInk = css("--text-2"), agentInk = css("--line-strong");
  c.peaks.forEach((p, i) => {
    const t = (i / n) * c.duration;
    const caller = lines.some((l) => l.role === "caller" && t >= l.t0 && t < l.t1);
    const bh = Math.max(2, p * (h - 4));
    ctx.fillStyle = i / n < progress ? played : caller ? callerInk : agentInk;
    ctx.fillRect(i * step + 1, (h - bh) / 2, Math.max(1, step - 2), bh);
  });
}

/* ---------------- map ---------------- */
function mapPadding() {
  if (innerWidth <= 900) return {top: 30, bottom: 30, left: 30, right: 30};
  const r = remPx();
  const gap = parseFloat(css("--gap")) * r;
  const width = (name) => parseFloat(css(name)) * r;
  const strip = document.querySelector(".strip").getBoundingClientRect().height || 4.6 * r;
  return {top: gap * 2.5, bottom: strip + gap * 2, left: width("--calls-w") + gap * 2.5, right: width("--sit-w") + gap * 2.5 + 2.6 * r};
}

function tintBasemap() {
  const set = (id, prop, value) => { try { map.setPaintProperty(id, prop, value); } catch { /* absent */ } };
  const light = state.theme === "light";
  for (const {id, type} of map.getStyle().layers) {
    if (type === "background") set(id, "background-color", light ? "#eef1f5" : "#122326");
    else if (id === "water") set(id, "fill-color", light ? "#bcd6f1" : "#0d3540");
    else if (id === "water_shadow") set(id, "fill-opacity", 0);
    else if (/park|landcover/.test(id) && type === "fill") set(id, "fill-color", light ? "#dce9d5" : "#15292c");
    else if (/landuse/.test(id) && type === "fill") set(id, "fill-color", light ? "#e8ecf1" : "#15292c");
    else if (/building/.test(id)) set(id, "fill-color", light ? "#e1e6ed" : "#172d31");
    else if (id === "waterway") set(id, "line-color", light ? "#a9c9ec" : "#1c5563");
    else if (/boundary/.test(id)) set(id, "line-color", light ? "#b5bfcd" : "#3a5055");
    else if (!light && /(road|bridge|tunnel)_.*case/.test(id)) set(id, "line-color", "#0f1d20");
    else if (!light && /(road|bridge|tunnel)_(mot|trunk|pri)/.test(id)) set(id, "line-color", "#4b5f62");
    else if (!light && /(road|bridge|tunnel)_/.test(id) && type === "line") set(id, "line-color", "#253233");
    else if (type === "symbol") {
      // English road and place names first (Sukhumvit Road, Asok Montri Road): the room reads English; Thai is the fallback.
      if (/^(roadname|poi|place|water)/.test(id)) try { map.setLayoutProperty(id, "text-field", ["coalesce", ["get", "name:en"], ["get", "name"]]); } catch { /* absent */ }
      set(id, "text-color", light ? (/place_(city|town|capital|suburbs)/.test(id) ? "#38445c" : /water/.test(id) ? "#4a7fb8" : "#6a7487") : (/water/.test(id) ? "#5f9fae" : "#a39f90"));
      set(id, "text-halo-color", light ? "#ffffff" : "#0e1b1e");
    }
  }
}

function gridGeoJSON() {
  const g = state.grid;
  const counts = new Map(squares(cityCalls()).map((s) => [s.ref, s]));
  const focusRefs = new Set(focusCalls().map((c) => c.ref));
  const features = [];
  for (let row = 0; row < g.rows; row++) for (let col = 0; col < g.cols; col++) {
    const ref = COLS[col] + (row + 1);
    const [[w, s], [e, n]] = cellBounds(ref);
    const sq = counts.get(ref);
    features.push({type: "Feature", properties: {ref, count: sq?.count || 0, critical: sq?.critical || 0, focus: focusRefs.has(ref)},
      geometry: {type: "Polygon", coordinates: [[[w, s], [e, s], [e, n], [w, n], [w, s]]]}});
  }
  return {type: "FeatureCollection", features};
}
// Square counts sit in each square's top-left corner, like a sheet annotation, so they never read as a label for a nearby point.
function countsGeoJSON() {
  const g = state.grid;
  const cw = (g.east - g.west) / g.cols, ch = (g.north - g.south) / g.rows;
  return {type: "FeatureCollection", features: squares(cityCalls()).filter((s) => s.count > 1).map((s) => {
    const [[w], [, n]] = cellBounds(s.ref);
    return {type: "Feature", properties: {count: s.count, critical: s.critical}, geometry: {type: "Point", coordinates: [w + cw * 0.05, n - ch * 0.05]}};
  })};
}
function callsGeoJSON() {
  const seen = new Map();
  const features = [];
  for (const c of cityCalls()) {
    if (c.focus || c.place?.lat == null) continue;
    const key = `${c.place.lat.toFixed(4)},${c.place.lng.toFixed(4)}`;
    const k = seen.get(key) || 0;
    seen.set(key, k + 1);
    const r = k ? 0.00055 * Math.sqrt(k) : 0;
    features.push({type: "Feature", properties: {id: c.id, sev: c.severity, rank: 2 - SEV_RANK[c.severity]},
      geometry: {type: "Point", coordinates: [c.place.lng + r * Math.cos(k * 2.4), c.place.lat + r * Math.sin(k * 2.4)]}});
  }
  return {type: "FeatureCollection", features};
}
function zonesGeoJSON() {
  const features = [];
  for (const id of new Set(focusCalls().map((c) => c.incident))) {
    const f = incidentFacts(id);
    const pts = f.calls.filter((c) => c.place?.lat != null);
    if (!pts.length || !(f.level || f.rising)) continue;
    const lat = pts.reduce((s, c) => s + c.place.lat, 0) / pts.length;
    const lng = pts.reduce((s, c) => s + c.place.lng, 0) / pts.length;
    const radius = 170 + 90 * (f.ks.length - 1); // metres, grows as more callers confirm
    const ring = [];
    for (let i = 0; i <= 48; i++) {
      const a = (i / 48) * 2 * Math.PI;
      ring.push([lng + (radius / (111_320 * Math.cos(lat * Math.PI / 180))) * Math.cos(a), lat + (radius / 110_540) * Math.sin(a)]);
    }
    features.push({type: "Feature", properties: {id}, geometry: {type: "Polygon", coordinates: [ring]}});
  }
  return {type: "FeatureCollection", features};
}

function addLayers() {
  if (map.getSource("grid")) return;
  const light = state.theme === "light";
  const critical = light ? "#d63a3f" : "#ff6a50";
  const flood = light ? "#3b8ee3" : "#5cc0d4";
  map.addSource("grid", {type: "geojson", data: gridGeoJSON()});
  map.addSource("calls", {type: "geojson", data: callsGeoJSON()});
  map.addSource("zones", {type: "geojson", data: zonesGeoJSON()});
  map.addSource("counts", {type: "geojson", data: countsGeoJSON()});
  if (typeof satFlood !== "undefined") satFlood.add(); // real satellite flood extent (flood.js), under everything below
  // No survey grid on the map (team decision, 28 Nov 2026): the call dots and the flood layer carry the picture.
  map.addLayer({id: "zones-fill", type: "fill", source: "zones", paint: {"fill-color": flood, "fill-opacity": light ? 0.18 : 0.22}});
  map.addLayer({id: "zones-line", type: "line", source: "zones", paint: {"line-color": flood, "line-width": 1.75, "line-dasharray": [2, 1.5]}});
  // Other desks' calls stay quiet: grey, with red kept for critical calls only.
  map.addLayer({id: "calls", type: "circle", source: "calls", layout: {"circle-sort-key": ["get", "rank"]}, paint: {
    "circle-radius": ["interpolate", ["linear"], ["zoom"], 3, 2, 9, 3.5, 12, 5, 15, 6],
    "circle-color": ["match", ["get", "sev"], "critical", critical, light ? "#8792a6" : "#8c968f"],
    "circle-stroke-color": light ? "#ffffff" : "#0b1719",
    "circle-stroke-width": 1.5,
  }});
  if (typeof fleet !== "undefined") fleet.addLayers(); // alert lines and the truck's route (fleet.js), on top
}

function renderMap() {
  if (!state.mapReady) return;
  map.getSource("grid")?.setData(gridGeoJSON());
  map.getSource("calls")?.setData(callsGeoJSON());
  map.getSource("zones")?.setData(zonesGeoJSON());
  map.getSource("counts")?.setData(countsGeoJSON());
  renderPins();
  placeOverlays();
  if (typeof fleet !== "undefined") fleet.sync();
}

function renderPins() {
  const calls = focusCalls();
  for (const [id, marker] of pins) if (!state.byId.has(id)) { marker.remove(); pins.delete(id); }
  calls.forEach((c) => {
    if (c.place?.lat == null) return;
    const k = classify(c);
    // The label says where the caller is; the person icon marks a call about someone trapped.
    const where = k.selfTrapped ? (k.inCar ? " · in a car" : k.inside ? " · inside" : "") : (k.witness || k.outside) ? " · street" : k.inside ? " · inside" : "";
    const color = k.heard && k.severity === "critical" ? css("--critical") : css("--primary");
    const n = state.calls.filter((x) => x.focus && arrived(x)).sort((a, b) => a.time - b.time).indexOf(c) + 1;
    const label = `Caller ${n}${k.heard ? where : ""}`;
    const html = `${isLive(c) ? `<span class="ripple" style="--ripple:${color};position:absolute;left:50%;top:50%"></span>` : ""}<svg><use href="#i-${k.trapped ? "person" : "phone"}"/></svg><span class="focus-pin-label${n % 2 ? " up" : ""}">${esc(label)}</span>`;
    let marker = pins.get(c.id);
    if (!marker) {
      const el = document.createElement("button");
      el.type = "button";
      el.className = "focus-pin";
      el.dataset.pin = c.id;
      marker = new maplibregl.Marker({element: el}).setLngLat([c.place.lng, c.place.lat]).addTo(map);
      pins.set(c.id, marker);
    }
    const el = marker.getElement();
    el.style.setProperty("--pin", color);
    el.setAttribute("aria-label", `${label}: ${c.caller.name}`);
    if (el.dataset.html !== html) { el.innerHTML = html; el.dataset.html = html; }
  });
}

let introUntil = 0;
function flyToFocus(incident) {
  if (!state.mapReady) return;
  // Let the opening globe-to-Bangkok flight land and settle before going down to the street.
  const wait = introUntil - Date.now();
  if (wait > 0) { setTimeout(() => flyToFocus(incident), wait); return; }
  const calls = state.calls.filter((c) => c.focus && c.incident === incident && arrived(c) && c.place?.lat != null);
  if (!calls.length) return;
  const key = `${incident}:${calls.length}`;
  if (state.flownTo.has(key)) return;
  state.flownTo.add(key);
  const lngs = calls.map((c) => c.place.lng), lats = calls.map((c) => c.place.lat);
  const pad = 0.004;
  const bounds = [[Math.min(...lngs) - pad, Math.min(...lats) - pad], [Math.max(...lngs) + pad, Math.max(...lats) + pad]];
  // The incident's story on the map (fleet.js) keeps the camera while a step plays or a rescue unit drives in.
  if (typeof fleet !== "undefined" && fleet.directs(incident, bounds)) return;
  frame(bounds, {maxZoom: 15, duration: 3200});
}

// MapLibre 5.6 on the globe overshoots an animated fitBounds (maxZoom 15 landed at 15.8), so bounds are framed with
// flyTo and a zoom computed here in Web Mercator. The padding keeps the target clear of the floating panels.
function frame([[w, s], [e, n]], {maxZoom = 16, duration = 900, ease = false} = {}) {
  const pad = mapPadding();
  const box = map.getContainer();
  const y = (lat) => (1 - Math.log(Math.tan(Math.PI / 4 + (lat * Math.PI) / 360)) / Math.PI) / 2;
  const availW = Math.max(80, box.clientWidth - pad.left - pad.right), availH = Math.max(80, box.clientHeight - pad.top - pad.bottom);
  const zoom = Math.min(maxZoom, Math.log2(availW / (((e - w) / 360) * 512)), Math.log2(availH / ((y(s) - y(n)) * 512)));
  const to = {center: [(w + e) / 2, (s + n) / 2], zoom, padding: pad, duration: reduceMotion ? 0 : duration, essential: true};
  // ease: a straight glide for a camera that follows something, without flyTo's zoom-out arc.
  if (ease) map.easeTo({...to, easing: (t) => t}); else map.flyTo(to);
}

function initMap() {
  map = new maplibregl.Map({
    container: "map", style: STYLES[state.theme],
    // Simulated data opens straight on Asok (no globe flight); live opens on the globe and flies in when a call arrives.
    center: MODE === "replay" ? [100.5585, 13.7315] : [100.55, 13.75], zoom: MODE === "replay" ? 14.4 : reduceMotion ? 10.4 : 1.7,
    minZoom: 1, maxZoom: 17, attributionControl: {compact: true}, dragRotate: false, pitchWithRotate: false,
  });
  map.touchZoomRotate.disableRotation();
  popup = new maplibregl.Popup({closeButton: false, closeOnClick: false, className: "map-pop", offset: 12});
  let first = true;
  map.on("style.load", () => {
    try { map.setProjection({type: "globe"}); } catch { /* flat fallback */ }
    tintBasemap();
    addLayers();
    state.mapReady = true;
    renderMap();
    if (first) {
      first = false;
      // Simulated data: a still view of the main incident, its stations and the rescue route. Nothing moves the camera after.
      if (MODE === "replay") { if (typeof fleet !== "undefined") fleet.init().then(() => fleet.overview()); else fitCity(0); return; }
      if (typeof fleet !== "undefined") fleet.init();
      const focus = focusCalls()[0];
      if (focus || reduceMotion) { if (focus) flyToFocus(focus.incident); else fitCity(0); }
      else {
        // Opening: the globe turns to Bangkok, the city holds for a beat, then the first call takes the camera to the street.
        introUntil = Date.now() + 400 + 2800 + 1200;
        setTimeout(() => fitCity(2800), 400);
      }
    }
  });
  // The OpenStreetMap, CARTO and satellite credits are required by their licences, so they stay in the map's "i" button,
  // folded away instead of written over the map.
  const foldCredits = () => map.getContainer().querySelector(".maplibregl-ctrl-attrib")?.classList.remove("maplibregl-compact-show");
  map.on("load", foldCredits);
  map.on("idle", function fold() { foldCredits(); map.off("idle", fold); });
  map.on("move", placeOverlays);
  map.on("resize", placeOverlays);
  map.on("mousemove", "calls", (e) => {
    map.getCanvas().style.cursor = "pointer";
    showCallPopup(e.features[0].properties.id, e.features[0].geometry.coordinates);
  });
  map.on("mouseleave", "calls", () => { map.getCanvas().style.cursor = ""; });
  map.on("click", (e) => {
    const hit = map.queryRenderedFeatures(e.point, {layers: ["calls"]})[0];
    if (hit) return showCallPopup(hit.properties.id, hit.geometry.coordinates);
    popup.remove(); // closed here rather than by closeOnClick, which would also close the popup a click on a call just opened
  });
}

function showCallPopup(id, coords) {
  const c = state.byId.get(id);
  if (!c) return;
  if (popup.isOpen() && popup._floodlinkId === id) return; // hovering the same call: keep the open popup (and its button) as is
  popup._floodlinkId = id;
  popup.setLngLat(coords).setHTML(`<strong>${esc(c.ref)} · ${esc(c.caller.name)}</strong><p>${esc(c.summary)}</p>${c.clip ? `<button type="button" class="pop-play" data-play="${esc(c.id)}" aria-pressed="false" aria-label="Play call from ${esc(c.caller.name)}"><svg><use href="#i-play"/></svg>${fmtDur(c.duration)}</button>` : ""}`).addTo(map);
  syncPopPlay();
}
// The popup's play button has its own class, so the call list's audio sync never touches it.
function syncPopPlay() {
  const b = document.querySelector(".map-pop .pop-play");
  if (!b) return;
  const on = b.dataset.play === playingId && !player.paused;
  b.setAttribute("aria-pressed", String(on));
  b.setAttribute("aria-label", `${on ? "Pause" : "Play"} call`);
  b.querySelector("use").setAttribute("href", `#i-${on ? "pause" : "play"}`);
}
for (const ev of ["play", "pause", "ended"]) player.addEventListener(ev, syncPopPlay);

function fitCity(duration = 900) {
  const g = state.grid;
  frame([[g.west, g.south], [g.east, g.north]], {duration});
}

function placeOverlays() {
  if (!state.mapReady) return;
  spreadPins();
  const zoom = map.getZoom();
  document.body.classList.toggle("zoomed-out", zoom < 12.5);
  if (innerWidth <= 900) return;
  const g = state.grid;
  const pad = mapPadding();
  const W = innerWidth, H = innerHeight;
  const cw = (g.east - g.west) / g.cols, ch = (g.north - g.south) / g.rows;
  // Ticks belong to the city view; at street zoom the grid has faded out, so they go too.
  const show = zoom >= 9 && zoom < 13.5;
  const desk = focusCalls().map((c) => c.ref).filter((r) => r !== "—");
  const hot = new Set(desk.length ? desk : squares(cityCalls()).slice(0, 3).map((s) => s.ref));
  const hotCols = new Set([...hot].map((r) => r[0]));
  const hotRows = new Set([...hot].map((r) => r.slice(1)));
  const ticks = [];
  if (show) {
    // Ticks hug the grid's top and left edges like a map sheet, and stick to the screen edge once the grid runs past it.
    const r = remPx();
    const nw = map.project([g.west, g.north]);
    const minLeft = document.querySelector(".calls").getBoundingClientRect().right + r * 0.9;
    const top = Math.max(r * 1.1, nw.y - r * 0.85);
    const left = Math.max(minLeft, nw.x - r * 0.95);
    for (let col = 0; col < g.cols; col++) {
      const p = map.project([g.west + (col + 0.5) * cw, (g.north + g.south) / 2]);
      if (p.x < pad.left || p.x > W - pad.right) continue;
      ticks.push(`<span class="margin-tick${hotCols.has(COLS[col]) ? " is-hot" : ""}" style="left:${p.x}px;top:${top}px">${COLS[col]}</span>`);
    }
    for (let row = 0; row < g.rows; row++) {
      const p = map.project([(g.west + g.east) / 2, g.north - (row + 0.5) * ch]);
      if (p.y < top + r * 1.2 || p.y > H - pad.bottom + r) continue;
      const cls = `margin-tick${hotRows.has(String(row + 1)) ? " is-hot" : ""}`;
      ticks.push(`<span class="${cls}" style="left:${left}px;top:${p.y}px">${row + 1}</span>`);
    }
  }
  $("margins").innerHTML = ticks.join("");
}

// Two callers at the same corner would stack their pins; nudge close pins apart on screen (the place stays approximate anyway).
function spreadPins() {
  const min = remPx() * 2.6;
  const street = map.getZoom() >= 13; // zoomed out, a nudge would move a pin by kilometres, so pins simply stack
  const placed = [];
  for (const marker of pins.values()) {
    if (!street) { marker.setOffset([0, 0]); continue; }
    const p = map.project(marker.getLngLat());
    let dx = 0, dy = 0;
    for (const q of placed) {
      const vx = p.x - q.x, vy = p.y - q.y;
      const d = Math.hypot(vx, vy);
      if (d >= min) continue;
      const push = min - d;
      const ux = d > 0.5 ? vx / d : 0.6, uy = d > 0.5 ? vy / d : 0.8;
      dx += ux * push; dy += uy * push;
    }
    marker.setOffset([dx, dy]);
    placed.push({x: p.x + dx, y: p.y + dy});
  }
}

function ripple(c) {
  if (!state.mapReady || c.place?.lat == null || reduceMotion) return;
  const el = document.createElement("div");
  el.className = "ripple once";
  el.style.setProperty("--ripple", c.severity === "critical" ? css("--critical") : c.severity === "high" ? css("--high") : css("--moderate"));
  const marker = new maplibregl.Marker({element: el}).setLngLat([c.place.lng, c.place.lat]).addTo(map);
  setTimeout(() => marker.remove(), 6500);
}

/* ---------------- theme ---------------- */
function applyTheme(theme) {
  state.theme = theme;
  document.documentElement.dataset.theme = theme;
  try { localStorage.setItem("floodlink-theme", theme); } catch { /* private mode */ }
  $("theme").innerHTML = `<svg><use href="#i-${theme === "light" ? "moon" : "sun"}"/></svg>`;
  $("theme").setAttribute("aria-label", theme === "light" ? "Switch to night theme" : "Switch to light theme");
  if (map) { state.mapReady = false; map.setStyle(STYLES[theme]); }
  render();
}

/* ---------------- wiring ---------------- */
function select(id, toggle = false) {
  state.userSelected = true;
  state.expandedId = toggle && state.expandedId === id ? null : id;
  state.selectedId = id;
  render();
  const c = state.byId.get(id);
  if (c?.place?.lat != null && map) map.easeTo({center: [c.place.lng, c.place.lat], zoom: Math.max(map.getZoom(), 15), padding: mapPadding(), duration: reduceMotion ? 0 : 700});
}
function wire() {
  $("call-list").addEventListener("click", (e) => {
    const row = e.target.closest(".call");
    if (!row) return;
    const id = row.dataset.id;
    if (e.target.closest(".mini-play")) { state.selectedId = state.expandedId = id; state.userSelected = true; render(); return playCall(id); }
    if (e.target.closest("#ev-play")) return playCall(id);
    const line = e.target.closest(".line[data-t0]");
    if (line) return seekTo(id, +line.dataset.t0);
    const wave = e.target.closest("#ev-wave");
    if (wave) {
      const rect = wave.getBoundingClientRect();
      return seekTo(id, ((e.clientX - rect.left) / rect.width) * state.byId.get(id).duration);
    }
    if (e.target.closest(".call-detail")) return;
    select(id, true);
  });
  $("call-list").addEventListener("keydown", (e) => { if (e.key === "Enter" && e.target.classList.contains("call")) { e.preventDefault(); select(e.target.dataset.id, true); } });
  // The situation panel is re-rendered often; keep the public message open or closed as the officer left it.
  $("situation-body").addEventListener("toggle", (e) => { if (e.target.matches("details.public")) publicOpen = e.target.open; }, true);
  $("earlier-list").addEventListener("click", (e) => {
    const b = e.target.closest("[data-goto]");
    const c = b && state.byId.get(b.dataset.goto);
    if (c?.place?.lat == null || !map) return;
    map.easeTo({center: [c.place.lng, c.place.lat], zoom: 14, padding: mapPadding(), duration: reduceMotion ? 0 : 800});
    showCallPopup(c.id, [c.place.lng, c.place.lat]);
  });
  document.addEventListener("click", (e) => {
    const p = e.target.closest("[data-play]");
    if (p) playCall(p.dataset.play);
    const a = e.target.closest("[data-approve]");
    if (a) {
      const id = a.dataset.approve;
      if (state.approved.has(id)) state.approved.delete(id); else state.approved.set(id, now());
      renderSituation();
      document.querySelector(`[data-approve="${CSS.escape(id)}"]`)?.focus({preventScroll: true});
    }
    const pin = e.target.closest("[data-pin]");
    if (pin) select(pin.dataset.pin);
  });
  $("rank-list").addEventListener("click", (e) => {
    const b = e.target.closest("[data-ref]");
    if (b && map) frame(cellBounds(b.dataset.ref), {maxZoom: 12.9, duration: 900});
  });
  $("zoom-in").addEventListener("click", () => map?.zoomIn());
  $("zoom-out").addEventListener("click", () => map?.zoomOut());
  $("fit-city").addEventListener("click", () => map && fitCity());
  $("globe-view").addEventListener("click", () => map?.flyTo({center: [100.5, 13.7], zoom: 1.8, duration: reduceMotion ? 0 : 2600}));
  $("theme").addEventListener("click", () => applyTheme(state.theme === "light" ? "night" : "light"));
  $("restart").addEventListener("click", async () => {
    if (MODE !== "live") return location.reload();
    // Live: clear the server too, so the next caller starts a new incident (INC-1) instead of linking to the old one.
    if (!confirm("Start a new run? This clears every call and incident on the naga server and on this dashboard.")) return;
    try {
      const res = await fetch(params.get("reset") || "/api/reset", {method: "POST"});
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
    } catch {
      alert("Could not reach the naga server, so nothing was cleared. Is it running?");
      return;
    }
    location.reload();
  });
  for (const b of document.querySelectorAll("[data-mode]")) b.addEventListener("click", () => {
    if (b.dataset.mode === MODE) return;
    const next = new URLSearchParams(location.search);
    if (b.dataset.mode === "replay") next.set("mode", "replay");
    else { next.delete("mode"); next.delete("feed"); if (STATIC_SITE) next.set("mode", "live"); }
    location.search = next.toString();
  });
  document.addEventListener("keydown", (e) => {
    if (e.metaKey || e.ctrlKey || e.altKey || e.target.closest("input, textarea")) return;
    const calls = focusCalls();
    const i = calls.findIndex((c) => c.id === state.selectedId);
    // Arrow keys move between calls only from the call list or the page itself, so they still scroll other panels.
    const inList = $("call-list").contains(e.target);
    const arrows = inList || e.target === document.body;
    const move = (c) => { if (!c) return; select(c.id); if (inList) $("call-list").querySelector(`.call[data-id="${CSS.escape(c.id)}"]`)?.focus(); };
    if (e.key === "j" || (arrows && e.key === "ArrowDown")) { e.preventDefault(); move(calls[i + 1]); }
    else if (e.key === "k" || (arrows && e.key === "ArrowUp")) { e.preventDefault(); move(calls[i - 1]); }
    else if (e.key === " " && !e.target.closest("button, summary, a, [contenteditable]")) { e.preventDefault(); playCall(state.selectedId); }
    else if (e.key === "Escape" && state.expandedId) { const id = state.expandedId; state.expandedId = null; render(); if (inList) $("call-list").querySelector(`.call[data-id="${CSS.escape(id)}"]`)?.focus(); }
  });
  addEventListener("resize", () => { drawWave(); placeOverlays(); });
}

function startClock() {
  const tickClock = () => {
    $("clock").textContent = clockFmt.format(now());
    for (const el of document.querySelectorAll("[data-live-since]")) el.textContent = fmtDur((now() - +el.dataset.liveSince) / 1000);
    for (const el of document.querySelectorAll("[data-due]")) el.textContent = countdown(+el.dataset.due);
  };
  tickClock();
  setInterval(tickClock, 1000);
  setInterval(() => { for (const el of document.querySelectorAll("[data-ago]")) el.textContent = ago(+el.dataset.ago); renderStrip(); }, 15_000);
}

async function main() {
  wire();
  startClock();
  applyTheme(state.theme);
  for (const b of document.querySelectorAll("[data-mode]")) b.setAttribute("aria-pressed", String(b.dataset.mode === MODE));
  const restart = $("restart");
  restart.title = MODE === "live" ? "Start a new run: clear every call and incident" : "Restart the simulation";
  restart.setAttribute("aria-label", restart.title);
  // The snapshot has nothing to restart and makes no sound.
  restart.hidden = MODE !== "live";
  $("sound").hidden = MODE !== "live";
  setFeed(MODE === "replay" ? "replay" : "connecting");
  try {
    // The scenario file also holds the map grid, so live mode loads it too, without playing any simulated call.
    const res = await fetch("scenario.json", {cache: "no-store"});
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const scenario = await res.json();
    if (MODE === "replay") loadSnapshot(scenario);
    else { state.grid = scenario.grid; state.onDuty = []; }
  } catch {
    $("situation-body").innerHTML = '<p class="fine">The scenario could not load. Run scripts/build_command_scenario.py and serve the web folder over HTTP.</p>';
    return;
  }
  render();
  if (window.maplibregl) initMap();
  connectLive();
}

main();
