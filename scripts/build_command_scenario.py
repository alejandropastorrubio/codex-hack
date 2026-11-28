"""Build the simulated Bangkok flood scenario for the police command dashboard.

Every caller, voice, location and transcript here is fictional. The clips are
synthetic speech from macOS `say`, so the dashboard can show a real audio
player and waveform without recording anyone.

    uv run python scripts/build_command_scenario.py          # macOS only (say, ffmpeg)

Writes web/command/scenario.json and web/command/clips/*.m4a.
"""

from __future__ import annotations

import array
import json
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "web" / "command"
CLIPS = OUT / "clips"
RATE = 16_000
GAP_S = 0.32
PEAKS = 72
AGENT_VOICE = "Samantha"

PLACES = {
    "asok": ("Asok junction, Sukhumvit Rd", "Watthana", 13.7372, 100.5603, "landmark"),
    "soi23house": ("House on Sukhumvit Soi 23, near Asok", "Watthana", 13.7393, 100.5631, "street"),
    "soi23street": ("Sukhumvit Soi 23, near Asok", "Watthana", 13.7386, 100.5625, "street"),
    "soi24": ("Sukhumvit Soi 24, Phrom Phong", "Khlong Toei", 13.7290, 100.5700, "street"),
    "ktmarket": ("Khlong Toei market, Rama 4 Rd", "Khlong Toei", 13.7186, 100.5562, "landmark"),
    "soi39": ("Sukhumvit Soi 39", "Watthana", 13.7340, 100.5745, "street"),
    "nana": ("Nana BTS, Sukhumvit Soi 4", "Khlong Toei", 13.7405, 100.5550, "landmark"),
    "rama4": ("Rama 4 Rd near Lumphini MRT", "Pathum Wan", 13.7255, 100.5450, "landmark"),
    "ratchada": ("Ratchadaphisek x Lat Phrao intersection", "Chatuchak", 13.8066, 100.5740, "landmark"),
    "ladprao": ("Lat Phrao Soi 71", "Wang Thonglang", 13.7975, 100.6050, "street"),
    "victory": ("Victory Monument roundabout", "Ratchathewi", 13.7649, 100.5383, "landmark"),
    "dindaeng": ("Din Daeng flats, Block 12", "Din Daeng", 13.7700, 100.5560, "street"),
    "ramk": ("Ramkhamhaeng Soi 24", "Bang Kapi", 13.7545, 100.6170, "street"),
    "bangkapi": ("Bang Kapi junction", "Bang Kapi", 13.7660, 100.6430, "landmark"),
    "onnut": ("On Nut BTS, Sukhumvit 77", "Suan Luang", 13.7057, 100.6010, "landmark"),
    "bangna": ("Bang Na intersection", "Bang Na", 13.6683, 100.6040, "landmark"),
    "latkrabang": ("Lat Krabang Rd near Soi 5", "Lat Krabang", 13.7230, 100.7450, "approximate"),
    "minburi": ("Min Buri market", "Min Buri", 13.8130, 100.7480, "landmark"),
    "donmueang": ("Vibhavadi Rd near Don Mueang", "Don Mueang", 13.9060, 100.5990, "approximate"),
    "laksi": ("Lak Si roundabout", "Lak Si", 13.8870, 100.5790, "landmark"),
    "silom": ("Silom Soi 9", "Bang Rak", 13.7255, 100.5280, "street"),
    "wongwian": ("Wongwian Yai roundabout", "Khlong San", 13.7260, 100.4950, "landmark"),
    "chatuchak": ("Kamphaeng Phet Rd, Chatuchak", "Chatuchak", 13.8010, 100.5500, "approximate"),
}

VOICES = [
    "Rishi", "Karen", "Moira", "Tessa", "Daniel", "Kathy", "Fred", "Ralph", "Albert",
    "Flo (Inglés (EE. UU.))", "Reed (Inglés (EE. UU.))", "Sandy (Inglés (EE. UU.))",
    "Shelley (Inglés (RU))", "Eddy (Inglés (RU))", "Rocko (Inglés (EE. UU.))",
]
ELDER_VOICES = ["Grandma (Inglés (EE. UU.))", "Grandpa (Inglés (RU))"]

# name, Thai script, voice hint ("elder" picks an older voice)
PEOPLE = [
    ("Somsri", "สมศรี"), ("Malee", "มาลี"),  # the two demo callers, named as they say it
    ("Anan Chaiyaporn", "อนันต์ ชัยพร"), ("Pimchanok Thongdee", "พิมพ์ชนก ทองดี"),
    ("Wichai Boonmee", "วิชัย บุญมี"), ("Kanokwan Saelim", "กนกวรรณ แซ่ลิ้ม"),
    ("Prasert Wongsa", "ประเสริฐ วงศ์ษา"), ("Nittaya Kaewkla", "นิตยา แก้วกล้า"),
    ("Thanawat Phumee", "ธนวัฒน์ ภูมี"), ("Siriporn Inthara", "ศิริพร อินทรา"),
    ("Chaiwat Noknoi", "ชัยวัฒน์ นกน้อย"), ("Ratana Jaidee", "รัตนา ใจดี"),
    ("Supachai Mekhin", "ศุภชัย เมฆินทร์"), ("Ploy Arunrat", "พลอย อรุณรัตน์"),
    ("Kittisak Duangjai", "กิตติศักดิ์ ดวงใจ"), ("Orathai Suwan", "อรทัย สุวรรณ"),
    ("Narong Petchsri", "ณรงค์ เพชรศรี"), ("Jintana Ruangrit", "จินตนา เรืองฤทธิ์"),
    ("Apichart Sombat", "อภิชาติ สมบัติ"), ("Wanida Phromma", "วนิดา พรหมมา"),
    ("Teerapong Kasem", "ธีรพงษ์ เกษม"), ("Sunee Chantra", "สุนีย์ จันทรา"),
    ("Pongsak Lertlum", "พงษ์ศักดิ์ เลิศล้ำ"), ("Duangporn Wiset", "ดวงพร วิเศษ"),
    ("Manop Saengthong", "มานพ แสงทอง"), ("Lamai Phongsri", "ละมัย พงษ์ศรี"),
    ("Yuthana Klinhom", "ยุทธนา กลิ่นหอม"), ("Benjawan Sukjai", "เบญจวรรณ สุขใจ"),
    ("Sakda Thepsiri", "ศักดา เทพศิริ"), ("Arunee Kongkaew", "อรุณี คงแก้ว"),
    ("Boonsong Pakdee", "บุญส่ง ภักดี"), ("Chutima Raksa", "ชุติมา รักษา"),
    ("Ekkachai Sirimongkol", "เอกชัย สิริมงคล"), ("Patcharee Noiwan", "พัชรี น้อยวาน"),
    ("Surasak Meesuk", "สุรศักดิ์ มีสุข"), ("Waraporn Tanyong", "วราภรณ์ ตันยง"),
    ("Kriangsak Prom", "เกรียงศักดิ์ พรหม"), ("Nantana Ubol", "นันทนา อุบล"),
    ("Tawee Sangsri", "ทวี แสงศรี"), ("Rungnapa Kitti", "รุ่งนภา กิตติ"),
    ("Pairoj Thammasak", "ไพโรจน์ ธรรมศักดิ์"), ("Saowalak Pong", "เสาวลักษณ์ ปง"),
]

# Each call: key, place, when (minutes before load if negative float, or "+seconds" live),
# severity, tags, facts, summary, transcript [(role, text)], incident, elder voice?
CALLS = [
    # ---------------- historic calls (minutes before page load) ----------------
    dict(place="soi24", at=-54, sev="high", tags=["Rising fast"], incident="INC-03",
         facts=dict(water="Knee-high, ~50 cm", rising="Yes, fast", people="Unknown", trapped="None reported", injuries="None reported", hazards="Stalled cars blocking lane"),
         summary="Soi 24 flooded knee-high and rising fast; cars stalled at the soi entrance.",
         lines=[("agent", "FloodLink emergency line. What is happening, and where are you?"),
                ("caller", "I'm on Sukhumvit Soi 24, near Phrom Phong. The water is at my knees and it's coming up fast."),
                ("agent", "Is anyone hurt or trapped?"),
                ("caller", "No one hurt. Two cars stalled at the entrance of the soi.")]),
    dict(place="ktmarket", at=-51, sev="critical", tags=["Trapped", "Child"], incident="INC-04",
         facts=dict(water="Waist-high, ~1 m", rising="Yes", people="1 adult, 2 children", trapped="Yes, ground-floor shophouse", injuries="None reported", hazards="Power still on in the building"),
         summary="Mother and two children trapped in a ground-floor shophouse behind Khlong Toei market; water waist-high, power still on.",
         lines=[("agent", "FloodLink emergency line. What is happening?"),
                ("caller", "We are stuck inside our shop behind Khlong Toei market. The water is up to my waist."),
                ("agent", "Who is with you?"),
                ("caller", "My two kids. They are six and nine. The electricity is still on, I am scared.")]),
    dict(place="nana", at=-49, sev="moderate", tags=["Road closed"], incident="INC-05",
         facts=dict(water="Ankle-high, ~15 cm", rising="No", people="Unknown", trapped="None reported", injuries="None reported", hazards="None reported"),
         summary="Sukhumvit Soi 4 at Nana ankle-deep; traffic still moving slowly.",
         lines=[("caller", "Hi, Sukhumvit Soi 4 by Nana station is flooded, maybe to the ankle."),
                ("agent", "Is anyone in danger?"),
                ("caller", "No, cars are still passing, just slowly.")]),
    dict(place="ratchada", at=-47, sev="high", tags=["Rising fast", "Vehicles"], incident="INC-06",
         facts=dict(water="Knee-high, ~45 cm", rising="Yes", people="Bus passengers, number unknown", trapped="None reported", injuries="None reported", hazards="Bus stalled in the junction"),
         summary="City bus stalled in the Ratchada–Lat Phrao junction; water knee-high and rising; passengers still on board.",
         lines=[("agent", "FloodLink emergency line. Where are you?"),
                ("caller", "Ratchada and Lat Phrao intersection, under the bridge. A city bus is stuck in the water."),
                ("agent", "Are people still on the bus?"),
                ("caller", "Yes, people are still inside, the driver told them to wait.")]),
    dict(place="soi39", at=-45, sev="moderate", tags=[], incident="INC-03",
         facts=dict(water="Knee-high, ~40 cm", rising="Unknown", people="Unknown", trapped="None reported", injuries="None reported", hazards="Open drain cover"),
         summary="Soi 39 knee-deep; caller warns of an open drain cover near the 7-Eleven.",
         lines=[("caller", "Sukhumvit Soi 39 is under water, knee deep."),
                ("agent", "Any danger you can see?"),
                ("caller", "A drain cover is open near the 7-Eleven. Someone could fall in.")]),
    dict(place="dindaeng", at=-43, sev="critical", tags=["Elderly", "Medical"], incident="INC-07", elder=True,
         facts=dict(water="Ground floor flooded", rising="Yes", people="1 elderly man", trapped="Yes, cannot use stairs", injuries="Needs dialysis today", hazards="Lift out of service"),
         summary="Elderly man on the 4th floor of Din Daeng Block 12 needs dialysis today; lift out, ground floor flooded.",
         lines=[("agent", "FloodLink emergency line. What is happening?"),
                ("caller", "I live in Din Daeng flats, block twelve, fourth floor. The lift is broken and the ground floor is flooded."),
                ("agent", "Do you need medical help?"),
                ("caller", "I need my dialysis today. I cannot walk down the stairs.")]),
    dict(place="victory", at=-40, sev="moderate", tags=["Road closed"], incident="INC-08",
         facts=dict(water="Shin-high, ~25 cm", rising="No", people="Unknown", trapped="None reported", injuries="None reported", hazards="None reported"),
         summary="Victory Monument roundabout shin-deep on the Phaya Thai side; motorbikes turning back.",
         lines=[("caller", "Victory Monument, the Phaya Thai side, water is maybe twenty five centimetres."),
                ("agent", "Is anyone hurt?"),
                ("caller", "No. Motorbikes are turning back.")]),
    dict(place="asok", at=-38, sev="moderate", tags=["Vehicles"], incident="INC-09",
         facts=dict(water="Shin-high, ~25 cm", rising="Unknown", people="Unknown", trapped="None reported", injuries="None reported", hazards="Traffic lights out"),
         summary="Traffic lights out at Asok junction; water shin-deep on Asok Montri Rd.",
         lines=[("caller", "The traffic lights at Asok junction are not working and water is on Asok Montri road."),
                ("agent", "How deep is the water?"),
                ("caller", "To the middle of my leg, maybe twenty five centimetres.")]),
    dict(place="ramk", at=-36, sev="high", tags=["Electrical hazard"], incident="INC-10",
         facts=dict(water="Knee-high, ~50 cm", rising="Yes", people="Unknown", trapped="None reported", injuries="None reported", hazards="Power line down in the water"),
         summary="Power line down into floodwater on Ramkhamhaeng Soi 24; residents told to stay inside.",
         lines=[("agent", "FloodLink emergency line. What is happening?"),
                ("caller", "On Ramkhamhaeng Soi 24 a power line fell into the water."),
                ("agent", "Is anyone near it?"),
                ("caller", "People are standing on the bridge watching. I told them to go inside.")]),
    dict(place="soi24", at=-33, sev="high", tags=["Rising fast"], incident="INC-03",
         facts=dict(water="Thigh-high, ~70 cm", rising="Yes", people="Unknown", trapped="None reported", injuries="None reported", hazards="Condo car park flooding"),
         summary="Second report from Soi 24: water now thigh-high; condo basement car park filling.",
         lines=[("caller", "Soi 24 again, the water is higher now, up to my thigh."),
                ("agent", "Is this the flooding already reported on Sukhumvit Soi 24?"),
                ("caller", "Yes, the same one. The car park under our condo is filling up.")]),
    dict(place="onnut", at=-31, sev="moderate", tags=[], incident="INC-11",
         facts=dict(water="Ankle-high, ~15 cm", rising="No", people="Unknown", trapped="None reported", injuries="None reported", hazards="None reported"),
         summary="On Nut BTS exit 2 ankle-deep; passengers waiting under the station.",
         lines=[("caller", "On Nut BTS, exit two, the street is flooded to the ankle."),
                ("agent", "Is anyone in danger?"),
                ("caller", "No, people are just waiting under the station.")]),
    dict(place="ktmarket", at=-29, sev="critical", tags=["Trapped", "Child"], incident="INC-04",
         facts=dict(water="Waist-high, ~1 m", rising="Yes", people="Same family, 1 adult, 2 children", trapped="Yes", injuries="None reported", hazards="Power still on"),
         summary="Neighbour confirms the family in the shophouse behind Khlong Toei market is still trapped.",
         lines=[("caller", "My neighbour and her children are still inside the shop behind the market."),
                ("agent", "Is this the family already reported behind Khlong Toei market?"),
                ("caller", "Yes. Nobody has come yet. The water is still going up.")]),
    dict(place="laksi", at=-27, sev="moderate", tags=["Road closed"], incident="INC-12",
         facts=dict(water="Knee-high, ~40 cm", rising="Unknown", people="Unknown", trapped="None reported", injuries="None reported", hazards="None reported"),
         summary="Lak Si roundabout knee-deep; underpass closed by volunteers.",
         lines=[("caller", "Lak Si roundabout, the underpass is closed, water is about knee high."),
                ("agent", "Is anyone hurt or trapped?"),
                ("caller", "No. Volunteers are stopping cars.")]),
    dict(place="silom", at=-25, sev="moderate", tags=[], incident="INC-13",
         facts=dict(water="Shin-high, ~20 cm", rising="No", people="Unknown", trapped="None reported", injuries="None reported", hazards="None reported"),
         summary="Silom Soi 9 shin-deep; shops putting up sandbags.",
         lines=[("caller", "Silom Soi 9 is flooded to the shin. Shops are putting sandbags."),
                ("agent", "Is anyone in danger?"),
                ("caller", "No, I just wanted to report it.")]),
    dict(place="rama4", at=-23, sev="high", tags=["Vehicles"], incident="INC-14",
         facts=dict(water="Knee-high, ~50 cm", rising="Yes", people="1 driver", trapped="Possibly, car door jammed", injuries="None reported", hazards="Heavy traffic"),
         summary="Taxi stalled on Rama 4 near Lumphini MRT; driver says the door is jammed.",
         lines=[("agent", "FloodLink emergency line. What is happening?"),
                ("caller", "I'm a taxi driver on Rama 4 near Lumphini station. The car died in the water."),
                ("agent", "Can you get out of the car?"),
                ("caller", "The door is stuck. The water is coming in under the seat.")]),
    dict(place="nana", at=-21, sev="moderate", tags=[], incident="INC-05",
         facts=dict(water="Shin-high, ~25 cm", rising="Yes, slowly", people="Unknown", trapped="None reported", injuries="None reported", hazards="None reported"),
         summary="Nana area now shin-deep; tourists asking where to go.",
         lines=[("caller", "Sukhumvit Soi 4, the water is higher now. Tourists are asking where to go."),
                ("agent", "Is this the flooding already reported near Nana station?"),
                ("caller", "Yes, same place.")]),
    dict(place="bangna", at=-19, sev="moderate", tags=["Road closed"], incident="INC-15",
         facts=dict(water="Knee-high, ~40 cm", rising="Unknown", people="Unknown", trapped="None reported", injuries="None reported", hazards="None reported"),
         summary="Bang Na intersection outbound lanes knee-deep; trucks only.",
         lines=[("caller", "Bang Na intersection, outbound side, only trucks can pass."),
                ("agent", "How deep is it?"),
                ("caller", "About the knee.")]),
    dict(place="ladprao", at=-17, sev="critical", tags=["Elderly", "Trapped"], incident="INC-16", elder=True,
         facts=dict(water="Chest-high in the house, ~1.2 m", rising="Yes", people="2 elderly residents", trapped="Yes, on the stairs", injuries="Unknown", hazards="None reported"),
         summary="Two elderly residents on the stairs of a single-storey house, Lat Phrao Soi 71; water chest-high inside.",
         lines=[("agent", "FloodLink emergency line. What is happening?"),
                ("caller", "My wife and I are on the stairs. Lat Phrao Soi 71. The water is to my chest inside the house."),
                ("agent", "Is anyone hurt?"),
                ("caller", "I don't know about my wife's leg. We cannot go out.")]),
    dict(place="soi39", at=-15, sev="high", tags=["Rising fast"], incident="INC-03",
         facts=dict(water="Thigh-high, ~70 cm", rising="Yes", people="Unknown", trapped="None reported", injuries="None reported", hazards="Open drain cover"),
         summary="Soi 39 now thigh-high; the open drain cover is no longer visible.",
         lines=[("caller", "Soi 39, the water is up to my thigh now. You can't see the open drain anymore."),
                ("agent", "Thank you. Is anyone in the water near it?"),
                ("caller", "A man on a motorbike, I shouted at him.")]),
    dict(place="bangkapi", at=-13, sev="moderate", tags=[], incident="INC-17",
         facts=dict(water="Shin-high, ~20 cm", rising="No", people="Unknown", trapped="None reported", injuries="None reported", hazards="None reported"),
         summary="Bang Kapi junction shin-deep in front of the mall.",
         lines=[("caller", "Bang Kapi junction in front of the mall, water to the shin."),
                ("agent", "Is anyone hurt?"),
                ("caller", "No.")]),
    dict(place="ratchada", at=-11, sev="high", tags=["Vehicles"], incident="INC-06",
         facts=dict(water="Knee-high, ~55 cm", rising="Yes", people="About 20 passengers", trapped="On the bus", injuries="None reported", hazards="None reported"),
         summary="Passenger on the stalled bus at Ratchada–Lat Phrao: about 20 people still aboard, water at the steps.",
         lines=[("caller", "I'm on the bus at Ratchada and Lat Phrao. About twenty people are still inside."),
                ("agent", "Is this the bus already reported at that intersection?"),
                ("caller", "Yes. The water is at the door steps now.")]),
    dict(place="wongwian", at=-9, sev="moderate", tags=[], incident="INC-18",
         facts=dict(water="Ankle-high, ~10 cm", rising="No", people="Unknown", trapped="None reported", injuries="None reported", hazards="None reported"),
         summary="Wongwian Yai roundabout ankle-deep; no danger reported.",
         lines=[("caller", "Wongwian Yai, a little water on the road, ankle deep."),
                ("agent", "Is anyone in danger?"),
                ("caller", "No, just reporting.")]),
    dict(place="ktmarket", at=-7, sev="high", tags=["Medical"], incident="INC-19",
         facts=dict(water="Knee-high", rising="Unknown", people="1 adult", trapped="None reported", injuries="Cut foot, bleeding", hazards="Debris in water"),
         summary="Man cut his foot on debris walking through water on Rama 4 by the market; bleeding.",
         lines=[("caller", "My husband cut his foot in the water near Khlong Toei market. It is bleeding a lot."),
                ("agent", "Where exactly are you now?"),
                ("caller", "On Rama 4 road, at the pedestrian bridge by the market.")]),
    dict(place="chatuchak", at=-5, sev="moderate", tags=[], incident="INC-20",
         facts=dict(water="Shin-high", rising="Unknown", people="Unknown", trapped="None reported", injuries="None reported", hazards="None reported"),
         summary="Kamphaeng Phet Rd shin-deep near the weekend market.",
         lines=[("caller", "Kamphaeng Phet road near Chatuchak market has water, to the shin."),
                ("agent", "Is anyone hurt?"),
                ("caller", "No.")]),
    dict(place="soi24", at=-3, sev="critical", tags=["Trapped", "Vehicles"], incident="INC-03",
         facts=dict(water="Thigh-high, ~75 cm", rising="Yes", people="1 driver", trapped="Yes, in a car", injuries="None reported", hazards="Current pulling toward the canal"),
         summary="Driver trapped in a car at the end of Soi 24; current pulling toward the canal.",
         lines=[("agent", "FloodLink emergency line. What is happening?"),
                ("caller", "I'm in my car at the end of Soi 24. The water is pushing the car toward the canal."),
                ("agent", "Is this the flooding already reported on Sukhumvit Soi 24?"),
                ("caller", "Yes. Please hurry, I can't open the door.")]),

    # ---------------- live replay (seconds after page load) ----------------
    # The two demo calls (focus=True) are the English lines of docs/demo-script.md (Asok junction).
    # A line may carry {"say": spoken text} when the transcript masks it, and {"hold": seconds}
    # the caller waits on the line before it (not in the clip). Their start times are set in main().
    dict(place="asok", at="+3", sev="high", tags=["Knee-high", "Vehicles"], incident="INC-1", key="demo-1", focus=True, voice="Karen", phone="081-•••-5678",
         facts=dict(water="Knee-high", rising="Not reported", people="Nobody in danger reported", trapped="None reported", injuries="None, caller says nobody is hurt", hazards="Cars stalling"),
         summary="Asok junction flooded knee-high; cars stalling; nobody hurt.",
         lines=[("agent", "Bangkok emergency line, what is your emergency?"),
                ("caller", "The road at Asok junction is flooded. The water is knee-high and cars are stalling."),
                ("agent", "Where exactly is this? A road, soi, junction or BTS station is fine."),
                ("caller", "Asok junction, where Sukhumvit Road crosses Asok Montri, by the BTS."),
                ("agent", "Is anyone hurt, trapped or in danger?"),
                ("caller", "No, nobody's hurt."),
                ("agent", "Police (191) is being alerted. Please stay on the line. Can I have your name and a number to call you back on?",
                 {"say": "Police, one nine one, is being alerted. Please stay on the line. Can I have your name and a number to call you back on?"}),
                ("caller", "Somsri. 081 ••• 5678.", {"say": "Somsri. Zero eight one, two three four, five six seven eight."}),
                ("agent", "So that's Asok junction, where Sukhumvit Road crosses Asok Montri. Is that correct?"),
                ("caller", "Yes, that's right.")]),
    dict(place="minburi", at="+14", sev="moderate", tags=[], incident="INC-22",
         facts=dict(water="Shin-high", rising="Unknown", people="Unknown", trapped="None reported", injuries="None reported", hazards="None reported"),
         summary="Min Buri market shin-deep; stalls moving goods up.",
         lines=[("caller", "Min Buri market, water to the shin. Sellers are moving things up."),
                ("agent", "Is anyone in danger?"),
                ("caller", "No.")]),
    dict(place="asok", at="+45", sev="critical", tags=["Trapped", "Elderly", "Rising fast"], incident="INC-1", key="demo-2", focus=True, voice="Moira", phone="089-•••-5432",
         facts=dict(water="Rising really fast", rising="Yes, fast", people="1 elderly woman", trapped="Yes, stuck in her car", injuries="Unknown", hazards="Rising water"),
         summary="Water rising fast at Asok junction; an elderly woman is stuck in her car and cannot get out; injuries unknown.",
         lines=[("agent", "Bangkok emergency line, what is your emergency?"),
                ("caller", "The water is rising really fast at Asok junction, and an elderly woman is stuck in her car."),
                ("agent", "Are you calling about the flood at Asok junction that was already reported?"),
                ("caller", "Yes, that's the one."),
                ("agent", "Is anyone hurt, trapped or in danger?"),
                ("caller", "She can't get out of the car. I don't know if she's hurt."),
                ("agent", "Help is already being arranged for this incident, and your details were passed on. Can I have your name and a number to call you back on?"),
                ("caller", "Malee. 089 ••• 5432.", {"say": "Malee. Zero eight nine, eight seven six, five four three two."}),
                ("agent", "So that's Asok junction, Sukhumvit Road. Is that correct?"),
                ("caller", "Yes."),
                ("agent", "Update: the rescue center accepted and is about 5 minutes away.", {"hold": 40.0})]),
    dict(place="donmueang", at="+70", sev="moderate", tags=["Road closed"], incident="INC-23",
         facts=dict(water="Knee-high", rising="Unknown", people="Unknown", trapped="None reported", injuries="None reported", hazards="None reported"),
         summary="Vibhavadi Rd frontage near Don Mueang knee-deep; frontage lanes closed.",
         lines=[("caller", "Vibhavadi road near Don Mueang, the frontage road is closed, water to the knee."),
                ("agent", "Is anyone hurt?"),
                ("caller", "No.")]),
    dict(place="nana", at="+104", sev="high", tags=["Rising fast"], incident="INC-05",
         facts=dict(water="Knee-high", rising="Yes", people="Unknown", trapped="None reported", injuries="None reported", hazards="Hotel lobby flooding"),
         summary="Nana: water now knee-high; hotel lobby on Soi 4 starting to flood.",
         lines=[("caller", "Soi 4 near Nana, water is at the knee now. Our hotel lobby is flooding."),
                ("agent", "Is this the flooding already reported near Nana station?"),
                ("caller", "Yes.")]),
]

PEOPLE_FOR_KEY = {"demo-1": 0, "demo-2": 1}

# Agency lines per incident: initial state, then live updates (seconds after load).
INCIDENTS = {
    "INC-03": dict(title="Sukhumvit Soi 24–39 flooding", agencies=[
        dict(agency="police", status="accepted", name="Sgt. Wiroj T.", eta=8),
        dict(agency="rescue", status="accepted", name="Kittipong S.", eta=12, requested_by=dict(name="Sgt. Wiroj T.", agency="police", reason="Driver trapped in a car near the canal"))]),
    "INC-04": dict(title="Family trapped behind Khlong Toei market", agencies=[
        dict(agency="police", status="accepted", name="Cpl. Apinya R.", eta=6),
        dict(agency="rescue", status="in_briefing", name="Somsak P.", requested_by=dict(name="Cpl. Apinya R.", agency="police", reason="Boat needed, children inside, power on"))]),
    "INC-05": dict(title="Nana / Sukhumvit Soi 4", agencies=[dict(agency="police", status="accepted", name="Sgt. Chalerm K.", eta=10)]),
    "INC-06": dict(title="Bus stalled at Ratchada–Lat Phrao", agencies=[
        dict(agency="police", status="accepted", name="Lt. Pornthip S.", eta=4),
        dict(agency="rescue", status="declined", name="Unit 4 Chatuchak", reason="All boats committed at Lat Phrao Soi 71", requested_by=dict(name="Lt. Pornthip S.", agency="police", reason="Evacuate passengers"))]),
    "INC-07": dict(title="Dialysis patient, Din Daeng Block 12", agencies=[
        dict(agency="police", status="accepted", name="Sgt. Manit J.", eta=15),
        dict(agency="rescue", status="unanswered", requested_by=dict(name="Sgt. Manit J.", agency="police", reason="Patient needs dialysis today"))]),
    "INC-08": dict(title="Victory Monument", agencies=[dict(agency="police", status="accepted", name="Cpl. Nopadol W.", eta=10)]),
    "INC-09": dict(title="Asok junction traffic lights out", agencies=[dict(agency="police", status="accepted", name="Sgt. Anucha P.", eta=5)]),
    "INC-10": dict(title="Power line down, Ramkhamhaeng 24", agencies=[
        dict(agency="police", status="accepted", name="Sgt. Theerawat B.", eta=9),
        dict(agency="rescue", status="ringing", requested_by=dict(name="Sgt. Theerawat B.", agency="police", reason="Live wire in water, cordon needed"))]),
    "INC-11": dict(title="On Nut BTS", agencies=[dict(agency="police", status="declined", name="Cpl. Rattana M.", reason="No danger reported; monitoring")]),
    "INC-12": dict(title="Lak Si underpass", agencies=[dict(agency="police", status="accepted", name="Sgt. Prayoon D.", eta=12)]),
    "INC-13": dict(title="Silom Soi 9", agencies=[dict(agency="police", status="unanswered")]),
    "INC-14": dict(title="Taxi driver trapped, Rama 4", agencies=[dict(agency="police", status="in_briefing", name="Cpl. Jirawat L.")]),
    "INC-15": dict(title="Bang Na intersection", agencies=[dict(agency="police", status="accepted", name="Sgt. Somkid A.", eta=14)]),
    "INC-16": dict(title="Elderly couple, Lat Phrao Soi 71", agencies=[
        dict(agency="police", status="accepted", name="Lt. Pornthip S.", eta=7),
        dict(agency="rescue", status="accepted", name="Unit 4 Chatuchak", eta=9, requested_by=dict(name="Lt. Pornthip S.", agency="police", reason="Boat needed, elderly on stairs"))]),
    "INC-17": dict(title="Bang Kapi junction", agencies=[dict(agency="police", status="ringing")]),
    "INC-18": dict(title="Wongwian Yai", agencies=[dict(agency="police", status="no_unit")]),
    "INC-19": dict(title="Cut foot, Khlong Toei", agencies=[
        dict(agency="police", status="accepted", name="Cpl. Apinya R.", eta=6),
        dict(agency="rescue", status="ringing", requested_by=dict(name="Cpl. Apinya R.", agency="police", reason="Bleeding foot wound"))]),
    "INC-20": dict(title="Kamphaeng Phet Rd", agencies=[dict(agency="police", status="ringing")]),
    "INC-1": dict(title="Asok junction, Sukhumvit Rd", agencies=[]),
    "INC-22": dict(title="Min Buri market", agencies=[]),
    "INC-23": dict(title="Vibhavadi frontage, Don Mueang", agencies=[]),
}

# Background agency updates (seconds after load). The demo incident's updates are timed from its calls in main().
UPDATES = [
    dict(at=16, incident="INC-22", agency="police", status="ringing"),
    dict(at=72, incident="INC-23", agency="police", status="ringing"),
    dict(at=100, incident="INC-22", agency="police", status="accepted", name="Cpl. Suchart N.", eta=11),
    dict(at=122, incident="INC-17", agency="police", status="accepted", name="Sgt. Boonlert C.", eta=9),
]

# On duty before the first call (stage 0). Responder names as the teammates type them on /police and /rescue.
ON_DUTY = [dict(name="Somchai", agency="police"), dict(name="Niran", agency="rescue")]
POLICE, RESCUE = ON_DUTY[0]["name"], ON_DUTY[1]["name"]
BOAT = "Boat for the elderly woman stuck in her car"

# Briefing lines from docs/demo-script.md sections 2 and 3.
POLICE_BRIEFING = [
    ("agent", "Flooding at Asok junction, where Sukhumvit Road crosses Asok Montri. The water is rising fast and an elderly woman is stuck in her car; injuries unknown. Two callers reported it. Do you accept, and how many minutes until you arrive?"),
    ("responder", "How deep is the water?"),
    ("agent", "Caller one said knee-high, and caller two said it is rising fast."),
    ("responder", "We need the rescue center to send a boat for the woman."),
    ("agent", "To confirm: you want the rescue center, for a boat?"),
    ("responder", "Yes."),
    ("agent", "The rescue center is being rung now. Do you accept the incident yourself?"),
    ("responder", "Yes, a patrol car will close the road. Ten minutes."),
]
RESCUE_BRIEFING = [
    ("agent", f"{POLICE} from police requested the rescue center: a boat for an elderly woman stuck in her car. Flooding at Asok junction, water rising fast, two callers. Do you accept, and how many minutes until you arrive?"),
    ("responder", "Accept. We'll be there with a boat in 5 minutes."),
    ("agent", "Accepted, about 5 minutes. Goodbye."),
]


def briefing(lines, upto: int) -> list[dict]:
    return [{"role": role, "text": text} for role, text in lines[:upto]]


def demo_updates(call_two: dict) -> list[dict]:
    """Agency steps of the demo incident, timed from caller two (run of show, stages 3 and 4, compressed).

    Caller two's last caller line ("Yes.") is followed by a 40 s hold before the agent's update, so the
    rescue acceptance lands at +38 s and the caller hears it at +40 s."""
    lines = call_two["transcript"]
    confirmed = call_two["at"] + lines[9]["show"]
    at = lambda dt: round(confirmed + dt, 1)
    inc = "INC-1"
    return [
        dict(at=at(2), incident=inc, agency="police", status="in_briefing", name=POLICE, transcript=briefing(POLICE_BRIEFING, 1)),
        dict(at=at(9), incident=inc, agency="police", transcript=briefing(POLICE_BRIEFING, 4)),
        dict(at=at(16), incident=inc, agency="rescue", status="ringing",
             requested_by=dict(name=POLICE, agency="police", reason=BOAT)),
        dict(at=at(17), incident=inc, agency="police", transcript=briefing(POLICE_BRIEFING, 7)),
        dict(at=at(24), incident=inc, agency="police", status="accepted", name=POLICE, eta=10, transcript=briefing(POLICE_BRIEFING, 8)),
        dict(at=at(28), incident=inc, agency="rescue", status="in_briefing", name=RESCUE, transcript=briefing(RESCUE_BRIEFING, 1)),
        dict(at=at(38), incident=inc, agency="rescue", status="accepted", name=RESCUE, eta=5, transcript=briefing(RESCUE_BRIEFING, 3)),
    ]


def run(*args: str) -> None:
    subprocess.run(args, check=True, capture_output=True)


def pcm(path: Path) -> array.array:
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-f", "s16le", "-ac", "1", "-ar", str(RATE), "-"],
        check=True, capture_output=True,
    ).stdout
    samples = array.array("h")
    samples.frombytes(raw)
    return samples


def synthesize(lines, caller_voice: str, work: Path, stem: str):
    """Speak each line into one clip. t0/t1 are clip times; show is when the line is complete on the
    live call (clip time plus any hold the caller spent waiting on the line)."""
    audio = array.array("h")
    timed = []
    gap = array.array("h", [0] * int(RATE * GAP_S))
    held = 0.0
    for index, (role, text, *rest) in enumerate(lines):
        opts = rest[0] if rest else {}
        held += opts.get("hold", 0.0)
        voice = AGENT_VOICE if role == "agent" else caller_voice
        rate = "185" if role == "agent" else "172"
        segment = work / f"{stem}-{index}.aiff"
        run("say", "-v", voice, "-r", rate, "-o", str(segment), opts.get("say", text))
        samples = pcm(segment)
        start = len(audio) / RATE
        audio.extend(samples)
        end = len(audio) / RATE
        timed.append({"role": role, "text": text, "t0": round(start, 2), "t1": round(end, 2), "show": round(end + held, 2)})
        audio.extend(gap)
    return audio, timed


def peaks(samples: array.array, count: int = PEAKS):
    size = max(1, len(samples) // count)
    values = []
    for i in range(count):
        chunk = samples[i * size:(i + 1) * size]
        values.append(max((abs(v) for v in chunk), default=0))
    top = max(values) or 1
    return [round(v / top, 3) for v in values]


def encode(samples: array.array, work: Path, target: Path) -> None:
    raw = work / (target.stem + ".pcm")
    raw.write_bytes(samples.tobytes())
    run("ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(RATE), "-ac", "1", "-i", str(raw),
        "-c:a", "aac", "-b:a", "40k", "-movflags", "+faststart", str(target))


def main() -> int:
    if not shutil.which("say") or not shutil.which("ffmpeg"):
        print("Needs macOS `say` and ffmpeg.", file=sys.stderr)
        return 1
    rng = random.Random(28112026)
    CLIPS.mkdir(parents=True, exist_ok=True)
    for old in CLIPS.glob("*.m4a"):
        old.unlink()
    people = PEOPLE[:]
    voices = VOICES[:]
    calls = []
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        free_people = [p for i, p in enumerate(people) if i not in PEOPLE_FOR_KEY.values()]
        rng.shuffle(free_people)
        for number, spec in enumerate(CALLS, start=1):
            call_id = f"C-{1040 + number}"
            label, district, lat, lng, precision = PLACES[spec["place"]]
            if spec.get("key") in PEOPLE_FOR_KEY:
                name, name_th = people[PEOPLE_FOR_KEY[spec["key"]]]
            else:
                name, name_th = free_people.pop()
            voice = spec.get("voice") or (rng.choice(ELDER_VOICES) if spec.get("elder") else voices[number % len(voices)])
            # Demo calls sit exactly on the landmark, so both land in the same grid square.
            jitter = 0.0 if precision == "landmark" or spec.get("focus") else 0.0016
            audio, timed = synthesize(spec["lines"], voice, work, call_id)
            clip = CLIPS / f"{call_id}.m4a"
            encode(audio, work, clip)
            at = spec["at"]
            live = isinstance(at, str)
            duration = round(len(audio) / RATE, 2)
            call = {
                "id": call_id,
                "live": live,
                "at": int(at[1:]) if live else at,
                "caller": {
                    "name": name, "nameTh": name_th,
                    "phone": spec.get("phone") or f"08{rng.randint(1, 9)}-•••-{rng.randint(1000, 9999)}",
                },
                "place": {
                    "label": label, "district": district, "precision": precision,
                    "lat": round(lat + rng.uniform(-jitter, jitter), 5),
                    "lng": round(lng + rng.uniform(-jitter, jitter), 5),
                },
                "severity": spec["sev"],
                "tags": spec["tags"],
                "facts": spec["facts"],
                "summary": spec["summary"],
                "incident": spec["incident"],
                "focus": spec.get("focus", False),
                "transcript": timed,
                "clip": f"clips/{call_id}.m4a",
                "duration": duration,
                "live_for": round(max(duration, timed[-1]["show"] + 1.5), 2),
                "peaks": peaks(audio),
            }
            if spec.get("key"):
                call["key"] = spec["key"]
            calls.append(call)
            print(call_id, spec["place"], f"{duration:.1f}s clip, on the line {call['live_for']:.1f}s")
    # Caller two rings in 3 s after caller one hangs up; the demo agency steps follow caller two.
    one = next(c for c in calls if c.get("key") == "demo-1")
    two = next(c for c in calls if c.get("key") == "demo-2")
    two["at"] = round(one["at"] + one["live_for"] + 3)
    rung = next(line for line in one["transcript"] if line["text"].startswith("No, nobody"))
    updates = [
        dict(at=round(one["at"] + rung["show"] + 0.5, 1), incident="INC-1", agency="police", status="ringing"),
        *demo_updates(two),
        *UPDATES,
    ]
    updates.sort(key=lambda u: u["at"])
    end = two["at"] + two["live_for"]
    print(f"demo: caller one at {one['at']}s, caller two at {two['at']}s, last step at {updates[-1]['at']}s, caller two hangs up at {end:.0f}s")
    scenario = {
        "simulated": True,
        "city": "Bangkok",
        "note": "Fictional callers, synthetic voices and simulated locations. Not real emergency data.",
        "grid": {"west": 100.44, "east": 100.80, "north": 13.94, "south": 13.64, "cols": 14, "rows": 12},
        "on_duty": ON_DUTY,
        "calls": calls,
        "incidents": INCIDENTS,
        "updates": updates,
    }
    (OUT / "scenario.json").write_text(json.dumps(scenario, ensure_ascii=False, indent=1))
    print("wrote", OUT / "scenario.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
