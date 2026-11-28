"use strict";

/* Simulated fleet on real streets (fleet.json, built by scripts/build_fleet.py), and the story of the desk's incident told
   on the map. Stations are real OpenStreetMap features; the police cars and fire trucks are simulated, never real units.

   Each step follows the recorded agency statuses of the desk's incident, and the camera goes where the step happens:
   - police rung       -> close-up on the nearest police station (a blue beacon), then the station and the incident,
                          joined by the alert line;
   - rescue requested  -> close-up on the nearest fire station (a red beacon with its alarm), then the station and the
                          incident;
   - rescue accepted   -> the route is drawn, one truck leaves that station with its siren on and the camera follows it.
                          It takes the minutes the responder said: an estimate, never a confirmed arrival. */

const fleet = (() => {
  const PATROL_SPEED = 13;      // m/s, about 47 km/h: visibly moving at street zoom without racing
  const SHOW_FROM_ZOOM = 11.5;  // vehicles and stations hide on the city overview and the globe
  const CLOSE_ZOOM = 16.4;      // the close-up on a station
  const FOLLOW_EVERY = 2400;    // ms between camera moves while following the truck
  let data = null;
  let loading = null;
  let raf = 0;
  let lastFrame = 0;
  let lastDash = 0;
  let dashStep = 0;
  const units = [];
  const stationMarkers = new Map();
  const beacons = {};
  const links = {};
  const story = {incident: null, seen: new Set(), dispatch: null, police: null, fire: null};
  const cam = {token: 0, until: 0, userUntil: 0, lastFollow: 0};
  // Simulated data is a still snapshot: the story is drawn as it stands, without camera moves or sound.
  const still = MODE === "replay";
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
  // A cue is a short sequence of shots with hold times. A newer cue replaces the one playing; while one plays,
  // or while the user is moving the map, nothing else moves the camera.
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
    u.ringMarker?.setLngLat(lngLat);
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

  // A beacon is the station's big circular marker while it takes part in the incident.
  function beacon(kind, s, distance) {
    if (beacons[kind]?.name === s.name) return beacons[kind];
    beacons[kind]?.marker.remove();
    const el = document.createElement("div");
    el.className = `beacon ${kind}`;
    el.innerHTML = `<div class="beacon-body">
      <span class="beacon-ring"></span><span class="beacon-ring"></span><span class="beacon-ring"></span>
      <span class="beacon-disc"><svg viewBox="0 0 24 24" aria-hidden="true">${kind === "police" ? BADGE : FIRE}</svg></span>
      <span class="beacon-tag"><span class="beacon-kind">${kind === "police" ? "Police station" : "Fire &amp; rescue station"} · ${fmtKm(distance)}</span><b class="beacon-name"></b><span class="beacon-status"></span></span>
    </div>`;
    el.querySelector(".beacon-name").textContent = s.name;
    el.title = s.nameTh ? `${s.name} · ${s.nameTh}` : s.name;
    const marker = new maplibregl.Marker({element: el}).setLngLat(lngLatOf(s)).addTo(map);
    stationMarker(kind, s).el.classList.add("is-beacon");
    beacons[kind] = {name: s.name, el, marker, status: el.querySelector(".beacon-status")};
    return beacons[kind];
  }
  function setBeacon(kind, text, mode) {
    const b = beacons[kind];
    if (!b) return;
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
    const police = light ? "#2f6bde" : "#7aa8ff";
    const fire = light ? "#d63a3f" : "#ff6a50";
    const casing = light ? "#ffffff" : "#0b1719";
    // The alert lines: straight, dashed and flowing, from the incident to each station that was rung.
    map.addLayer({id: "fleet-links-casing", type: "line", source: "fleet-links", layout: {"line-cap": "round"}, paint: {
      "line-color": casing, "line-width": 7, "line-opacity": ["case", ["get", "active"], 0.8, 0.35],
    }});
    map.addLayer({id: "fleet-links", type: "line", source: "fleet-links", layout: {"line-cap": "butt"}, paint: {
      "line-color": ["match", ["get", "kind"], "police", police, fire],
      "line-width": 3.5, "line-opacity": ["case", ["get", "active"], 1, 0.35], "line-dasharray": [0, 4, 3],
    }});
    // The truck's route: driven part solid, the part ahead dashed and flowing towards the incident.
    map.addLayer({id: "fleet-route-casing", type: "line", source: "fleet-route", layout: {"line-cap": "round", "line-join": "round"}, paint: {
      "line-color": casing, "line-width": 11, "line-opacity": 0.9,
    }});
    map.addLayer({id: "fleet-route-done", type: "line", source: "fleet-route", filter: ["==", ["get", "part"], "done"], layout: {"line-cap": "round", "line-join": "round"}, paint: {
      "line-color": fire, "line-width": 6, "line-opacity": 0.55,
    }});
    map.addLayer({id: "fleet-route-ahead", type: "line", source: "fleet-route", filter: ["==", ["get", "part"], "ahead"], layout: {"line-join": "round"}, paint: {
      "line-color": fire, "line-width": 6, "line-dasharray": [0, 4, 3],
    }});
    renderLines();
  }
  function renderLines() {
    if (!state.mapReady || !map.getSource("fleet-links")) return;
    map.getSource("fleet-links").setData({type: "FeatureCollection", features: Object.entries(links).map(([kind, l]) => line(l.coords, {kind, active: l.active}))});
    const d = story.dispatch;
    if (!d?.unit) { map.getSource("fleet-route").setData(EMPTY); return; }
    const p = d.unit.p;
    const drawn = p.total * Math.min(1, (Date.now() - d.drawFrom) / 1400); // the route draws itself from the station
    map.getSource("fleet-route").setData({type: "FeatureCollection", features: [
      line(slice(p, 0, Math.min(d.unit.pos, drawn)), {part: "done"}),
      line(slice(p, d.unit.pos, drawn), {part: "ahead"}),
    ].filter((f) => f.geometry.coordinates.length > 1)});
  }
  // Flowing dashes: step through dash patterns (the MapLibre animated-line technique).
  const DASH = [[0, 4, 3], [0.5, 4, 2.5], [1, 4, 2], [1.5, 4, 1.5], [2, 4, 1], [2.5, 4, 0.5], [3, 4, 0], [0, 0.5, 3, 3.5], [0, 1, 3, 3], [0, 1.5, 3, 2.5], [0, 2, 3, 2], [0, 2.5, 3, 1.5], [0, 3, 3, 1], [0, 3.5, 3, 0.5]];
  function flowDashes() {
    dashStep = (dashStep + 1) % DASH.length;
    for (const id of ["fleet-links", "fleet-route-ahead"]) if (map.getLayer(id)) map.setPaintProperty(id, "line-dasharray", DASH[dashStep]);
  }

  /* ---------- the ETA ring ---------- */
  function ringEl() {
    const el = document.createElement("div");
    el.className = "eta-ring";
    el.innerHTML = `<div class="eta-body"><svg viewBox="0 0 72 72" aria-hidden="true"><circle class="eta-track" cx="36" cy="36" r="31"/><circle class="eta-prog" cx="36" cy="36" r="31" pathLength="100"/></svg>
      <span class="eta-text"><b class="eta-time"></b><small class="eta-unit">min left</small></span></div>`;
    return el;
  }
  function renderRing(u) {
    const d = u.dispatch;
    const left = Math.max(0, d.acceptedAt + d.durationMs - Date.now());
    // The same countdown as the response steps in the situation panel (a sped-up replay counts down faster).
    const k = 1 - left / d.durationMs;
    const time = left > 0 ? `${Math.floor(left / 60000)}:${String(Math.floor((left % 60000) / 1000)).padStart(2, "0")}` : "Due";
    if (u.ringTime.textContent !== time) {
      u.ringTime.textContent = time;
      u.ringUnit.textContent = left > 0 ? "min left" : "estimate";
    }
    u.ringProg.style.strokeDashoffset = String(100 - k * 100);
    u.ring.classList.toggle("is-due", left === 0);
    u.el.classList.toggle("is-due", left === 0);
    return left;
  }

  /* ---------- story ---------- */
  function deskIncident() {
    const calls = focusCalls().filter((c) => c.place?.lat != null);
    if (!calls.length) return null;
    // Once a story has started on the map it stays with its incident.
    let id = story.incident && calls.some((c) => c.incident === story.incident) ? story.incident : null;
    if (!id) {
      // The most severe incident; between equals, the one whose response has gone furthest (most agencies rung).
      const ids = [...new Set(calls.map((c) => c.incident))];
      const rung = (x) => state.incidents[x]?.agencies?.length || 0;
      id = ids.map((x) => ({x, f: incidentFacts(x)}))
        .sort((a, b) => SEV_RANK[a.f.severity] - SEV_RANK[b.f.severity] || rung(b.x) - rung(a.x))[0].x;
    }
    const c = calls.find((x) => x.incident === id);
    return {id, point: [c.place.lng, c.place.lat], inc: state.incidents[id] || {agencies: []}};
  }

  const POLICE_TEXT = {
    ringing: () => "Calling the duty officer…", in_briefing: (a) => `Briefing ${a.name || "the officer"}`,
    accepted: (a) => `${a.name || "Officer"} accepted${a.eta != null ? ` · ${a.eta} min` : ""}`,
    handed_over: () => "Handed to rescue", declined: () => "Declined", unanswered: () => "No answer",
  };
  const FIRE_TEXT = {
    // Short: "Needs a boat and a pump" -> "Alarm · boat and pump".
    ringing: (a) => (a.requested_by?.reason ? `Alarm · ${a.requested_by.reason.replace(/^needs\s+/i, "").replace(/\b(?:a|an|the)\s+/gi, "")}` : "Alarm"),
    in_briefing: (a) => `Briefing ${a.name || "the crew"}`,
    accepted: (a) => `On the way${a.eta != null ? ` · ~${a.eta} min` : ""}`,
    declined: () => "Declined", unanswered: () => "No answer", no_unit: () => "No unit free",
  };
  const modeOf = (status) => (status === "ringing" ? "alert" : status === "in_briefing" ? "talk" : "calm");

  function sync() {
    if (!data || !state.mapReady) return;
    const desk = deskIncident();
    if (!desk) return;
    if (story.incident !== desk.id) Object.assign(story, {incident: desk.id, seen: new Set()});
    const agencies = desk.inc.agencies || [];
    const police = agencies.find((a) => a.agency === "police");
    const rescue = agencies.find((a) => a.agency === "rescue" || a.agency === "fire");
    const fresh = [];
    const first = (key) => !story.seen.has(key) && story.seen.add(key);

    if (police && police.status !== "no_unit" && data.police_stations?.length) {
      const near = story.police ||= nearest(data.police_stations, desk.point);
      beacon("police", near.s, near.d);
      setBeacon("police", (POLICE_TEXT[police.status] || (() => "Police alerted"))(police), modeOf(police.status));
      links.police = {coords: [desk.point, lngLatOf(near.s)], active: police.status === "ringing" || police.status === "in_briefing"};
      if (first("police")) fresh.push("police");
      if (police.status === "in_briefing" && first("police:talk")) fresh.push("talk");
    }
    if (rescue && data.fire_stations?.length) {
      const near = story.fire ||= nearest(data.fire_stations, desk.point);
      if (first("fire")) {
        fresh.push("fire");
        for (const s of data.fire_stations) stationMarker("fire", s);
        (data.fire_loops || []).forEach((coords, i) => addUnit("fire", coords, {offset: i * 700}));
      }
      beacon("fire", near.s, near.d);
      setBeacon("fire", (FIRE_TEXT[rescue.status] || (() => "Rescue alerted"))(rescue), modeOf(rescue.status));
      links.fire = rescue.status === "accepted" ? undefined : {coords: [desk.point, lngLatOf(near.s)], active: rescue.status !== "declined"};
      if (!links.fire) delete links.fire;
      if (rescue.status === "in_briefing" && first("fire:talk")) fresh.push("talk");
      if (rescue.status === "accepted" && rescue.eta != null && first("dispatch")) { fresh.push("dispatch"); dispatch(desk, rescue, near); }
    }
    renderLines();

    // Several steps can arrive at once (a dashboard opened mid-incident): play the latest one only.
    const step = fresh.includes("dispatch") ? "dispatch" : fresh.includes("fire") ? "fire" : fresh.includes("police") ? "police" : fresh.at(-1);
    if (step === "police") {
      play("police");
      const s = lngLatOf(story.police.s);
      cue([{move: closeUp(s), hold: 4400}, {move: frameOn([s, desk.point], 15.8, {pad: 0.004}), hold: 3000}]);
    } else if (step === "fire") {
      play("alarm");
      const s = lngLatOf(story.fire.s);
      cue([{move: closeUp(s), hold: 4800}, {move: frameOn([s, desk.point], 15.8, {pad: 0.004}), hold: 3000}]);
    } else if (step === "talk") play("blip");
  }

  async function dispatch(desk, rescue, near) {
    story.dispatch = {incident: desk.id};
    const coords = await routeTo(lngLatOf(near.s), desk.point);
    const acceptedAt = rescue.history?.find((h) => h.status === "accepted")?.at || Date.now();
    // The responder's minutes, scaled like the rest of a sped-up replay.
    const durationMs = rescue.eta * 60_000;
    const unit = addUnit("fire", coords, {loop: false, speed: 0});
    unit.el.classList.add("dispatched");
    unit.dispatch = {acceptedAt, durationMs};
    // The countdown rides on its own marker above the truck, so it stays upright while the truck turns.
    unit.ring = ringEl();
    unit.ringTime = unit.ring.querySelector(".eta-time");
    unit.ringUnit = unit.ring.querySelector(".eta-unit");
    unit.ringProg = unit.ring.querySelector(".eta-prog");
    unit.ringMarker = new maplibregl.Marker({element: unit.ring, anchor: "bottom", offset: [0, -22]}).setLngLat(coords[0]).addTo(map);
    renderRing(unit);
    Object.assign(story.dispatch, {unit, drawFrom: still ? 0 : Date.now(), due: false});
    play("chime");
    setTimeout(() => play("siren", 9), 500);
    story.dispatch.sirenAt = Date.now() + 25_000;
    cue([{move: frameOn(coords, 15.8, {pad: 0.003}), hold: 3600}]);
  }

  // A route from the station to the incident: the prebuilt one when the incident is where it was built for,
  // otherwise the public OSRM router, otherwise a straight line (still drawn honestly as an estimate).
  async function routeTo(from, to) {
    const prebuilt = data.dispatch_routes?.find((r) => meters(r.coords.at(-1), to) < 400 && meters(r.coords[0], from) < 400);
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

  // While the truck drives in, the camera keeps the truck and the incident in view and closes in as it gets near.
  function follow() {
    const d = story.dispatch;
    if (still || !d?.unit || busy() || Date.now() < cam.userUntil || d.due) return;
    if (Date.now() - cam.lastFollow < FOLLOW_EVERY) return;
    cam.lastFollow = Date.now();
    const p = d.unit.p;
    frameAround([at(p, d.unit.pos).lngLat, p.coords.at(-1)], 16.6, {duration: FOLLOW_EVERY + 200, ease: true, pad: 0.0016});
  }

  function tick(t) {
    raf = requestAnimationFrame(tick);
    if (t - lastDash > 70) { lastDash = t; if (state.mapReady) flowDashes(); }
    if (t - lastFrame < 33) return; // about 30 frames a second is plenty for cars
    const dt = Math.min(0.2, (t - (lastFrame || t)) / 1000);
    lastFrame = t;
    const visible = map.getZoom() >= SHOW_FROM_ZOOM;
    document.body.classList.toggle("fleet-hidden", !visible);
    for (const u of units) {
      if (u.dispatch) {
        const k = Math.min(1, (Date.now() - u.dispatch.acceptedAt) / u.dispatch.durationMs);
        u.pos = u.p.total * k;
        const left = renderRing(u);
        const d = story.dispatch;
        if (left === 0 && !d.due) {
          d.due = true;
          play("chime");
          u.ringMarker.setOffset([-64, 34]); // beside the incident's pins, not over their labels
          cue([{move: frameOn([u.p.coords.at(-1)], 16.4, {pad: 0.0012}), hold: 3000}]);
        } else if (left > 0 && !still && Date.now() > d.sirenAt) {
          d.sirenAt = Date.now() + 25_000;
          play("siren", 3);
        }
      } else if (visible) {
        u.pos += u.speed * dt;
        if (u.loop) u.pos %= u.p.total;
      }
      if (visible || u.dispatch) place(u);
    }
    if (story.dispatch?.unit) { renderLines(); follow(); }
  }

  async function init() {
    if (loading) return loading;
    loading = (async () => {
      try {
        const res = await fetch("fleet.json", {cache: "no-store"});
        if (!res.ok) return;
        data = await res.json();
      } catch { return; }
      for (const s of data.police_stations || []) stationMarker("police", s);
      (data.police_loops || []).forEach((coords, i) => addUnit("police", coords, {offset: i * 900}));
      // A hand on the map wins: dragging or zooming pauses the camera for a while.
      const hold = () => { cam.userUntil = Date.now() + 12_000; };
      map.on("dragstart", hold);
      map.on("wheel", hold);
      cancelAnimationFrame(raf);
      raf = requestAnimationFrame(tick);
      sync();
    })();
    return loading;
  }

  // The desk's flyToFocus asks first: the story owns the camera while a step plays or a truck is on its way.
  // A call about another incident still gets a short look, then the camera goes back to the truck.
  function directs(incident, bounds) {
    if (still) return false;
    if (busy() && incident === story.incident) return true;
    if (!story.dispatch?.unit || story.dispatch.due) return busy();
    if (incident !== story.dispatch.incident) cue([{move: () => frame(bounds, {maxZoom: 15, duration: 2400}), hold: 6000}]);
    return true;
  }

  // The opening view of the snapshot: the desk's main incident with the stations that answered it, framed at once.
  function overview() {
    const desk = deskIncident();
    if (!desk) return fitCity(0);
    const points = [desk.point, ...[story.police, story.fire].filter(Boolean).map((n) => lngLatOf(n.s))];
    frameAround(points, 15.4, {duration: 0, pad: 0.004});
  }

  return {init, sync, addLayers, directs, overview};
})();
