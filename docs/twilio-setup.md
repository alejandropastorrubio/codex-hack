# Phone line setup: Twilio to OpenAI Realtime

A real phone number whose calls are answered by an OpenAI Realtime voice agent. Our server never touches the audio: it accepts the call, then listens on a sideband WebSocket for transcripts and tool calls.

```
Caller ─► Twilio number ─► Elastic SIP Trunk ─► sip:proj_…@sip.api.openai.com
                                                   │ webhook: realtime.call.incoming
                                                   ▼
                                  our server POST /webhook (through a tunnel)
                                    1. accept the call (session config)
                                    2. sideband WebSocket ─► transcripts, tool calls
```

Takes about 20 minutes if nothing goes wrong. Who does what: account sign-ups, payments and number purchases are done by a human in the Twilio and OpenAI consoles.

## 0. Before you start

- **OpenAI API key with balance**, created in the same OpenAI project that calls will be routed to. The accept call and the sideband connection must use a key from that project. Confirm with the organisers whether the hackathon Codex credits can pay for the Realtime API. If not, the key needs its own balance.
- **Twilio account.** Trial accounts are restricted. Upgrade with a small top-up before the demo.
- **Number country.** Buy a **US local number**, which is available straight away. UK numbers usually need a regulatory bundle (address, sometimes ID) that will not be approved on a Saturday. Calling a US number from a UK mobile is an international call, so check the caller's plan.

## 1. OpenAI: project ID

platform.openai.com → Settings → Project → General → copy the **Project ID** (`proj_…`). Put it in `.env` as `OPENAI_PROJECT_ID`.

## 2. Twilio: number and SIP trunk

1. Console → Phone Numbers → Manage → **Buy a number**. Country: United States. Capability: Voice.
2. Console → **Elastic SIP Trunking** → Trunks → **Create new SIP Trunk**. Name it `openai-realtime`. If Elastic SIP Trunking is not in the sidebar, find it under Explore Products and pin it.
3. Trunk → **Origination** → Add new Origination URI:
   ```
   sip:proj_XXXXXXXX@sip.api.openai.com;transport=tls
   ```
   Keep the default priority and weight.
4. Trunk → **Phone Numbers** → Add an existing number → pick the number from step 1.

Leave Termination empty: we only receive calls.

## 3. Tunnel to the laptop

OpenAI has to reach our webhook from the internet. Cloudflare quick tunnels need no account:

```bash
brew install cloudflared
```

```bash
cloudflared tunnel --url http://localhost:8000
```

Copy the `https://….trycloudflare.com` URL it prints. The URL changes every time the tunnel restarts, so leave it running in its own terminal for the whole day and restart only the server.

## 4. OpenAI: webhook

platform.openai.com → Settings → Project → **Webhooks** → Create.

- URL: `https://<tunnel>.trycloudflare.com/webhook`
- Event: `realtime.call.incoming`

Copy the signing secret (`whsec_…`) into `.env` as `OPENAI_WEBHOOK_SECRET` straight away. You may not be able to see it again.

## 5. Smoke test

`.env` needs `OPENAI_API_KEY` and `OPENAI_WEBHOOK_SECRET`. Then:

```bash
uv run scripts/sip_smoke.py
```

Call the number. The agent should answer "Bangkok emergency line, what is your emergency?" and the terminal should show:

```
incoming call …a1b2c3 from <sip:+44…>
accepted …a1b2c3 (model gpt-realtime-2.1, transcription gpt-live-transcribe)
[a1b2c3] AGENT : Bangkok emergency line, what is your emergency?
[a1b2c3] CALLER: There's a fire in a building on Sukhumvit Soi 11.
```

The script also prints every new event type the first time it sees it, so we learn the real event names before building the dashboard.

`scripts/sip_smoke.py` only checks the setup. The real call handler (alerts, dashboard, transfer to an officer) goes through an OpenSpec change.

Optional overrides in `.env`: `REALTIME_MODEL` (default `gpt-realtime-2.1`), `TRANSCRIBE_MODEL` (default `gpt-live-transcribe`), `PORT` (default `8000`).

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| Phone rings, then silence or hang-up, nothing in the server log | Webhook is not reaching us. Check the tunnel URL in the OpenAI webhook, the `/webhook` path, and that the server is running. Twilio Console → Monitor → Logs → Calls shows the SIP response code. |
| `bad signature` in the log | `OPENAI_WEBHOOK_SECRET` is wrong or belongs to another webhook. |
| `accept failed` with 401/403/404 | The API key is from a different project than the `proj_…` in the Origination URI. |
| `accept failed` mentioning the model | Set `REALTIME_MODEL=gpt-realtime` or `TRANSCRIBE_MODEL=gpt-4o-transcribe`. |
| Agent talks but no `CALLER:` lines | Transcription model not accepted. Try `TRANSCRIBE_MODEL=gpt-4o-transcribe`. |
| Twilio shows SIP 400 and no webhook ever fires | Known community report from May 2026 ([thread](https://community.openai.com/t/realtime-api-over-sip-inbound-calls-never-trigger-realtime-call-incoming-webhook-twilio-elastic-sip-trunk/1399596)). Fall back to the browser (WebRTC) call for the demo and keep debugging in parallel. |

## References

- [OpenAI: Realtime API with SIP](https://developers.openai.com/api/docs/guides/realtime-sip.md)
- [OpenAI: accept call reference](https://developers.openai.com/api/docs/api-reference/realtime-calls/accept-call)
- [Twilio: Connect the Realtime SIP Connector to Elastic SIP Trunking](https://www.twilio.com/en-us/blog/developers/tutorials/product/openai-realtime-api-elastic-sip-trunking)
