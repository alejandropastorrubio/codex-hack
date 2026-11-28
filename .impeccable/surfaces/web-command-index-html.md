---
version: 1
slug: "web-command-index-html"
primary_target: "web/command/index.html"
related_targets: []
---

# Command dashboard (web/command/index.html)

Mode: Operate. Audience: police command officers in a dark Bangkok command room, reading a projector from 3–5 m during a flood. Task: see where calls concentrate, hear and read what callers said, see what each agency has done. Constraints: simulation labels, no "rescued", AI summaries labelled, names shown to police, phone numbers masked.

## Direction contract

FORM: seed:14c354d0d145748c, candidate 6 of the grounded list: the Royal Thai Survey 1:50,000 topographic sheet, read at night.

THESIS: The city is a survey sheet with a lettered grid; every call gets a grid reference an officer can say over the radio ("F4, eleven calls"). Refuses the category default of a card wall with a heatmap blob and a neon accent.

OWN-WORLD: Night-chart ground (deep blue-green ink, not black), survey colours dimmed for the dark: water cyan, roads sepia hairlines, grid and margin ticks in parchment. Severity: critical vermilion, trapped amber, other calls parchment. Sarabun (Thai government standard face) for all text, Chivo Mono only for times, grid refs and measurements. One-pixel rules, no shadows on panels, no glow.

STORY: Globe to Bangkok on load; the grid squares fill as calls arrive; the officer picks the darkest square, then a call, then hears it.

FIRST VIEWPORT: Top bar with monumental counts; call queue left; the map sheet centre with lettered margins; selected call evidence right (clip, transcript, AI facts, agency lines); timeline and busiest squares under the map.

SIGNATURE: Grid squares as the concentration encoding, labelled in the margin like a survey sheet, shared by map, queue rows, ranking and radio language.

RAISES: monumental numerals with one message per line (from airport wayfinding); states are stamped and never disappear (from ticket wallet); one-pixel ruled hairlines (from ruling engine); the timeline window scopes every view (from the specimen's single control).
