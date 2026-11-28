# naga hackathon video script

**Target cut** 1:40. The pitch and demo slot is 3:00, leaving 1:20 for the presenter. Judges have a separate 2:00 for questions.

**Voice-over** Ryan (Microsoft `en-GB-RyanNeural`), in English. Start measured and let the urgency come from the calls and the edit. The audition file is `demo/voice-samples/ryan.wav`.

Keep **Controlled simulation · Bangkok** visible through the incident sequence. Capture the voice workflow from one recorded rehearsal with teammates. The dialogue below gives cues for that rehearsal. Use the audio, captions, and arrival estimate from the recorded run. Duck the score for each spoken exchange.

## 0:00 to 0:12 · Bangkok to Asok

**Picture.** Open on the police command map. Push from Bangkok into Asok junction and cut to the caller’s browser as the call connects. Bring the score in under the map.

**Ryan**

> When floodwater cuts off a street in Bangkok, each caller sees part of what’s happening. The command centre has to work out which calls describe the same emergency.

## 0:12 to 0:24 · The first call rings police

**Picture.** Show the caller speaking and the transcript appearing. Cut on the ring to the officer’s phone. Hold long enough to read **Asok junction** on the incident card.

**Caller one**

> The water’s knee-high at Asok junction. Cars are stalling.

**Ryan**

> Naga opens an incident and rings the on-duty officer’s browser.

## 0:24 to 0:39 · The officer requests rescue

**Picture.** The officer answers. Let a moment of the briefing play or show it in captions. Stay on the officer’s screen for the request, then cut to the rescue centre ringing. Show the requesting officer and reason on the incident card.

**Police officer**

> We need a boat. Pass it to the rescue centre.

**Ryan**

> The officer makes the call. Naga records who requested the handover and why, then briefs the rescue centre by voice.

## 0:39 to 0:51 · Rescue accepts

**Picture.** Show the rescue responder answer. Cut to the dashboard as the status changes to **Accepted**. Hold on the responder’s estimate.

**Rescue responder**

> We accept. Five minutes.

**Ryan**

> The arrival estimate comes from the responder. The caller still on the line hears it, too.

## 0:51 to 1:05 · The second call changes the same incident

**Picture.** Cut to the second caller. Match-cut back to the same incident card as its report count changes from one to two. Open the second transcript and hold on the trapped-person detail.

**Caller two**

> A woman’s stuck in her car at Asok junction.

**Ryan**

> Naga adds the report to the same incident without ringing police again. The caller hears who’s coming and the time remaining.

## 1:05 to 1:21 · How it works

**Picture.** Overlay **WebRTC + OpenAI Realtime** on the call, **FastAPI · dispatch rules** on the handover, and **Server-Sent Events · dashboard updates** on the incident card. Keep the accepted status and the report count readable.

**Ryan**

> WebRTC carries browser audio to OpenAI Realtime. A FastAPI server validates the agent’s actions and enforces the handover rules. Server-sent events update the dashboard as decisions happen.

## 1:21 to 1:40 · What we built and where it goes

**Picture.** Pull back from the incident card to the Bangkok command map. During the Codex line, show the Flood Atlas entry in the build log. End on the naga wordmark and hold the URL to the public replay for the final four seconds.

**Ryan**

> We used Codex to build and test an offline flood map prototype. For a pilot, we’d store incidents in a shared database and test whether handovers get faster across dispatch centres.

**End card**

> naga  
> Two calls. One incident. Rescue accepted.  
> Interactive replay · alejandropastorrubio.github.io/codex-hack/

## Submission check

The video covers the Thailand flood-reporting problem, the people who use naga, the working prototype, the incident-linking and human handover, the implementation, a concrete Codex contribution, and what a pilot would test. Put the team name, members, and selected challenge in the form. Include the deck, GitHub repository, and publicly accessible demo link. Check those links in a signed-out browser before the **17:30 GMT** code freeze.

Use the [public command map](https://alejandropastorrubio.github.io/codex-hack/) as the interactive replay of simulated data. The voice workflow in the video is the recording of the server-backed prototype. The submission instructions call for a publicly accessible working demo. If the judges must be able to place calls themselves, the browser voice flow needs a separately accessible, controlled server deployment.

[Submission form](https://docs.google.com/forms/d/e/1FAIpQLSdd-aT3fzpzLWQQpOjzqlb2mou_h50ZnmbQWv8WASLzfIYRYg/viewform) · [Live rehearsal script](demo-script.md) · [Architecture](architecture.md)
