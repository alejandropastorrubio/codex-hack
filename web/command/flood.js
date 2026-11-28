"use strict";

/* Satellite flood extent: the real EOS-RS Flood Proxy Map of Bangkok, Sentinel-1 radar of 27 September 2026
   (flood-extent.json, built by scripts/build_flood_extent.py). It is a past observation, never live conditions,
   and a place without blue is "not detected", not "dry": radar misses water between buildings.
   command.js calls satFlood.add() from addLayers(), so the layer comes back after every theme switch. */

const satFlood = (() => {
  let data = null;
  const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const date = (iso) => { const [y, m, d] = iso.split("-").map(Number); return `${d} ${MONTHS[m - 1]} ${y}`; };

  fetch("flood-extent.json")
    .then((r) => (r.ok ? r.json() : Promise.reject(new Error(`flood-extent.json ${r.status}`))))
    .then((d) => { data = d; caption(); if (state.mapReady) add(); })
    .catch((err) => console.warn("Satellite flood extent unavailable:", err.message));

  function caption() {
    const s = data.source;
    const el = document.getElementById("flood-source");
    if (!el) return;
    // This caption is also the CC BY credit for the layer.
    el.innerHTML = `Satellite flood extent · ${date(s.observed)} · past event, not live<br><a href="${s.url}" target="_blank" rel="noopener">EOS-RS, Copernicus Sentinel-1</a> · ${s.licence}`;
    el.title = `${s.name}. ${s.caveat} ${s.licence}: ${s.credit}.`;
    el.hidden = false;
  }

  // Under the basemap's roads and labels, and under the grid, zones, call points and pins.
  function beforeId() {
    const layers = map.getStyle().layers;
    return layers.find((l) => /^(tunnel|road|bridge)_/.test(l.id) || l.type === "symbol")?.id;
  }

  function add() {
    if (!data || !map || map.getSource("flood-extent")) return;
    const light = state.theme === "light";
    map.addSource("flood-extent", {type: "geojson", data});
    const before = beforeId();
    map.addLayer({id: "flood-extent", type: "fill", source: "flood-extent", filter: ["!", ["has", "footprint"]], paint: {
      "fill-color": light ? "#3f7fd0" : "#3d8fe0",
      "fill-opacity": ["interpolate", ["linear"], ["zoom"], 9, light ? 0.38 : 0.3, 15, light ? 0.3 : 0.34],
      "fill-antialias": true,
    }}, before);
    // The area the radar covered: outside it there is no observation at all.
    map.addLayer({id: "flood-footprint", type: "line", source: "flood-extent", filter: ["has", "footprint"], maxzoom: 12, paint: {
      "line-color": light ? "#3f7fd0" : "#3d8fe0", "line-width": 1, "line-dasharray": [4, 3], "line-opacity": 0.45,
    }}, before);
  }

  return {add, get source() { return data?.source; }};
})();
