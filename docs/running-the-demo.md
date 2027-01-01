# Running the full demo with phones

The [README](../README.md#run-it) starts naga on one laptop. This page adds the responders' phones and the checks to make before a live run.

## Responders' phones

Police and the rescue center answer on their own phones, in the browser. Phones need HTTPS for the microphone, so expose the laptop with a Cloudflare quick tunnel (no account needed):

```bash
brew install cloudflared
```

```bash
cloudflared tunnel --url http://localhost:8000
```

It prints an address like `https://<random-words>.trycloudflare.com`. On each responder's phone, open that address followed by `/police` or `/rescue` (or `/officer` to pick the agency) and tap **Go on Duty**. The name is preset for the demo (Roberto on `/police`, Alonso on `/rescue`) and can be changed. Each agency has its own emblem, colour and ringtone. On the caller page, the switch at the top picks who is calling (Ale or Bernardo). Keep the page open and the screen on. A ring only reaches agencies with someone on duty. Use earphones on the phones so the agent does not hear itself.

A ring stops after 90 seconds if nobody answers, and that agency then stays unanswered for the incident. For the demo add `RING_TIMEOUT_S=600` to `.env`. The address changes every time the tunnel starts. The demo is a simulation: no real phone number or emergency service is ever called.

## Before and during the run

- **Who opens what.** Ale and Bernardo call from the laptop at http://localhost:8000 (the switch at the top picks the caller). Roberto opens `<tunnel>/police` and Alonso `<tunnel>/rescue` on their phones. The dashboard at http://localhost:8000/dashboard goes on the projector.
- **Check the phones first.** After **Go on Duty** the dot under the name turns green within a few seconds. If the phone says no live events are arriving, rings will not reach it: Cloudflare documents that [quick tunnels do not support Server-Sent Events](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/do-more-with-tunnels/trycloudflare/), which carry the rings. Use another tunnel in that case.
- **Restart the server before the live run.** Incidents from a rehearsal stay open, and the agent would ask the first caller whether they are calling about them. With phones connected, press Ctrl+C twice.
- **Before the first call**, the dashboard must list both responders on duty. An agency with nobody on duty at the moment of the alert is not rung later for that incident.
- **On the phones.** Sound on (an iPhone on silent does not ring), auto-lock off, earphones in. Press End only after the agent confirms the decision; ending earlier rings the phone again.
