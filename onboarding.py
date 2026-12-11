"""
onboarding.py — คำถามตอนสมัคร (state machine)

แต่ละขั้นถามด้วยปุ่ม quick reply (postback) ยกเว้นส่วนสูง/น้ำหนักที่ให้พิมพ์
postback data รูปแบบ: "ob=<step>&v=<value>"

ลำดับ:
consent → sex → age (พิมพ์) → body (พิมพ์) → goal → [run ถ้าลดน้ำหนัก] → exp → place → days → time → health → done
"""
from __future__ import annotations

import re
import time
from urllib.parse import parse_qs

import cards
import nutrition
import running
import store

CONSENT_VERSION = "2026-12-v1"

STEPS = ["sex", "age", "body", "goal", "run", "exp", "place", "days", "time", "health"]
TOTAL = len(STEPS)
MIN_AGE = 13

# ---------- ตัวเลือกของแต่ละข้อ ----------
SEX = [("m", "👨 ชาย"), ("f", "👩 หญิง")]


GOAL_LABEL = {
    "lose": "🔥 ลดน้ำหนัก",
    "gain": "💪 เพิ่มกล้าม",
    "recomp": "⚖️ ลีน สร้างกล้าม",
    "fit": "🏃 แข็งแรงขึ้น",
}
GOAL_ORDER = {
    "f": ["lose", "recomp", "fit", "gain"],
    "m": ["recomp", "gain", "lose", "fit"],
}

EXP = [("none", "ไม่เคย"), ("lt6", "ไม่ถึง 6 เดือน"),
       ("6to24", "6 เดือน–2 ปี"), ("gt24", "2 ปีขึ้นไป")]

PLACE = [("gym", "🏢 ยิม"), ("home_db", "🏠 บ้าน มีดัมเบล"), ("home_bw", "🏠 บ้าน ตัวเปล่า")]

DAYS = [("2", "2 วัน"), ("3", "3 วัน"), ("4", "4 วัน"), ("5", "5 วัน")]

TIME = [("06", "🌅 06:00"), ("07", "🌅 07:00"), ("08", "🌅 08:00"), ("17", "🌆 17:00")]

HEALTH = [("none", "✅ ไม่มีเลย"), ("some", "⚠️ มีบางข้อ")]

RUN = list(running.ABILITY_LABEL.items())

LABELS = {
    "sex": dict(SEX), "goal": GOAL_LABEL, "run": dict(RUN), "exp": dict(EXP),
    "place": dict(PLACE), "days": dict(DAYS), "time": dict(TIME), "health": dict(HEALTH),
}

WEEKDAYS = {2: ["จ", "พฤ"], 3: ["จ", "พ", "ศ"], 4: ["จ", "อ", "พฤ", "ศ"], 5: ["จ", "อ", "พ", "ศ", "ส"]}
SPLIT = {2: "Full body", 3: "Full body", 4: "Upper / Lower", 5: "Push / Pull / Legs + Upper / Lower"}


# ---------- ตัวช่วยสร้างข้อความ ----------
def _qr(step: str, options: list[tuple[str, str]]) -> dict:
    return {"items": [
        {"type": "action", "action": {
            "type": "postback", "label": label[:20],
            "data": f"ob={step}&v={value}", "displayText": label}}
        for value, label in options
    ]}


def _text(text: str, quick: dict | None = None) -> dict:
    msg = {"type": "text", "text": text}
    if quick:
        msg["quickReply"] = quick
    return msg


def steps_for(p: dict) -> list[str]:
    """ข้อ "วิ่งได้นานแค่ไหน" ถามเฉพาะคนที่เลือกลดน้ำหนัก"""
    if p.get("goal") and p["goal"] != "lose":
        return [s for s in STEPS if s != "run"]
    return STEPS


def _progress(step: str, p: dict) -> str:
    steps = steps_for(p)
    return f"({steps.index(step) + 1}/{len(steps)})"


def question(step: str, rec: dict) -> list[dict]:
    """ข้อความคำถามของขั้นนั้นๆ"""
    p = rec["profile"]
    n = _progress(step, p)
    if step == "sex":
        return [_text(f"{n} เพศของคุณ\n(ใช้คำนวณพลังงานที่ร่างกายใช้ต่อวัน)", _qr("sex", SEX))]
    if step == "age":
        return [_text(f"{n} อายุเท่าไรครับ\nพิมพ์เป็นตัวเลขได้เลย เช่น  28")]
    if step == "body":
        return [_text(f"{n} พิมพ์ส่วนสูง (ซม.) และน้ำหนัก (กก.)\n"
                      "เว้นวรรคระหว่างกัน เช่น  165 58")]
    if step == "goal":
        order = GOAL_ORDER.get(p.get("sex"), GOAL_ORDER["m"])
        return [_text(f"{n} เป้าหมายหลักของคุณคืออะไร",
                      _qr("goal", [(g, GOAL_LABEL[g]) for g in order]))]
    if step == "run":
        return [_text(f"{n} ตอนนี้วิ่งต่อเนื่องได้นานแค่ไหน\n(ใช้จัดโปรแกรมวิ่งลดไขมันให้)", _qr("run", RUN))]
    if step == "exp":
        return [_text(f"{n} เคยเล่นเวทมาก่อนไหม", _qr("exp", EXP))]
    if step == "place":
        return [_text(f"{n} ส่วนใหญ่จะออกกำลังกายที่ไหน", _qr("place", PLACE))]
    if step == "days":
        return [_text(f"{n} ออกกำลังกายได้กี่วันต่อสัปดาห์", _qr("days", DAYS))]
    if step == "time":
        return [_text(f"{n} อยากให้ส่งการ์ดแผนวันนี้ตอนกี่โมง", _qr("time", TIME))]
    if step == "health":
        return [_text(
            f"{n} ข้อสุดท้าย มีข้อไหนตรงกับคุณไหม\n"
            "• แพทย์เคยบอกว่ามีโรคหัวใจ หรือความดันสูง\n"
            "• เจ็บหน้าอก หน้ามืด หรือเวียนหัวเวลาออกแรง\n"
            "• บาดเจ็บข้อต่อ หรือกระดูก\n"
            "• ตั้งครรภ์ หรือเพิ่งคลอด\n"
            "• ใช้ยารักษาโรคประจำตัว",
            _qr("health", HEALTH))]
    return []


def welcome() -> list[dict]:
    return [
        _text("สวัสดีครับ 👋 ผม Cool Trainer\n"
              "โค้ชส่วนตัวใน LINE ช่วยวางแผนการกินและการออกกำลังกายให้คุณ"),
        cards.consent(),
    ]


# ---------- ตรวจคำตอบที่พิมพ์ ----------
def parse_age(text: str) -> int | None:
    """'28', 'อายุ 28 ปี' → 28  (รับ 5–100 ที่เหลือถือว่าพิมพ์ผิด)"""
    nums = re.findall(r"\d+", text)
    if len(nums) != 1:
        return None
    age = int(nums[0])
    return age if 5 <= age <= 100 else None


def parse_body(text: str) -> tuple[float, float] | None:
    """'165 58', '165/58', 'สูง 165 หนัก 58.5' → (165, 58)  ถ้าสลับกันจะสลับให้"""
    nums = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", text.replace(",", "."))]
    if len(nums) != 2:
        return None
    a, b = nums
    if 120 <= b <= 220 and 30 <= a <= 250 and not (120 <= a <= 220 and 30 <= b <= 250):
        a, b = b, a  # พิมพ์น้ำหนักก่อน
    if 120 <= a <= 220 and 30 <= b <= 250:
        return a, b
    return None


# ---------- ตัวจัดการหลัก ----------
def start(user_id: str) -> list[dict]:
    """เริ่ม (หรือเริ่มใหม่) — เก็บสถานะยินยอมเดิมไว้ ถ้าเคยยินยอมแล้ว"""
    old = store.get(user_id) or {}
    rec = store.new_user()
    if old.get("consent_at"):
        rec["consent_at"] = old["consent_at"]
        rec["consent_version"] = old.get("consent_version")
        rec["step"] = STEPS[0]
        store.save(user_id, rec)
        return [_text("เริ่มตั้งค่าใหม่ครับ 🔄")] + question(STEPS[0], rec)
    store.save(user_id, rec)
    return welcome()


def handle_postback(user_id: str, data: str) -> list[dict] | None:
    """คืน None ถ้าไม่ใช่ postback ของ onboarding"""
    q = parse_qs(data)
    if "ob" not in q:
        return None
    step, value = q["ob"][0], (q.get("v") or [""])[0]

    if step == "restart":
        return start(user_id)

    rec = store.get(user_id) or store.new_user()

    if step == "consent":
        if value == "yes":
            rec["consent_at"] = time.time()
            rec["consent_version"] = CONSENT_VERSION
            rec["step"] = STEPS[0]
            store.save(user_id, rec)
            return [_text("ขอบคุณครับ 🙏 ใช้เวลาประมาณ 1 นาที")] + question(STEPS[0], rec)
        store.save(user_id, rec)
        return [_text("ได้เลยครับ พร้อมเมื่อไรพิมพ์ \"เริ่ม\" หรือกดปุ่มด้านล่างได้เลย",
                      {"items": [{"type": "action", "action": {
                          "type": "postback", "label": "✅ เริ่มเลย",
                          "data": "ob=consent&v=yes", "displayText": "เริ่มเลย"}}]})]

    if step == "start" and rec.get("onboarded"):
        return [_text("ลุยกันเลย 💪\n"
                      "ตอนนี้ระบบการ์ดรายวันและบันทึกเวทกำลังพัฒนาอยู่ "
                      "เดี๋ยวพร้อมแล้วจะแจ้งนะครับ")]

    # ปุ่มเก่าที่ไม่ตรงขั้นปัจจุบัน → ถามข้อปัจจุบันซ้ำ
    if step != rec.get("step") or value not in LABELS.get(step, {}):
        return current(user_id, rec)

    p = rec["profile"]
    if step == "sex":
        p["sex"] = value
    elif step == "goal":
        p["goal"] = value
    elif step == "run":
        p["run_ability"] = value
    elif step == "exp":
        p["exp"] = value
    elif step == "place":
        p["place"] = value
    elif step == "days":
        p["days"] = int(value)
    elif step == "time":
        p["notify_hour"] = int(value)
    elif step == "health":
        p["health_caution"] = value == "some"

    return _advance(user_id, rec)


def handle_text(user_id: str, text: str) -> list[dict] | None:
    """คืน None ถ้าผู้ใช้ทำ onboarding เสร็จแล้ว (ให้ส่วนอื่นของบอทจัดการต่อ)"""
    rec = store.get(user_id)
    if rec is None:
        return start(user_id)
    if rec.get("onboarded"):
        return None

    step = rec.get("step")
    if step == "consent":
        if text.strip() in ("เริ่ม", "เริ่มเลย", "ยินยอม"):
            return handle_postback(user_id, "ob=consent&v=yes")
        return [cards.consent()]

    if step == "age":
        age = parse_age(text)
        if age is None:
            return [_text("ขอเป็นตัวเลขอายุนะครับ เช่น  28")]
        if age < MIN_AGE:
            return [_text(f"ขออภัยครับ ตอนนี้ Cool Trainer รองรับอายุ {MIN_AGE} ปีขึ้นไป 🙏")]
        rec["profile"]["age"] = age
        rec["profile"]["minor"] = age < 18
        return _advance(user_id, rec)

    if step == "body":
        parsed = parse_body(text)
        if not parsed:
            return [_text("ขอเป็นตัวเลข 2 ตัวนะครับ ส่วนสูง (ซม.) แล้วตามด้วยน้ำหนัก (กก.)\n"
                          "เช่น  165 58")]
        rec["profile"]["height"], rec["profile"]["weight"] = parsed
        return _advance(user_id, rec)

    # ขั้นอื่นต้องกดปุ่ม → ถามซ้ำ
    return [_text("กดเลือกจากปุ่มด้านล่างได้เลยครับ 👇")] + question(step, rec)


def current(user_id: str, rec: dict | None = None) -> list[dict]:
    rec = rec or store.get(user_id)
    if not rec:
        return start(user_id)
    if rec.get("onboarded"):
        out = [cards.plan_summary(rec)]
        if (rec.get("plan") or {}).get("run"):
            out.append(cards.run_card(rec))
        return out
    if rec.get("step") == "consent":
        return [cards.consent()]
    return question(rec["step"], rec)


def _advance(user_id: str, rec: dict) -> list[dict]:
    steps = steps_for(rec["profile"])
    i = steps.index(rec["step"])
    if i + 1 < len(steps):
        rec["step"] = steps[i + 1]
        store.save(user_id, rec)
        return question(rec["step"], rec)
    return _finish(user_id, rec)


def _finish(user_id: str, rec: dict) -> list[dict]:
    p = rec["profile"]
    t = nutrition.targets(p)
    days = int(p["days"])
    rec["plan"] = {
        "nutrition": t,
        "split": SPLIT[days],
        "weekdays": WEEKDAYS[days],
        "run": running.build_plan(p, WEEKDAYS[days], t["bmi"]) if p["goal"] == "lose" else None,
        "created": time.time(),
    }
    rec["step"] = "done"
    rec["onboarded"] = True
    store.save(user_id, rec)

    out: list[dict] = []
    if p.get("health_caution"):
        out.append(_text(
            "⚠️ จากข้อสุขภาพที่ตอบมา แนะนำให้ปรึกษาแพทย์ก่อนเริ่มออกกำลังกายนะครับ\n"
            "ระหว่างนี้ผมจะจัดโปรแกรมแบบเบาและค่อยเป็นค่อยไปให้ "
            "ถ้ามีอาการเจ็บ เวียนหัว หรือแน่นหน้าอก ให้หยุดทันที"))
    out.append(cards.plan_summary(rec))
    if rec["plan"]["run"]:
        out.append(cards.run_card(rec))
    return out
