# Demo script

Four people on stage, about 2 minutes of the 3-minute pitch:

| Role | Who | Phone |
|---|---|---|
| Caller 1, สมชาย (Somchai) | teammate | calls the Twilio number |
| Caller 2, มาลี (Malee) | teammate | calls the Twilio number |
| Caller 3, นิรันดร์ (Niran) | teammate | calls the Twilio number |
| Firefighter | teammate | receives the agent's outbound call |
| AI intake agent | the system | answers every call, then calls the firefighter |

**The story in one line:** three calls come in, the system turns them into **two incidents** on the map, and the firefighter gets **one** briefing for the fire, not two.

- Callers 1 and 2 report **the same fire** in Khlong Toei, described in different words. They merge into one red pin. Caller 2 adds that someone is trapped, which raises the severity.
- Caller 3 reports **a gas leak** at Chatuchak. It shows as a separate yellow pin.

All lines are in Thai, with an English translation for the subtitles on the dashboard.

---

## Run of show (what the dashboard shows at each beat)

| # | Beat | Dashboard |
|---|---|---|
| 1 | Somchai calls | Live transcript appears. Red pin drops at Khlong Toei. Incident A: fire, 1 caller |
| 2 | Malee calls | Her call is **merged** into Incident A: pin shows ×2, severity rises to high, "1 person trapped, 2nd floor" is added |
| 3 | Niran calls | Yellow pin at Chatuchak. Incident B: gas leak, 1 caller |
| 4 | Agent calls the firefighter | Incident A status: "calling fire unit" |
| 5 | Firefighter confirms | Incident A status: "dispatched, ETA 8 min" |

Header counter at the end: **3 calls → 2 incidents → 1 briefing call**.

---

## 1. The AI intake agent's script (same for every caller)

The agent always asks four things in this order: name, what is happening, where, and whether anyone is trapped or injured. Then it reads the report back and gives safety advice.

| Step | Thai | English |
|---|---|---|
| Greeting + name | สวัสดีค่ะ ศูนย์รับแจ้งเหตุค่ะ ขอทราบชื่อผู้แจ้งด้วยค่ะ | Hello, emergency reporting centre. May I have your name? |
| What | เกิดเหตุอะไรขึ้นคะ | What is happening? |
| Where | เกิดเหตุที่ไหนคะ บอกชื่อถนน ซอย หรือสถานที่ใกล้เคียงได้เลยค่ะ | Where is it? A road, soi or nearby landmark is fine. |
| People | มีคนติดอยู่ข้างใน หรือมีคนบาดเจ็บไหมคะ | Is anyone trapped inside or injured? |
| Read-back | ขอทวนนะคะ คุณ{ชื่อ} แจ้ง{เหตุ} ที่{สถานที่} ถูกต้องไหมคะ | Let me repeat: {name} is reporting {incident} at {place}. Is that right? |
| Close (new incident) | รับแจ้งแล้วค่ะ กำลังประสานเจ้าหน้าที่ดับเพลิง กรุณาอยู่ห่างจากอาคาร และอย่ากลับเข้าไปข้างในนะคะ | Report received. We are contacting the fire service. Please stay away from the building and do not go back inside. |
| Close (merged into an existing incident) | ขอบคุณค่ะ เหตุนี้มีผู้แจ้งเข้ามาแล้ว และเจ้าหน้าที่กำลังได้รับข้อมูลค่ะ ข้อมูลที่คุณเพิ่มมา ดิฉันจะส่งต่อให้ทันทีค่ะ | Thank you. This incident has already been reported and the fire service is being briefed. I will pass on what you added right away. |
| Gas-leak safety advice | ระหว่างนี้ อย่าเปิดหรือปิดสวิตช์ไฟ และอย่าจุดไฟนะคะ ให้ทุกคนออกห่างจากร้านค่ะ | Meanwhile, do not switch any lights on or off and do not light anything. Get everyone away from the shop. |

The **merged** closing line is the moment that shows the grouping live: the agent knows, while still on the call, that this is the same fire.

---

## 2. What the callers say

### Caller 1: สมชาย (Somchai), fire at Khlong Toei

| Agent asks | Somchai says (Thai) | English |
|---|---|---|
| Name | ผมชื่อสมชายครับ | My name is Somchai. |
| What | ไฟไหม้ครับ! ห้องแถวไฟไหม้ ควันดำเต็มไปหมดเลยครับ | Fire! A shophouse is on fire, there's black smoke everywhere. |
| Where | ตรงข้ามตลาดคลองเตยครับ ถนนพระรามสี่ | Opposite Khlong Toei Market, on Rama IV Road. |
| People | ไม่แน่ใจครับ เห็นคนวิ่งออกมาหลายคน | I'm not sure. I saw a lot of people running out. |
| Read-back | ใช่ครับ | Yes. |

→ Agent uses the **new incident** closing line. Red pin appears.

### Caller 2: มาลี (Malee), the same fire, in different words

| Agent asks | Malee says (Thai) | English |
|---|---|---|
| Name | ดิฉันชื่อมาลีค่ะ | My name is Malee. |
| What | ตึกแถวไฟไหม้ค่ะ ควันเยอะมาก | A row building is on fire, there's a lot of smoke. |
| Where | แยกคลองเตยค่ะ ถนนพระรามสี่ | Khlong Toei intersection, Rama IV Road. |
| People | มีค่ะ! มีคุณยายติดอยู่ชั้นสอง ลงมาไม่ได้ค่ะ | Yes! An old lady is stuck on the second floor, she can't get down. |
| Read-back | ใช่ค่ะ | Yes. |

→ Agent uses the **merged** closing line. The pin shows ×2 and the incident is marked "1 person trapped".

Malee deliberately says "ตึกแถว" instead of "ห้องแถว" and a different landmark, so the merge has to work on meaning and location, not identical words.

### Caller 3: นิรันดร์ (Niran), gas leak at Chatuchak

| Agent asks | Niran says (Thai) | English |
|---|---|---|
| Name | ผมชื่อนิรันดร์ครับ | My name is Niran. |
| What | ได้กลิ่นแก๊สแรงมากครับ ถังแก๊สร้านก๋วยเตี๋ยวรั่ว | There's a really strong smell of gas. A noodle shop's gas cylinder is leaking. |
| Where | ตลาดนัดจตุจักร ใกล้ประตูหนึ่งครับ | Chatuchak Weekend Market, near Gate 1. |
| People | ไม่มีครับ คนออกมาหมดแล้ว | No, everyone is out. |
| Read-back | ใช่ครับ | Yes. |

→ Agent uses the **new incident** closing line plus the **gas-leak safety advice**. Yellow pin appears.

---

## 3. The agent's script when it calls the firefighter

One call for Incident A, built from **both** callers' reports.

| Step | Thai | English |
|---|---|---|
| Opening | สวัสดีค่ะ ระบบรับแจ้งเหตุอัตโนมัติค่ะ มีเหตุไฟไหม้ที่ต้องส่งต่อค่ะ | Hello, this is the automated reporting system. I have a fire to hand over. |
| Briefing (generated by the system, word for word) | แจ้งเหตุไฟไหม้ ที่ ตรงข้ามตลาดคลองเตย ถนนพระรามสี่ มีผู้แจ้ง 2 ราย รายแรกเมื่อ 3 นาทีที่แล้ว มีผู้ติดค้าง 1 คน (คุณยาย ชั้นสอง) ไม่ทราบว่ามีผู้บาดเจ็บหรือไม่ ระดับความรุนแรงสูง | Fire reported opposite Khlong Toei Market, Rama IV Road. 2 callers, first report 3 minutes ago. 1 person trapped (an old lady, second floor). Not known whether anyone is injured. Severity high. |
| Ask | รบกวนยืนยันการรับเหตุ และเวลาที่คาดว่าจะถึงค่ะ | Please confirm you are taking this, and your estimated arrival time. |
| When it doesn't know | ผู้แจ้งไม่ได้ระบุค่ะ ต้องการให้โทรกลับไปถามผู้แจ้งไหมคะ | The callers didn't say. Do you want me to call them back and ask? |
| Confirm back | รับทราบค่ะ รถดับเพลิงสองคัน รถกู้ภัยหนึ่งคัน ถึงในประมาณแปดนาที ถ้ามีผู้แจ้งเพิ่ม จะส่งข้อมูลให้ทาง SMS ทันทีค่ะ | Understood: two fire engines and one rescue vehicle, about eight minutes away. If more people call, I'll send the update by SMS straight away. |

The "when it doesn't know" line matters for the Q&A: the agent says it does not know instead of making something up.

---

## 4. What we say as the firefighter

| Firefighter says (Thai) | English | What the system does |
|---|---|---|
| รับทราบครับ ทางเข้ารถดับเพลิงเข้าได้ไหมครับ | Copy. Can a fire engine get in there? | Agent answers with the "when it doesn't know" line |
| ไม่ต้องครับ ส่งรถดับเพลิงสองคันกับรถกู้ภัยหนึ่งคัน ถึงในประมาณแปดนาทีครับ | No need. Sending two fire engines and one rescue vehicle, there in about eight minutes. | Pulls out "2 engines, 1 rescue, ETA 8 min". Agent reads it back. Dashboard status → dispatched |
| ครับ ขอบคุณครับ | OK, thanks. | Call ends |

Optional, if there is time: the firefighter adds "มีเหตุอื่นอีกไหมครับ" (Anything else?), and the agent answers "มีอีกหนึ่งเหตุค่ะ แก๊สรั่วที่ตลาดนัดจตุจักร ใกล้ประตูหนึ่ง ไม่มีผู้บาดเจ็บค่ะ" (One more: a gas leak at Chatuchak Weekend Market near Gate 1, no one injured).

---

## What the system pulls out of each call

This is what the Twilio side hands to grouping, and what grouping hands to the dashboard.

| Call | Name | Category (pin colour) | Location as spoken | Trapped / injured | Incident |
|---|---|---|---|---|---|
| 1 | สมชาย | fire (red) | ตรงข้ามตลาดคลองเตย ถนนพระรามสี่ | unknown | A (new) |
| 2 | มาลี | fire (red) | แยกคลองเตย ถนนพระรามสี่ | 1 trapped, 2nd floor | A (merged) |
| 3 | นิรันดร์ | gas leak (yellow) | ตลาดนัดจตุจักร ใกล้ประตูหนึ่ง | none | B (new) |

Proposed colours: red = fire, yellow = hazard (gas or chemical), blue = rescue or other. Pin size or a badge shows the number of callers.

## Rehearsal notes

- Callers 1 and 2 should call close together (within a minute). Real fires get many calls at once, and that is the problem we solve.
- Stick to the lines. The grouping is tuned on these three calls, so improvising on stage is a risk.
- Record one clean run as a backup video for `demo/` in case Twilio or the venue Wi-Fi fails.
