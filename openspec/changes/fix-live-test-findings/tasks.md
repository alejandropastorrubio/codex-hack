# Tasks

## 1. Callers' facts and names

- [x] 1.1 Store `caller_name`, `summary` and `injuries` on each `Report` (`incidents.py`): set them on create and link, and update them through `update_report` for a repeat report on the same call. Verify with `test_linked_report_keeps_the_first_callers_details_for_the_briefing` and `test_callback_only_update_keeps_each_callers_report`.
- [x] 1.2 List each caller's name, report and conversation in the briefing facts (`briefing.py`). Verify that the briefing contains "knee-high" after caller two links.
- [x] 1.3 Ask for the name with the callback number, add `caller_name` to `report_incident` and `IncidentReport`, and keep the summary on a name- or number-only repeat (`agent.py`, `server.py`). Verify with `test_intake_asks_for_the_name` and `test_name_is_stored_on_the_report_and_in_the_briefing`.

## 2. Agent rules

- [x] 2.1 Require "To confirm: you want …?" and a yes before `request_agency`, in the rules and in the tool description. Verify with `test_briefing_confirms_the_agency_before_escalating`.
- [x] 2.2 Forbid narrated filler in the intake and briefing instructions. Verify with `test_both_agents_are_told_not_to_narrate`.
- [x] 2.3 Trim the keyword list in `language.py` to the demo's places. Verify with `test_keyword_list_is_short_and_has_no_unused_districts`.

## 3. Rings

- [x] 3.1 Re-send a ring only when the ringing card changes (`events.py`, `ring_card`). Verify with `test_transcript_lines_do_not_re_ring_but_card_changes_do` and the existing `test_ring_resent_on_change_and_stopped_when_taken`.

## 4. Checks

- [x] 4.1 Run `uv run pytest` and `openspec validate --all`, and verify both pass.
- [ ] 4.2 Rerun the Asok flow live. Check that police hears "knee-high", that the agent confirms before ringing the rescue center, that the names appear on the reports, that there's no filler, and that no stray words appear in the caller transcripts.

## Workflow follow-up

- Agree with the owner of `add-officer-dispatch` before merging to `main`.
