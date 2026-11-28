"use strict";

/* Satellite flood extent: the real EOS-RS Flood Proxy Map of Bangkok, Sentinel-1 radar of 27 September 2026
   (flood-extent.json, built by scripts/build_flood_extent.py; past the radar footprint the blue is simulated by
   scripts/extend_flood_extent.py). It is a past observation, never live conditions,
   and a place without blue is "not detected", not "dry": radar misses water between buildings.
   command.js calls satFlood.add() from addLayers(), so the layer comes back after every theme switch. */

const satFlood = (() => {
  let data = null;
  const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const date = (iso) => { const [y, m, d] = iso.split("-").map(Number); return `${d} ${MONTHS[m - 1]} ${y}`; };

  fetch("flood-extent.json?v=202611282345")
    .then((r) => (r.ok ? r.json() : Promise.reject(new Error(`flood-extent.json ${r.status}`))))
    .then((d) => { data = d; tag(); if (state.mapReady) add(); })
    .catch((err) => console.warn("Satellite flood extent unavailable:", err.message));

  /* Simulated "live" look: patches rise and recede over time instead of sitting still. It is a visual effect on the
     same polygons (no new water anywhere); the attribution says so. Each patch gets a level from a smooth noise field
     over its position, and each of a few regions has its own water level that drifts up and down. A patch shows when
     its region's level is above its own, so wet areas grow and shrink together rather than blinking at random. */
  const LEVELS = 16, REGIONS = 4, TICK_MS = 400;
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let timer = null;

  function tag() {
    let seed = 7;
    const rand = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
    for (const f of data.features) {
      if (f.properties.footprint) continue;
      const [x, y] = f.geometry.coordinates[0][0];
      const n = (Math.sin(x * 61 + 1.3) + Math.sin(y * 47 + 0.4) + Math.sin((x + y) * 113) * 0.6 + Math.sin((x - y) * 191) * 0.4) / 3;
      const level = Math.min(0.999, Math.max(0, 0.5 + 0.5 * n + (rand() - 0.5) * 0.25));
      // About 45% of the patches never recede, so the map is never close to empty.
      const region = (x > 100.52 ? 1 : 0) + (y > 13.74 ? 2 : 0);
      f.properties.k = rand() < 0.45 ? -1 : region * LEVELS + Math.floor(level * LEVELS);
    }
  }

  // Visibility (0 to 1) of every level in every region at time t, as a ["match"] on k = region * LEVELS + level.
  function visibility(t) {
    const out = ["match", ["get", "k"]];
    for (let r = 0; r < REGIONS; r++) {
      // Water level between ~0.2 and ~1.1, on two waves (about 19 s and 8 s) with a different phase per region.
      const w = 0.65 + 0.32 * Math.sin(t / 3 + r * 1.7) + 0.14 * Math.sin(t / 1.3 + r * 2.9);
      for (let l = 0; l < LEVELS; l++) {
        const v = 0.12 + 0.88 * Math.max(0, Math.min(1, (w - l / LEVELS) * 6)); // dims, never fully gone
        out.push(r * LEVELS + l, +v.toFixed(2));
      }
    }
    out.push(1); // patches that never recede (k = -1)
    return out;
  }

  function opacity(light, t) {
    const v = reduced ? 1 : visibility(t);
    return ["interpolate", ["linear"], ["zoom"], 9, ["*", light ? 0.38 : 0.3, v], 15, ["*", light ? 0.3 : 0.34, v]];
  }

  function animate() {
    clearInterval(timer);
    if (reduced) return;
    const t0 = performance.now() - 4000; // start mid-wave, so the map is already moving in the first seconds
    timer = setInterval(() => {
      if (!map.getLayer("flood-extent") || document.hidden) return;
      map.setPaintProperty("flood-extent", "fill-opacity", opacity(state.theme === "light", (performance.now() - t0) / 1000));
    }, TICK_MS);
  }

  // Under the basemap's roads and labels, and under the grid, zones, call points and pins.
  function beforeId() {
    const layers = map.getStyle().layers;
    return layers.find((l) => /^(tunnel|road|bridge)_/.test(l.id) || l.type === "symbol")?.id;
  }

  function add() {
    if (!data || !map || map.getSource("flood-extent")) return;
    const light = state.theme === "light";
    // The CC BY credit sits in the map's attribution (the "i" button), not in a caption over the map.
    const s = data.source;
    map.addSource("flood-extent", {type: "geojson", data,
      attribution: `Flood extent ${date(s.observed)}, past event replayed as a simulated live view: <a href="${s.url}" target="_blank" rel="noopener">EOS-RS, Copernicus Sentinel-1</a> · ${s.licence}${s.simulated ? " · outside the dashed radar footprint: simulated" : ""}`});
    const before = beforeId();
    map.addLayer({id: "flood-extent", type: "fill", source: "flood-extent", filter: ["!", ["has", "footprint"]], paint: {
      "fill-color": light ? "#3f7fd0" : "#3d8fe0",
      "fill-opacity": opacity(light, 4),
      "fill-opacity-transition": {duration: TICK_MS, delay: 0},
      "fill-antialias": true,
    }}, before);
    animate();
    // The area the radar covered: outside it there is no observation at all.
    map.addLayer({id: "flood-footprint", type: "line", source: "flood-extent", filter: ["has", "footprint"], maxzoom: 12, paint: {
      "line-color": light ? "#3f7fd0" : "#3d8fe0", "line-width": 1, "line-dasharray": [4, 3], "line-opacity": 0.45,
    }}, before);
  }

  return {add, get source() { return data?.source; }};
})();
