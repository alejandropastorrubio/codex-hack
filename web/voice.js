/*
 * voice.js: shared browser voice-call code for the Bangkok emergency line.
 * Used by /web/call.html (intake) and /web/officer.html (responder briefing).
 *
 * startCall({ endpoint, audioEl, onEvent, onState, onMicReady }) -> handle
 *   Starts a WebRTC call with the OpenAI Realtime API through our server.
 *   - Asks for the microphone (echo cancellation, noise suppression, auto gain).
 *   - Creates an RTCPeerConnection and the "oai-events" data channel.
 *   - POSTs the SDP offer to `endpoint` (Content-Type: application/sdp) and
 *     applies the SDP answer from the response body.
 *   - Reads the optional response header X-Opening-Instructions. When the data
 *     channel opens it sends response.create, with response.instructions set
 *     to that header if present, so the agent speaks first.
 *   Returns the handle synchronously, so the page can hang up while still
 *   connecting. (Awaiting it is harmless.) The handle is
 *     { hangup(), mute(on), muted, state }
 *   hangup stops the mic tracks and closes the call; mute(true) silences the
 *   microphone without ending the call, mute(false) turns it back on.
 *   Callbacks (all optional):
 *     onState(state, info)  state is one of
 *         "connecting"   right away
 *         "in-call"      data channel open, opening response requested
 *         "ended"        hung up locally, or the connection closed
 *         "error"        info = { status, error }; status is the HTTP status
 *                        of the endpoint (e.g. 409), or 0 if the request or
 *                        the connection itself failed
 *         "mic-denied"   info = { error }; getUserMedia failed or no mic API
 *       "ended", "error" and "mic-denied" are final; each call reports one.
 *     onEvent(event)        every parsed JSON event from the data channel
 *     onMicReady()          microphone granted, before the offer is sent
 *
 * createTranscript(containerEl, { caller: "Caller", agent: "Agent" })
 *   -> { handleEvent(event), clear() }
 *   Renders the realtime events as rows
 *     <div class="row caller|agent"><div class="who">Label</div><div class="text">…</div></div>
 *   keyed by item_id, so a caller line whose transcription finishes late
 *   still sits where that turn started. Pass handleEvent as onEvent.
 */

export function startCall({ endpoint, audioEl = null, onEvent = () => {}, onState = () => {}, onMicReady = null } = {}) {
  let state = null;
  let finished = false;
  let pc = null;
  let mic = null;
  let dc = null;

  const emit = (next, info = {}) => {
    state = next;
    try { onState(next, info); } catch (err) { console.error("onState", err); }
  };

  function teardown() {
    try { dc && dc.close(); } catch {}
    if (mic) mic.getTracks().forEach((track) => track.stop());
    if (pc) {
      pc.getSenders().forEach((sender) => sender.track && sender.track.stop());
      try { pc.close(); } catch {}
    }
    if (audioEl) audioEl.srcObject = null;
    pc = null; mic = null; dc = null;
  }

  function finish(next, info) {
    if (finished) return;
    finished = true;
    teardown();
    emit(next, info);
  }

  let muted = false;
  const handle = {
    hangup() { finish("ended"); },
    mute(on) {
      muted = Boolean(on);
      if (mic) mic.getAudioTracks().forEach((track) => { track.enabled = !muted; });
      return muted;
    },
    get muted() { return muted; },
    get state() { return state; },
  };

  (async () => {
    emit("connecting");

    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
      });
    } catch (err) {
      console.warn("microphone", err);
      finish("mic-denied", { error: err });
      return;
    }
    if (finished) { stream.getTracks().forEach((track) => track.stop()); return; }
    mic = stream;
    if (muted) stream.getAudioTracks().forEach((track) => { track.enabled = false; });
    if (onMicReady) { try { onMicReady(); } catch (err) { console.error("onMicReady", err); } }

    const peer = new RTCPeerConnection();
    pc = peer;
    peer.ontrack = (event) => {
      if (!audioEl) return;
      audioEl.srcObject = event.streams[0] || new MediaStream([event.track]);
      // `autoplay` alone is not always honoured when the element is reused for a second call.
      const playing = audioEl.play && audioEl.play();
      if (playing && playing.catch) playing.catch((err) => console.warn("remote audio", err));
    };
    stream.getTracks().forEach((track) => peer.addTrack(track, stream));
    peer.onconnectionstatechange = () => {
      const s = peer.connectionState;
      if (s !== "failed" && s !== "closed") return;
      if (state === "in-call") finish("ended");
      else if (state === "connecting") finish("error", { status: 0, error: new Error(`connection ${s}`) });
    };

    let opening = null;
    const channel = peer.createDataChannel("oai-events");
    dc = channel;
    channel.onmessage = (message) => {
      let event;
      try { event = JSON.parse(message.data); } catch { return; }
      try { onEvent(event); } catch (err) { console.error("onEvent", err); }
    };
    channel.onopen = () => {
      if (finished) return;
      emit("in-call");
      channel.send(JSON.stringify(opening ? { type: "response.create", response: { instructions: opening } } : { type: "response.create" }));
    };
    channel.onclose = () => { if (state === "in-call") finish("ended"); };

    let status = 0;
    try {
      const offer = await peer.createOffer();
      await peer.setLocalDescription(offer);
      const response = await fetch(endpoint, { method: "POST", body: offer.sdp, headers: { "Content-Type": "application/sdp" } });
      status = response.status;
      if (finished) return;
      if (!response.ok) throw new Error(`call setup returned ${response.status}`);
      opening = response.headers.get("X-Opening-Instructions");
      // The server percent-encodes non-ASCII (Thai) text, because headers are Latin-1 only.
      if (opening) { try { opening = decodeURIComponent(opening); } catch { /* plain text with a stray % */ } }
      const sdp = await response.text();
      if (finished) return;
      await peer.setRemoteDescription({ type: "answer", sdp });
    } catch (err) {
      if (finished) return;
      console.warn("call setup", err);
      finish("error", { status, error: err });
    }
  })();

  return handle;
}

export function createTranscript(container, labels = {}) {
  const names = { caller: "Caller", agent: "Agent", ...labels };
  let rows = new Map(); // conversation item id -> { el, textEl, text }

  function ensureRow(itemId, role) {
    let row = rows.get(itemId);
    if (!row) {
      const el = document.createElement("div");
      el.className = `row ${role}`;
      const who = document.createElement("div");
      who.className = "who";
      who.textContent = names[role] || role;
      const textEl = document.createElement("div");
      textEl.className = "text pending";
      textEl.textContent = "…";
      el.append(who, textEl);
      container.appendChild(el);
      row = { el, textEl, text: "" };
      rows.set(itemId, row);
    }
    return row;
  }

  function writeRow(row, text, final) {
    row.text = text;
    row.textEl.textContent = text || "…";
    row.textEl.classList.toggle("pending", !final && !text);
    container.scrollTop = container.scrollHeight;
  }

  function removeRow(itemId) {
    const row = rows.get(itemId);
    if (row) { row.el.remove(); rows.delete(itemId); }
  }

  function handleEvent(event) {
    if (!event || typeof event !== "object") return;
    switch (event.type) {
      case "input_audio_buffer.committed":
        ensureRow(event.item_id, "caller");
        break;
      case "conversation.item.input_audio_transcription.delta": {
        const row = ensureRow(event.item_id, "caller");
        writeRow(row, row.text + (event.delta || ""), false);
        break;
      }
      case "conversation.item.input_audio_transcription.completed": {
        const text = (event.transcript || "").trim();
        if (!text) { removeRow(event.item_id); break; }
        writeRow(ensureRow(event.item_id, "caller"), text, true);
        break;
      }
      case "conversation.item.input_audio_transcription.failed":
        writeRow(ensureRow(event.item_id, "caller"), "(inaudible)", true);
        break;
      case "response.output_audio_transcript.delta": {
        const row = ensureRow(event.item_id, "agent");
        writeRow(row, row.text + (event.delta || ""), false);
        break;
      }
      case "response.output_audio_transcript.done":
        writeRow(ensureRow(event.item_id, "agent"), (event.transcript || "").trim(), true);
        break;
      case "error":
        console.warn("Realtime error", event.error);
        break;
    }
  }

  function clear() {
    rows = new Map();
    container.replaceChildren();
  }

  return { handleEvent, clear };
}
