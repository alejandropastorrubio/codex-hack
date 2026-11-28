"use strict";

const HAT_YAI = [7.0086, 100.4747];
const PROJECT_EXTENT = [100.25, 6.82, 100.65, 7.25];
const WORLD_BOUNDS = [[-85, -180], [85, 180]];
const TOP_DISTRICTS = 5;
const $ = (id) => document.getElementById(id);

const field = {
  observation: $("observation-select"), district: $("district-select"), flood: $("flood-toggle"),
  mapStatus: $("map-status"), reset: $("reset-map"), analysis: $("analysis-data"),
  area: $("area-value"), scope: $("area-scope"), date: $("observation-date"),
  source: $("observation-source"), sourceLink: $("source-link"), attribution: $("source-attribution"),
  product: $("product-scope"), ranking: $("district-ranking"), ranks: $("rank-list"),
  showAll: $("toggle-ranking"), unassigned: $("unassigned-area"), notes: $("data-notes"),
  selected: $("selection-status"), empty: $("empty-state"),
};

const map = L.map("map", {
  attributionControl: false, zoomControl: false,
  minZoom: 0, maxZoom: 15, scrollWheelZoom: false,
});
L.control.zoom({position: "topright", zoomInTitle: "Zoom in", zoomOutTitle: "Zoom out"}).addTo(map);
L.control.scale({position: "bottomright", imperial: false}).addTo(map);

for (const [pane, z] of [["outline", 340], ["context", 350], ["world-tiles", 360], ["flood", 370], ["districts", 430]]) {
  map.createPane(pane).style.zIndex = String(z);
}

const onlineBasemap = $("online-basemap");
const basemapStatus = $("basemap-status");
const osmCredit = $("osm-credit");
const worldTiles = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  pane: "world-tiles", noWrap: true, keepBuffer: 1,
  referrerPolicy: "strict-origin-when-cross-origin",
  attribution: '<a href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors</a>',
});
L.control.attribution({prefix: false}).addTo(map);
const outlineRenderer = L.canvas({pane: "outline"});
const contextRenderer = L.canvas({pane: "context"});
const floodRenderer = L.canvas({pane: "flood"});
const localPlaces = L.layerGroup();
map.on("zoomend", () => {
  if (map.getZoom() >= 8) localPlaces.addTo(map);
  else localPlaces.remove();
});
const dateFormatter = new Intl.DateTimeFormat("en-GB", {dateStyle: "long", timeZone: "Asia/Bangkok"});
const areaFormatter = new Intl.NumberFormat("en-GB", {maximumFractionDigits: 1, minimumFractionDigits: 1});
const byName = new Intl.Collator("en");
const districts = new Map();
const rankButtons = new Map();
const state = {observation: null, districtId: "", showAll: false, request: 0};
let floodLayer;
let extentLayer;
let localContextAvailable = false;
let tileFailure = false;

function setBasemap() {
  basemapStatus.hidden = true;
  if (onlineBasemap.checked) worldTiles.addTo(map);
  else worldTiles.remove();
  osmCredit.hidden = onlineBasemap.checked || !localContextAvailable;
}

worldTiles.on("loading", () => {
  tileFailure = false;
});
worldTiles.on("tileerror", () => {
  tileFailure = true;
});
worldTiles.on("load", () => {
  basemapStatus.textContent = "Online map detail unavailable in some areas. The offline map fills the gaps.";
  basemapStatus.hidden = !onlineBasemap.checked || !tileFailure;
});

function bounds(extent) {
  return L.latLngBounds([extent[1], extent[0]], [extent[3], extent[2]]);
}

function formatDate(day) {
  return dateFormatter.format(new Date(day + "T00:00:00+07:00"));
}

function formatArea(squareMetres) {
  if (squareMetres === 0) return "0";
  return squareMetres < 50_000 ? "<0.1" : areaFormatter.format(squareMetres / 1e6);
}

function report(message) {
  field.mapStatus.textContent = message;
  field.mapStatus.hidden = !message;
}

function showOverview() {
  map.fitBounds(bounds(state.observation?.analysisExtent || PROJECT_EXTENT), {
    padding: [24, 24], maxZoom: 12, animate: false,
  });
}

showOverview();
onlineBasemap.checked = new URLSearchParams(window.location.search).get("basemap") !== "offline";
onlineBasemap.addEventListener("change", setBasemap);
setBasemap();
$("world-view").addEventListener("click", () => map.fitBounds(WORLD_BOUNDS, {padding: [14, 14], animate: false}));

async function data(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error("Flood data request returned HTTP " + response.status);
  return response.json();
}

function showOutline(outline) {
  L.geoJSON(outline, {
    pane: "outline", renderer: outlineRenderer, interactive: false,
    style: {color: "#a9b9a6", weight: 1, fillColor: "#f0f0e4", fillOpacity: 1},
  }).addTo(map);
}

function contextStyle(feature) {
  if (feature.properties.kind === "water") {
    return {color: "#7baac0", weight: feature.properties.category === "river" ? 1.8 : 1.2, opacity: .76};
  }
  const main = ["motorway", "trunk", "primary"].includes(feature.properties.category);
  return main ? {color: "#b4966e", weight: 1.8, opacity: .78} : {color: "#baad96", weight: 1, opacity: .75};
}

function showContext(context) {
  const {features} = context;
  L.geoJSON(features.filter((item) => item.properties.kind !== "place"), {
    pane: "context", renderer: contextRenderer, interactive: false, style: contextStyle,
  }).addTo(map);
  const places = features.filter((item) => item.properties.kind === "place");
  const eligible = places.filter((item) => ["city", "town"].includes(item.properties.category));
  for (const item of eligible) {
    const [lon, lat] = item.geometry.coordinates;
    if (map.distance(HAT_YAI, [lat, lon]) > 1800) showPlace([lat, lon], item.properties.name);
  }
  localContextAvailable = true;
  osmCredit.textContent = context.source.attribution;
  osmCredit.hidden = onlineBasemap.checked;
}

function showPlace(location, name, principal = false) {
  const pane = principal ? "overlayPane" : "context";
  L.circleMarker(location, {
    pane,
    radius: principal ? 4 : 2.3, color: "#fff", weight: 1, fillColor: "#254950",
    fillOpacity: 1, interactive: false, className: principal ? "hat-yai-point" : "",
  }).addTo(principal ? map : localPlaces).bindTooltip(document.createTextNode(name), {
    pane: principal ? "tooltipPane" : "context",
    permanent: true, direction: !principal && location[1] > 100.54 ? "left" : "right",
    offset: [0, 0], className: "place-label",
  });
}

function boundaryStyle(selected, emphasized = false) {
  return {
    color: selected ? "#19545c" : "#748981", weight: selected ? 3 : emphasized ? 2 : 1.05,
    fillColor: "#eef7f6", fillOpacity: selected ? .075 : .001,
  };
}

function showDistricts(boundaries) {
  L.geoJSON(boundaries, {
    pane: "districts",
    style: () => boundaryStyle(false),
    onEachFeature(feature, layer) {
      const {id} = feature.properties;
      districts.set(id, layer);
      layer.on("click", () => selectDistrict(id, true));
      layer.on("mouseover", () => layer.setStyle(boundaryStyle(id === state.districtId, true)));
      layer.on("mouseout", () => layer.setStyle(boundaryStyle(id === state.districtId)));
    },
  }).addTo(map);
  $("district-credit").href = boundaries.source.url;
  $("district-credit").textContent = "Districts: " + boundaries.source.attribution;
  $("district-credit").hidden = false;
}

function refreshOverlay() {
  if (floodLayer) floodLayer.remove();
  if (!field.flood.checked || !state.observation) return;
  const {features} = state.observation.geojson;
  const filtered = state.districtId ? features.filter((item) => item.properties.districtId === state.districtId) : features;
  floodLayer = L.geoJSON(filtered, {
    pane: "flood", renderer: floodRenderer, interactive: false,
    style: {stroke: false, fillColor: "#147fae", fillOpacity: .79},
  }).addTo(map);
}

function refreshMetric() {
  const {summary, coverageLabel} = state.observation;
  const district = summary?.districts.find((item) => item.id === state.districtId);
  const area = district?.areaM2 ?? summary?.totalM2;
  field.area.textContent = area === undefined ? "—" : formatArea(area) + " km²";
  field.scope.textContent = district ? district.name + " · within analysis extent" : coverageLabel;
  field.empty.hidden = area !== 0;
  field.empty.textContent = district
    ? "No flood was mapped in this district within the analysis extent."
    : "No flood was mapped within the analysis extent.";
  field.selected.textContent = area === undefined ? "" : field.scope.textContent + ": " + field.area.textContent;
}

function summaryRows() {
  return state.observation?.summary?.districts || [];
}

function updateRankSelection() {
  for (const [id, row] of rankButtons) {
    row.setAttribute("aria-pressed", String(id === state.districtId));
  }
}

function renderRanking() {
  const rows = summaryRows();
  const maximum = rows[0]?.areaM2 || 1;
  const visible = state.showAll ? rows : rows.slice(0, TOP_DISTRICTS);
  rankButtons.clear();
  field.ranks.replaceChildren();
  for (const item of visible) {
    const li = document.createElement("li");
    const row = document.createElement("button");
    const label = document.createElement("span");
    const value = document.createElement("span");
    const track = document.createElement("span");
    const bar = document.createElement("span");
    row.type = "button";
    row.className = "rank-row";
    row.dataset.districtId = item.id;
    label.textContent = item.name;
    value.textContent = formatArea(item.areaM2);
    value.className = "rank-value";
    track.className = "bar-track";
    track.setAttribute("aria-hidden", "true");
    bar.className = "bar";
    bar.style.width = (100 * item.areaM2 / maximum) + "%";
    track.append(bar);
    row.append(label, value, track);
    row.setAttribute("aria-label", item.name + ", " + value.textContent + " square kilometres");
    row.addEventListener("click", () => selectDistrict(item.id, true));
    li.append(row);
    field.ranks.append(li);
    rankButtons.set(item.id, row);
  }
  updateRankSelection();
  field.showAll.hidden = rows.length <= TOP_DISTRICTS;
  field.showAll.textContent = state.showAll ? "Show top " + TOP_DISTRICTS : "Show all " + rows.length + " districts";
  const unassigned = state.observation.summary?.unassignedM2 || 0;
  field.unassigned.hidden = unassigned === 0;
  field.unassigned.textContent = formatArea(unassigned) + " km² unassigned to a district";
  field.ranking.hidden = !rows.length;
}

function selectDistrict(id, move) {
  if (id && !summaryRows().some((item) => item.id === id)) return;
  state.districtId = id;
  field.district.value = id;
  for (const [key, layer] of districts) {
    layer.setStyle(boundaryStyle(key === id));
    if (key === id) layer.bringToFront();
  }
  refreshOverlay();
  refreshMetric();
  updateRankSelection();
  if (!move) return;
  const selected = districts.get(id);
  if (selected) map.fitBounds(selected.getBounds(), {padding: [28, 28], maxZoom: 13, animate: false});
  else showOverview();
}

function commitObservation(observation) {
  state.observation = observation;
  const rows = [...summaryRows()].sort((a, b) => byName.compare(a.name, b.name));
  field.district.replaceChildren(
    new Option("Entire analysis extent", ""),
    ...rows.map((item) => new Option(item.name, item.id)),
  );
  field.district.disabled = !rows.length;
  field.flood.disabled = false;
  const day = observation.observation.date;
  field.date.dateTime = day;
  field.date.textContent = formatDate(day);
  field.sourceLink.href = observation.source.url;
  field.sourceLink.title = observation.source.name;
  field.source.hidden = false;
  field.attribution.textContent = observation.source.attribution;
  field.notes.hidden = !observation.summary;
  const product = [observation.provenance?.sensor, observation.productScope].filter(Boolean);
  field.product.textContent = product.length ? "Source product: " + product.join(" · ") : "";
  if (extentLayer) extentLayer.remove();
  extentLayer = L.rectangle(bounds(observation.analysisExtent), {
    pane: "districts", color: "#60716d", weight: 1.3,
    fill: false, dashArray: "5 4", interactive: false,
  }).addTo(map);
  const selected = rows.some((item) => item.id === state.districtId) ? state.districtId : "";
  selectDistrict(selected, true);
  renderRanking();
}

async function selectObservation(id) {
  const request = ++state.request;
  field.analysis.setAttribute("aria-busy", "true");
  report("Loading selected observation…");
  try {
    const observation = await data("/api/flood/observations/" + encodeURIComponent(id));
    if (request !== state.request) return;
    commitObservation(observation);
    report("");
  } catch {
    if (request !== state.request) return;
    if (state.observation) field.observation.value = state.observation.id;
    report("This observation could not load. The previous replay is still displayed.");
  } finally {
    if (request === state.request) field.analysis.setAttribute("aria-busy", "false");
  }
}

async function start() {
  const [world, outline, catalog, context, boundaries] = await Promise.allSettled([
    data("/world.geojson"), data("/thailand.geojson"), data("/api/flood/catalog"),
    data("/api/flood/context"), data("/api/flood/districts"),
  ]);
  if (world.status === "fulfilled") showOutline(world.value);
  if (outline.status === "fulfilled") showOutline(outline.value);
  if (context.status === "fulfilled") showContext(context.value);
  if (boundaries.status === "fulfilled") showDistricts(boundaries.value);
  showPlace(HAT_YAI, "Hat Yai", true);
  field.reset.disabled = false;

  if (catalog.status === "fulfilled" && catalog.value.observations.length) {
    const {observations, defaultId} = catalog.value;
    field.observation.replaceChildren(...observations.map((item) =>
      new Option(formatDate(item.observation.date), item.id),
    ));
    field.observation.value = defaultId;
    field.observation.disabled = observations.length < 2;
    await selectObservation(defaultId);
    if (state.observation && (context.status !== "fulfilled" || boundaries.status !== "fulfilled")) {
      report("Some local map layers are unavailable. Prepare the dashboard using the README.");
    }
    if (state.observation) return;
  }

  try {
    const replay = await data("/api/flood/replay");
    field.observation.replaceChildren(new Option(formatDate(replay.observation.date)));
    field.observation.disabled = true;
    commitObservation({...replay, analysisExtent: replay.provenance?.clipExtent || PROJECT_EXTENT});
    report("The Hat Yai replay is available. Prepare the dashboard to enable district statistics and date selection.");
  } catch {
    report("The replay could not load. Prepare the data using the README, then reload this page.");
    field.scope.textContent = "Observation unavailable";
  } finally {
    field.analysis.setAttribute("aria-busy", "false");
  }
}

field.reset.addEventListener("click", () => state.observation ? selectDistrict("", true) : showOverview());
field.flood.addEventListener("change", refreshOverlay);
field.district.addEventListener("change", () => selectDistrict(field.district.value, true));
field.observation.addEventListener("change", () => selectObservation(field.observation.value));
field.showAll.addEventListener("click", () => {
  state.showAll = !state.showAll;
  renderRanking();
});
start();
