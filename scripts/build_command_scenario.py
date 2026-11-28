"""Build the simulated Bangkok flood scenario for the police command dashboard.

Every caller, voice, location and transcript here is fictional. The clips are
synthetic speech from macOS `say`, so the dashboard can show a real audio
player and waveform without recording anyone.

    uv run python scripts/build_command_scenario.py          # macOS only (say, ffmpeg)

Writes web/command/scenario.json and web/command/clips/*.m4a.
"""

from __future__ import annotations

import array
import hashlib
import os
import urllib.request
from concurrent.futures import ThreadPoolExecutor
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
GAP_S = 0.2  # short turns: an emergency call does not pause politely
PEAKS = 72
AGENT_VOICE = "Samantha"

# Realistic voices: OpenAI gpt-4o-mini-tts when OPENAI_API_KEY is set (otherwise macOS `say`).
# Clips are cached in _local/tts-cache (git-ignored) so a rebuild only pays for changed lines.
OPENAI_KEY = os.environ.get("OPENAI_API_KEY", "").split()[0] if os.environ.get("OPENAI_API_KEY") else ""
TTS_MODEL = "gpt-4o-mini-tts"
TTS_CACHE = Path(__file__).resolve().parents[1] / "_local" / "tts-cache"
AGENT_TTS = ("sage", "A Bangkok emergency dispatcher on a busy flood night, speaking English with a light Thai accent. "
             "Brisk, focused and steady: short questions, quick pace, calm authority, no small talk. A real person on a phone line.")
FEMALE_TTS = ["shimmer", "coral", "nova", "ballad"]
MALE_TTS = ["ash", "verse", "echo", "onyx"]
# Put the voice in the caller's situation: outside in the rain, in rising water, scared, on a mobile phone.
MOOD = {
    "critical": ("You are panicking. Someone is in danger right in front of you and the water keeps rising. Speak very fast and loud, "
                 "breathless, voice cracking and shaking, words tumbling out, almost shouting over heavy rain, begging for help."),
    "high": ("You are scared and stressed, standing in floodwater in the rain. Speak fast and urgently, a bit breathless, "
             "voice tense and raised, rushing through the details."),
    "moderate": "You are worried and in a hurry, out in the rain. Speak quickly, slightly anxious, to the point.",
}
CALLER_STYLE = ("A Thai person in Bangkok calling the emergency line on a mobile phone during a flood, speaking English with a Thai accent. "
                "{mood} Real emotion, natural breaths and hesitations; never calm, never robotic, never like a narrator.")
# Played a little faster than spoken (pitch kept) and through a phone line, with rain behind the caller.
TEMPO = {"critical": 1.35, "high": 1.3, "moderate": 1.2}
AGENT_TEMPO = 1.12
# Speech engines leave dead air at both ends and in long pauses; people in trouble do not.
TRIM = ("silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.05,"
        "areverse,silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.08,areverse,"
        "silenceremove=stop_periods=-1:stop_threshold=-42dB:stop_duration=0.3")
LINE = "highpass=f=260,lowpass=f=3500,acompressor=threshold=0.1:ratio=3:attack=5:release=80"
RAIN = {"critical": 0.06, "high": 0.045, "moderate": 0.03}


def tts_file(text: str, voice: str, instructions: str) -> Path:
    key = hashlib.sha1(f"{TTS_MODEL}|{voice}|{instructions}|{text}".encode()).hexdigest()
    path = TTS_CACHE / f"{key}.wav"
    if path.exists():
        return path
    body = json.dumps({"model": TTS_MODEL, "voice": voice, "input": text, "instructions": instructions, "response_format": "wav"}).encode()
    req = urllib.request.Request("https://api.openai.com/v1/audio/speech", data=body, method="POST",
                                 headers={"Authorization": f"Bearer {OPENAI_KEY}", "Content-Type": "application/json"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=90) as res:
                data = res.read()
            break
        except Exception:
            if attempt == 3:
                raise
    TTS_CACHE.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".part")
    tmp.write_bytes(data)
    tmp.replace(path)
    return path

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
    ("Krit Wattana", "กฤต วัฒนา"),  # caller three (demo-3), kept out of the shuffle so the other names do not change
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
                ("caller", "Hello! On Ramkhamhaeng Soi 24 a power line just fell into the water!"),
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
                ("caller", "Hello? Hello, yes, the road at Asok junction is flooded! The water is knee-high and cars are stalling everywhere."),
                ("agent", "Where exactly is this? A road, soi, junction or BTS station is fine."),
                ("caller", "Asok junction! Where Sukhumvit Road crosses Asok Montri, right by the BTS."),
                ("agent", "Is anyone hurt, trapped or in danger?"),
                ("caller", "No, no, nobody's hurt. But it's getting worse, fast."),
                ("agent", "A flood at Asok junction. Police (191) is being alerted. Please stay on the line.",
                 {"say": "A flood at Asok junction. Police, one nine one, is being alerted. Please stay on the line."}),
                ("agent", "Can I have your name?"),
                ("caller", "Somsri. It's Somsri."),
                ("agent", "Update: the rescue center accepted. Niran is on the way and will arrive in about 5 minutes.", {"hold": 40.0})]),
    dict(place="minburi", at="+14", sev="moderate", tags=[], incident="INC-22",
         facts=dict(water="Shin-high", rising="Unknown", people="Unknown", trapped="None reported", injuries="None reported", hazards="None reported"),
         summary="Min Buri market shin-deep; stalls moving goods up.",
         lines=[("caller", "Min Buri market, water to the shin. Sellers are moving things up."),
                ("agent", "Is anyone in danger?"),
                ("caller", "No.")]),
    dict(place="asok", at="+45", sev="critical", tags=["Trapped", "Elderly", "Rising fast"], incident="INC-1", key="demo-2", focus=True, voice="Moira", phone="089-•••-5432",
         facts=dict(water="Rising really fast", rising="Yes, fast", people="1 elderly woman", trapped="Yes, stuck in her car", injuries="Unknown", hazards="Rising water"),
         summary="Water rising fast at Asok junction; an elderly woman is stuck in her car. Rescue center already on the way.",
         lines=[("agent", "Bangkok emergency line, what is your emergency?"),
                ("caller", "Please, please help! The water is rising really fast at Asok junction, and an elderly woman is stuck in her car, she can't get out!"),
                ("agent", "Are you calling about the flood at Asok junction that was already reported?"),
                ("caller", "Yes, yes, that's the one! Please hurry!"),
                ("agent", "Niran from the rescue center is already on the way and should arrive in about 4 minutes. Your details were added to the incident. Please stay on the line."),
                ("agent", "Can I have your name?"),
                ("caller", "Malee. Please, she's so scared.")]),
    # Simulated data mode: more calls reach the desk after the demo incident, so the full app can be shown.
    dict(place="nana", at="+0", sev="high", tags=["Knee-high"], incident="INC-2", key="extra-1", focus=True,
         facts=dict(water="Knee-high in a hotel lobby", rising="Unknown", people="Guests upstairs", trapped="None reported", injuries="None reported", hazards="Power still on in the lobby"),
         summary="Hotel lobby on Sukhumvit Soi 4 flooding knee-high; guests upstairs; power still on in the lobby.",
         lines=[("agent", "Bangkok emergency line, what is your emergency?"),
                ("caller", "Hello? I'm at a hotel on Sukhumvit Soi 4, near Nana. Water is pouring into the lobby, it's already knee-high!"),
                ("agent", "Is anyone hurt, trapped or in danger?"),
                ("caller", "No, the guests are upstairs, but the power is still on down here, I'm scared someone gets a shock!"),
                ("agent", "A flood at Sukhumvit Soi 4, near Nana. Police (191) is being alerted. Please stay on the line.", {"say": "A flood at Sukhumvit Soi 4, near Nana. Police, one nine one, is being alerted. Please stay on the line."})]),
    dict(place="ratchada", at="+0", sev="high", tags=["Vehicles"], incident="INC-3", key="extra-2", focus=True,
         facts=dict(water="Up to the bus steps", rising="Yes", people="Bus passengers", trapped="None reported", injuries="None reported", hazards="Bus stalled in the junction"),
         summary="City bus stalled in floodwater at Ratchada and Lat Phrao; passengers still aboard; nobody hurt.",
         lines=[("agent", "Bangkok emergency line, what is your emergency?"),
                ("caller", "A city bus is stuck in the water at Ratchada and Lat Phrao! There are still people on the bus!"),
                ("agent", "Is anyone hurt, trapped or in danger?"),
                ("caller", "Nobody is hurt, but the water keeps coming up. The driver told everyone to wait inside."),
                ("agent", "A flood at the Ratchada and Lat Phrao junction. Police (191) is being alerted. Please stay on the line.", {"say": "A flood at the Ratchada and Lat Phrao junction. Police, one nine one, is being alerted. Please stay on the line."})]),
    dict(place="ramk", at="+0", sev="high", tags=["Electrical hazard"], incident="INC-4", key="extra-3", focus=True,
         facts=dict(water="Knee-high", rising="Unknown", people="Children nearby", trapped="None reported", injuries="None reported", hazards="Power line down in the water"),
         summary="Power line down in floodwater on Ramkhamhaeng Soi 24; children playing nearby; nobody hurt.",
         lines=[("agent", "Bangkok emergency line, what is your emergency?"),
                ("caller", "On Ramkhamhaeng Soi 24 a power line fell into the water."),
                ("agent", "Is anyone hurt, trapped or in danger?"),
                ("caller", "Nobody is hurt yet, but kids are playing right next to the water, please hurry!"),
                ("agent", "A flood at Ramkhamhaeng Soi 24. Police (191) is being alerted. Please stay on the line.", {"say": "A flood at Ramkhamhaeng Soi 24. Police, one nine one, is being alerted. Please stay on the line."})]),
    dict(place="onnut", at="+0", sev="moderate", tags=[], incident="INC-5", key="extra-4", focus=True,
         facts=dict(water="Ankle-deep", rising="No", people="Commuters waiting", trapped="None reported", injuries="None reported", hazards="None reported"),
         summary="On Nut BTS exit 2 ankle-deep; commuters waiting under the station.",
         lines=[("agent", "Bangkok emergency line, what is your emergency?"),
                ("caller", "On Nut BTS, exit two. The road is flooded to the ankle."),
                ("agent", "Is anyone hurt, trapped or in danger?"),
                ("caller", "No, people are just waiting under the station."),
                ("agent", "A flood at On Nut BTS, exit two. Police (191) is being alerted. Please stay on the line.", {"say": "A flood at On Nut BTS, exit two. Police, one nine one, is being alerted. Please stay on the line."})]),
    # More city calls arriving during the simulation (other desks).
    dict(place="soi39", at="+20", sev="moderate", tags=[], incident="INC-03",
         facts=dict(water="See transcript", rising="Unknown", people="Unknown", trapped="None reported", injuries="Unknown", hazards="None reported"),
         summary='Soi 39: water steady at the knee; cars turning back.',
         lines=[('caller', 'Sukhumvit Soi 39, the water is at the knee now. Cars are turning back.'), ('agent', 'Is anyone in danger?'), ('caller', 'No.')]),
    dict(place="victory", at="+48", sev="moderate", tags=[], incident="INC-08",
         facts=dict(water="See transcript", rising="Unknown", people="Unknown", trapped="None reported", injuries="Unknown", hazards="None reported"),
         summary='Victory Monument: buses diverted, water shin-deep.',
         lines=[('caller', 'At Victory Monument the buses are being diverted. The water is to the shin.'), ('agent', 'Is anyone hurt?'), ('caller', 'No, nobody.')]),
    dict(place="silom", at="+92", sev="moderate", tags=[], incident="INC-13",
         facts=dict(water="See transcript", rising="Unknown", people="Unknown", trapped="None reported", injuries="Unknown", hazards="None reported"),
         summary='Silom Soi 9: shops sandbagging, water rising slowly.',
         lines=[('caller', "Silom Soi 9, the shops are putting sandbags. It's rising slowly."), ('agent', 'Is anyone in danger?'), ('caller', 'Not right now.')]),
    dict(place="bangkapi", at="+128", sev="high", tags=[], incident="INC-17",
         facts=dict(water="See transcript", rising="Unknown", people="Unknown", trapped="None reported", injuries="Unknown", hazards="None reported"),
         summary='Bang Kapi junction: motorbikes stalled in knee-deep water.',
         lines=[('caller', 'Bang Kapi junction, lots of motorbikes stalled. The water is knee deep.'), ('agent', 'Is anyone hurt?'), ('caller', 'One man fell, but he got up.')]),
    dict(place="laksi", at="+170", sev="moderate", tags=[], incident="INC-12",
         facts=dict(water="See transcript", rising="Unknown", people="Unknown", trapped="None reported", injuries="Unknown", hazards="None reported"),
         summary='Lak Si underpass still closed; traffic backed up.',
         lines=[('caller', 'Lak Si underpass is still closed and traffic is backed up a long way.'), ('agent', 'Is anyone in danger?'), ('caller', 'No.')]),
    dict(place="chatuchak", at="+205", sev="moderate", tags=[], incident="INC-20",
         facts=dict(water="See transcript", rising="Unknown", people="Unknown", trapped="None reported", injuries="Unknown", hazards="None reported"),
         summary='Kamphaeng Phet Rd: market vendors moving stock; shin-deep.',
         lines=[('caller', "Kamphaeng Phet road by the market, vendors are moving their stock. It's shin deep."), ('agent', 'Is anyone hurt?'), ('caller', 'No.')]),
    dict(place="bangna", at="+240", sev="high", tags=[], incident="INC-15",
         facts=dict(water="See transcript", rising="Unknown", people="Unknown", trapped="None reported", injuries="Unknown", hazards="None reported"),
         summary='Bang Na: water rising at the intersection; trucks only.',
         lines=[('caller', 'Bang Na intersection, the water is rising. Only trucks can pass now.'), ('agent', 'Is anyone in danger?'), ('caller', 'Not yet.')]),
    dict(place="wongwian", at="+275", sev="moderate", tags=[], incident="INC-18",
         facts=dict(water="See transcript", rising="Unknown", people="Unknown", trapped="None reported", injuries="Unknown", hazards="None reported"),
         summary='Wongwian Yai: water draining slowly.',
         lines=[('caller', 'Wongwian Yai, the water is going down slowly now.'), ('agent', 'Is anyone hurt?'), ('caller', 'No, everyone is fine.')]),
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
    # Caller three (desk): a second danger a few hundred metres from Asok while the rescue truck is on its way there.
    # The same on-duty officer, who handed Asok to the rescue center, goes to this one himself.
    dict(place="soi23street", at="+0", sev="high", tags=["Open drain"], incident="INC-6", key="demo-3", focus=True,
         facts=dict(water="Knee-high, pulling into an open drain", rising="Unknown", people="Pedestrians walking past", trapped="None reported", injuries="None, nobody hurt yet", hazards="Drain cover off under the water"),
         summary="Open drain under knee-high water on Sukhumvit Soi 23; people walking past; nobody hurt yet.",
         lines=[("agent", "Bangkok emergency line, what is your emergency?"),
                ("caller", "Hi, I'm on Sukhumvit Soi 23, just up from Asok. A drain cover came off and the water is pulling into the hole, people are walking right over it!"),
                ("agent", "Is anyone hurt, trapped or in danger?"),
                ("caller", "Not yet, but it's dark and they can't see it. Someone is going to fall in!"),
                ("agent", "An open drain on Sukhumvit Soi 23. Police (191) is being alerted. Please stay on the line.",
                 {"say": "An open drain on Sukhumvit Soi 23. Police, one nine one, is being alerted. Please stay on the line."}),
                ("agent", "Update: Somchai from police is coming himself and will arrive in about 6 minutes.", {"hold": 12.0}),
                ("caller", "Okay, thank you. I'll keep people away from it.")]),
]

PEOPLE_FOR_KEY = {"demo-1": 0, "demo-2": 1, "demo-3": 42}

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
    "INC-2": dict(title="Hotel lobby, Sukhumvit Soi 4", agencies=[]),
    "INC-3": dict(title="Bus stalled, Ratchada x Lat Phrao", agencies=[]),
    "INC-4": dict(title="Power line down, Ramkhamhaeng 24", agencies=[]),
    "INC-5": dict(title="On Nut BTS, exit 2", agencies=[]),
    "INC-6": dict(title="Open drain, Sukhumvit Soi 23", agencies=[]),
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
BOAT = "Needs a boat and a pump"

# Briefing lines from docs/demo-script.md sections 2 and 3 (police first, then handover).
POLICE_BRIEFING = [
    ("agent", "Flooding at Asok junction, where Sukhumvit Road crosses Asok Montri. The water is knee-high and cars are stalling; nobody is hurt. One caller reported it. Do you accept, and how many minutes until you arrive?"),
    ("responder", "How deep is the water?"),
    ("agent", "The caller said knee-high."),
    ("responder", "This needs a boat and a pump. Pass it to the rescue center."),
    ("agent", "The rescue center is being alerted and has the incident now. Goodbye."),
]
# Caller three: the same officer takes the open drain himself (he is a few minutes away), so no handover.
POLICE_BRIEFING_DRAIN = [
    ("agent", "Open drain under knee-high water on Sukhumvit Soi 23, near Asok. People are walking past; nobody is hurt yet. One caller. Do you accept, and how many minutes until you arrive?"),
    ("responder", "I'm close. I'll go myself, about 6 minutes."),
    ("agent", "Accepted, about 6 minutes. Goodbye."),
]
RESCUE_BRIEFING = [
    ("agent", f"Flooding at Asok junction, knee-high, cars stalling, nobody hurt, one caller. {POLICE} from police passed this incident to you: it needs a boat and a pump. Do you accept, and how many minutes until you arrive?"),
    ("responder", "Accept. We'll be there with a boat in 5 minutes."),
    ("agent", "Accepted, about 5 minutes. Goodbye."),
]


def briefing(lines, upto: int) -> list[dict]:
    return [{"role": role, "text": text} for role, text in lines[:upto]]


def demo_updates(call_one: dict) -> list[dict]:
    """Agency steps of the demo incident (run of show stages 1-3, compressed), timed from caller one.

    Police rings after "No, nobody's hurt."; the rescue center accepts 2 s before caller one, still on
    the line, hears the update."""
    lines = call_one["transcript"]
    rung = call_one["at"] + next(l for l in lines if "nobody's hurt" in l["text"])["show"] + 0.5
    accepted = call_one["at"] + lines[-1]["show"] - 2
    at = lambda base, dt: round(base + dt, 1)
    inc = "INC-1"
    return [
        dict(at=at(rung, 0), incident=inc, agency="police", status="ringing"),
        dict(at=at(rung, 6), incident=inc, agency="police", status="in_briefing", name=POLICE, transcript=briefing(POLICE_BRIEFING, 1)),
        dict(at=at(rung, 12), incident=inc, agency="police", transcript=briefing(POLICE_BRIEFING, 3)),
        dict(at=at(rung, 20), incident=inc, agency="police", status="handed_over", name=POLICE, transcript=briefing(POLICE_BRIEFING, 5)),
        dict(at=at(rung, 20.5), incident=inc, agency="rescue", status="ringing",
             requested_by=dict(name=POLICE, agency="police", reason=BOAT)),
        dict(at=at(rung, 27), incident=inc, agency="rescue", status="in_briefing", name=RESCUE, transcript=briefing(RESCUE_BRIEFING, 1)),
        dict(at=round(accepted, 1), incident=inc, agency="rescue", status="accepted", name=RESCUE, eta=5, transcript=briefing(RESCUE_BRIEFING, 3)),
    ]


def drain_updates(call: dict) -> list[dict]:
    """Police steps for caller three: rung after the read-back, accepted 2 s before the caller hears the update."""
    lines = call["transcript"]
    rung = call["at"] + next(l for l in lines if "being alerted" in l["text"])["show"] + 0.5
    accepted = call["at"] + next(l for l in lines if l["text"].startswith("Update:"))["show"] - 2
    inc = call["incident"]
    return [
        dict(at=round(rung, 1), incident=inc, agency="police", status="ringing"),
        dict(at=round(rung + 4, 1), incident=inc, agency="police", status="in_briefing", name=POLICE, transcript=briefing(POLICE_BRIEFING_DRAIN, 1)),
        dict(at=round(max(accepted, rung + 9), 1), incident=inc, agency="police", status="accepted", name=POLICE, eta=6,
             transcript=briefing(POLICE_BRIEFING_DRAIN, 3)),
    ]


def run(*args: str) -> None:
    subprocess.run(args, check=True, capture_output=True)


def pcm(path: Path, fx: str | None = None) -> array.array:
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), *(["-af", fx] if fx else []), "-f", "s16le", "-ac", "1", "-ar", str(RATE), "-"],
        check=True, capture_output=True,
    ).stdout
    samples = array.array("h")
    samples.frombytes(raw)
    return samples


def synthesize(lines, caller_voice: str, work: Path, stem: str, tts: tuple[str, str, str] | None = None):
    """Speak each line into one clip. t0/t1 are clip times; show is when the line is complete on the
    live call (clip time plus any hold the caller spent waiting on the line)."""
    audio = array.array("h")
    timed = []
    gap = array.array("h", [0] * int(RATE * GAP_S))
    held = 0.0
    for index, (role, text, *rest) in enumerate(lines):
        opts = rest[0] if rest else {}
        held += opts.get("hold", 0.0)
        spoken = opts.get("say", text)
        if tts and OPENAI_KEY:
            caller_voice_tts, caller_style, sev = tts
            voice, style = AGENT_TTS if role == "agent" else (caller_voice_tts, caller_style)
            tempo = AGENT_TEMPO if role == "agent" else TEMPO.get(sev, 1.1)
            samples = pcm(tts_file(spoken, voice, style), f"{TRIM},atempo={tempo},{LINE}")
        else:
            voice = AGENT_VOICE if role == "agent" else caller_voice
            rate = "185" if role == "agent" else "172"
            segment = work / f"{stem}-{index}.aiff"
            run("say", "-v", voice, "-r", rate, "-o", str(segment), spoken)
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


def encode(samples: array.array, work: Path, target: Path, rain: float = 0.0) -> None:
    raw = work / (target.stem + ".pcm")
    raw.write_bytes(samples.tobytes())
    if rain:
        # Rain on the caller's end of the line: band-limited pink noise under the whole call (timings unchanged).
        mix = (f"[0:a]dynaudnorm=f=150:g=11:p=0.9[voice];"
               f"anoisesrc=color=pink:amplitude={rain}:sample_rate={RATE},highpass=f=500,lowpass=f=3400[rain];"
               "[voice][rain]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95")
        run("ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(RATE), "-ac", "1", "-i", str(raw), "-filter_complex", mix,
            "-c:a", "aac", "-b:a", "48k", "-movflags", "+faststart", str(target))
        return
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
        # Assign every caller first, so all speech can be fetched in parallel.
        plan = []
        for number, spec in enumerate(CALLS, start=1):
            person = people[PEOPLE_FOR_KEY[spec["key"]]] if spec.get("key") in PEOPLE_FOR_KEY else free_people.pop()
            index = PEOPLE.index(person)
            female = index < 2 or index % 2 == 1
            pool = FEMALE_TTS if female else MALE_TTS
            style = CALLER_STYLE.format(mood=MOOD.get(spec["sev"], MOOD["moderate"]))
            plan.append((person, (pool[number % len(pool)], style, spec["sev"])))
        if OPENAI_KEY:
            jobs = []
            for spec, (_, caller_tts) in zip(CALLS, plan):
                for role, text, *rest in spec["lines"]:
                    spoken = (rest[0] if rest else {}).get("say", text)
                    voice, style = AGENT_TTS if role == "agent" else caller_tts[:2]
                    jobs.append((spoken, voice, style))
            with ThreadPoolExecutor(max_workers=8) as pool:
                list(pool.map(lambda job: tts_file(*job), jobs))
            print(f"{len(jobs)} lines spoken with {TTS_MODEL}")
        for number, spec in enumerate(CALLS, start=1):
            call_id = f"C-{1040 + number}"
            label, district, lat, lng, precision = PLACES[spec["place"]]
            (name, name_th), caller_tts = plan[number - 1]
            voice = spec.get("voice") or (rng.choice(ELDER_VOICES) if spec.get("elder") else voices[number % len(voices)])
            # Demo calls sit exactly on the landmark, so both land in the same grid square.
            jitter = 0.0 if precision == "landmark" or spec.get("focus") else 0.0016
            audio, timed = synthesize(spec["lines"], voice, work, call_id, caller_tts)
            clip = CLIPS / f"{call_id}.m4a"
            encode(audio, work, clip, RAIN.get(spec["sev"], 0.025) if OPENAI_KEY else 0.0)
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
    # Caller one stays on the line until the rescue center accepts; caller two rings in 3 s after caller one hangs up.
    one = next(c for c in calls if c.get("key") == "demo-1")
    two = next(c for c in calls if c.get("key") == "demo-2")
    two["at"] = round(one["at"] + one["live_for"] + 3)
    # Caller three rings in 4 s after caller two hangs up.
    three = next(c for c in calls if c.get("key") == "demo-3")
    three["at"] = round(two["at"] + two["live_for"] + 4)
    # The extra desk calls follow caller two, about 22 s apart; police answers and accepts each one.
    officers = [("Sgt. Chalerm K.", 8), ("Lt. Pornthip S.", 6), ("Sgt. Theerawat B.", 9), ("Cpl. Rattana M.", 12)]
    extra_updates = []
    start = three["at"] + three["live_for"] + 8
    for i, call in enumerate(c for c in calls if c.get("key", "").startswith("extra-")):
        call["at"] = round(start + 22 * i)
        alerted = call["at"] + next(l for l in call["transcript"] if "being alerted" in l["text"])["show"] + 0.5
        name, eta = officers[i % len(officers)]
        extra_updates += [
            dict(at=round(alerted, 1), incident=call["incident"], agency="police", status="ringing"),
            dict(at=round(alerted + 9, 1), incident=call["incident"], agency="police", status="in_briefing", name=name),
            dict(at=round(alerted + 19, 1), incident=call["incident"], agency="police", status="accepted", name=name, eta=eta),
        ]
    updates = [*demo_updates(one), *drain_updates(three), *extra_updates, *UPDATES]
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
