// Virtual time for frame-exact recording. Injected before any page script.
// Time only moves when the recorder calls __clock.advance(ms): timers, requestAnimationFrame, Date, performance.now
// and every CSS/Web animation follow it. Network and workers stay real, so the recorder waits for the map to settle.
(() => {
  const EPOCH = Date.UTC(2026, 10, 28, 11, 12, 30); // 18:12:30 in Bangkok
  const RealDate = Date;
  const perfBase = 1000;
  let vnow = 0;
  let seq = 0;
  const timers = new Map(); // id -> {due, fn, args, every}
  let rafs = new Map();
  let rafSeq = 0;

  class VDate extends RealDate {
    constructor(...a) { if (a.length === 0) super(EPOCH + vnow); else super(...a); }
    static now() { return EPOCH + vnow; }
  }
  VDate.UTC = RealDate.UTC; VDate.parse = RealDate.parse;
  window.Date = VDate;
  performance.now = () => perfBase + vnow;

  window.setTimeout = (fn, ms = 0, ...args) => { const id = ++seq; timers.set(id, {due: vnow + Math.max(0, +ms || 0), fn, args, seq: id}); return id; };
  window.setInterval = (fn, ms = 0, ...args) => { const id = ++seq; const every = Math.max(1, +ms || 1); timers.set(id, {due: vnow + every, fn, args, every, seq: id}); return id; };
  window.clearTimeout = window.clearInterval = (id) => { timers.delete(id); };
  window.requestAnimationFrame = (fn) => { const id = ++rafSeq; rafs.set(id, fn); return id; };
  window.cancelAnimationFrame = (id) => { rafs.delete(id); };

  // Pending fetches, so the recorder can wait for them.
  let inflight = 0;
  const realFetch = window.fetch.bind(window);
  window.fetch = (...a) => { inflight++; return realFetch(...a).finally(() => { inflight--; }); };

  const animStart = new WeakMap();
  function syncAnimations() {
    if (!document.getAnimations) return;
    for (const a of document.getAnimations()) {
      let s = animStart.get(a);
      if (s === undefined) {
        s = vnow - Math.max(0, Number(a.currentTime) || 0);
        animStart.set(a, s);
        try { a.pause(); } catch {}
      }
      try { a.currentTime = vnow - s; } catch {}
    }
  }

  function runTimersUntil(target) {
    for (let guard = 0; guard < 100000; guard++) {
      let next = null;
      for (const t of timers.values()) if (t.due <= target && (!next || t.due < next.due || (t.due === next.due && t.seq < next.seq))) next = t;
      if (!next) break;
      const id = [...timers.entries()].find(([, t]) => t === next)[0];
      vnow = Math.max(vnow, next.due);
      if (next.every) { next.due += next.every; next.seq = ++seq; } else timers.delete(id);
      try { typeof next.fn === "function" ? next.fn(...next.args) : eval(next.fn); } catch (e) { console.error("timer", e); }
    }
  }
  function runRafs() {
    const list = rafs;
    rafs = new Map();
    for (const fn of list.values()) { try { fn(perfBase + vnow); } catch (e) { console.error("raf", e); } }
  }

  window.__clock = {
    get now() { return vnow; },
    advance(ms) {
      const target = vnow + ms;
      runTimersUntil(target);
      vnow = target;
      runRafs();
      syncAnimations();
      return vnow;
    },
    flush() { runTimersUntil(vnow); runRafs(); syncAnimations(); },
    settled() {
      if (inflight > 0) return false;
      const m = typeof map !== "undefined" ? map : null;
      if (!m || !window.__mapReady) return true;
      try { return m.areTilesLoaded() && !!m.style && m.style._loaded !== false; } catch { return true; }
    },
  };
})();
