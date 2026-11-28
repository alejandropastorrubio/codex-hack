"use strict";

/* Simulated fleet on real streets (fleet.json, built by scripts/build_fleet.py).
   Stations are real OpenStreetMap features; the police cars and fire trucks are simulated, never real units.
   Story on the map, driven by the recorded agency statuses of the desk's incident:
   - police rung        -> the camera shows the nearest police station and the incident;
   - rescue requested   -> fire trucks join the patrols and the nearest fire station is shown;
   - rescue accepted    -> one truck leaves that station with its siren on and drives to the incident,
                           taking the minutes the responder said (their estimate; arrival is never confirmed here). */

const fleet = (() => {
  const PATROL_SPEED = 13;      // m/s, about 47 km/h: visibly moving at street zoom without racing
  const SHOW_FROM_ZOOM = 11.5;  // vehicles and stations hide on the city overview and the globe
  let data = null;
  let loading = null;
  let raf = 0;
  let lastFrame = 0;
  const units = [];
  const stationMarkers = new Map();
  const story = {incident: null, police: false, fire: false, dispatch: null};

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
    u.labelMarker?.setLngLat(lngLat);
  }

  const SHIELD = '<path d="M12 3l7 3v5c0 4.5-3 8.3-7 10-4-1.7-7-5.5-7-10V6z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/>';
  const FLAME = '<path d="M12 3c1 3.2 4.8 5 4.8 9.6A4.8 4.8 0 017.2 12.6c0-2.2 1.2-3.6 2.4-4.8.2 1.6 1 2.6 2 3 .4-2.6.2-5.3.4-7.8z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/>';
  function stationMarker(kind, s) {
    const key = `${kind}:${s.name}`;
    if (stationMarkers.has(key)) return stationMarkers.get(key);
    const el = document.createElement("div");
    el.className = `station ${kind}`;
    el.title = s.nameTh ? `${s.name} · ${s.nameTh}` : s.name;
    el.innerHTML = `<span class="station-icon"><svg viewBox="0 0 24 24">${kind === "police" ? SHIELD : FLAME}</svg></span><span class="station-label" hidden></span>`;
    const marker = new maplibregl.Marker({element: el}).setLngLat([s.lng, s.lat]).addTo(map);
    const entry = {el, marker, label: el.querySelector(".station-label")};
    stationMarkers.set(key, entry);
    return entry;
  }
  function highlight(kind, s, text) {
    for (const [key, m] of stationMarkers) if (key.startsWith(`${kind}:`)) { m.el.classList.remove("is-key"); m.label.hidden = true; }
    const m = stationMarker(kind, s);
    m.el.classList.add("is-key");
    m.label.textContent = text;
    m.label.hidden = false;
  }

  function nearest(list, [lng, lat]) {
    return list.map((s) => ({s, d: meters([lng, lat], [s.lng, s.lat])})).sort((a, b) => a.d - b.d)[0];
  }
  const fmtKm = (m) => (m < 1000 ? `${Math.round(m / 10) * 10} m` : `${(m / 1000).toFixed(1)} km`);
  function frameAround(points, maxZoom = 15.2) {
    const lngs = points.map((p) => p[0]), lats = points.map((p) => p[1]);
    const pad = 0.0025;
    frame([[Math.min(...lngs) - pad, Math.min(...lats) - pad], [Math.max(...lngs) + pad, Math.max(...lats) + pad]], {maxZoom, duration: 2600});
  }

  // A route from the station to the incident: the prebuilt one when the incident is where it was built for,
  // otherwise the public OSRM router, otherwise a straight line (still drawn honestly as an estimate).
  async function routeTo(from, to) {
    const prebuilt = data.dispatch_routes?.find((r) => meters(r.coords.at(-1), to) < 400 && meters(r.coords[0], from) < 400);
    if (prebuilt) return [...prebuilt.coords, to];
    try {
      const url = `https://router.project-osrm.org/route/v1/driving/${from[0]},${from[1]};${to[0]},${to[1]}?overview=full&geometries=geojson`;
      const res = await fetch(url);
      const json = await res.json();
      const coords = json.routes?.[0]?.geometry?.coordinates;
      if (coords?.length > 1) return [...coords, to];
    } catch { /* offline: fall back to a straight line */ }
    return [from, to];
  }

  function deskIncident() {
    const calls = focusCalls().filter((c) => c.place?.lat != null);
    if (!calls.length) return null;
    const ids = [...new Set(calls.map((c) => c.incident))];
    const ranked = ids.map((id) => ({id, f: incidentFacts(id)})).sort((a, b) => SEV_RANK[a.f.severity] - SEV_RANK[b.f.severity]);
    const id = ranked[0].id;
    const c = calls.find((x) => x.incident === id);
    return {id, point: [c.place.lng, c.place.lat], inc: state.incidents[id] || {agencies: []}};
  }

  function sync() {
    if (!data || !state.mapReady) return;
    const desk = deskIncident();
    if (!desk) return;
    if (story.incident !== desk.id) Object.assign(story, {incident: desk.id, police: false, fire: false});
    const lines = desk.inc.agencies || [];
    const police = lines.find((a) => a.agency === "police");
    const rescue = lines.find((a) => a.agency === "rescue" || a.agency === "fire");

    if (police && police.status !== "no_unit" && !story.police && data.police_stations?.length) {
      story.police = true;
      const near = nearest(data.police_stations, desk.point);
      highlight("police", near.s, `${near.s.name} · ${fmtKm(near.d)}`);
      frameAround([desk.point, [near.s.lng, near.s.lat]]);
    }
    if (rescue && !story.fire && data.fire_stations?.length) {
      story.fire = true;
      for (const s of data.fire_stations) stationMarker("fire", s);
      (data.fire_loops || []).forEach((coords, i) => addUnit("fire", coords, {offset: i * 700}));
      const near = nearest(data.fire_stations, desk.point);
      highlight("fire", near.s, `${near.s.name} · ${fmtKm(near.d)}`);
      frameAround([desk.point, [near.s.lng, near.s.lat]]);
    }
    if (rescue?.status === "accepted" && rescue.eta != null && story.dispatch?.incident !== desk.id) dispatch(desk, rescue);
  }

  async function dispatch(desk, rescue) {
    story.dispatch = {incident: desk.id};
    const near = nearest(data.fire_stations, desk.point);
    const from = [near.s.lng, near.s.lat];
    const coords = await routeTo(from, desk.point);
    const acceptedAt = rescue.history?.find((h) => h.status === "accepted")?.at || Date.now();
    // The responder's minutes, scaled like the rest of a sped-up replay.
    const durationMs = (rescue.eta * 60_000) / (state.feed === "replay" ? SPEED : 1);
    const unit = addUnit("fire", coords, {loop: false, speed: 0});
    unit.el.classList.add("dispatched");
    unit.dispatch = {acceptedAt, durationMs, name: rescue.name || "Rescue center"};
    // The label rides on its own marker so it stays upright while the truck turns.
    const label = document.createElement("div");
    label.className = "vehicle-label";
    unit.label = label;
    unit.labelMarker = new maplibregl.Marker({element: label, anchor: "top", offset: [0, 24]}).setLngLat(coords[0]).addTo(map);
    story.dispatch.unit = unit;
    frameAround(coords, 15.4);
  }

  function tick(t) {
    raf = requestAnimationFrame(tick);
    if (t - lastFrame < 33) return; // about 30 frames a second is plenty for cars
    const dt = Math.min(0.2, (t - (lastFrame || t)) / 1000);
    lastFrame = t;
    const visible = map.getZoom() >= SHOW_FROM_ZOOM;
    document.body.classList.toggle("fleet-hidden", !visible);
    for (const u of units) {
      if (u.dispatch) {
        const k = Math.min(1, (Date.now() - u.dispatch.acceptedAt) / u.dispatch.durationMs);
        u.pos = u.p.total * k;
        const left = Math.max(0, u.dispatch.acceptedAt + u.dispatch.durationMs - Date.now());
        u.label.textContent = left > 0 ? `${u.dispatch.name} · ${Math.floor(left / 60000)}:${String(Math.floor((left % 60000) / 1000)).padStart(2, "0")}` : `${u.dispatch.name} · due now`;
        u.el.classList.toggle("is-due", left === 0);
      } else if (visible) {
        u.pos += u.speed * dt * (state.feed === "replay" ? Math.min(SPEED, 3) : 1);
        if (u.loop) u.pos %= u.p.total;
      }
      if (visible || u.dispatch) place(u);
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
      for (const s of data.police_stations || []) stationMarker("police", s);
      (data.police_loops || []).forEach((coords, i) => addUnit("police", coords, {offset: i * 900}));
      cancelAnimationFrame(raf);
      raf = requestAnimationFrame(tick);
      sync();
    })();
    return loading;
  }

  // Any unit on its way keeps the camera: later calls to the desk do not pull the view away from it.
  const isDispatching = () => Boolean(story.dispatch);
  // Frame the truck's remaining route and the incident.
  function reframe() {
    const u = story.dispatch?.unit;
    if (!u) return;
    const ahead = u.p.coords.filter((_, i) => u.p.cum[i] >= u.pos);
    frameAround([at(u.p, u.pos).lngLat, ...ahead], 15.4);
  }

  return {init, sync, isDispatching, reframe};
})();
