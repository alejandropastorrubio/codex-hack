# naga demo script: Asok junction

Rehearsal script for the flow in [floodlink-context.md §3](floodlink-context.md) and the code on `main` (`agent.py`, `briefing.py`, `server.py`). **Everything is simulated:** fictional callers and victims, teammates as responders, no real emergency number is ever dialled.

> **Three roles: callers, police (191) and the rescue center (199).** The rescue center handles rescue *and* fire. There is no separate fire or ambulance page.
>
> **Every incident goes to police first.** Police decides: accept, decline, or pass it to the rescue center. The agent acts on that straight away, without asking police to confirm, and the server records who passed it on and why.
>
> **Language: naga works in Thai and English. The live demo is in English.**
> - **English (live demo, default):** use the pages as they are.
> - **Thai:** add `?lang=th` to the caller and responder pages, or set `FLOODLINK_LANGUAGE=th`.
> - **Both:** `?lang=both` follows whichever language the person speaks.
>
> **Every line below has both languages.** We say the English column on stage. The Thai column is what the same call sounds like in Thai mode. Incidents are written in English in every mode, and transcripts keep the language spoken.
>
> **Agent lines are the expected wording.** The model says them from its instructions; only the greeting is fixed text.

| Role | Who | Page |
|---|---|---|
| Caller one | teammate | laptop: `/` |
| Caller two | teammate (or the same one, second call) | laptop: `/` |
| Police, "Somchai" | teammate, phone + earphones | `/police` |
| Rescue center, "Niran" | teammate, phone + earphones | `/rescue` |
| Presenter | teammate | `/dashboard` on the projector |

Before starting:
- Put `RING_TIMEOUT_S=600` in `.env`, as the README says, so a ring never times out while we talk on stage. Then run the server: `uv run python -m codex_hack`.
- Start the tunnel, and give the phones `https://<tunnel>/police` and `https://<tunnel>/rescue`.

**The story in one line:** caller one reports the flood and police is rung. Police passes it to the rescue center for a boat. The rescue center accepts with "5 minutes". Caller two reports the same flood, is linked to it, and hears the rescue center is already on the way. Nobody is rung twice, and the dashboard shows every step.

---

## Run of show (target under 3:00)

| Time | Stage | On stage | Dashboard |
|---|---|---|---|
| 0:00–0:15 | 0 | Hook. Somchai (police) and Niran (rescue center) are already on duty | Somchai under police, Niran under rescue center. No incidents |
| 0:15–0:50 | 1 | **Caller one**, full call | INC-1: flood, Asok junction, nobody in danger, 1 report. Police: ringing |
| 0:50–1:25 | 2 | **Somchai answers.** Briefed unprompted, asks how deep the water is, passes it to the rescue center ("we need a boat") | Police: handed over to the rescue center (never rung again). Rescue center: ringing, passed on by Somchai, "boat" |
| 1:25–1:55 | 3 | **Niran answers.** The briefing opens with who passed it on and why. Accepts with "5 minutes". Caller one, still on the line, hears it | Rescue center: accepted, Niran, 5 min |
| 1:55–2:35 | 4 | **Caller two.** Elderly woman stuck in her car. The agent asks whether this is the flood already reported; the caller says yes and hears the rescue center is on the way and the minutes left | Same card: 2 reports, now with the trapped woman. Nobody is rung |
| 2:35–2:50 | 5 | Presenter walks the dashboard: "The same call works in Thai" | Every step and transcript on the card |

**Rehearse this:**
- **Caller one stays on the line** until the rescue center accepts, so stage 3 has someone to tell.
- **Somchai says "pass it to the rescue center"**, not "send the rescue center as well". The first hands the incident over. The second keeps police on it too, and the agent then asks police to accept or decline.
- **Say the place clearly:** "Asok junction, Sukhumvit Road". The briefing can only repeat what the speech-to-text heard.
- **Run the "not the same incident" case once:** caller two says "No, this is somewhere else", and a second incident is created and rings police.

---

## 1. Intake agent (both callers)

It is fast. It asks only for what it doesn't know yet, one short question at a time, and never repeats an answer back or asks the caller to confirm it:
1. what happened;
2. the exact location (a road, soi, junction, BTS/MRT station or landmark is enough);
3. whether anyone is hurt or in danger;
4. the caller's name (asked after the incident is reported, so it never holds up the alert).

It reads back what happened and where **once**, when it says police is being alerted. It never says help is on the way until a responder accepts. If an open incident matches, it asks the linking question before reporting anything.

| Step | English (live demo) | Thai (`?lang=th`) |
|---|---|---|
| Greeting (fixed text) | "Bangkok emergency line, what is your emergency?" | "สายด่วนเหตุฉุกเฉินกรุงเทพฯ ค่ะ เกิดเหตุอะไรคะ" |
| Location | "Where exactly is this? A road, soi, junction or BTS station is fine." | "เกิดเหตุที่ไหนคะ บอกชื่อถนน ซอย แยก หรือสถานีบีทีเอสได้เลยค่ะ" |
| People | "Is anyone hurt, trapped or in danger?" | "มีคนบาดเจ็บ ติดอยู่ หรือตกอยู่ในอันตรายไหมคะ" |
| Read-back + alert (new incident) | "A flood at Asok junction. Police (191) is being alerted. Please stay on the line." | "น้ำท่วมที่แยกอโศกนะคะ กำลังแจ้งตำรวจ 191 ให้ค่ะ กรุณาถือสายรอไว้ค่ะ" |
| Name | "Can I have your name?" | "ขอทราบชื่อด้วยค่ะ" |
| Possible match | "Are you calling about the flood at Asok junction that was already reported?" | "ใช่เหตุน้ำท่วมที่แยกอโศกที่มีคนแจ้งไว้แล้วหรือเปล่าคะ" |
| Linked, unit on the way | "Niran from the rescue center is already on the way and should arrive in about 3 minutes. Your details were added to the incident. Please stay on the line." | "คุณนิรันดร์จากศูนย์กู้ภัยกำลังไปค่ะ จะถึงในอีกประมาณสามนาที ข้อมูลของคุณเพิ่มเข้าไปในเหตุแล้วค่ะ กรุณาถือสายรอไว้ค่ะ" |
| Linked, nobody accepted yet | "Help is already being arranged for this incident, and your details were passed on. Please stay on the line." | "เหตุนี้กำลังประสานความช่วยเหลืออยู่แล้ว และส่งข้อมูลของคุณต่อให้แล้วค่ะ กรุณาถือสายรอไว้ค่ะ" |
| Location corrected | "Got it, Asok junction by the BTS." | "รับทราบค่ะ แยกอโศก ใกล้บีทีเอสนะคะ" |
| Nobody on duty | "A flood at Asok junction. No unit is on duty right now; a dispatcher will follow up. Please stay on the line." | "น้ำท่วมที่แยกอโศกนะคะ ตอนนี้ยังไม่มีหน่วยประจำการ เจ้าหน้าที่ศูนย์จะติดต่อกลับค่ะ กรุณาถือสายรอไว้ค่ะ" |
| Update: accepted | "Update: the rescue center accepted. Niran is on the way and will arrive in about 5 minutes." | "แจ้งความคืบหน้าค่ะ ศูนย์กู้ภัยรับเหตุแล้ว คุณนิรันดร์กำลังไป จะถึงในประมาณห้านาทีค่ะ" |
| Update: no answer / declined | "Update: a dispatcher is arranging another unit." | "แจ้งความคืบหน้าค่ะ เจ้าหน้าที่ศูนย์กำลังจัดหน่วยอื่นให้ค่ะ" |

### Caller one: flood, nobody in danger → police

| Agent asks | English (live demo) | Thai |
|---|---|---|
| What happened | "The road at Asok junction is flooded. The water is knee-high and cars are stalling." | "ถนนตรงแยกอโศกน้ำท่วมค่ะ น้ำสูงถึงเข่า รถดับกันหลายคันแล้ว" |
| Where exactly | "Asok junction, where Sukhumvit Road crosses Asok Montri, by the BTS." | "แยกอโศกค่ะ ตรงที่ถนนสุขุมวิทตัดกับถนนอโศกมนตรี ใกล้บีทีเอส" |
| Hurt or in danger | "No, nobody's hurt." | "ไม่มีใครเจ็บค่ะ" |
| *(agent reads back, says police is being alerted)* | | |
| Name | "Somsri." | "สมศรีค่ะ" |

→ INC-1: flood, Asok junction, nobody in danger. It goes to **police**, and Somchai's phone rings. Somsri stays on the line.

### Caller two (after the rescue center accepted): same flood, someone trapped → linked

| Agent asks | English (live demo) | Thai |
|---|---|---|
| What happened | "The water is rising really fast at Asok junction, and an elderly woman is stuck in her car." | "น้ำขึ้นเร็วมากที่แยกอโศกค่ะ มีคุณยายติดอยู่ในรถ ออกมาไม่ได้" |
| "Are you calling about the flood at Asok junction…?" | "Yes, that's the one." | "ใช่ค่ะ เหตุเดียวกันเลย" |
| *(agent: the rescue center is on the way, minutes left)* | | |
| Name | "Malee." | "มาลีค่ะ" |

→ Linked as report 2 on INC-1: the card now includes the trapped woman, and **nobody is rung**. Each report keeps its caller's name and words, so the record still has Somsri's "knee-high". The minutes Malee hears count down from Niran's "5 minutes".

---

## 2. Briefing → police (Somchai, `/police`)

Police gets every incident first. If the facts show someone trapped, hurt or in danger, or a fire, the agent recommends the rescue center and asks "Do you take it, or shall I pass it to the rescue center?". Otherwise it asks whether police accepts. Either way, police decides.

| Step | English (live demo) | Thai (`/police?lang=th`) |
|---|---|---|
| Agent opens, unprompted | "Flooding at Asok junction, where Sukhumvit Road crosses Asok Montri. The water is knee-high and cars are stalling; nobody is hurt. One caller reported it. Do you accept, and how many minutes until you arrive?" | "น้ำท่วมที่แยกอโศก ตรงถนนสุขุมวิทตัดกับอโศกมนตรีค่ะ น้ำสูงถึงเข่า รถดับหลายคัน ไม่มีผู้บาดเจ็บ มีผู้แจ้งหนึ่งรายค่ะ รับเหตุไหมคะ อีกกี่นาทีถึงคะ" |
| Somchai | "How deep is the water?" | "น้ำลึกแค่ไหนครับ" |
| Agent (from the caller's words) | "The caller said knee-high." | "ผู้แจ้งบอกว่าสูงถึงเข่าค่ะ" |
| Somchai | "This needs a boat and a pump. Pass it to the rescue center." | "ต้องใช้เรือกับเครื่องสูบน้ำ ส่งต่อให้ศูนย์กู้ภัยเลยครับ" |
| Agent (no confirmation question) | "The rescue center is being alerted and has the incident now. Goodbye." | "กำลังแจ้งศูนย์กู้ภัย และส่งเหตุนี้ให้ศูนย์กู้ภัยแล้วค่ะ ขอบคุณค่ะ" |

→ Police: **handed over** to the rescue center, and police is never rung again for this incident. Rescue center: ringing, "passed on by Somchai: boat and pump".

If the agent doesn't have something, it says "I don't have that information." It never guesses.

## 3. Briefing → rescue center (Niran, `/rescue`)

| Step | English (live demo) | Thai (`/rescue?lang=th`) |
|---|---|---|
| Agent opens, unprompted | "Flooding at Asok junction, knee-high, cars stalling, nobody hurt, one caller. Somchai from police passed this incident to you: it needs a boat and a pump. Do you accept, and how many minutes until you arrive?" | "น้ำท่วมที่แยกอโศก น้ำสูงถึงเข่า รถดับหลายคัน ไม่มีผู้บาดเจ็บ มีผู้แจ้งหนึ่งรายค่ะ คุณสมชายจากตำรวจส่งเหตุนี้ให้ศูนย์กู้ภัย เพราะต้องใช้เรือและเครื่องสูบน้ำ รับเหตุไหมคะ อีกกี่นาทีถึงคะ" |
| Niran | "Accept. We'll be there with a boat in 5 minutes." | "รับเหตุครับ จะนำเรือไป อีกห้านาทีถึง" |
| Agent | "Accepted, about 5 minutes. Goodbye." | "รับทราบค่ะ ประมาณห้านาที ขอบคุณค่ะ" |

→ Caller one, still on the line, hears the update. If caller two's report arrives while Niran is still being briefed, the agent tells Niran what is new straight away.

**Unscripted on purpose:** Niran may give another time or decline. The dashboard shows exactly what was said. A decline is never re-dispatched automatically, and nothing ever shows "rescued".

---

## What reaches the responders and the dashboard

| From the call | Where it goes |
|---|---|
| What happened, where, who is hurt or in danger | Incident fields (type, location, summary, injuries), written by the agent through `report_incident`. They're shown on the ringing phone and the dashboard card, and read in the briefing. A later caller's report updates the summary; "nobody hurt" never erases someone already reported in danger |
| Each caller's name, report and words | Stored per caller on the incident. The briefing lists them caller by caller, and the dashboard shows each transcript collapsible |
| A location correction from the first caller | Updates the incident, and a responder being briefed hears it |
| Who passed the incident on, and why | "Requested by" on the rescue center line, "handed over" on the police line, and the opening of the rescue center's briefing |
| Accept with minutes / decline with reason | The agency's status line on the dashboard, an update to callers still on the line, and the minutes left told to any later caller |

## Hardest Q&A questions

1. **"How does it know two calls are the same incident?"** The agent sees the open incidents when a call starts, asks the caller whether it is the same one, and links only on a yes. Each report keeps its own transcript.
2. **"Can the AI dispatch on its own?"** No. Every new incident goes to police by a fixed rule in code. The rescue center is rung only when a police responder passes the incident on or asks for it, and the server records who, why and when. Accepting needs the minutes the responder said.
3. **"Why doesn't the agent ask police to confirm?"** Speed. The responder's words are the decision, and every request is recorded with who made it and why, so it can be audited afterwards.
4. **"Does it work in Thai?"** Yes: English, Thai or both. We demo in English for reliability on stage, and we haven't yet tested it with native speakers on noisy lines.
5. **"What if two responders answer?"** The first answer takes the call, and the other phone shows "taken".
6. **"Is this replacing 191 or 199?"** No. It is a simulation of an overflow layer for a command centre.
