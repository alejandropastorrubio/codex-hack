from datetime import datetime, timedelta

from codex_hack.incidents.briefing import MAX_CHARS, UNKNOWN_PEOPLE_TH, clean_spoken

from .conftest import T0, make_report

THREE_MIN_LATER = T0 + timedelta(minutes=3)


def _ingest_fire(store, demo_calls):
    store.ingest(demo_calls[0])
    return store.ingest(demo_calls[1]).incident_id


def test_demo_fire_briefing(store, demo_calls):
    incident_id = _ingest_fire(store, demo_calls)
    text = store.briefing(incident_id, THREE_MIN_LATER)
    parts = [
        "ไฟไหม้",
        "ตรงข้ามตลาดคลองเตย ถนนพระรามสี่",
        "มีผู้แจ้ง 2 ราย",
        "3 นาทีที่แล้ว",
        "มีผู้ติดค้าง 1 คน",
        "ชั้นสอง",
        "ระดับความรุนแรงสูง",
    ]
    for part in parts:
        assert part in text, part
    # Stated in the order the spec asks for.
    positions = [text.index(p) for p in parts if p != "ชั้นสอง"]
    assert positions == sorted(positions)
    assert "ครับ" not in text


def test_nobody_knew_about_people(store):
    store.ingest(make_report("1", "ไฟไหม้", "ตลาดคลองเตย", people="ไม่แน่ใจครับ"))
    [incident] = store.list_incidents(THREE_MIN_LATER)
    assert UNKNOWN_PEOPLE_TH in incident["briefing"]
    assert "คน" not in incident["briefing"].replace(UNKNOWN_PEOPLE_TH, "")


def test_same_incident_same_briefing(store, demo_calls):
    incident_id = _ingest_fire(store, demo_calls)
    assert store.briefing(incident_id, THREE_MIN_LATER) == store.briefing(incident_id, THREE_MIN_LATER)


def test_many_callers_stay_short(store):
    for i in range(12):
        store.ingest(make_report(
            f"c{i}",
            "ไฟไหม้ ควันเยอะ",
            "ตลาดคลองเตย ถนนพระรามสี่ ฝั่งตรงข้ามร้านขายของชำที่มีป้ายสีเขียวขนาดใหญ่ใกล้กับทางเข้าซอยเล็ก ๆ" * 3,
            minutes=i,
            people=f"มีเด็กติดอยู่ชั้น{i + 1}" if i % 2 else "มีคุณยายติดอยู่ชั้นสอง",
        ))
    [incident] = store.list_incidents(T0 + timedelta(minutes=15))
    text = incident["briefing"]
    assert len(text) <= MAX_CHARS
    for part in ["ไฟไหม้", "ตลาดคลองเตย", "มีผู้แจ้ง 12 ราย", "มีผู้ติดค้าง 1 คน", "ระดับความรุนแรงสูง"]:
        assert part in text, part


def test_briefing_updates_after_merge(store, demo_calls):
    store.ingest(demo_calls[0])
    [before] = store.list_incidents(THREE_MIN_LATER)
    store.ingest(demo_calls[1])
    [after] = store.list_incidents(THREE_MIN_LATER)
    assert "มีผู้แจ้ง 1 ราย" in before["briefing"]
    assert "มีผู้แจ้ง 2 ราย" in after["briefing"]
    assert "ติดค้าง 1 คน" not in before["briefing"]
    assert "ติดค้าง 1 คน" in after["briefing"]


def test_under_a_minute():
    from codex_hack.incidents.briefing import _minutes_ago

    assert _minutes_ago(T0, T0 + timedelta(seconds=20)) == "รายแรกเมื่อไม่ถึงหนึ่งนาทีที่แล้ว"
    assert _minutes_ago(T0, T0 - timedelta(minutes=5)) == "รายแรกเมื่อไม่ถึงหนึ่งนาทีที่แล้ว"


def test_clean_spoken_keeps_words_with_particle_letters():
    assert clean_spoken("ตรงข้ามตลาดคลองเตยครับ ถนนพระรามสี่") == "ตรงข้ามตลาดคลองเตย ถนนพระรามสี่"
    assert clean_spoken("คะแนนดีค่ะ!") == "คะแนนดี"


def test_public_api_round_trip(demo_calls):
    from codex_hack import incidents

    incidents.reset()
    try:
        results = [incidents.ingest(c) for c in demo_calls]
        assert [r.status for r in results] == ["new", "joined", "new"]
        assert len(incidents.list_incidents(datetime.fromisoformat("2026-11-28T14:05:00+07:00"))) == 2
    finally:
        incidents.reset()
