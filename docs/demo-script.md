# FloodLink demo script: Asok junction

Rehearsal script for the flow in [floodlink-context.md §3](floodlink-context.md) and the `add-browser-voice-intake`, `add-officer-dispatch` and `add-thai-language-option` specs. **Everything is simulated:** fictional callers and victims, teammates as responders, no real emergency numbers dialled.

> **Language: FloodLink works in Thai and English. The live demo is in English.**
> - **On this branch (`main` plus this script) only English runs.** The Thai and bilingual modes (`?lang=th`, `?lang=both`) come from the `add-thai-language-option` change on branch `bernardo`, which is not on `main` yet. Test English on the phones now.
> - **English (live demo, default):** open the pages as they are: `/`, `/officer`, `/dashboard`.
> - **Thai:** open `/?lang=th` for the caller and `/officer?lang=th` for responders, or start the server with `FLOODLINK_LANGUAGE=th`.
> - **Both:** `?lang=both` greets in both languages and follows whichever one the person speaks.
>
> **Every line below has both languages.** We say the English column on stage. The Thai column is what the same call sounds like in Thai mode.
>
> **In every mode,** incident fields (type, summary, injuries) are written in English, so any responder and the dashboard can read every incident, and transcripts keep the language that was spoken.
>
> **Agent lines are the expected wording.** The model says them from its instructions (`agent.py`, `briefing.py`, `language.py`). Only the greetings are fixed text.

| Role | Who | Device |
|---|---|---|
| Caller one | teammate | laptop call page (`/`) |
| Caller two | teammate (or the same one, second call) | laptop call page (`/`) |
| Police, "Somchai" | teammate | phone, officer page (`/officer`), earphones |
| Fire and rescue, "Niran" | teammate | phone, officer page (`/officer`), earphones |
| Presenter | teammate | dashboard (`/dashboard`) on the projector |

**The story in one line:** two calls become one linked incident, police is briefed by voice and asks fire for a boat, fire accepts with "5 minutes", and the dashboard shows every step.

---

## Run of show (target under 3:00)

| Time | Stage | On stage | Dashboard |
|---|---|---|---|
| 0:00–0:15 | 0 | Hook. Somchai (police) and Niran (fire) are already on duty | Somchai under police, Niran under fire. No incidents |
| 0:15–0:50 | 1 | **Caller one**, full call | INC-1: flood, Asok junction, no injuries, 1 report. Police: ringing. Somchai's phone rings |
| 0:50–1:25 | 2 | **Caller two.** The agent asks whether this is the flooding already reported, and the caller says yes | Same card: 2 reports, summary now includes the elderly woman. No second dispatch. The ringing police card updates |
| 1:25–2:05 | 3 | **Somchai answers.** Briefed unprompted, asks how deep the water is, asks fire for a boat | Police: in briefing (Somchai). Fire: ringing, requested by Somchai, "need a rescue boat" |
| 2:05–2:35 | 4 | **Niran answers.** Briefing opens with who asked and why. Accepts with "5 minutes" | Fire: accepted, Niran, 5 min |
| 2:35–2:50 | 5 | Caller two, still on the line, hears it. Presenter: "Same call works in Thai: `?lang=th`" | Every transcript is visible on the card |

**Rehearse this:**
- **Police must not answer too early.** Somchai lets the phone ring until caller two has confirmed, so the briefing covers both reports. The ring times out after 90 s.
- **Caller two stays on the line** until fire accepts, otherwise stage 5 has nobody to tell.
- **Run the "not the same incident" case once:** caller two says "No, this is a different place", and a second incident is created.
- **Run one full Thai call** (`/?lang=th`) and one `?lang=both` call that switches language halfway, so we can answer "does it really work in Thai?" with something we have heard ourselves.

---

## 1. Intake agent (both callers)

One short question at a time: what happened, the exact location, whether anyone is hurt or trapped, a callback number. The agent reads the location back and never promises help will arrive. It only says which agency is being alerted.

| Step | English (live demo) | Thai (`?lang=th`) |
|---|---|---|
| Greeting (fixed text) | "Bangkok emergency line, what is your emergency?" | "สายด่วนเหตุฉุกเฉินกรุงเทพฯ ค่ะ เกิดเหตุอะไรคะ" |
| Location | "Where exactly are you? A street, soi, BTS or MRT station, or a landmark." | "เกิดเหตุที่ไหนคะ บอกชื่อถนน ซอย สถานีบีทีเอสหรือเอ็มอาร์ที หรือสถานที่ใกล้เคียงได้เลยค่ะ" |
| People | "Is anyone hurt or trapped?" | "มีคนบาดเจ็บหรือติดอยู่ไหมคะ" |
| Callback | "What number can we call you back on?" | "ขอเบอร์โทรกลับด้วยค่ะ" |
| Read-back | "So that's {location}. Is that right?" | "ขอทวนนะคะ เกิดเหตุที่{สถานที่} ถูกต้องไหมคะ" |
| Possible match | "Are you calling about the {type} at {location} that was already reported?" | "ใช่เหตุ{ประเภท}ที่{สถานที่}ที่มีคนแจ้งไว้แล้วหรือเปล่าคะ" |
| Close: new incident | "Thank you. I'm alerting the {agency} now. Please stay on the line." | "ขอบคุณค่ะ กำลังแจ้ง{หน่วยงาน}ให้นะคะ กรุณาถือสายรอไว้ก่อนค่ะ" |
| Close: linked report | "Thank you. Help is already being arranged for that incident, and I've passed on what you told me. Please stay on the line." | "ขอบคุณค่ะ เหตุนี้กำลังประสานความช่วยเหลืออยู่แล้ว และส่งข้อมูลของคุณต่อให้แล้วค่ะ กรุณาถือสายรอไว้ค่ะ" |
| Close: nobody on duty | "Thank you. I've logged this, and a dispatcher will follow up with you." | "ขอบคุณค่ะ บันทึกเหตุไว้แล้ว เจ้าหน้าที่ศูนย์จะติดต่อกลับนะคะ" |
| Update while on the line | "An update: {agency} has accepted and is about {minutes} minutes away." | "แจ้งความคืบหน้าค่ะ {หน่วยงาน}รับเหตุแล้ว จะถึงในประมาณ {นาที} นาทีค่ะ" |

In Thai mode the agent still writes the incident in English, for example location "แยกอโศก (Asok junction)" and summary "Road flooded knee-high, cars stalling." So the English-speaking dashboard and any responder can read it.

### Caller one

| Agent asks | English (live demo) | Thai |
|---|---|---|
| What happened | "The road at Asok junction is flooded. The water is knee-high and cars are stalling." | "ถนนตรงแยกอโศกน้ำท่วมครับ น้ำสูงถึงเข่า รถดับกันหลายคันแล้ว" |
| Where exactly | "Asok junction, where Sukhumvit Road crosses Asok Montri, by the BTS." | "แยกอโศกครับ ตรงที่ถนนสุขุมวิทตัดกับถนนอโศกมนตรี ใกล้บีทีเอส" |
| Hurt or trapped | "No, nobody's hurt." | "ไม่มีใครเจ็บครับ" |
| Callback | "081 234 5678." | "ศูนย์แปดหนึ่ง สองสามสี่ ห้าหกเจ็ดแปดครับ" |
| Read-back | "Yes, that's right." | "ใช่ครับ ถูกต้อง" |

→ Incident created: flood, Asok junction, no injuries. A flood with nobody trapped goes to **police** first.

### Caller two

| Agent asks | English (live demo) | Thai |
|---|---|---|
| What happened | "The water is rising really fast at Asok, and there's an elderly woman stuck in her car." | "น้ำขึ้นเร็วมากเลยค่ะที่อโศก มีคุณยายติดอยู่ในรถ ออกมาไม่ได้" |
| Where exactly | "Asok, near the BTS station." | "อโศกค่ะ ใกล้สถานีบีทีเอส" |
| Possible match | "Yes, that's the one." | "ใช่ค่ะ เหตุเดียวกันเลย" |
| Hurt or trapped | "The old lady can't get out of her car. I don't know if she's hurt." | "คุณยายออกจากรถไม่ได้ค่ะ ไม่รู้ว่าบาดเจ็บหรือเปล่า" |
| Callback | "089 876 5432." | "ศูนย์แปดเก้า แปดเจ็ดหก ห้าสี่สามสองค่ะ" |
| Read-back | "Yes." | "ใช่ค่ะ" |

→ Linked as report 2: the summary now includes the trapped woman, the location stays "Asok junction", and nothing is dispatched again.

Callers use ครับ or ค่ะ to match the speaker.

---

## 2. Briefing agent → police (Somchai)

| Step | English (live demo) | Thai (`/officer?lang=th`) |
|---|---|---|
| Opening (unprompted) | "This is FloodLink, a simulation. Incident INC-1: Asok junction is flooded and the water is rising fast. An elderly woman is stuck in her car. Two callers reported it. Can you accept, and when can you be there?" | "ฟลัดลิงก์ค่ะ เป็นการจำลองสถานการณ์ เหตุ INC-1 น้ำท่วมที่แยกอโศก น้ำกำลังขึ้นเร็ว มีคุณยายติดอยู่ในรถ มีผู้แจ้งสองรายค่ะ รับเหตุไหมคะ จะถึงในกี่นาทีคะ" |
| Somchai: depth? | "How deep is the water?" | "น้ำลึกแค่ไหนครับ" |
| Agent answers from the reports | "Caller one said knee-high, and caller two said it is rising fast." | "ผู้แจ้งรายแรกบอกว่าสูงถึงเข่า รายที่สองบอกว่าน้ำกำลังขึ้นเร็วค่ะ" |
| Somchai: injured? | "Is the woman injured?" | "คุณยายบาดเจ็บไหมครับ" |
| Agent doesn't know | "I don't have that information. The caller didn't know." | "ไม่มีข้อมูลส่วนนั้นค่ะ ผู้แจ้งไม่ทราบค่ะ" |
| Somchai escalates | "We need fire and rescue with a rescue boat." | "ขอหน่วยดับเพลิงและกู้ภัยพร้อมเรือกู้ภัยด้วยครับ" |
| Agent confirms first | "To confirm, you want me to call fire and rescue for a rescue boat?" | "ยืนยันนะคะ ให้เรียกหน่วยดับเพลิงและกู้ภัยพร้อมเรือกู้ภัย ใช่ไหมคะ" |
| Somchai | "Yes." | "ใช่ครับ" |
| Agent | "Fire and rescue is being rung now." | "กำลังเรียกหน่วยดับเพลิงและกู้ภัยให้ค่ะ" |

## 3. Briefing agent → fire and rescue (Niran)

| Step | English (live demo) | Thai |
|---|---|---|
| Opening (unprompted) | "This is FloodLink, a simulation. Somchai from police asked for fire and rescue: they need a rescue boat. Incident INC-1: Asok junction is flooded, the water is rising fast, and an elderly woman is stuck in her car. Can you accept, and how many minutes away are you?" | "ฟลัดลิงก์ค่ะ เป็นการจำลองสถานการณ์ คุณสมชายจากตำรวจขอหน่วยดับเพลิงและกู้ภัย ต้องการเรือกู้ภัยค่ะ เหตุ INC-1 น้ำท่วมที่แยกอโศก น้ำกำลังขึ้นเร็ว มีคุณยายติดอยู่ในรถ รับเหตุไหมคะ อีกกี่นาทีถึงคะ" |
| Niran | "Accept. We'll be there in 5 minutes." | "รับเหตุครับ อีกห้านาทีถึง" |
| Agent | "Thank you. Fire and rescue accepted, about 5 minutes. I'll let the callers know." | "ขอบคุณค่ะ หน่วยดับเพลิงและกู้ภัยรับเหตุแล้ว ประมาณห้านาที จะแจ้งผู้แจ้งให้ทราบค่ะ" |

**Unscripted on purpose:** Niran may say 8 minutes or decline. The dashboard must show exactly what was said. A decline is never re-dispatched automatically, and nothing ever shows "rescued".

---

## Hardest Q&A questions

1. **"Does it actually work in Thai?"** Yes. Every agent runs in English, Thai or both, and in both mode it follows the caller's language. We demo in English for reliability on stage. Incidents are kept in English so any responder can read them, and each caller's words are kept in their own language. We have not yet tested it with native speakers on noisy lines, so we say "supported", not "validated".
2. **"How does it know two calls are the same incident?"** The agent sees the open incidents when the call starts and asks the caller to confirm. It links only on a yes, and on a no it opens a separate incident. Each report keeps its own transcript.
3. **"Can the AI dispatch on its own?"** No. The first agency follows a fixed routing rule (police for a flood with nobody trapped, fire when someone is trapped). A second agency is rung only when a responder asks for it, and the server records who asked, why and when. Accepting requires the arrival time the responder said.
4. **"What if two responders answer?"** The first answer claims the assignment, and the other phone stops ringing and shows "taken".
5. **"Is this replacing 191 or 1669?"** No. It is a simulation of an overflow layer for a command centre.
