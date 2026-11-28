# Future emergency-call events layer

The next phase can add authorized emergency-call events as a separate map layer. The Atlas already has an observation ID, a selected district ID, and a map viewport. The event adapter will take those inputs without changing the flood source or the area calculation.

For the hackathon, use only simulated FloodLink events from consenting teammates. The FloodLink scenario is at Asok junction in Bangkok, outside the historical Hat Yai analysis extent. Any integration demo must present those as separate locations and data sources. [FloodLink team context](floodlink-context.md)

| Query information | Meaning |
| --- | --- |
| `observationId` | Stable Atlas observation ID used to explain why the events are being viewed alongside this map |
| `startAt`, `endBefore` | Explicit event query window in UTC, with an inclusive start and exclusive end |
| `districtId` | Optional geoBoundaries ADM2 ID, shared by the map, the ranking, and the filter |
| `bbox` | Optional visible bounds in WGS84, ordered west, south, east, north |

For an observation with only a calendar date, propose that day in `Asia/Bangkok` as the initial event filter. Display the event window to the user. An observation date gives context for the filter and can differ from an acquisition timestamp or the duration of the flood.

| Event field | Meaning |
| --- | --- |
| `id` | Opaque ID for deduplication |
| `occurredAt` | Provider event time in UTC |
| `category` | Approved operational category |
| `location` | Permitted precision, which can be a district reference, an approved WGS84 point, or unavailable |

Keep provider credentials, authorization checks, and format conversion on the server. The browser contract excludes caller names, phone numbers, addresses, recordings, and transcripts. Display district-only events as an aggregate or district reference. Apply duplicate handling and late-arriving updates in the adapter, and communicate outages and data timestamps separately from the flood observation. Event counts remain separate from flood extent and areas.

This document defines the next integration boundary. This release has no emergency-event endpoint, event requests, or end-user event data.
