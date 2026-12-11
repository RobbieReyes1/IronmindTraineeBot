"""
exercises.py — คลังท่าเวท + ตารางเล่นแต่ละวัน + เซ็ต/ครั้ง ตามเป้าหมายและประสบการณ์

โครง:
- EX: ท่าแต่ละท่า (ชื่อไทย/อังกฤษ, กล้ามเนื้อ, ประเภท, คำค้นวิดีโอ, จุดสำคัญ)
- SLOTS: "ช่อง" ของโปรแกรม เช่น ท่าดันอกแนวนอน → เลือกท่าตามสถานที่ (ยิม/ดัมเบล/ตัวเปล่า)
- SESSIONS: แต่ละวันเล่นช่องไหนบ้าง (Full body A/B, Upper/Lower, Push/Pull/Legs)
- today_session(): วันนี้เล่น session ไหน + ท่า + เซ็ต/ครั้ง/พัก

วิดีโอ: ใช้ลิงก์ค้นหา YouTube (ภาษาไทย + ชื่ออังกฤษ) — ได้คลิปสอนภาษาไทยเสมอ ไม่มีลิงก์เสีย
ต่อไปถ้าถ่ายคลิปเอง ใส่ "video" ใน EX ได้ จะใช้แทนลิงก์ค้นหาทันที
"""
from __future__ import annotations

from urllib.parse import quote

# ---------- คลังท่า ----------
# type: compound (ท่าหลายข้อต่อ) / iso (ท่าแยกส่วน) / core (แกนกลาง เป็นวินาที) / bw (ตัวเปล่า นับครั้ง)
EX: dict[str, dict] = {
    # อก
    "bb_bench": {"th": "บาร์เบลเบนช์เพรส", "en": "Barbell Bench Press", "muscle": "อก ไหล่หน้า หลังแขน",
                 "type": "compound", "alias": ["เบนช์", "bench", "เบนช์เพรส", "bench press"],
                 "cue": "สะบักบีบชิด เท้าวางแน่น ลดบาร์ลงกลางอก ศอกทำมุม ~45° กับลำตัว"},
    "db_bench": {"th": "ดัมเบลเบนช์เพรส", "en": "Dumbbell Bench Press", "muscle": "อก ไหล่หน้า หลังแขน",
                 "type": "compound", "alias": ["ดัมเบลเบนช์", "db bench", "dumbbell press"],
                 "cue": "ลดดัมเบลลงข้างอกช้าๆ ดันขึ้นให้ดัมเบลชิดกันด้านบน"},
    "machine_chest": {"th": "เครื่องดันอก", "en": "Machine Chest Press", "muscle": "อก ไหล่หน้า หลังแขน",
                      "type": "compound", "alias": ["chest press", "เครื่องอก"],
                      "cue": "ปรับเบาะให้ด้ามจับอยู่ระดับกลางอก หลังติดพนักตลอด"},
    "incline_db": {"th": "อินไคลน์ดัมเบลเพรส", "en": "Incline Dumbbell Press", "muscle": "อกบน ไหล่หน้า",
                   "type": "compound", "alias": ["อินไคลน์", "incline", "อกบน"],
                   "cue": "เบาะเอียง 30–45° ลดดัมเบลลงข้างอกบน"},
    "pushup": {"th": "วิดพื้น", "en": "Push-up", "muscle": "อก ไหล่หน้า หลังแขน",
               "type": "bw", "alias": ["วิดพื้น", "push up", "pushup", "push-up"],
               "cue": "ลำตัวตรงเป็นแผ่นเดียว ลดอกเกือบแตะพื้น ถ้ายังไม่ไหวให้วางเข่า"},
    "incline_pushup": {"th": "วิดพื้นมือวางสูง", "en": "Incline Push-up", "muscle": "อกล่าง ไหล่หน้า หลังแขน",
                       "type": "bw", "alias": ["วิดพื้นมือวางสูง", "incline push up"],
                       "cue": "มือวางบนโต๊ะ/เก้าอี้ ยิ่งสูงยิ่งง่าย"},
    # หลัง
    "lat_pulldown": {"th": "แลตพูลดาวน์", "en": "Lat Pulldown", "muscle": "หลังกว้าง หน้าแขน",
                     "type": "compound", "alias": ["พูลดาวน์", "pulldown", "lat pulldown", "แลต"],
                     "cue": "ดึงบาร์ลงหาอกบน อกยื่น ศอกลงข้างลำตัว ไม่เหวี่ยงตัว"},
    "cable_row": {"th": "เคเบิลโรว์", "en": "Seated Cable Row", "muscle": "หลังกลาง หน้าแขน",
                  "type": "compound", "alias": ["เคเบิลโรว์", "cable row", "seated row", "โรว์นั่ง"],
                  "cue": "หลังตรง ดึงด้ามจับเข้าหาท้อง บีบสะบักค้าง 1 วินาที"},
    "db_row": {"th": "ดัมเบลโรว์แขนเดียว", "en": "One-arm Dumbbell Row", "muscle": "หลังกลาง หลังกว้าง",
               "type": "compound", "alias": ["ดัมเบลโรว์", "db row", "dumbbell row", "โรว์"],
               "cue": "มือและเข่าข้างหนึ่งวางบนม้านั่ง ดึงดัมเบลเข้าหาสะโพก"},
    "pullup": {"th": "ดึงข้อ", "en": "Pull-up", "muscle": "หลังกว้าง หน้าแขน",
               "type": "bw", "alias": ["ดึงข้อ", "pull up", "pullup", "chin up"],
               "cue": "ยังดึงไม่ได้ใช้ยางช่วย หรือกระโดดขึ้นแล้วค่อยๆ ลง 3–5 วินาที"},
    "towel_row": {"th": "โรว์ใต้โต๊ะ", "en": "Inverted Row (table)", "muscle": "หลังกลาง หน้าแขน",
                  "type": "bw", "alias": ["inverted row", "โรว์ใต้โต๊ะ"],
                  "cue": "นอนใต้โต๊ะที่แข็งแรง จับขอบโต๊ะ ดึงอกขึ้นหาขอบ ลำตัวตรง"},
    "face_pull": {"th": "เฟซพูล", "en": "Face Pull", "muscle": "ไหล่หลัง หลังบน",
                  "type": "iso", "alias": ["เฟซพูล", "face pull"],
                  "cue": "ดึงเชือกเข้าหาหน้าผาก ศอกสูง แยกมือออกข้างหู"},
    "rear_delt_db": {"th": "ดัมเบลกางแขนไหล่หลัง", "en": "Dumbbell Rear Delt Fly", "muscle": "ไหล่หลัง",
                     "type": "iso", "alias": ["rear delt", "ไหล่หลัง"],
                     "cue": "ก้มตัว หลังตรง กางแขนออกข้างโดยงอศอกเล็กน้อย"},
    # ไหล่
    "ohp": {"th": "บาร์เบลโอเวอร์เฮดเพรส", "en": "Overhead Press", "muscle": "ไหล่ หลังแขน",
            "type": "compound", "alias": ["โอเวอร์เฮด", "overhead press", "ohp", "ดันไหล่"],
            "cue": "เกร็งท้อง-ก้น ดันบาร์ขึ้นเหนือหัวเป็นเส้นตรง ไม่แอ่นหลัง"},
    "db_shoulder": {"th": "ดัมเบลชอลเดอร์เพรส", "en": "Dumbbell Shoulder Press", "muscle": "ไหล่ หลังแขน",
                    "type": "compound", "alias": ["shoulder press", "ดัมเบลไหล่"],
                    "cue": "นั่งหลังพิง ดันดัมเบลขึ้นเหนือหัว ลงมาระดับหู"},
    "pike_pushup": {"th": "วิดพื้นแบบไพค์", "en": "Pike Push-up", "muscle": "ไหล่ หลังแขน",
                    "type": "bw", "alias": ["pike push up", "ไพค์"],
                    "cue": "ยกสะโพกสูงเป็นรูปตัว V ลดหัวลงระหว่างมือ"},
    "lateral_raise": {"th": "ดัมเบลยกข้าง", "en": "Lateral Raise", "muscle": "ไหล่ข้าง",
                      "type": "iso", "alias": ["ยกข้าง", "lateral raise", "side raise", "ไหล่ข้าง"],
                      "cue": "ยกแขนออกข้างถึงระดับไหล่ ศอกงอเล็กน้อย ไม่เหวี่ยง ใช้น้ำหนักเบา"},
    "band_lateral": {"th": "ยกขวดน้ำออกข้าง", "en": "Lateral Raise (water bottles)", "muscle": "ไหล่ข้าง",
                     "type": "iso", "alias": [], "cue": "ใช้ขวดน้ำหรือกระเป๋าแทนดัมเบล ยกช้าๆ"},
    # แขน
    "db_curl": {"th": "ดัมเบลเคิร์ล", "en": "Dumbbell Curl", "muscle": "หน้าแขน",
                "type": "iso", "alias": ["เคิร์ล", "curl", "หน้าแขน", "bicep curl"],
                "cue": "ศอกแนบลำตัว ยกขึ้นแล้วลดลงช้าๆ ไม่เหวี่ยงหลัง"},
    "hammer_curl": {"th": "แฮมเมอร์เคิร์ล", "en": "Hammer Curl", "muscle": "หน้าแขน ปลายแขน",
                    "type": "iso", "alias": ["แฮมเมอร์", "hammer curl"],
                    "cue": "จับดัมเบลแนวตั้งเหมือนถือค้อน ศอกแนบตัว"},
    "pushdown": {"th": "เคเบิลพุชดาวน์", "en": "Triceps Pushdown", "muscle": "หลังแขน",
                 "type": "iso", "alias": ["พุชดาวน์", "pushdown", "หลังแขน", "triceps"],
                 "cue": "ศอกแนบตัวอยู่กับที่ กดลงจนแขนเหยียดสุด"},
    "db_overhead_ext": {"th": "ดัมเบลเหยียดแขนเหนือหัว", "en": "Overhead Triceps Extension",
                        "muscle": "หลังแขน", "type": "iso", "alias": ["overhead extension"],
                        "cue": "ถือดัมเบลด้วยสองมือเหนือหัว ลดลงหลังศีรษะ ศอกชี้ขึ้น"},
    "bench_dip": {"th": "ดิปเก้าอี้", "en": "Bench Dip", "muscle": "หลังแขน",
                  "type": "bw", "alias": ["ดิป", "dip", "bench dip"],
                  "cue": "มือวางขอบเก้าอี้ ลดตัวลงจนศอก ~90° อย่าลงลึกจนเจ็บไหล่"},
    # ขา
    "bb_squat": {"th": "บาร์เบลสควอท", "en": "Barbell Back Squat", "muscle": "ต้นขาหน้า ก้น",
                 "type": "compound", "alias": ["สควอท", "squat", "back squat", "สคอว์ท"],
                 "cue": "เท้ากว้างระดับไหล่ อกตั้ง นั่งลงจนต้นขาขนานพื้น เข่าไปทางเดียวกับปลายเท้า"},
    "goblet_squat": {"th": "กอบเล็ทสควอท", "en": "Goblet Squat", "muscle": "ต้นขาหน้า ก้น",
                     "type": "compound", "alias": ["กอบเล็ท", "goblet squat"],
                     "cue": "ถือดัมเบลชิดอก นั่งลงระหว่างเท้า หลังตรง"},
    "bw_squat": {"th": "สควอทตัวเปล่า", "en": "Bodyweight Squat", "muscle": "ต้นขาหน้า ก้น",
                 "type": "bw", "alias": ["air squat", "สควอทตัวเปล่า"],
                 "cue": "ยื่นแขนไปข้างหน้าช่วยทรงตัว นั่งลงช้า 3 วินาที"},
    "leg_press": {"th": "เลกเพรส", "en": "Leg Press", "muscle": "ต้นขาหน้า ก้น",
                  "type": "compound", "alias": ["เลกเพรส", "leg press"],
                  "cue": "หลังติดเบาะ ลดลงจนเข่า ~90° อย่าล็อกเข่าตอนเหยียด"},
    "rdl": {"th": "โรมาเนียนเดดลิฟต์", "en": "Romanian Deadlift", "muscle": "ต้นขาหลัง ก้น หลังล่าง",
            "type": "compound", "alias": ["rdl", "โรมาเนียน", "romanian deadlift", "เดดลิฟต์", "deadlift"],
            "cue": "ดันสะโพกไปด้านหลัง หลังตรงตลอด ลดลงถึงกลางหน้าแข้ง รู้สึกตึงต้นขาหลัง"},
    "db_rdl": {"th": "ดัมเบลโรมาเนียนเดดลิฟต์", "en": "Dumbbell RDL", "muscle": "ต้นขาหลัง ก้น",
               "type": "compound", "alias": ["db rdl"],
               "cue": "ดัมเบลชิดขา ดันสะโพกไปด้านหลัง หลังตรง"},
    "glute_bridge": {"th": "กลูทบริดจ์", "en": "Glute Bridge", "muscle": "ก้น ต้นขาหลัง",
                     "type": "bw", "alias": ["บริดจ์", "glute bridge", "hip thrust", "ฮิปทรัสต์"],
                     "cue": "นอนหงายชันเข่า ดันสะโพกขึ้น บีบก้นค้าง 1–2 วินาที"},
    "lunge": {"th": "ลันจ์", "en": "Walking Lunge", "muscle": "ต้นขา ก้น",
              "type": "compound", "alias": ["ลันจ์", "lunge"],
              "cue": "ก้าวยาว ลดเข่าหลังเกือบแตะพื้น ลำตัวตั้งตรง (นับข้างละครั้ง)"},
    "split_squat": {"th": "สปลิทสควอท", "en": "Split Squat", "muscle": "ต้นขา ก้น",
                    "type": "bw", "alias": ["split squat", "บัลแกเรียน", "bulgarian"],
                    "cue": "ยืนเท้าหน้า-หลัง ลดตัวลงตรงๆ (นับข้างละครั้ง)"},
    "leg_curl": {"th": "เครื่องเลกเคิร์ล", "en": "Leg Curl", "muscle": "ต้นขาหลัง",
                 "type": "iso", "alias": ["เลกเคิร์ล", "leg curl", "ต้นขาหลัง"],
                 "cue": "งอเข่าดึงแป้นเข้าหาก้น ลดลงช้าๆ"},
    "calf_raise": {"th": "เขย่งน่อง", "en": "Calf Raise", "muscle": "น่อง",
                   "type": "iso", "alias": ["น่อง", "calf raise", "เขย่ง"],
                   "cue": "ยืนขอบบันได ลดส้นลงต่ำสุดแล้วเขย่งสูงสุด ค้าง 1 วินาที"},
    # แกนกลาง
    "plank": {"th": "แพลงก์", "en": "Plank", "muscle": "แกนกลางลำตัว",
              "type": "core", "alias": ["แพลงก์", "plank", "แพลงค์"],
              "cue": "ศอกอยู่ใต้ไหล่ ลำตัวตรง เกร็งท้อง-ก้น ไม่ให้สะโพกตก"},
    "dead_bug": {"th": "เดดบัก", "en": "Dead Bug", "muscle": "แกนกลางลำตัว",
                 "type": "core", "alias": ["dead bug", "เดดบัก"],
                 "cue": "นอนหงาย หลังล่างแนบพื้น เหยียดแขน-ขาตรงข้ามสลับกันช้าๆ"},
}

# ---------- ช่องในโปรแกรม → ท่าตามสถานที่ ----------
# "gym_beg" = ท่าที่ง่ายกว่าสำหรับมือใหม่ที่เล่นในยิม
SLOTS: dict[str, dict] = {
    "h_press": {"gym": "bb_bench", "gym_beg": "machine_chest", "home_db": "db_bench", "home_bw": "pushup"},
    "incline": {"gym": "incline_db", "home_db": "incline_db", "home_bw": "incline_pushup"},
    "v_pull": {"gym": "lat_pulldown", "home_db": "pullup", "home_bw": "pullup"},
    "h_pull": {"gym": "cable_row", "home_db": "db_row", "home_bw": "towel_row"},
    "row2": {"gym": "db_row", "home_db": "db_row", "home_bw": "towel_row"},
    "v_press": {"gym": "ohp", "gym_beg": "db_shoulder", "home_db": "db_shoulder", "home_bw": "pike_pushup"},
    "lateral": {"gym": "lateral_raise", "home_db": "lateral_raise", "home_bw": "band_lateral"},
    "rear": {"gym": "face_pull", "home_db": "rear_delt_db", "home_bw": "band_lateral"},
    "curl": {"gym": "db_curl", "home_db": "db_curl", "home_bw": "towel_row"},
    "hammer": {"gym": "hammer_curl", "home_db": "hammer_curl", "home_bw": "towel_row"},
    "triceps": {"gym": "pushdown", "home_db": "db_overhead_ext", "home_bw": "bench_dip"},
    "squat": {"gym": "bb_squat", "gym_beg": "goblet_squat", "home_db": "goblet_squat", "home_bw": "bw_squat"},
    "leg_press": {"gym": "leg_press", "home_db": "lunge", "home_bw": "split_squat"},
    "hinge": {"gym": "rdl", "gym_beg": "db_rdl", "home_db": "db_rdl", "home_bw": "glute_bridge"},
    "lunge": {"gym": "lunge", "home_db": "lunge", "home_bw": "split_squat"},
    "ham": {"gym": "leg_curl", "home_db": "glute_bridge", "home_bw": "glute_bridge"},
    "calf": {"gym": "calf_raise", "home_db": "calf_raise", "home_bw": "calf_raise"},
    "core": {"gym": "plank", "home_db": "plank", "home_bw": "plank"},
    "core2": {"gym": "dead_bug", "home_db": "dead_bug", "home_bw": "dead_bug"},
}

SESSIONS: dict[str, dict] = {
    "full_a": {"name": "Full Body A", "th": "ทั้งตัว (ขา อก หลัง ไหล่)",
               "slots": ["squat", "h_press", "h_pull", "v_press", "core"]},
    "full_b": {"name": "Full Body B", "th": "ทั้งตัว (สะโพก อกบน หลัง ขา)",
               "slots": ["hinge", "incline", "v_pull", "lunge", "core2"]},
    "upper": {"name": "Upper", "th": "ร่างกายส่วนบน",
              "slots": ["h_press", "h_pull", "v_press", "v_pull", "lateral", "triceps"]},
    "lower": {"name": "Lower", "th": "ร่างกายส่วนล่าง",
              "slots": ["squat", "hinge", "lunge", "ham", "calf", "core"]},
    "push": {"name": "Push Day", "th": "อก ไหล่ หลังแขน",
             "slots": ["h_press", "v_press", "incline", "lateral", "triceps"]},
    "pull": {"name": "Pull Day", "th": "หลัง หน้าแขน ไหล่หลัง",
             "slots": ["v_pull", "h_pull", "row2", "rear", "curl", "hammer"]},
    "legs": {"name": "Leg Day", "th": "ขา ก้น น่อง",
             "slots": ["squat", "hinge", "leg_press", "ham", "calf"]},
}

ROTATION = {
    2: ["full_a", "full_b"],
    3: ["full_a", "full_b", "full_a"],
    4: ["upper", "lower", "upper", "lower"],
    5: ["push", "pull", "legs", "upper", "lower"],
}


def video_url(ex_id: str) -> str:
    ex = EX[ex_id]
    if ex.get("video"):
        return ex["video"]
    return "https://www.youtube.com/results?search_query=" + quote(f"วิธีเล่น {ex['th']} {ex['en']}")


def prescription(ex_type: str, profile: dict) -> dict:
    """เซ็ต / ครั้ง / พัก ตามเป้าหมาย ประสบการณ์ และข้อจำกัดสุขภาพ"""
    goal, exp = profile.get("goal", "fit"), profile.get("exp", "none")
    beginner = exp in ("none", "lt6")
    careful = bool(profile.get("health_caution")) or bool(profile.get("minor"))

    if ex_type == "core":
        return {"sets": 3, "reps": "30–45 วินาที", "rest": "45 วินาที"}
    if ex_type == "bw":
        sets = 3
        reps = "8–15 ครั้ง" if not careful else "8–12 ครั้ง"
        return {"sets": sets, "reps": reps, "rest": "60–90 วินาที"}
    if careful:
        return {"sets": 2 if ex_type == "iso" else 3, "reps": "12–15 ครั้ง", "rest": "90 วินาที"}
    if ex_type == "compound":
        if goal == "gain" and not beginner:
            return {"sets": 4, "reps": "6–8 ครั้ง", "rest": "2–3 นาที"}
        if goal in ("gain", "recomp"):
            return {"sets": 3, "reps": "8–10 ครั้ง", "rest": "2 นาที"}
        if goal == "lose":
            return {"sets": 3, "reps": "10–12 ครั้ง", "rest": "90 วินาที"}
        return {"sets": 3, "reps": "8–12 ครั้ง", "rest": "90 วินาที"}
    # iso
    return {"sets": 3, "reps": "12–15 ครั้ง" if goal == "lose" else "10–12 ครั้ง", "rest": "60 วินาที"}


def pick(slot: str, profile: dict) -> str:
    s = SLOTS[slot]
    place = profile.get("place", "gym")
    if place == "gym" and profile.get("exp") in ("none", "lt6") and "gym_beg" in s:
        return s["gym_beg"]
    return s.get(place) or s["gym"]


def session_for_day(plan: dict, day: str) -> str | None:
    if day not in plan["weekdays"]:
        return None
    rot = ROTATION[len(plan["weekdays"])]
    return rot[plan["weekdays"].index(day)]


def build_session(session_key: str, profile: dict) -> dict:
    ses = SESSIONS[session_key]
    slots = list(ses["slots"])
    if profile.get("exp") == "none":
        slots = slots[:4] + [s for s in slots[4:] if s.startswith("core")][:1]  # มือใหม่: ไม่เกิน 5 ท่า
    seen, items = set(), []
    for slot in slots:
        ex_id = pick(slot, profile)
        if ex_id in seen:
            continue
        seen.add(ex_id)
        items.append({"id": ex_id, **EX[ex_id], **prescription(EX[ex_id]["type"], profile),
                      "video": video_url(ex_id), "slot": slot})
    total_sets = sum(i["sets"] for i in items)
    minutes = 10 + total_sets * 2.5  # วอร์ม 10 นาที + ~2.5 นาที/เซ็ต รวมพัก
    return {"key": session_key, "name": ses["name"], "th": ses["th"], "items": items,
            "minutes": int(round(minutes / 5) * 5)}


def alternatives(ex_id: str, profile: dict) -> list[str]:
    """ท่าทดแทนจากช่องเดียวกัน (เช่น เครื่องไม่ว่าง / ไม่มีอุปกรณ์)"""
    out: list[str] = []
    for s in SLOTS.values():
        if ex_id in s.values():
            for v in s.values():
                if v != ex_id and v not in out:
                    out.append(v)
    return out[:3]


def find_mentioned(text: str, limit: int = 3) -> list[str]:
    """หาท่าที่ถูกพูดถึงในข้อความ (ชื่อไทย/อังกฤษ/ชื่อเล่น) ชื่อยาวก่อน กันจับคำสั้นผิด"""
    low = text.lower()
    names = []
    for ex_id, ex in EX.items():
        for n in [ex["th"], ex["en"]] + ex.get("alias", []):
            if n:
                names.append((len(n), n.lower(), ex_id))
    found: list[str] = []
    taken = low
    for _, n, ex_id in sorted(names, reverse=True):
        if n in taken and ex_id not in found:
            found.append(ex_id)
            taken = taken.replace(n, " ")
            if len(found) >= limit:
                break
    return found


def warmup_text(session_key: str) -> str:
    lower = session_key in ("lower", "legs", "full_a", "full_b")
    return ("วอร์ม 5–10 นาที: เดินเร็ว/ปั่นจักรยาน 5 นาที + "
            + ("สควอทตัวเปล่า 10 ครั้ง, ฮิปบริดจ์ 10 ครั้ง" if lower else "หมุนไหล่ 10 รอบ, วิดพื้นเบาๆ 10 ครั้ง")
            + " แล้วเล่นท่าแรกเซ็ตเบาๆ 1–2 เซ็ตก่อน")
