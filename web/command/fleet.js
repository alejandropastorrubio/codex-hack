"use strict";

/* Simulated fleet on real streets (fleet.json, built by scripts/build_fleet.py), and the response to the desk's incidents
   told on the map. Stations are real OpenStreetMap features; police cars and fire trucks are simulated, never real units.

   Everything follows the recorded agency lines of every incident on the desk:
   - an agency rung     -> its station becomes a beacon (blue police, red fire) joined to the incident by an alert line;
   - an agency accepts  -> one of its vehicles drives from the station to the point that incident's caller gave, with
                           the route drawn and a ring counting down the minutes the responder said (an estimate, never a
                           confirmed arrival). Several vehicles can be on the way at once, to different points.
   - the same responder accepts again (the on-duty officer takes a second incident) -> the same vehicle goes on, from
                           where it is, to the new point.
   Live data: the camera goes where each step happens, with sound. Simulated data: a still, simple snapshot of the main
   story only (the on-duty officer and rescue crew, their two stations and vehicles): no patrols, no station labels,
   no camera moves or sound, so anyone can read it at a glance. */

const fleet = (() => {
  const PATROL_SPEED = 13;      // m/s, about 47 km/h: visibly moving at street zoom without racing
  const SHOW_FROM_ZOOM = 9.5;   // vehicles and stations show from the city view in; they hide on the globe
  const CLOSE_ZOOM = 16.4;      // the close-up on a station
  const FOLLOW_EVERY = 2400;    // ms between camera moves while following a vehicle
  const NEARBY_M = 3000;        // trips this close to the main incident share its opening view
  const still = MODE === "replay";
  let data = null;
  let loading = null;
  let raf = 0;
  let lastFrame = 0;
  let lastDash = 0;
  let dashStep = 0;
  let lastRings = 0;
  let fireShown = false;
  const units = [];
  const stationMarkers = new Map();
  const beacons = new Map();   // "police:Lumpini Police Station" -> beacon
  const links = new Map();     // "INC-1:police" -> alert line
  const trips = new Map();     // "INC-1:rescue" -> a vehicle on its way
  const vehicles = new Map();  // "police:Somchai" -> that responder's vehicle
  const homes = new Map();     // "police:Somchai" -> the station that responder answers from
  const seen = new Set();      // steps already shown (camera and sound play once per step)
  const cam = {token: 0, until: 0, userUntil: 0, lastFollow: 0};
  const play = (name, ...args) => { if (!still && typeof sound !== "undefined") sound.play(name, ...args); };
  const wait = (ms) => new Promise((r) => setTimeout(r, ms));

  /* ---------- geometry ---------- */
  const rad = (d) => (d * Math.PI) / 180;
  function meters([lng1, lat1], [lng2, lat2]) {
    const dLat = rad(lat2 - lat1), dLng = rad(lng2 - lng1);
    const h = Math.sin(dLat / 2) ** 2 + Math.cos(rad(lat1)) * Math.cos(rad(lat2)) * Math.sin(dLng / 2) ** 2;
    return 12_742_000 * Math.asin(Math.sqrt(h));
  }
  function bearing([lng1, lat1], [lng2, lat2]) {
    const y = Math.sin(rad(lng2 - lng1)) * Math.cos(rad(lat2));
    const x = Math.cos(rad(lat1)) * Math.sin(rad(lat2)) - Math.sin(rad(lat1)) * Math.cos(rad(lat2)) * Math.cos(rad(lng2 - lng1));
    return (Math.atan2(y, x) * 180) / Math.PI;
  }
  function path(coords) {
    const cum = [0];
    for (let i = 1; i < coords.length; i++) cum.push(cum[i - 1] + meters(coords[i - 1], coords[i]));
    return {coords, cum, total: cum.at(-1) || 1};
  }
  function at(p, d) {
    const dist = Math.max(0, Math.min(p.total, d));
    let i = 1;
    while (i < p.cum.length - 1 && p.cum[i] < dist) i++;
    const a = p.coords[i - 1], b = p.coords[i];
    const seg = p.cum[i] - p.cum[i - 1] || 1;
    const t = (dist - p.cum[i - 1]) / seg;
    return {lngLat: [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t], heading: bearing(a, b)};
  }
  // The part of a path between two distances along it.
  function slice(p, from, to) {
    const a = Math.max(0, from), b = Math.min(p.total, to);
    if (b <= a) return [];
    const out = [at(p, a).lngLat];
    for (let i = 0; i < p.coords.length; i++) if (p.cum[i] > a && p.cum[i] < b) out.push(p.coords[i]);
    out.push(at(p, b).lngLat);
    return out;
  }
  function nearest(list, [lng, lat]) {
    return list.map((s) => ({s, d: meters([lng, lat], [s.lng, s.lat])})).sort((a, b) => a.d - b.d)[0];
  }
  const fmtKm = (m) => (m < 1000 ? `${Math.round(m / 10) * 10} m` : `${(m / 1000).toFixed(1)} km`);
  const lngLatOf = (s) => [s.lng, s.lat];

  /* ---------- camera ---------- */
  // A cue is a short sequence of shots with hold times. A newer cue replaces the one playing; while one plays, or while
  // the user is moving the map, nothing else moves the camera. The still snapshot never moves it.
  function cue(shots) {
    if (still) return;
    const token = ++cam.token;
    cam.until = Date.now() + shots.reduce((s, x) => s + x.hold, 0);
    (async () => {
      for (const s of shots) {
        if (token !== cam.token) return;
        if (Date.now() > cam.userUntil) s.move();
        await wait(s.hold);
      }
      if (token === cam.token) { cam.until = 0; cam.lastFollow = 0; }
    })();
  }
  const busy = () => Date.now() < cam.until;
  const closeUp = (lngLat) => () => map.flyTo({center: lngLat, zoom: CLOSE_ZOOM, padding: mapPadding(), duration: reduceMotion ? 0 : 2600, curve: 1.5, essential: true});
  function frameAround(points, maxZoom = 15.6, {duration = 2400, ease = false, pad = 0.0022} = {}) {
    const lngs = points.map((p) => p[0]), lats = points.map((p) => p[1]);
    frame([[Math.min(...lngs) - pad, Math.min(...lats) - pad], [Math.max(...lngs) + pad, Math.max(...lats) + pad]], {maxZoom, duration, ease});
  }
  const frameOn = (points, maxZoom, opts) => () => frameAround(points, maxZoom, opts);

  /* ---------- vehicles ---------- */
  const CAR = `<svg viewBox="0 0 16 28" aria-hidden="true"><rect x="1.5" y="1" width="13" height="26" rx="4" class="body"/><rect x="3" y="6" width="10" height="5" rx="1.5" class="glass"/><rect x="3" y="18" width="10" height="4" rx="1.2" class="glass"/><rect x="3.5" y="12.5" width="9" height="3" rx="1" class="bar"/></svg>`;
  const TRUCK = `<svg viewBox="0 0 16 32" aria-hidden="true"><rect x="1" y="1" width="14" height="30" rx="3" class="body"/><rect x="2.5" y="3" width="11" height="5" rx="1.5" class="glass"/><rect x="2.5" y="10" width="11" height="2" class="stripe"/><rect x="5" y="14" width="6" height="15" rx="1" class="ladder"/></svg>`;

  function vehicleEl(kind) {
    const el = document.createElement("div");
    el.className = `vehicle ${kind}`;
    el.innerHTML = `<span class="siren" aria-hidden="true"></span>${kind === "police" ? CAR : TRUCK}`;
    return el;
  }
  function addUnit(kind, coords, {offset = 0, speed = PATROL_SPEED, loop = true} = {}) {
    const p = path(coords);
    const el = vehicleEl(kind);
    const marker = new maplibregl.Marker({element: el, rotationAlignment: "map", pitchAlignment: "map"}).setLngLat(coords[0]).addTo(map);
    const unit = {kind, p, pos: offset % p.total, speed, loop, el, marker};
    units.push(unit);
    place(unit);
    return unit;
  }
  function place(u) {
    const {lngLat, heading} = at(u.p, u.pos);
    u.marker.setLngLat(lngLat);
    u.marker.setRotation(heading);
    u.trip?.ringMarker?.setLngLat(lngLat);
  }

  /* ---------- stations and beacons ---------- */
  const SHIELD = '<path d="M12 3l7 3v5c0 4.5-3 8.3-7 10-4-1.7-7-5.5-7-10V6z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/>';
  const FLAME = '<path d="M12 3c1 3.2 4.8 5 4.8 9.6A4.8 4.8 0 017.2 12.6c0-2.2 1.2-3.6 2.4-4.8.2 1.6 1 2.6 2 3 .4-2.6.2-5.3.4-7.8z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/>';
  // Solid versions for the beacons: a police badge (shield and star) and a flame.
  const BADGE = '<path d="M12 2.4l7.6 3v5.7c0 4.9-3.2 9-7.6 10.8-4.4-1.8-7.6-5.9-7.6-10.8V5.4z" fill="currentColor"/><path d="M12 7.3l1.3 2.7 2.9.4-2.1 2 .5 2.9-2.6-1.4-2.6 1.4.5-2.9-2.1-2 2.9-.4z" class="cut"/>';
  const FIRE = '<path d="M12.4 2.2c1.3 3.9 6 6 6 11.6a6.4 6.4 0 01-12.8 0c0-3 1.6-4.8 3.2-6.4.2 2.2 1.2 3.4 2.6 4 .6-3.4.3-6.4 1-9.2z" fill="currentColor"/><path d="M12 13.2c.6 1.6 2.4 2.4 2.4 4.4a2.4 2.4 0 01-4.8 0c0-1.1.6-1.8 1.3-2.4.1.8.5 1.3 1 1.5.2-1.2 0-2.4.1-3.5z" class="cut"/>';

  function stationMarker(kind, s) {
    const key = `${kind}:${s.name}`;
    if (stationMarkers.has(key)) return stationMarkers.get(key);
    const el = document.createElement("div");
    el.className = `station ${kind}`;
    el.title = s.nameTh ? `${s.name} · ${s.nameTh}` : s.name;
    el.innerHTML = `<span class="station-icon"><svg viewBox="0 0 24 24">${kind === "police" ? SHIELD : FLAME}</svg></span>`;
    const marker = new maplibregl.Marker({element: el}).setLngLat(lngLatOf(s)).addTo(map);
    const entry = {el, marker};
    stationMarkers.set(key, entry);
    return entry;
  }

  // A beacon is a station's big circular marker while it takes part in a response. It shows the latest step there.
  function beacon(kind, s) {
    const key = `${kind}:${s.name}`;
    if (beacons.has(key)) return beacons.get(key);
    const el = document.createElement("div");
    el.className = `beacon ${kind}${still ? " simple" : ""}`;
    el.innerHTML = `<div class="beacon-body">
      <span class="beacon-ring"></span><span class="beacon-ring"></span><span class="beacon-ring"></span>
      <span class="beacon-disc"><svg viewBox="0 0 24 24" aria-hidden="true">${kind === "police" ? BADGE : FIRE}</svg></span>
      <span class="beacon-tag"><span class="beacon-kind"></span><b class="beacon-name"></b><span class="beacon-status"></span></span>
    </div>`;
    el.querySelector(".beacon-name").textContent = s.name;
    el.title = s.nameTh ? `${s.name} · ${s.nameTh}` : s.name;
    const marker = new maplibregl.Marker({element: el}).setLngLat(lngLatOf(s)).addTo(map);
    stationMarker(kind, s).el.classList.add("is-beacon");
    const b = {el, marker, s, kind0: kind, kind: el.querySelector(".beacon-kind"), status: el.querySelector(".beacon-status")};
    beacons.set(key, b);
    return b;
  }
  function setBeacon(b, {text, mode, km, kind}) {
    const label = `${kind === "police" ? "Police station" : "Fire & rescue station"} · ${km}`;
    if (b.kind.textContent !== label) b.kind.textContent = label;
    if (b.status.textContent !== text) b.status.textContent = text;
    b.el.dataset.mode = mode; // alert: rings fast and the disc shakes; talk: slow rings; calm: still
  }

  /* ---------- lines on the map ---------- */
  const EMPTY = {type: "FeatureCollection", features: []};
  const line = (coords, props = {}) => ({type: "Feature", properties: props, geometry: {type: "LineString", coordinates: coords}});
  function addLayers() {
    if (map.getSource("fleet-links")) return;
    const light = state.theme === "light";
    map.addSource("fleet-links", {type: "geojson", data: EMPTY});
    map.addSource("fleet-route", {type: "geojson", data: EMPTY});
    const color = ["match", ["get", "kind"], "police", light ? "#2f6bde" : "#7aa8ff", light ? "#d63a3f" : "#ff6a50"];
    const casing = light ? "#ffffff" : "#0b1719";
    // Alert lines: straight, dashed and flowing, from an incident to each station rung for it.
    map.addLayer({id: "fleet-links-casing", type: "line", source: "fleet-links", layout: {"line-cap": "round"}, paint: {
      "line-color": casing, "line-width": 7, "line-opacity": ["case", ["get", "active"], 0.8, 0.35],
    }});
    map.addLayer({id: "fleet-links", type: "line", source: "fleet-links", layout: {"line-cap": "butt"}, paint: {
      "line-color": color, "line-width": 3.5, "line-opacity": ["case", ["get", "active"], 1, 0.35], "line-dasharray": [0, 4, 3],
    }});
    // Routes: the driven part solid, the part ahead dashed and flowing towards the incident (blue police, red fire).
    map.addLayer({id: "fleet-route-casing", type: "line", source: "fleet-route", layout: {"line-cap": "round", "line-join": "round"}, paint: {
      "line-color": casing, "line-width": 11, "line-opacity": 0.9,
    }});
    map.addLayer({id: "fleet-route-done", type: "line", source: "fleet-route", filter: ["==", ["get", "part"], "done"], layout: {"line-cap": "round", "line-join": "round"}, paint: {
      "line-color": color, "line-width": 6, "line-opacity": 0.5,
    }});
    map.addLayer({id: "fleet-route-ahead", type: "line", source: "fleet-route", filter: ["==", ["get", "part"], "ahead"], layout: {"line-join": "round"}, paint: {
      "line-color": color, "line-width": 6, "line-dasharray": [0, 4, 3],
    }});
    renderLines();
  }
  function renderLines() {
    if (!state.mapReady || !map.getSource("fleet-links")) return;
    map.getSource("fleet-links").setData({type: "FeatureCollection", features: [...links.values()].map((l) => line(l.coords, {kind: l.kind, active: l.active}))});
    const features = [];
    for (const t of trips.values()) {
      if (!t.unit || t.superseded) continue;
      const p = t.p;
      const drawn = p.total * Math.min(1, (Date.now() - t.drawFrom) / 1400); // a new route draws itself from the station
      features.push(line(slice(p, 0, Math.min(t.unit.pos, drawn)), {part: "done", kind: t.kind}), line(slice(p, t.unit.pos, drawn), {part: "ahead", kind: t.kind}));
    }
    map.getSource("fleet-route").setData({type: "FeatureCollection", features: features.filter((f) => f.geometry.coordinates.length > 1)});
  }
  // Flowing dashes: step through dash patterns (the MapLibre animated-line technique).
  const DASH = [[0, 4, 3], [0.5, 4, 2.5], [1, 4, 2], [1.5, 4, 1.5], [2, 4, 1], [2.5, 4, 0.5], [3, 4, 0], [0, 0.5, 3, 3.5], [0, 1, 3, 3], [0, 1.5, 3, 2.5], [0, 2, 3, 2], [0, 2.5, 3, 1.5], [0, 3, 3, 1], [0, 3.5, 3, 0.5]];
  function flowDashes() {
    dashStep = (dashStep + 1) % DASH.length;
    for (const id of ["fleet-links", "fleet-route-ahead"]) if (map.getLayer(id)) map.setPaintProperty(id, "line-dasharray", DASH[dashStep]);
  }

  /* ---------- the countdown ring ---------- */
  // A ring above a vehicle on its way, counting down the responder's estimate (the same countdown as the situation
  // panel). When it runs out the ring goes away: the station's beacon says "Estimate reached", never "arrived".
  function addRing(t) {
    const el = document.createElement("div");
    el.className = `eta-ring ${t.kind}`;
    el.innerHTML = `<div class="eta-body"><svg viewBox="0 0 72 72" aria-hidden="true"><circle class="eta-track" cx="36" cy="36" r="31"/><circle class="eta-prog" cx="36" cy="36" r="31" pathLength="100"/></svg>
      <span class="eta-text"><b class="eta-time"></b><small class="eta-who"></small></span></div>`;
    // The responder's name without the rank ("Sgt. Theerawat B." -> "Theerawat B."), so the ring says whose vehicle it is.
    el.querySelector(".eta-who").textContent = (t.who || (t.kind === "police" ? "Police" : "Rescue")).replace(/^(?:Sgt|Lt|Cpl|Capt|Pol|Maj|Col)\.?\s+/i, "");
    el.title = `${t.who || "Responder"}: their estimate, counting down`;
    t.ring = el;
    t.ringTime = el.querySelector(".eta-time");
    t.ringProg = el.querySelector(".eta-prog");
    t.ringMarker = new maplibregl.Marker({element: el, anchor: "center", offset: RING_SPOTS[0]}).setLngLat(t.p.coords[0]).addTo(map);
    t.spot = 0;
  }
  // A ring sits above its vehicle unless that covers a station's beacon or another ring; then below, left or right.
  // A vehicle that has just left sits on its station's beacon, where every close spot is covered (two cars from one
  // station even share the spot), so the ring steps further out; if nothing is clear, it takes the least covered spot.
  const RING_SPOTS = [[0, -60], [0, 60], [-62, 0], [62, 0], [0, -112], [-114, 0], [114, 0], [0, 140]];
  function placeRings() {
    // The floating panels count too: a ring under the calls list or the strip cannot be read.
    const taken = [...document.querySelectorAll(".beacon-disc, .beacon-tag, .float, .map-tools")].map((el) => el.getBoundingClientRect());
    const covered = (r) => taken.reduce((sum, o) => sum + Math.max(0, Math.min(r.right, o.right) - Math.max(r.left, o.left)) * Math.max(0, Math.min(r.bottom, o.bottom) - Math.max(r.top, o.top)), 0);
    for (const t of activeTrips()) {
      if (!t.ringMarker) continue;
      const at0 = map.project(at(t.p, t.unit.pos).lngLat);
      const box = map.getContainer().getBoundingClientRect();
      const size = t.ring.offsetWidth || 76;
      const rect = ([dx, dy]) => {
        const x = box.left + at0.x + dx - size / 2, y = box.top + at0.y + dy - size / 2;
        return {left: x, right: x + size, top: y, bottom: y + size};
      };
      const cover = RING_SPOTS.map((s) => covered(rect(s)));
      const free = cover.indexOf(0);
      const pick = free >= 0 ? free : cover.indexOf(Math.min(...cover));
      if (pick !== t.spot) { t.spot = pick; t.ringMarker.setOffset(RING_SPOTS[pick]); }
      taken.push(rect(RING_SPOTS[pick]));
    }
  }
  function dropRing(t) {
    t.ringMarker?.remove();
    t.ringMarker = null;
  }
  function renderRing(t) {
    const left = Math.max(0, t.acceptedAt + t.durationMs - Date.now());
    if (!t.ringMarker) return left;
    const time = `${Math.floor(left / 60000)}:${String(Math.floor((left % 60000) / 1000)).padStart(2, "0")}`;
    if (t.ringTime.textContent !== time) t.ringTime.textContent = time;
    t.ringProg.style.strokeDashoffset = String(100 * (left / t.durationMs));
    return left;
  }

  /* ---------- the response, from the agency lines ---------- */
  const kindOf = (agency) => (agency === "police" ? "police" : "fire");
  const stationsOf = (kind) => (kind === "police" ? data.police_stations : data.fire_stations) || [];
  // Who answers a line: its responder, or while it still rings, the one on duty for that agency.
  const responderOf = (a) => a.name || state.onDuty?.find((r) => r.agency === a.agency)?.name || null;

  // Every incident on the desk that has a located call, its calls oldest first.
  function deskIncidents() {
    const byId = new Map();
    for (const c of focusCalls()) {
      if (c.place?.lat == null) continue;
      if (!byId.has(c.incident)) byId.set(c.incident, []);
      byId.get(c.incident).push(c);
    }
    // Oldest incident first, so a responder's own station is the one they first answered from.
    return [...byId].map(([id, calls]) => ({id, calls: calls.sort((a, b) => a.time - b.time), inc: state.incidents[id] || {agencies: []}}))
      .sort((a, b) => a.calls[0].time - b.calls[0].time);
  }
  // Where to go: the latest caller's point when the agency accepted (a later caller may stand somewhere else).
  function pointAt(d, t = Infinity) {
    const c = [...d.calls].reverse().find((x) => x.time <= t) || d.calls[0];
    return [c.place.lng, c.place.lat];
  }
  const lastAt = (a) => a.history?.at(-1)?.at || 0;
  const acceptedAtOf = (a) => a.history?.find((h) => h.status === "accepted")?.at || Date.now();
  // The station a line is answered from: the responder's own station once known, else the nearest to the incident.
  function stationFor(kind, a, point) {
    const who = responderOf(a);
    const key = who && `${kind}:${who}`;
    if (key && homes.has(key)) return homes.get(key);
    const s = nearest(stationsOf(kind), point)?.s;
    // Only a line someone answered tells where they are: a ringing line names the first officer on duty as a guess,
    // and another officer may pick it up, so the guess must not pin that first officer to this station.
    if (a.name && s) homes.set(key, s);
    return s;
  }

  const POLICE_TEXT = {
    ringing: () => "Calling the duty officer…", in_briefing: (a) => `Briefing ${a.name || "the officer"}`,
    accepted: (a) => (a.eta != null ? `${a.name || "Officer"} on the way · ~${a.eta} min` : `${a.name || "Officer"} accepted`),
    handed_over: () => "Handed to rescue", declined: () => "Declined", unanswered: () => "No answer", no_unit: () => "No officer free",
  };
  const FIRE_TEXT = {
    // Short: "Needs a boat and a pump" -> "Alarm · boat and pump".
    ringing: (a) => (a.requested_by?.reason ? `Alarm · ${a.requested_by.reason.replace(/^needs\s+/i, "").replace(/\b(?:a|an|the)\s+/gi, "")}` : "Alarm"),
    in_briefing: (a) => `Briefing ${a.name || "the crew"}`,
    accepted: (a) => (a.eta != null ? `On the way · ~${a.eta} min` : "Accepted"),
    declined: () => "Declined", unanswered: () => "No answer", no_unit: () => "No unit free",
  };
  const modeOf = (status) => (status === "ringing" ? "alert" : status === "in_briefing" ? "talk" : "calm");

  function sync() {
    if (!data || !state.mapReady) return;
    const desk = deskIncidents();
    const fresh = [];
    const marks = [];
    // The snapshot keeps to the main story: only the lines answered by the people on duty.
    const duty = new Set((state.onDuty || []).map((r) => r.name));
    for (const d of desk) {
      for (const a of d.inc.agencies || []) {
        if (still && !duty.has(responderOf(a))) continue;
        const kind = kindOf(a.agency);
        const key = `${d.id}:${a.agency}`;
        if (!stationsOf(kind).length || (a.status === "no_unit" && kind === "police")) continue;
        const trip = trips.get(key);
        // A vehicle on its way keeps the point it set out for: the live incident has one location for all its callers,
        // and a later, more exact location must not move the beacon's distance away from the route on the map.
        const point = (!trip?.superseded && trip?.to) || pointAt(d, a.status === "accepted" ? acceptedAtOf(a) : Infinity);
        const s = stationFor(kind, a, point);
        if (!s) continue;
        if (kind === "fire" && !fireShown && !still) {
          fireShown = true;
          for (const f of data.fire_stations) stationMarker("fire", f);
          (data.fire_loops || []).forEach((coords, i) => addUnit("fire", coords, {offset: i * 700}));
        }
        const due = trip?.due && !trip.superseded;
        const text = due ? "Estimate reached" : ((kind === "police" ? POLICE_TEXT : FIRE_TEXT)[a.status] || (() => "Alerted"))(a);
        marks.push({b: beacon(kind, s), at: lastAt(a), text, mode: modeOf(a.status), km: fmtKm(meters(point, lngLatOf(s))), kind});
        if (still) links.delete(key);
        else if (a.status === "ringing" || a.status === "in_briefing") links.set(key, {coords: [point, lngLatOf(s)], kind, active: true});
        else if (a.status === "handed_over") links.set(key, {coords: [point, lngLatOf(s)], kind, active: false});
        else links.delete(key);
        const step = `${key}:${a.status}`;
        if (!seen.has(step)) {
          seen.add(step);
          if (a.status === "ringing") fresh.push({type: kind === "police" ? "police" : "alarm", s, point, at: lastAt(a)});
          else if (a.status === "in_briefing") fresh.push({type: "talk", at: lastAt(a)});
        }
        if (a.status === "accepted" && a.eta != null && !trips.has(key)) startTrip(key, d, a, kind, s);
      }
    }
    // Several lines can share a station: its beacon shows the latest step, or how many of its vehicles are out.
    marks.sort((x, y) => x.at - y.at).forEach((m) => setBeacon(m.b, m));
    for (const b of beacons.values()) {
      const out = activeTrips().filter((t) => t.station === b.s && t.kind === b.kind0).length;
      if (out > 1) b.status.textContent = `${out} ${b.kind0 === "police" ? "cars" : "trucks"} on the way`;
    }
    renderLines();

    // Several steps can arrive at once (a dashboard opened mid-incident): show the latest one only.
    const step = fresh.sort((x, y) => x.at - y.at).filter((f) => f.type !== "talk").at(-1) || fresh.at(-1);
    if (!step) return;
    if (step.type === "talk") return play("blip");
    play(step.type);
    const s = lngLatOf(step.s);
    cue([{move: closeUp(s), hold: step.type === "alarm" ? 4800 : 4400}, {move: frameOn([s, step.point], 15.8, {pad: 0.004}), hold: 3000}]);
  }

  function startTrip(key, d, a, kind, s) {
    const t = {key, incident: d.id, kind, station: s, who: a.name || null, acceptedAt: acceptedAtOf(a), durationMs: a.eta * 60_000, due: false, superseded: false};
    trips.set(key, t);
    t.ready = drive(t, d, a, kind, s);
  }
  async function drive(t, d, a, kind, s) {
    const to = t.to = pointAt(d, t.acceptedAt);
    const who = responderOf(a);
    // The same responder accepting again: the vehicle they already drive goes on from where it is.
    const prior = who ? vehicles.get(`${kind}:${who}`) : null;
    const from = prior ? at(prior.p, prior.pos).lngLat : lngLatOf(s);
    const coords = await routeTo(from, to);
    t.p = path(coords);
    if (prior) {
      if (prior.trip) { prior.trip.superseded = true; dropRing(prior.trip); }
      t.unit = prior;
      prior.p = t.p;
      prior.pos = 0;
    } else {
      t.unit = addUnit(kind, coords, {loop: false, speed: 0});
    }
    if (who) vehicles.set(`${kind}:${who}`, t.unit);
    t.unit.trip = t;
    t.unit.el.classList.add("dispatched");
    t.unit.el.classList.remove("is-due");
    t.drawFrom = still ? 0 : Date.now();
    t.sirenAt = Date.now() + 25_000;
    if (Date.now() < t.acceptedAt + t.durationMs) addRing(t);
    else t.due = true;
    renderRing(t);
    place(t.unit);
    sync();
    play("chime");
    setTimeout(() => play("siren", 9), 500);
    cue([{move: frameOn(coords, 15.8, {pad: 0.003}), hold: 3600}]);
  }

  // A route from the station to the incident: the prebuilt one when the incident is where it was built for,
  // otherwise the public OSRM router, otherwise a straight line (still drawn honestly as an estimate).
  async function routeTo(from, to) {
    const prebuilt = data.dispatch_routes?.find((r) => r.start && meters(r.start, from) < 5 && meters(r.end, to) < 5);
    if (prebuilt) return arrive(prebuilt.coords, to);
    try {
      const url = `https://router.project-osrm.org/route/v1/driving/${from[0]},${from[1]};${to[0]},${to[1]}?overview=full&geometries=geojson`;
      const json = await (await fetch(url)).json();
      const coords = json.routes?.[0]?.geometry?.coordinates;
      if (coords?.length > 1) return arrive(coords, to);
    } catch { /* offline: fall back to a straight line */ }
    return [from, to];
  }
  // The router obeys one-way streets and may pass the incident to turn back; an emergency vehicle stops when it gets there.
  function arrive(coords, to) {
    const i = coords.findIndex((c) => meters(c, to) < 60);
    return [...(i > 0 ? coords.slice(0, i + 1) : coords), to];
  }

  // While vehicles drive in, the camera keeps the newest one and its incident in view and closes in as it gets near.
  function follow() {
    if (still || busy() || Date.now() < cam.userUntil || Date.now() - cam.lastFollow < FOLLOW_EVERY) return;
    const t = activeTrips().sort((x, y) => y.acceptedAt - x.acceptedAt)[0];
    if (!t) return;
    cam.lastFollow = Date.now();
    const here = at(t.p, t.unit.pos).lngLat;
    const points = [here, t.p.coords.at(-1)];
    // Just out of its station, the station's tag and the rings hang below the vehicle: keep them clear of the bottom strip.
    if (t.unit.pos < 500) points.push([here[0], here[1] - 0.0025]);
    frameAround(points, 16.6, {duration: FOLLOW_EVERY + 200, ease: true, pad: 0.0016});
  }
  const activeTrips = () => [...trips.values()].filter((t) => t.unit && !t.superseded && !t.due);

  function tick(time) {
    raf = requestAnimationFrame(tick);
    if (time - lastDash > 70) { lastDash = time; if (state.mapReady) flowDashes(); }
    if (time - lastFrame < 33) return; // about 30 frames a second is plenty for cars
    const dt = Math.min(0.2, (time - (lastFrame || time)) / 1000);
    lastFrame = time;
    const visible = map.getZoom() >= SHOW_FROM_ZOOM;
    document.body.classList.toggle("fleet-hidden", !visible);
    for (const u of units) {
      const t = u.trip;
      if (t && !t.superseded) {
        u.pos = t.p.total * Math.min(1, (Date.now() - t.acceptedAt) / t.durationMs);
        const left = renderRing(t);
        if (left === 0 && !t.due) {
          t.due = true;
          dropRing(t);
          u.el.classList.add("is-due");
          play("chime");
          sync();
          cue([{move: frameOn([t.p.coords.at(-1)], 16.2, {pad: 0.0015}), hold: 3000}]);
        } else if (left > 0 && !still && Date.now() > t.sirenAt) {
          t.sirenAt = Date.now() + 25_000;
          play("siren", 3);
        }
      } else if (!t && visible) {
        u.pos += u.speed * dt;
        if (u.loop) u.pos %= u.p.total;
      }
      if (visible || t) place(u);
    }
    if (activeTrips().length) {
      renderLines();
      follow();
      if (time - lastRings > 250) { lastRings = time; placeRings(); }
    }
  }

  async function init() {
    if (loading) return loading;
    loading = (async () => {
      try {
        const res = await fetch("fleet.json", {cache: "no-store"});
        if (!res.ok) return;
        data = await res.json();
      } catch { return; }
      // Patrols and every station's icon give the live map texture; the snapshot leaves them out to stay simple.
      // Live: every police and fire station and the patrols are on the map from the start, before any call.
      if (!still) {
        for (const s of data.police_stations || []) stationMarker("police", s);
        (data.police_loops || []).forEach((coords, i) => addUnit("police", coords, {offset: i * 900}));
        fireShown = true;
        for (const s of data.fire_stations || []) stationMarker("fire", s);
        (data.fire_loops || []).forEach((coords, i) => addUnit("fire", coords, {offset: i * 700}));
      }
      // A hand on the map wins: dragging or zooming pauses the camera for a while.
      const hold = () => { cam.userUntil = Date.now() + 12_000; };
      map.on("dragstart", hold);
      map.on("wheel", hold);
      cancelAnimationFrame(raf);
      raf = requestAnimationFrame(tick);
      sync();
      await Promise.all([...trips.values()].map((t) => t.ready));
    })();
    return loading;
  }

  // The desk's flyToFocus asks first: the response owns the camera while a step plays or a vehicle is on its way.
  // A call about an incident with no vehicle on the way still gets a short look, then the camera goes back.
  function directs(incident, bounds) {
    if (still) return false;
    if (busy()) return true;
    const active = activeTrips();
    if (!active.length) return false;
    if (!active.some((t) => t.incident === incident)) cue([{move: () => frame(bounds, {maxZoom: 15, duration: 2400}), hold: 6000}]);
    return true;
  }

  // The snapshot's opening view: the main incident, the stations that answered it and the vehicles on their way nearby.
  function overview() {
    const desk = deskIncidents();
    if (!desk.length) return fitCity(0);
    const rung = (d) => d.inc.agencies?.length || 0;
    const main = desk.map((d) => ({d, f: incidentFacts(d.id)}))
      .sort((x, y) => SEV_RANK[x.f.severity] - SEV_RANK[y.f.severity] || rung(y.d) - rung(x.d))[0].d;
    const home = pointAt(main);
    const points = [home];
    for (const t of trips.values()) {
      if (!t.p || t.superseded) continue;
      const ends = [t.p.coords[0], t.p.coords.at(-1)];
      if (t.incident === main.id || ends.some((e) => meters(e, home) < NEARBY_M)) points.push(...ends);
    }
    frameAround(points, 15.4, {duration: 0, pad: 0.003});
  }

  return {init, sync, addLayers, directs, overview};
})();
