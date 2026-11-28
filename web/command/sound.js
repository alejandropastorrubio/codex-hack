"use strict";

/* Sound cues for the command room, synthesised with Web Audio (no files):
   ring   - a call reaches the desk (phone ring)
   police - police are alerted (radio two-tone)
   alarm  - the rescue center is requested (station alarm bell)
   siren  - a rescue unit leaves (wail siren)
   blip   - a responder comes on the line (radio squelch)
   chime  - a responder accepts, or an estimate is reached
   Browsers only allow sound after a click or key press, so the page unlocks audio on the first one
   and the speaker button in the top bar turns it on or off (remembered on this browser). */

const sound = (() => {
  let ctx = null;
  let master = null;
  let enabled = true;
  try { enabled = localStorage.getItem("naga-sound") !== "off"; } catch { /* private mode */ }

  function context() {
    if (!ctx) {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      ctx = new AC();
      master = ctx.createGain();
      master.gain.value = 0.55;
      master.connect(ctx.destination);
    }
    return ctx;
  }
  const ready = () => enabled && ctx && ctx.state === "running";

  function unlock() {
    const c = context();
    if (c && c.state !== "running") c.resume().then(render).catch(() => {});
  }
  addEventListener("pointerdown", unlock, {capture: true});
  addEventListener("keydown", unlock, {capture: true});

  function tone({freq, type = "sine", start = 0, dur = 0.2, gain = 0.3, to = null, attack = 0.01}) {
    const c = ctx;
    const t0 = c.currentTime + start;
    const osc = c.createOscillator();
    const g = c.createGain();
    osc.type = type;
    osc.frequency.setValueAtTime(freq, t0);
    if (to) osc.frequency.linearRampToValueAtTime(to, t0 + dur);
    g.gain.setValueAtTime(0.0001, t0);
    g.gain.exponentialRampToValueAtTime(gain, t0 + attack);
    g.gain.setValueAtTime(gain, t0 + Math.max(attack, dur - 0.05));
    g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
    osc.connect(g).connect(master);
    osc.start(t0);
    osc.stop(t0 + dur + 0.02);
  }

  const cues = {
    // Two short rings of a phone (440 + 480 Hz).
    ring() {
      for (const s of [0, 0.5, 1.4, 1.9]) {
        tone({freq: 440, start: s, dur: 0.38, gain: 0.16});
        tone({freq: 480, start: s, dur: 0.38, gain: 0.16});
      }
    },
    // Radio chirp and a two-tone alert.
    police() {
      tone({freq: 1800, to: 2400, start: 0, dur: 0.09, gain: 0.12, type: "square"});
      for (let i = 0; i < 4; i++) {
        tone({freq: 960, start: 0.2 + i * 0.32, dur: 0.15, gain: 0.2, type: "triangle"});
        tone({freq: 760, start: 0.36 + i * 0.32, dur: 0.15, gain: 0.2, type: "triangle"});
      }
    },
    // A fire station alarm: a fast bell for about two seconds.
    alarm() {
      for (let i = 0; i < 16; i++) {
        tone({freq: 1180, start: i * 0.13, dur: 0.11, gain: 0.18, type: "square"});
        tone({freq: 2360, start: i * 0.13, dur: 0.08, gain: 0.05});
      }
    },
    // A wailing siren that rises and falls.
    siren(seconds = 6) {
      const cycles = Math.max(1, Math.round(seconds / 1.6));
      for (let i = 0; i < cycles; i++) {
        tone({freq: 620, to: 1250, start: i * 1.6, dur: 0.8, gain: 0.14, type: "sawtooth", attack: 0.05});
        tone({freq: 1250, to: 620, start: i * 1.6 + 0.8, dur: 0.8, gain: 0.14, type: "sawtooth", attack: 0.02});
      }
    },
    // A short radio squelch: a responder is on the line.
    blip() {
      tone({freq: 2200, to: 1500, start: 0, dur: 0.07, gain: 0.1, type: "square"});
      tone({freq: 1320, start: 0.1, dur: 0.12, gain: 0.14, type: "triangle"});
    },
    // Three rising notes.
    chime() {
      [784, 988, 1319].forEach((f, i) => tone({freq: f, start: i * 0.14, dur: 0.5, gain: 0.16}));
    },
  };

  function play(name, ...args) {
    if (!ready()) return;
    try { cues[name](...args); } catch { /* never let sound break the page */ }
  }

  function render() {
    const b = document.getElementById("sound");
    if (!b) return;
    const on = enabled && ctx?.state === "running";
    b.innerHTML = `<svg><use href="#i-${on ? "sound" : "mute"}"/></svg>`;
    b.setAttribute("aria-pressed", String(enabled));
    b.setAttribute("aria-label", !enabled ? "Turn sound on" : on ? "Turn sound off" : "Click to enable sound");
    b.title = b.getAttribute("aria-label");
    b.classList.toggle("needs-click", enabled && !on);
  }
  function toggle() {
    const c = context();
    if (enabled && c?.state === "running") enabled = false;
    else { enabled = true; c?.resume(); }
    try { localStorage.setItem("naga-sound", enabled ? "on" : "off"); } catch { /* private mode */ }
    setTimeout(render, 60);
    if (enabled) setTimeout(() => play("chime"), 120);
  }
  addEventListener("DOMContentLoaded", () => {
    document.getElementById("sound")?.addEventListener("click", toggle);
    render();
  });

  return {play, render};
})();
