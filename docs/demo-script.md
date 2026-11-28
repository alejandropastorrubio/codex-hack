# FloodLink demo script: Asok junction

Rehearsal script for the flow in [floodlink-context.md §3](floodlink-context.md) and the code on `main` (`agent.py`, `briefing.py`). **Everything is simulated:** fictional callers and victims, teammates as responders, no real emergency number is ever dialled.

> **Three roles: callers, police (191) and the rescue center (199).** The rescue center handles rescue *and* fire. There is no separate fire or ambulance page.
>
> **Language: FloodLink works in Thai and English. The live demo is in English.**
> - **English (live demo, default):** use the pages as they are.
> - **Thai:** add `?lang=th` to the caller and responder pages, or set `FLOODLINK_LANGUAGE=th`.
> - **Both:** `?lang=both` follows whichever language the person speaks.
> - **Where it lives:** Thai mode is in `add-thai-language-option` (branch `bernardo`). Check that it's on the branch you run before showing Thai.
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
- Run the server with `RING_TIMEOUT_S=180`, so police can wait for caller two without the ring timing out.
- Start the tunnel, and give the phones `https://<tunnel>/police` and `https://<tunnel>/rescue`.

**The story in one line:** two calls become one linked incident. Police is briefed by voice and asks the rescue center for a boat. The rescue center accepts with "5 minutes", and the dashboard shows every step.

---

## Run of show (target under 3:00)

| Time | Stage | On stage | Dashboard |
|---|---|---|---|
| 0:00–0:15 | 0 | Hook. Somchai (police) and Niran (rescue center) are already on duty | Somchai under police, Niran under rescue center. No incidents |
| 0:15–0:50 | 1 | **Caller one**, full call | INC-1: flood, Asok junction, nobody in danger, 1 report. Police: ringing |
| 0:50–1:25 | 2 | **Caller two.** The agent asks whether this is the flood already reported; the caller says yes | Same card: 2 reports, now with the elderly woman. No new dispatch. The police ring updates |
| 1:25–2:05 | 3 | **Somchai answers.** Briefed unprompted, asks how deep the water is, asks the rescue center for a boat, sends a patrol car | Police: in briefing, then accepted (10 min). Rescue center: ringing, requested by Somchai, "boat" |
| 2:05–2:35 | 4 | **Niran answers.** The briefing opens with who asked and why. Accepts with "5 minutes" | Rescue center: accepted, Niran, 5 min |
| 2:35–2:50 | 5 | Caller two, still on the line, hears it. Presenter: "The same call works in Thai" | Every transcript visible on the card |

**Rehearse this:**
- **Somchai lets the phone ring** until caller two has confirmed, so the briefing covers both reports.
- **Caller two stays on the line** until the rescue center accepts, otherwise stage 5 has nobody to tell.
- **Say the place clearly:** "Asok junction, Sukhumvit Road". The briefing can only repeat what the speech-to-text heard.
- **Run the "not the same incident" case once:** caller two says "No, this is somewhere else", and a second incident is created.

---

## 1. Intake agent (both callers)

It asks only for what it doesn't know yet, one short question at a time:
1. what happened;
2. the exact location (a road, soi, junction, BTS/MRT station or landmark is enough);
3. whether anyone is hurt or in danger;
4. the caller's name and a callback number.

It reads the location back and never says help is on the way. It only says which agency is being alerted.

**Routing (fixed rule, in code):**
- **Rescue center:** anyone trapped, hurt or needing evacuation, and fires.
- **Police:** a flood where nobody is in danger, crime, traffic, and everything else.

| Step | English (live demo) | Thai (`?lang=th`) |
|---|---|---|
| Greeting (fixed text) | "Bangkok emergency line, what is your emergency?" | "สายด่วนเหตุฉุกเฉินกรุงเทพฯ ค่ะ เกิดเหตุอะไรคะ" |
| Location | "Where exactly is this? A road, soi, junction or BTS station is fine." | "เกิดเหตุที่ไหนคะ บอกชื่อถนน ซอย แยก หรือสถานีบีทีเอสได้เลยค่ะ" |
| People | "Is anyone hurt, trapped or in danger?" | "มีคนบาดเจ็บ ติดอยู่ หรือตกอยู่ในอันตรายไหมคะ" |
| Name + callback | "Can I have your name and a number to call you back on?" | "ขอชื่อและเบอร์โทรกลับด้วยค่ะ" |
| Read-back | "So that's {location}. Is that correct?" | "ขอทวนนะคะ เกิดเหตุที่{สถานที่} ถูกต้องไหมคะ" |
| Possible match | "Are you calling about the {type} at {location} that was already reported?" | "ใช่เหตุ{ประเภท}ที่{สถานที่}ที่มีคนแจ้งไว้แล้วหรือเปล่าคะ" |
| New incident | "{Police (191) / The rescue center (199)} is being alerted. Please stay on the line." | "กำลังแจ้ง{ตำรวจ 191 / ศูนย์กู้ภัย 199}ให้นะคะ กรุณาถือสายรอไว้ค่ะ" |
| Linked report | "Help is already being arranged for this incident, and your details were passed on. Please stay on the line." | "เหตุนี้กำลังประสานความช่วยเหลืออยู่แล้ว และส่งข้อมูลของคุณต่อให้แล้วค่ะ กรุณาถือสายรอไว้ค่ะ" |
| Nobody on duty | "A dispatcher will follow up with you. Please stay on the line." | "เจ้าหน้าที่ศูนย์จะติดต่อกลับนะคะ กรุณาถือสายรอไว้ค่ะ" |
| Update: accepted | "Update: the rescue center accepted and is about 5 minutes away." | "แจ้งความคืบหน้าค่ะ ศูนย์กู้ภัยรับเหตุแล้ว จะถึงในประมาณห้านาทีค่ะ" |
| Update: no answer / declined | "Update: a dispatcher is arranging another unit." | "แจ้งความคืบหน้าค่ะ เจ้าหน้าที่ศูนย์กำลังจัดหน่วยอื่นให้ค่ะ" |

### Caller one: flood, nobody in danger → police

| Agent asks | English (live demo) | Thai |
|---|---|---|
| What happened | "The road at Asok junction is flooded. The water is knee-high and cars are stalling." | "ถนนตรงแยกอโศกน้ำท่วมค่ะ น้ำสูงถึงเข่า รถดับกันหลายคันแล้ว" |
| Where exactly | "Asok junction, where Sukhumvit Road crosses Asok Montri, by the BTS." | "แยกอโศกค่ะ ตรงที่ถนนสุขุมวิทตัดกับถนนอโศกมนตรี ใกล้บีทีเอส" |
| Hurt or in danger | "No, nobody's hurt." | "ไม่มีใครเจ็บค่ะ" |
| Name + callback | "Somsri. 081 234 5678." | "สมศรีค่ะ ศูนย์แปดหนึ่ง สองสามสี่ ห้าหกเจ็ดแปด" |
| Read-back | "Yes, that's right." | "ใช่ค่ะ ถูกต้อง" |

→ INC-1: flood, Asok junction, nobody in danger, so it goes to **police**. Somchai's phone rings.

### Caller two: same flood, someone trapped → linked

| Agent asks | English (live demo) | Thai |
|---|---|---|
| What happened | "The water is rising really fast at Asok junction, and an elderly woman is stuck in her car." | "น้ำขึ้นเร็วมากที่แยกอโศกค่ะ มีคุณยายติดอยู่ในรถ ออกมาไม่ได้" |
| "Are you calling about the flood at Asok junction…?" | "Yes, that's the one." | "ใช่ค่ะ เหตุเดียวกันเลย" |
| Hurt or in danger | "She can't get out of the car. I don't know if she's hurt." | "คุณยายออกจากรถไม่ได้ค่ะ ไม่รู้ว่าบาดเจ็บหรือเปล่า" |
| Name + callback | "Malee. 089 876 5432." | "มาลีค่ะ ศูนย์แปดเก้า แปดเจ็ดหก ห้าสี่สามสอง" |
| Read-back | "Yes." | "ใช่ค่ะ" |

→ Linked as report 2 on INC-1: the summary now includes the trapped woman, and nothing is dispatched again. Each report keeps its caller's name and what they reported, so the briefing still has caller one's "knee-high".

---

## 2. Briefing → police (Somchai, `/police`)

| Step | English (live demo) | Thai (`/police?lang=th`) |
|---|---|---|
| Agent opens, unprompted | "Flooding at Asok junction, where Sukhumvit Road crosses Asok Montri. The water is rising fast and an elderly woman is stuck in her car; injuries unknown. Two callers reported it. Do you accept, and how many minutes until you arrive?" | "น้ำท่วมที่แยกอโศก ตรงถนนสุขุมวิทตัดกับอโศกมนตรีค่ะ น้ำกำลังขึ้นเร็ว มีคุณยายติดอยู่ในรถ ไม่ทราบว่าบาดเจ็บหรือไม่ มีผู้แจ้งสองรายค่ะ รับเหตุไหมคะ อีกกี่นาทีถึงคะ" |
| Somchai | "How deep is the water?" | "น้ำลึกแค่ไหนครับ" |
| Agent (from caller one's words) | "Caller one said knee-high, and caller two said it is rising fast." | "ผู้แจ้งรายแรกบอกว่าสูงถึงเข่า รายที่สองบอกว่าน้ำกำลังขึ้นเร็วค่ะ" |
| Somchai | "We need the rescue center to send a boat for the woman." | "ขอศูนย์กู้ภัยส่งเรือมาช่วยคุณยายด้วยครับ" |
| Agent confirms first | "To confirm: you want the rescue center, for a boat?" | "ยืนยันนะคะ ให้เรียกศูนย์กู้ภัย พร้อมเรือ ใช่ไหมคะ" |
| Somchai | "Yes." | "ใช่ครับ" |
| Agent | "The rescue center is being rung now. Do you accept the incident yourself?" | "กำลังเรียกศูนย์กู้ภัยให้ค่ะ ตำรวจรับเหตุด้วยไหมคะ" |
| Somchai | "Yes, a patrol car will close the road. Ten minutes." | "รับครับ จะส่งรถสายตรวจไปปิดถนน อีกสิบนาที" |

If the agent doesn't have something, it says "I don't have that information." It never guesses.

## 3. Briefing → rescue center (Niran, `/rescue`)

| Step | English (live demo) | Thai (`/rescue?lang=th`) |
|---|---|---|
| Agent opens, unprompted | "Somchai from police requested the rescue center: a boat for an elderly woman stuck in her car. Flooding at Asok junction, water rising fast, two callers. Do you accept, and how many minutes until you arrive?" | "คุณสมชายจากตำรวจขอศูนย์กู้ภัยค่ะ ต้องการเรือไปช่วยคุณยายที่ติดอยู่ในรถ น้ำท่วมที่แยกอโศก น้ำกำลังขึ้นเร็ว มีผู้แจ้งสองราย รับเหตุไหมคะ อีกกี่นาทีถึงคะ" |
| Niran | "Accept. We'll be there with a boat in 5 minutes." | "รับเหตุครับ จะนำเรือไป อีกห้านาทีถึง" |
| Agent | "Accepted, about 5 minutes. Goodbye." | "รับทราบค่ะ ประมาณห้านาที ขอบคุณค่ะ" |

**Unscripted on purpose:** Niran may say another time or decline. The dashboard shows exactly what was said. A decline is never re-dispatched automatically, and nothing ever shows "rescued".

---

## What reaches the responders and the dashboard

| From the call | Where it goes |
|---|---|
| What happened, where, who is hurt or in danger | Incident fields (type, location, summary, injuries), written by the agent through `report_incident`. They're shown on the ringing phone and the dashboard card, and read in the briefing |
| Each caller's name, report and words | Stored per caller on the incident (name, what they reported, transcript). The briefing lists them caller by caller; the dashboard shows each transcript collapsible |
| Callback number | Stored on the incident and kept private |
| Who asked for the rescue center, and why | "Requested by" on the rescue center line, and the opening of its briefing |
| Accept with minutes / decline with reason | The agency's status line on the dashboard, and an update to callers still on the line |

## Hardest Q&A questions

1. **"How does it know two calls are the same incident?"** The agent sees the open incidents when a call starts, asks the caller to confirm, and links only on a yes. Each report keeps its own transcript.
2. **"Can the AI dispatch on its own?"** No. The first agency follows a fixed routing rule. The rescue center is rung only when police asks for it, and the server records who asked, why and when. Accepting needs the minutes the responder said.
3. **"Does it work in Thai?"** Yes: English, Thai or both. We demo in English for reliability on stage, and we haven't yet tested it with native speakers on noisy lines.
4. **"What if two responders answer?"** The first answer takes the call, and the other phone shows "taken".
5. **"Is this replacing 191 or 199?"** No. It is a simulation of an overflow layer for a command centre.
