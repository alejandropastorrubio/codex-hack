# Proposal

## Why

During a flood the police command room receives many calls at once. The dispatch dashboard in `add-officer-dispatch` lists incidents and agency lines, but an officer cannot see where calls concentrate, who called, or hear what they said. Decision of 28 Nov 2026: police see caller names, a short clip and the transcript of each call, on a map that marks calls as they arrive.

## What Changes

- A command page at `/web/command/`: a full-screen map of Bangkok with floating panels, light theme after the GISTDA Disaster Platform, with a night theme toggle.
- Map: a lettered survey grid (A–P, 1–12, no I or O) shaded by calls in the last hour; the desk's calls as labelled pins (inside / street) with the flooding area reported by callers.
- Left, "Live calls": only the calls reaching this desk. Each shows the caller's name, live transcript and labels that appear while the caller speaks (person trapped, calling from inside, witness on the street, cannot walk, water level, hazards, same incident). Clip and full transcript open on click.
- Right, "Situation now": the incident distilled for officers and the public: headline, place, three or four key points, response steps with times, what is not known yet, and a draft public message the officer must approve.
- Bottom strip: calls in Bangkok in the last hour, the three busiest squares, agency lines responding or not answered, legend.
- A simulated replay of the two demo calls and a live mode on `/api/events?role=dashboard`.

## Users and demo

Royal Thai Police command officers in Bangkok. Demo (script in `docs/demo-script.md` on the team branch): the page opens on the globe and flies to Bangkok. Somsri reports Asok junction flooded knee-high, nobody hurt; Malee reports an elderly woman stuck in her car and confirms the same incident. The right panel reads "Elderly woman trapped in a car" and its steps end with "Rescue center on the way, about 5 min". Agencies are police (191) and the rescue center (199).

## Capabilities

### New Capabilities

- `police-command-dashboard`

### Modified Capabilities

None. It reads the event contract of `add-officer-dispatch` and asks it for two optional report fields: `caller_name` and `clip_url`.

## Out of scope

Real calls or recordings of non-consenting people, automatic dispatch from the page, persistence of "reviewed" marks, Thai-language transcripts, satellite flood layers for Bangkok.
