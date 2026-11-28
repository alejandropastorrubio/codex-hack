"use strict";

/* Recorded tour of the police command page (?tour). A director plays the simulated Asok incident in step with the
   narration: every visual beat is placed on a word of the voice-over (timings.json from edge-tts word boundaries).
   Audio is not played here: narration, caller clips and the page's sound cues are logged with their times and mixed
   afterwards. Under the recorder, time is virtual (clock.js), so every frame is exact. */

(() => {
  if (typeof TOUR === "undefined" || !TOUR) return;
  document.body.classList.add("tour-intro");

  const CLIP1 = {id: "C-1066", src: "clips/C-1066.m4a", from: 4.82, to: 8.72};
  const CLIP2 = {id: "C-1068", src: "clips/C-1068.m4a", from: 7.6, to: 10.3};
  const sfx = window.__tourSfx = [];
  const plan = window.__tourAudio = [];
  let startMs = null;
  const vnow = () => (window.__clock ? window.__clock.now : performance.now());
  const elapsed = () => (startMs == null ? 0 : (vnow() - startMs) / 1000);

  // Every sound cue of the page is logged for the mix instead of played.
  if (typeof sound !== "undefined") sound.play = (name, ...args) => { if (startMs != null) sfx.push({t: +elapsed().toFixed(3), name, args}); };

  /* ---------- overlay ---------- */
  const root = document.createElement("div");
  root.id = "tour";
  document.body.append(root);
  const el = (cls, html = "", parent = root) => { const d = document.createElement("div"); d.className = cls; d.innerHTML = html; parent.append(d); return d; };
  const ICON = {
    phone: '<svg viewBox="0 0 24 24"><path d="M7.2 3.8l2.4.4 1.3 3.6-1.8 1.4a11 11 0 005.7 5.7l1.4-1.8 3.6 1.3.4 2.4c-.2 1.4-1.4 2.4-2.8 2.4C10.3 19.2 4.8 13.7 4.8 6.6c0-1.4 1-2.6 2.4-2.8z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg>',
    link: '<svg viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><path d="M10 14a4 4 0 005.7 0l3-3a4 4 0 00-5.7-5.7l-1.2 1.2"/><path d="M14 10a4 4 0 00-5.7 0l-3 3a4 4 0 005.7 5.7l1.2-1.2"/></g></svg>',
    voice: '<svg viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><path d="M4 10v4M8 7v10M12 4v16M16 8v8M20 11v2"/></g></svg>',
    check: '<svg viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M8 12.3l2.7 2.7L16.2 9.5"/></g></svg>',
    code: '<svg viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M8.5 7L3.5 12l5 5M15.5 7l5 5-5 5"/></g></svg>',
    shield: '<svg viewBox="0 0 24 24"><path d="M12 3l7 3v5c0 4.5-3 8.3-7 10-4-1.7-7-5.5-7-10V6z" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"/><path d="M8.8 12l2.2 2.2 4.2-4.4" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  };
  const scrim = el("t-scrim");
  const grain = el("t-grain");

  const s1 = el("t-slide", `
    <div class="t-kicker">Bangkok · September 2026</div>
    <div class="t-big t-reveal r0"><span class="count">0</span><small>people hit by the floods</small></div>
    <div class="t-row t-reveal r2"><div class="t-stat2">×2</div><div class="t-stat2-label"><b>Calls to the 1669 emergency line</b><br>more than doubled, to over 7,200 a day</div></div>
    <div class="t-source t-reveal r2">Sources: Bangkok Post, 28 Sep 2026 · Khaosod English, 28 Sep 2026</div>`);
  const FRAGMENTS = ["Asok is flooded", "Knee-high water", "Cars stalling", "Near the BTS", "Is it the same flood?", "Water rising fast",
    "Sukhumvit Road", "Can't get through", "Bus stuck", "Someone is trapped", "Water in the shop", "Getting worse", "Which soi?",
    "Power still on", "At the junction", "Engine died", "Please hurry", "Kids nearby", "Road closed?", "Still raining"];
  const s2 = el("t-slide", `
    <div class="t-kicker">The problem</div>
    <div class="t-title">Twenty callers. <em>One street.</em></div>
    <div class="t-sub t-reveal r1">Each with half the story.</div>
    <div class="t-calls">${FRAGMENTS.map((f) => `<span class="t-call${f === "Someone is trapped" ? " is-trapped" : ""}">${ICON.phone}${f}</span>`).join("")}</div>
    <div class="t-sub t-reveal r2" style="margin-top:1.6rem">The detail that matters, <b>someone is trapped</b>, gets lost.</div>`);
  const s3 = el("t-slide", `
    <img class="t-logo" src="../img/brand/logo-naga-white.svg" alt="naga">
    <div class="t-steps">
      <div class="t-step t-reveal r1"><span class="ico">${ICON.phone}</span><div>Answers every call<small>An AI voice agent, from a simple web page</small></div></div>
      <div class="t-step t-reveal r2"><span class="ico">${ICON.link}</span><div>Links calls into one incident<small>Same place, same emergency, one picture</small></div></div>
      <div class="t-step t-reveal r3"><span class="ico">${ICON.voice}</span><div>Briefs police and rescue by voice<small>On the responder's own phone</small></div></div>
    </div>
    <div class="t-human t-reveal r4">${ICON.check}<span><b>People make every decision.</b> The AI collects, links and briefs.</span></div>`);

  const spot = el("t-spot");
  const ring = el("t-ring");
  const cursor = el("t-cursor", '<svg viewBox="0 0 26 26"><path d="M4 3l16.5 9.2-7.3 1.6-3.6 6.9z" fill="#fff" stroke="#0b1719" stroke-width="1.6" stroke-linejoin="round"/></svg>');
  const tech = el("t-tech", `
    <div class="t-tech-head"><h3>How it works</h3><span class="t-badge t-reveal b0">${ICON.code}Built and tested with Codex</span></div>
    <div class="t-flow">
      <div class="t-node t-reveal n0"><div class="n-kicker">Caller</div><b>Browser call page</b><span>No app to install</span></div>
      <div class="t-arrow t-reveal n0"><i></i>WebRTC</div>
      <div class="t-node t-reveal n1"><div class="n-kicker">Voice agent</div><b>OpenAI Realtime</b><span>Listens, speaks, calls tools</span></div>
      <div class="t-arrow both t-reveal n2"><i></i>Tool calls</div>
      <div class="t-node core t-reveal n2"><div class="n-kicker">Server</div><b>FastAPI</b><span>Links reports, rings responders, records every handover</span></div>
      <div class="t-arrow t-reveal n4"><i></i>Live events</div>
      <div class="t-node t-reveal n4"><div class="n-kicker">Screens</div><b>Command map and officer phones</b><span>Server-Sent Events</span></div>
    </div>
    <div class="t-rule t-reveal n3">${ICON.shield}<span><b>Plain code, not the model,</b> makes every dispatch decision. The model only proposes, through tools.</span></div>`);
  const end = el("t-end", `<div>
    <img src="../img/brand/logo-naga-white.svg" alt="naga">
    <div class="tag">Every call. <span>One incident.</span> The right responder.</div>
    <div class="meta"><span>Police command map · <b>simulated data, fictional callers</b></span><span>TSIN × OpenAI Codex Hackathon · Smart Cities</span>
    <span class="url">alejandropastorrubio.github.io/codex-hack</span></div></div>`);
  const fade = el("t-fade on");

  /* ---------- helpers ---------- */
  const on = (node, yes = true) => node.classList.toggle("on", yes);
  const q = (sel) => document.querySelector(sel);
  const rectOf = (node, pad = 6) => { const r = node.getBoundingClientRect(); return {x: r.left - pad, y: r.top - pad, w: r.width + pad * 2, h: r.height + pad * 2}; };
  const place = (node, r) => Object.assign(node.style, {left: `${r.x}px`, top: `${r.y}px`, width: `${r.w}px`, height: `${r.h}px`});
  function jumpOrMove(node, r) {
    if (!node.classList.contains("on")) { node.style.transition = "none"; place(node, r); void node.offsetWidth; node.style.transition = ""; } else place(node, r);
  }
  function spotOn(target, pad = 8) { const n = typeof target === "string" ? q(target) : target; if (!n) return; jumpOrMove(spot, rectOf(n, pad)); on(spot); }
  function ringOn(target, pad = 6) { const n = typeof target === "string" ? q(target) : target; if (!n) return; jumpOrMove(ring, rectOf(n, pad)); on(ring); }
  const ringOff = () => on(ring, false);
  let cursorXY = [720, 470];
  function cursorTo(target, dx = 0, dy = 0) {
    const n = typeof target === "string" ? q(target) : target;
    if (!n) return;
    const r = n.getBoundingClientRect();
    cursorXY = [r.left + r.width / 2 + dx, r.top + r.height / 2 + dy];
    cursor.style.transform = `translate(${cursorXY[0] - 4}px, ${cursorXY[1] - 3}px)`;
  }
  function cursorShow(x, y) { cursorXY = [x, y]; cursor.style.transition = "none"; cursor.style.transform = `translate(${x - 4}px, ${y - 3}px)`; void cursor.offsetWidth; cursor.style.transition = ""; on(cursor); }
  function click(fn) {
    cursor.classList.add("down");
    const c = el("t-click");
    c.style.left = `${cursorXY[0]}px`; c.style.top = `${cursorXY[1]}px`;
    sfx.push({t: +elapsed().toFixed(3), name: "click", args: []});
    setTimeout(() => cursor.classList.remove("down"), 130);
    setTimeout(() => on(cursor, false), 520);
    setTimeout(() => c.remove(), 700);
    fn?.();
  }
  // Scroll tweens on the virtual clock.
  function scrollTween(getNode, to, ms = 450) {
    const n0 = getNode();
    if (!n0) return;
    const from = n0.scrollTop, steps = Math.max(1, Math.round(ms / 33));
    for (let i = 1; i <= steps; i++) setTimeout(() => {
      const n = getNode();
      if (!n) return;
      const k = i / steps, e = 1 - Math.pow(1 - k, 3);
      const target = typeof to === "function" ? to(n) : to;
      n.scrollTop = from + (target - from) * e;
    }, i * 33);
  }
  const linesBottom = () => scrollTween(() => $("ev-lines"), (n) => n.scrollHeight - n.clientHeight, 420);

  /* ---------- the plan: narration first, visuals hang on its words ---------- */
  let timings;
  const seg = {};
  function word(id, text, nth = 0) {
    const words = timings[id].words;
    const norm = (s) => s.toLowerCase().replace(/[^a-z0-9]/g, "");
    let k = -1;
    const hits = words.filter((w) => norm(w[0]) === norm(text));
    if (hits[nth]) k = words.indexOf(hits[nth]);
    if (k < 0) { console.warn("word not found", id, text); return seg[id]; }
    return seg[id] + words[k][1];
  }
  function layout() {
    let cur = 0.45;
    const say = (id, gap) => { cur += gap; seg[id] = +cur.toFixed(3); plan.push({t: seg[id], kind: "voice", id, file: `tts/${id}.wav`, dur: timings[id].duration}); cur += timings[id].duration; };
    const clip = (c, gap) => { cur += gap; c.t = +cur.toFixed(3); plan.push({t: c.t, kind: "clip", id: c.id, file: c.src, from: c.from, to: c.to}); cur += c.to - c.from; };
    say("s1", 0); say("s2", 0.4); say("s3", 0.4); say("s4", 0.6); say("s5", 0.5);
    clip(CLIP1, 0.3); say("s6", 0.3); say("s7", 0.35); say("s8", 0.35); say("s9", 0.5);
    clip(CLIP2, 0.15); say("s10", 0.3); say("s11", 0.4); say("s12", 0.3); say("s13", 0.6);
    say("s14", 0.45); say("s15", 0.5);
    return cur + 1.7;
  }

  /* ---------- scenario access ---------- */
  let sc;
  const raw = (id) => sc.calls.find((c) => c.id === id);
  function deskCall(id, {revealAll = false, liveMs = Infinity, incident = null, timeAgo = 0} = {}) {
    const r = raw(id);
    const call = {...r, source: "sim", time: Date.now() - timeAgo};
    if (incident) call.incident = incident;
    call.transcript = r.transcript.map((l) => ({...l, reveal: revealAll ? Date.now() : Infinity}));
    call.endsAt = Date.now() + liveMs;
    addCall(call, true);
    return call;
  }
  function reveal(id, ...idx) {
    const c = state.byId.get(id);
    for (const i of idx) if (c.transcript[i]) c.transcript[i].reveal = Date.now();
    render();
    if (state.expandedId === id) linesBottom();
  }
  const update = (u) => { applyUpdate(u); render(); };
  const scUpdate = (incident, agency, status) => sc.updates.find((u) => u.incident === incident && u.agency === agency && (status === undefined ? !u.status : u.status === status));
  const expand = (id) => { state.userSelected = true; state.selectedId = id; state.expandedId = id; render(); linesBottom(); };
  const stepEl = (prefix) => [...document.querySelectorAll(".situation .step")].find((s) => s.querySelector("b")?.textContent.startsWith(prefix));

  function at(t, fn) { setTimeout(() => { try { fn(); } catch (e) { console.error("tour step", t, e); } }, Math.max(0, t * 1000)); }

  /* ---------- the tour ---------- */
  function run(total) {
    // History on the city map: earlier calls, placed in the past like the replay did.
    for (const r of sc.calls.filter((c) => !c.live && !c.focus)) addCall({...r, source: "sim", time: Date.now() + r.at * 60_000});
    state.incidents = {};
    render();
    // The mode switch starts on Live, the cursor picks Simulated data.
    const modeBtns = [...document.querySelectorAll("[data-mode]")];
    modeBtns.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.mode === "live")));

    // Globe turns towards Thailand under the slides, without map labels; Bangkok gets its own marker.
    const symbols = map.getStyle().layers.filter((l) => l.type === "symbol" && (map.getLayoutProperty(l.id, "visibility") || "visible") === "visible").map((l) => l.id);
    symbols.forEach((id) => map.setLayoutProperty(id, "visibility", "none"));
    const bkkEl = document.createElement("div");
    bkkEl.className = "t-bkk";
    bkkEl.innerHTML = "<span>Bangkok</span>";
    const bkk = new maplibregl.Marker({element: bkkEl}).setLngLat([100.5018, 13.7563]).addTo(map);
    // Panel and countdown read the same second.
    setInterval(() => { for (const n of document.querySelectorAll("[data-due]")) n.textContent = countdown(+n.dataset.due); }, 100);
    map.jumpTo({center: [52, 10], zoom: 1.85, padding: {left: 640, right: 0, top: 0, bottom: 0}});
    map.easeTo({center: [100.5, 13.7], zoom: 2.05, padding: {left: 640, right: 0, top: 0, bottom: 0}, duration: (seg.s4 - 0.6) * 1000, easing: (k) => k});

    /* Slide 1: the numbers. */
    at(0, () => { on(scrim); on(grain); });
    at(0.12, () => on(fade, false));
    at(0.25, () => on(s1));
    const countAt = word("s1", "seven") - 0.05;
    at(countAt - 0.15, () => on(s1.querySelector(".r0")));
    for (let i = 0; i <= 26; i++) at(countAt + i * 0.035, () => { const k = 1 - Math.pow(1 - i / 26, 3); s1.querySelector(".count").textContent = Math.round(700000 * k).toLocaleString("en-US"); });
    at(word("s1", "Calls") - 0.1, () => s1.querySelectorAll(".r2").forEach((n) => on(n)));

    /* Slide 2: the problem. */
    at(seg.s2 - 0.62, () => s1.classList.add("out"));
    at(seg.s2 - 0.18, () => on(s2));
    const chips = [...s2.querySelectorAll(".t-call")];
    const c0 = word("s2", "twenty"), c1 = word("s2", "story");
    chips.forEach((chip, i) => at(c0 + (i * (c1 - c0)) / chips.length, () => on(chip)));
    at(word("s2", "each") - 0.1, () => on(s2.querySelector(".r1")));
    at(word("s2", "detail") - 0.1, () => { on(s2.querySelector(".r2")); s2.querySelector(".t-calls").classList.add("dim"); });
    at(word("s2", "trapped") - 0.15, () => s2.querySelector(".t-call.is-trapped").classList.add("crit"));
    at(word("s2", "lost") - 0.05, () => s2.querySelector(".t-call.is-trapped").classList.add("lost"));

    /* Slide 3: naga. */
    at(seg.s3 - 0.62, () => s2.classList.add("out"));
    at(seg.s3 - 0.18, () => on(s3));
    at(word("s3", "answers") - 0.05, () => on(s3.querySelector(".r1")));
    at(word("s3", "links") - 0.05, () => on(s3.querySelector(".r2")));
    at(word("s3", "briefs") - 0.05, () => on(s3.querySelector(".r3")));
    at(word("s3", "People") - 0.05, () => on(s3.querySelector(".r4")));

    /* Into the app. */
    const s3end = seg.s3 + timings.s3.duration;
    at(s3end + 0.05, () => s3.classList.add("out"));
    at(s3end + 0.2, () => { on(scrim, false); on(grain, false); bkk.remove(); symbols.forEach((id) => map.setLayoutProperty(id, "visibility", "visible")); fitCity(2800); });
    at(s3end + 0.45, () => document.body.classList.remove("tour-intro"));
    at(seg.s4 + 0.05, () => { cursorShow(820, 300); });
    at(seg.s4 + 0.12, () => cursorTo('[data-mode="replay"]', 10, 4));
    at(word("s4", "simulation") + 0.05, () => click(() => modeBtns.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.mode === "replay")))));

    /* Call 1: Asok junction. */
    const call1At = seg.s5 - 0.3;
    at(call1At, () => { deskCall("C-1066"); state.selectedId = "C-1066"; render(); flyToFocus("INC-1"); });
    at(call1At + 0.15, () => reveal("C-1066", 0));
    at(call1At + 0.35, () => { cursorShow(560, 330); cursorTo('.call[data-id="C-1066"] .transcript-btn'); });
    at(call1At + 1.15, () => click(() => expand("C-1066")));
    at(CLIP1.t + (CLIP1.to - CLIP1.from) - 0.25, () => reveal("C-1066", 1));
    at(word("s6", "where") - 0.05, () => reveal("C-1066", 2));
    at(word("s6", "where") + 0.55, () => reveal("C-1066", 3));
    at(word("s6", "hurt") - 0.25, () => reveal("C-1066", 4));
    at(word("s6", "hurt") + 0.3, () => reveal("C-1066", 5));
    at(word("s6", "opens") - 0.05, () => reveal("C-1066", 6));
    at(word("s6", "rings") - 0.05, () => update(scUpdate("INC-1", "police", "ringing")));
    at(word("s6", "briefing") - 0.1, () => update(scUpdate("INC-1", "police", "in_briefing")));
    at(seg.s7 + 0.4, () => { const u = scUpdate("INC-1", "police"); if (u) update(u); });

    /* The officer asks for a boat: handover to the rescue center. */
    at(word("s7", "boat") + 0.1, () => update(scUpdate("INC-1", "police", "handed_over")));
    at(word("s7", "boat") + 0.45, () => update(scUpdate("INC-1", "rescue", "ringing")));
    at(word("s7", "boat") + 0.9, () => reveal("C-1066", 7, 8));
    at(word("s7", "logs") - 0.05, () => ringOn(stepEl("Rescue center requested"), 2));
    at(word("s7", "rescue") + 0.2, ringOff);
    at(seg.s8 - 0.55, () => update(scUpdate("INC-1", "rescue", "in_briefing")));

    /* Rescue accepts with its own estimate. */
    at(word("s8", "accepts") - 0.1, () => update(scUpdate("INC-1", "rescue", "accepted")));
    at(word("s8", "accepts") + 0.9, () => reveal("C-1066", 9));
    at(word("s8", "estimate") - 0.3, () => ringOn(stepEl("Rescue center on the way"), 2));
    at(seg.s9 - 0.35, ringOff);
    at(seg.s9 - 0.3, () => { const c = state.byId.get("C-1066"); c.endsAt = Date.now(); render(); });

    /* Call 2: same junction, someone trapped. */
    const call2At = seg.s9 - 0.15;
    at(call2At, () => {
      const c = deskCall("C-1068", {incident: "INC-NEW"});
      // The agent tells this caller the estimate from the rescue center, as minutes left: about five.
      c.transcript[4] = {...c.transcript[4], text: "Niran from the rescue center is already on the way, about 5 minutes away by their estimate. Your details were added to the incident. Please stay on the line."};
      state.selectedId = "C-1068"; render();
    });
    at(call2At + 0.12, () => reveal("C-1068", 0));
    at(call2At + 0.3, () => { cursorShow(560, 380); cursorTo('.call[data-id="C-1068"] .transcript-btn'); });
    at(call2At + 1.1, () => click(() => expand("C-1068")));
    at(CLIP2.t + (CLIP2.to - CLIP2.from) - 0.2, () => reveal("C-1068", 1));
    at(CLIP2.t + (CLIP2.to - CLIP2.from) + 0.05, () => ringOn('.call[data-id="C-1068"] .chips', 4));
    at(seg.s10 + 0.05, () => reveal("C-1068", 2));
    at(seg.s10 + 0.5, () => reveal("C-1068", 3));
    at(seg.s10 + 0.2, ringOff);
    at(word("s10", "adds") - 0.1, () => { state.byId.get("C-1068").incident = "INC-1"; reveal("C-1068", 4); });
    at(word("s10", "same", 1) - 0.05, () => ringOn('.call[data-id="C-1068"] .call-place', 5));
    at(word("s10", "tells") + 0.05, () => { const lines = document.querySelectorAll("#ev-lines .line.agent"); ringOn(lines[lines.length - 1], 3); });
    at(word("s10", "doesn't") - 0.05, () => ringOn(stepEl("Police alerted"), 2));
    at(seg.s11 - 0.25, ringOff);

    /* The situation panel. */
    at(seg.s11 - 0.15, () => { reveal("C-1068", 5, 6); spotOn(".situation", 4); });
    at(word("s11", "who's") - 0.05, () => ringOn(".situation .sit-head", 6));
    at(word("s11", "water") - 0.05, () => ringOn(".situation .kp.water", 4));
    at(word("s11", "every") - 0.05, () => ringOn(".situation .steps", 3));
    at(seg.s12 - 0.1, () => { ringOff(); scrollTween(() => q(".situation"), (n) => n.scrollHeight - n.clientHeight, 600); });
    at(seg.s12 + 0.05, () => { cursorShow(1040, 560); cursorTo(".situation details.public .public-state"); });
    at(seg.s12 + 0.85, () => click(() => { const d = q(".situation details.public"); if (d) { d.open = true; publicOpen = true; } scrollTween(() => q(".situation"), (n) => n.scrollHeight - n.clientHeight, 500); }));
    at(seg.s12 + 1.4, () => { on(cursor); cursorTo(".situation [data-approve]"); });
    at(seg.s12 + 2.3, () => click(() => q(".situation [data-approve]")?.click()));

    /* Across the city. */
    at(seg.s13 - 0.3, () => { ringOff(); on(spot, false); window.__camLock = true; fitCity(2800); });
    at(seg.s13 + 0.1, () => scrollTween(() => q(".situation"), 0, 700));
    at(seg.s13 + 0.5, () => { const c = state.byId.get("C-1068"); c.endsAt = Date.now(); state.expandedId = null; render(); });
    ["C-1069", "C-1070", "C-1071"].forEach((id, i) => at(seg.s13 + 0.9 + i * 0.8, () => { deskCall(id, {revealAll: true, liveMs: 30_000}); render(); }));
    // Other desks' calls ripple in across the city; their times spread over the last minutes so the chart reads well.
    const cityLive = sc.calls.filter((c) => c.live && !c.focus);
    cityLive.forEach((r, i) => at(seg.s13 + 0.6 + (i * 3.0) / cityLive.length, () => { addCall({...r, source: "sim", time: Date.now() - (i % 6) * 125_000 - 20_000}, true); render(); }));

    /* How it works. */
    at(seg.s14 - 0.35, () => { scrim.classList.add("full"); on(scrim); on(grain); on(tech); });
    at(seg.s14 + 0.05, () => on(tech.querySelector(".b0")));
    at(word("s14", "build") - 0.05, () => tech.querySelectorAll(".n0").forEach((n) => on(n)));
    at(word("s14", "OpenAI") - 0.1, () => tech.querySelectorAll(".n1").forEach((n) => on(n)));
    at(word("s14", "FastAPI") - 0.1, () => tech.querySelectorAll(".n2").forEach((n) => on(n)));
    at(word("s14", "plain") - 0.1, () => tech.querySelectorAll(".n3").forEach((n) => on(n)));
    at(word("s14", "dispatch") - 0.1, () => tech.querySelectorAll(".n4").forEach((n) => on(n)));

    /* End card. */
    at(seg.s15 - 0.65, () => on(tech, false));
    at(seg.s15 - 0.3, () => on(end));
    at(total - 0.75, () => on(fade));
  }

  /* ---------- start ---------- */
  async function prepare() {
    timings = await (await fetch("timings.json", {cache: "no-store"})).json();
    const total = layout();
    window.__tourTotal = total;
    const ready = setInterval(() => {
      if (!window.__scenario || !window.__mapReady || !document.querySelector(".station")) return;
      clearInterval(ready);
      sc = window.__scenario;
      window.__tourReady = true;
      if (params.has("autoplay")) window.__tourStart();
    }, 50);
    window.__tourStart = () => { startMs = vnow(); run(total); };
  }
  prepare();
})();
