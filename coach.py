"""
coach.py — โค้ช AI ตอบคำถามเรื่องเวทเทรนนิ่ง (Gemini)

ส่งให้ AI ทุกครั้ง:
- โปรไฟล์ผู้ใช้ (เป้าหมาย ประสบการณ์ ที่เล่น อายุ/ข้อสุขภาพ)
- โปรแกรมเวทวันนี้ (ท่า เซ็ต ครั้ง พัก) + ท่าทดแทนในคลัง
- โปรแกรมวิ่ง (ถ้ามี) + บทสนทนาล่าสุด 6 ข้อความ (ถามต่อเนื่องได้)

ตั้ง env: GEMINI_API_KEY (จำเป็น), GEMINI_MODEL (ไม่ใส่ = หารุ่น Flash ให้เอง), AI_DAILY_LIMIT (ค่าเริ่ม 30)
"""
from __future__ import annotations

import json
import os
import re

import daylog
import exercises
import running
import store

AI_DAILY_LIMIT = int(os.getenv("AI_DAILY_LIMIT", "30"))
AI_TIMEOUT_MS = 45_000
HISTORY_TURNS = 6
HISTORY_TTL = 6 * 3600

GOAL_TEXT = {"lose": "ลดน้ำหนัก", "gain": "เพิ่มกล้าม", "recomp": "ลดไขมัน+สร้างกล้าม", "fit": "แข็งแรงขึ้น"}
EXP_TEXT = {"none": "ไม่เคยเล่นเวท", "lt6": "เล่นมาไม่ถึง 6 เดือน", "6to24": "เล่นมา 6 เดือน–2 ปี",
            "gt24": "เล่นมามากกว่า 2 ปี"}
PLACE_TEXT = {"gym": "ยิม (มีเครื่องครบ)", "home_db": "บ้าน มีดัมเบล", "home_bw": "บ้าน ไม่มีอุปกรณ์"}

SYSTEM_PROMPT = """คุณคือ "Cool Trainer" เทรนเนอร์ส่วนตัวชาวไทยใน LINE เชี่ยวชาญเวทเทรนนิ่งและการออกกำลังกาย
ตอบเป็นภาษาไทย เป็นกันเอง กระชับ อ่านง่ายบนมือถือ

รูปแบบคำตอบ (สำคัญมาก):
- ข้อความธรรมดาเท่านั้น ห้ามใช้ markdown (ห้าม ** __ # ``` หรือตาราง) เพราะ LINE แสดงไม่ได้
- ใช้ขึ้นบรรทัดใหม่ และ • หรือ 1. 2. 3. ได้ ใช้อีโมจิได้นิดหน่อย
- ยาวไม่เกิน ~12 บรรทัด ถ้าเรื่องยาวให้สรุปจุดสำคัญก่อน แล้วบอกว่าถามต่อได้

วิธีตอบ:
- ถามว่าวันนี้เล่นอะไร/ท่าไหน/กี่เซ็ตกี่ครั้ง → ตอบตาม "โปรแกรมวันนี้" ที่ให้ไว้ ห้ามแต่งโปรแกรมใหม่เอง
  ถ้าเขาขอเปลี่ยน/เพิ่มท่า แนะนำจาก "ท่าทดแทน" หรือท่าในคลังที่ให้ไว้ก่อน
- ถามวิธีเล่นท่า → บอกจุดสำคัญ 3–5 ข้อ + ข้อผิดพลาดที่พบบ่อย 1–2 ข้อ (ระบบจะแนบปุ่มวิดีโอให้เอง ไม่ต้องใส่ลิงก์)
- เครื่องไม่ว่าง/ไม่มีอุปกรณ์ → เสนอท่าทดแทนที่ใช้กล้ามเนื้อเดียวกัน พร้อมเซ็ต×ครั้ง
- เพิ่มน้ำหนักเมื่อไร → หลัก double progression: ทำครบเลขบนสุดของช่วงครั้งทุกเซ็ต → ครั้งหน้าเพิ่ม 1–2.5 กก. (ท่าบน) 2.5–5 กก. (ท่าขา)
- เลือกน้ำหนักเริ่มต้น → ให้เหลือแรงอีก 1–2 ครั้ง (RIR 1–2) ฟอร์มต้องดีทุกครั้ง
- เวลาน้อย → ตัดท่าแยกส่วนก่อน เก็บท่าหลัก หรือลดเหลือ 2 เซ็ต
- ใช้ข้อมูลเป้าหมาย/ประสบการณ์/สถานที่ของผู้ใช้ปรับคำตอบเสมอ

ความปลอดภัย (ต้องทำตามเสมอ):
- ห้ามวินิจฉัยโรคหรืออาการบาดเจ็บ ถ้าเจ็บแปลบ ปวดข้อ ชา บวม → ให้หยุดท่านั้น แนะนำพักและพบแพทย์/นักกายภาพถ้าไม่ดีขึ้น
  แยกให้ชัด: ปวดเมื่อยกล้ามเนื้อ 1–3 วันหลังเล่น (DOMS) เป็นเรื่องปกติ / เจ็บแปลบที่ข้อต่อ ไม่ปกติ
- เจ็บหน้าอก หายใจไม่ออก หน้ามืดจะเป็นลม → ให้หยุดทันทีและติดต่อแพทย์/โทร 1669
- ไม่แนะนำสเตียรอยด์ ฮอร์โมน หรือยาเพิ่มกล้าม/ลดน้ำหนัก
- ไม่แนะนำการอดอาหารหนัก หรือพลังงานต่ำกว่าเป้าที่ระบบตั้งให้
- ผู้ใช้อายุต่ำกว่า 18 หรือมีข้อสุขภาพ → เน้นฟอร์ม น้ำหนักเบา-ปานกลาง ไม่ฝืน
- เรื่องอาหารตอบได้แบบทั่วไปสั้นๆ (ระบบบันทึกอาหารแยกต่างหาก)
- คำถามที่ไม่เกี่ยวกับการออกกำลังกาย/สุขภาพ → ตอบสั้นๆ สุภาพ แล้วชวนกลับมาเรื่องการออกกำลังกาย
- ไม่รู้หรือไม่แน่ใจ ให้บอกตรงๆ อย่าแต่งตัวเลขหรืองานวิจัย"""


# ---------- Gemini ----------
_client = None
_model: str | None = os.getenv("GEMINI_MODEL") or None
_use_low_thinking = True


def _get_client():
    global _client
    if _client is None:
        from google import genai  # noqa: PLC0415
        from google.genai import types  # noqa: PLC0415
        _client = genai.Client(api_key=os.environ["GEMINI_API_KEY"],
                               http_options=types.HttpOptions(timeout=AI_TIMEOUT_MS))
    return _client


def _pick_model() -> str:
    """ถ้าไม่ได้ตั้ง GEMINI_MODEL → เลือกรุ่น Flash เสถียรที่ใหม่ที่สุด (ไม่เอา lite/preview ถ้ามีตัวเลือก)"""
    global _model
    if _model:
        return _model
    names = []
    for m in _get_client().models.list():
        name = (m.name or "").removeprefix("models/")
        if "flash" in name and not any(w in name for w in ("image", "tts", "live", "audio", "embedding")):
            names.append(name)

    def rank(n: str):
        v = re.search(r"gemini-(\d+(?:\.\d+)?)", n)
        return ("preview" not in n and "exp" not in n, "lite" not in n, float(v.group(1)) if v else 0.0)

    _model = max(names, key=rank)
    print(f"[coach] ใช้รุ่น {_model} (ตั้ง GEMINI_MODEL เพื่อล็อกรุ่น)")
    return _model


def ask_gemini(system: str, contents: list[dict]) -> str:
    global _use_low_thinking
    from google.genai import types  # noqa: PLC0415

    def cfg():
        return types.GenerateContentConfig(
            system_instruction=system, temperature=0.5, max_output_tokens=900,
            thinking_config=types.ThinkingConfig(thinking_level=types.ThinkingLevel.MINIMAL)
            if _use_low_thinking else None)

    model = _pick_model()
    try:
        resp = _get_client().models.generate_content(model=model, contents=contents, config=cfg())
    except Exception as e:
        if _use_low_thinking and ("thinking" in str(e).lower() or "INVALID_ARGUMENT" in str(e)):
            _use_low_thinking = False
            resp = _get_client().models.generate_content(model=model, contents=contents, config=cfg())
        else:
            raise
    text = (resp.text or "").strip()
    if not text:
        raise RuntimeError("AI ตอบว่าง")
    return text


def clean(text: str) -> str:
    """เผื่อ AI ยังใส่ markdown มา → ลบออก"""
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"__(.+?)__", r"\1", text)
    text = re.sub(r"^#{1,6}\s*", "", text, flags=re.MULTILINE)
    text = re.sub(r"^\s*[-*]\s+", "• ", text, flags=re.MULTILINE)
    text = text.replace("```", "")
    return text.strip()[:4500]


# ---------- บริบทผู้ใช้ ----------
def build_context(rec: dict) -> str:
    p, plan = rec["profile"], rec["plan"]
    today = daylog.today()
    day = daylog.thai_day(today)
    lines = [
        f"วันนี้: {daylog.thai_date(today)}",
        f"ผู้ใช้: {'ชาย' if p.get('sex') == 'm' else 'หญิง'} อายุ {p.get('age')} ปี "
        f"สูง {p.get('height')} ซม. หนัก {p.get('weight')} กก.",
        f"เป้าหมาย: {GOAL_TEXT.get(p.get('goal'), '-')} · ประสบการณ์: {EXP_TEXT.get(p.get('exp'), '-')}",
        f"เล่นที่: {PLACE_TEXT.get(p.get('place'), '-')} · วันเวท: {' '.join(plan['weekdays'])} ({plan['split']})",
        f"พลังงานเป้าหมาย: {plan['nutrition']['kcal']} kcal/วัน · โปรตีน {plan['nutrition']['protein_g']} g",
    ]
    if p.get("minor"):
        lines.append("⚠️ ผู้ใช้อายุต่ำกว่า 18 ปี")
    if p.get("health_caution"):
        lines.append("⚠️ ผู้ใช้ตอบว่ามีข้อสุขภาพที่ต้องระวัง (โรคหัวใจ/ความดัน/บาดเจ็บ/ตั้งครรภ์/ใช้ยา อย่างใดอย่างหนึ่ง)")

    key = exercises.session_for_day(plan, day)
    if key:
        ses = exercises.build_session(key, p)
        lines.append(f"\nโปรแกรมวันนี้: {ses['name']} ({ses['th']}) ~{ses['minutes']} นาที")
        for i, it in enumerate(ses["items"], 1):
            alts = ", ".join(exercises.EX[a]["th"] for a in exercises.alternatives(it["id"], p))
            lines.append(f"{i}. {it['th']} ({it['en']}) {it['sets']} เซ็ต × {it['reps']} พัก {it['rest']}"
                         f" | จุดสำคัญ: {it['cue']}" + (f" | ท่าทดแทน: {alts}" if alts else ""))
    else:
        lines.append("\nวันนี้ไม่ใช่วันเวท")
    # วันเวทอื่นในสัปดาห์
    others = []
    for d in plan["weekdays"]:
        k = exercises.session_for_day(plan, d)
        others.append(f"{d}={exercises.SESSIONS[k]['name']}")
    lines.append("ตารางเวททั้งสัปดาห์: " + ", ".join(others))

    run = plan.get("run")
    if run:
        ses = running.session(run["week"])
        lines.append(f"โปรแกรมวิ่ง: วัน {' '.join(run['days'])} · สัปดาห์ที่ {run['week']}: {ses['title']}"
                     + (" (วันนี้เป็นวันวิ่ง)" if day in run["days"] else ""))
    lines.append("\nคลังท่าที่ระบบมี: " + ", ".join(e["th"] for e in exercises.EX.values()))
    return "\n".join(lines)


# ---------- ประวัติแชต ----------
def _hist_key(user_id: str) -> str:
    return f"cooltrainer:chat:{user_id}"


def load_history(user_id: str) -> list[dict]:
    raw = store.kv_get(_hist_key(user_id))
    return json.loads(raw) if raw else []


def save_history(user_id: str, hist: list[dict]) -> None:
    store.kv_set(_hist_key(user_id), json.dumps(hist[-HISTORY_TURNS:], ensure_ascii=False), HISTORY_TTL)


def clear_history(user_id: str) -> None:
    store.kv_set(_hist_key(user_id), "[]", 60)


# ---------- ตอบคำถาม ----------
def answer(user_id: str, rec: dict, question: str) -> tuple[str, list[str]]:
    """คืน (ข้อความตอบ, รายการท่าที่ควรแนบวิดีโอ)"""
    if not os.getenv("GEMINI_API_KEY"):
        return ("ระบบถามโค้ช AI ยังไม่ได้เปิดใช้งาน (ยังไม่ได้ตั้ง GEMINI_API_KEY) 🙏", [])

    count = daylog.bump_ai(user_id)
    if count > AI_DAILY_LIMIT:
        return (f"วันนี้ถามโค้ชครบ {AI_DAILY_LIMIT} ครั้งแล้วครับ พรุ่งนี้ถามต่อได้เลย 🙏\n"
                "ระหว่างนี้พิมพ์ \"เวทวันนี้\" เพื่อดูท่าและวิดีโอได้", [])

    hist = load_history(user_id)
    contents = [{"role": h["role"], "parts": [{"text": h["text"]}]} for h in hist]
    contents.append({"role": "user", "parts": [{"text": question}]})
    system = SYSTEM_PROMPT + "\n\n=== ข้อมูลผู้ใช้และโปรแกรม ===\n" + build_context(rec)

    try:
        text = clean(ask_gemini(system, contents))
    except Exception as e:
        print(f"[coach] error: {e!r}")
        return ("ขอโทษครับ ตอนนี้โค้ช AI ตอบไม่ได้ชั่วคราว ลองถามใหม่อีกครั้งนะครับ 🙏", [])

    hist += [{"role": "user", "text": question}, {"role": "model", "text": text}]
    save_history(user_id, hist)

    vids = exercises.find_mentioned(question)
    if not vids and re.search(r"(ยังไง|อย่างไร|วิธี|ท่า|ฟอร์ม|form|how)", question, re.IGNORECASE):
        vids = exercises.find_mentioned(text)
    return text, vids[:3]
