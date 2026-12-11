"""
bot.py — Cool Trainer: LINE webhook (ขั้นที่ 1: onboarding)

รันบนเครื่อง:
    uvicorn bot:app --port 8000
เปิด tunnel ให้ LINE ยิงเข้ามาได้:
    cloudflared tunnel --url http://localhost:8000
เอา https://xxxx.trycloudflare.com/callback ไปใส่เป็น Webhook URL ใน LINE Developers

คำสั่งในแชต:
    เริ่ม / เริ่มใหม่     → ตอบคำถามตั้งค่าใหม่
    แผนของฉัน          → ดูการ์ดแผน
    ลบข้อมูล            → ลบข้อมูลทั้งหมด (PDPA)
    วิธีใช้ / help       → วิธีใช้
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
from urllib.parse import parse_qs

import requests
from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Request

load_dotenv("token.env")

import cards  # noqa: E402
import coach  # noqa: E402
import daylog  # noqa: E402
import exercises  # noqa: E402
import onboarding  # noqa: E402  (โหลด env ก่อน เพราะ store อ่าน env ตอน import)
import report  # noqa: E402
import running  # noqa: E402
import store  # noqa: E402

TOKEN = os.environ["LINE_CHANNEL_ACCESS_TOKEN"]
SECRET = os.environ["LINE_CHANNEL_SECRET"]
API = "https://api.line.me/v2/bot"
AUTH = {"Authorization": f"Bearer {TOKEN}"}

HELP_TEXT = (
    "📖 วิธีใช้ Cool Trainer\n"
    "• \"เวทวันนี้\" → ท่าวันนี้ เซ็ต × ครั้ง + วิดีโอวิธีเล่น\n"
    "• \"รายงาน\" → สรุปวันนี้: กินไปเท่าไร เหลือเท่าไร เล่นอะไร\n"
    "• \"กิน ข้าวมันไก่ 600\" → บันทึกอาหาร (ใส่ p30 = โปรตีน 30 g)\n"
    "• \"ลบอาหารล่าสุด\" → ลบรายการที่บันทึกผิด\n"
    "• \"แผนของฉัน\" → ดูเป้าแคล/โปรตีน และโปรแกรม\n"
    "• \"โปรแกรมวิ่ง\" → ดูโปรแกรมวิ่งลดไขมัน (เป้าหมายลดน้ำหนัก)\n"
    "• \"เริ่มใหม่\" → ตอบคำถามตั้งค่าใหม่\n"
    "• \"ลบข้อมูล\" → ลบข้อมูลของคุณทั้งหมด\n"
    "• พิมพ์ถามโค้ชได้เลย เช่น \"เบนช์เพรสเล่นยังไง\" \"เครื่องไม่ว่างเล่นอะไรแทน\"\n"
    "\n🔜 กำลังมา: การ์ดเช้าอัตโนมัติ, ถ่ายรูปอาหาร, บันทึกน้ำหนักแต่ละเซ็ต"
)

app = FastAPI()


# ---------- LINE API ----------
def verify_signature(body: bytes, signature: str) -> bool:
    mac = hmac.new(SECRET.encode(), body, hashlib.sha256).digest()
    return hmac.compare_digest(base64.b64encode(mac).decode(), signature or "")


def show_loading(user_id: str, seconds: int = 30) -> None:
    """จุดๆๆ กำลังพิมพ์ ระหว่างรอ AI"""
    try:
        requests.post(f"{API}/chat/loading/start", headers=AUTH,
                      json={"chatId": user_id, "loadingSeconds": seconds}, timeout=5)
    except Exception:
        pass


def send(reply_token: str, to: str, messages: list[dict]) -> None:
    """ตอบด้วย reply (ไม่นับโควตา) ถ้า reply token หมดอายุค่อย push แทน"""
    messages = messages[:5]  # LINE รับได้สูงสุด 5 ข้อความต่อครั้ง
    r = requests.post(f"{API}/message/reply", headers=AUTH,
                      json={"replyToken": reply_token, "messages": messages}, timeout=15)
    if r.status_code == 200:
        print(f"[reply] ok → {to[:8]}… ({len(messages)} ข้อความ)")
        return
    print(f"[reply] {r.status_code} {r.text} → ลอง push แทน")
    r = requests.post(f"{API}/message/push", headers=AUTH,
                      json={"to": to, "messages": messages}, timeout=15)
    if r.status_code != 200:
        print(f"[push] {r.status_code} {r.text} (to={to[:8]}…)")
    else:
        print(f"[push] ok → {to[:8]}…")


def text_msg(text: str) -> dict:
    return {"type": "text", "text": (text or "").strip()[:5000] or "..."}


def confirm_delete() -> dict:
    return {
        "type": "template", "altText": "ยืนยันลบข้อมูล",
        "template": {
            "type": "confirm",
            "text": "ลบข้อมูลทั้งหมดของคุณ (โปรไฟล์และแผน)? ย้อนกลับไม่ได้",
            "actions": [
                {"type": "postback", "label": "ลบเลย", "data": "del=yes", "displayText": "ลบเลย"},
                {"type": "postback", "label": "ยกเลิก", "data": "del=no", "displayText": "ยกเลิก"},
            ],
        },
    }


# ---------- จัดการข้อความ ----------
def on_text(user_id: str, text: str) -> list[dict]:
    t = text.strip()
    low = t.lower()

    if t in ("เริ่มใหม่", "แก้ไขแผน", "ตั้งค่าใหม่"):
        return onboarding.start(user_id)
    if t in ("ลบข้อมูล", "ลบข้อมูลของฉัน"):
        return [confirm_delete()]
    if low in ("help", "วิธีใช้", "เมนู"):
        return [text_msg(HELP_TEXT)]
    if t in ("แผนของฉัน", "แผน", "ดูแผน"):
        return onboarding.current(user_id)
    if t in ("โปรแกรมวิ่ง", "วิ่ง", "แผนวิ่ง"):
        return run_program(user_id)
    if t in ("รายงาน", "สรุป", "วันนี้", "รายงานวันนี้"):
        return daily_report(user_id)
    if t in ("เวทวันนี้", "ท่าวันนี้", "วันนี้เล่นอะไร", "ตารางเวท", "เวท", "เล่นอะไรดี"):
        return workout_today(user_id)
    if t in ("ล้างแชต", "เริ่มคุยใหม่"):
        coach.clear_history(user_id)
        return [text_msg("ล้างบทสนทนากับโค้ชแล้วครับ ถามเรื่องใหม่ได้เลย")]
    if t in ("ลบอาหารล่าสุด", "ลบอาหาร", "ยกเลิกอาหาร"):
        return undo_food(user_id)
    food = daylog.parse_food(t)
    if food is not None:
        return log_food(user_id, food)

    out = onboarding.handle_text(user_id, t)
    if out is not None:
        return out

    # onboarding เสร็จแล้ว → ถามโค้ช AI
    return ask_coach(user_id, t)


QUICK_AFTER_COACH = {"items": [
    {"type": "action", "action": {"type": "message", "label": "📋 เวทวันนี้", "text": "เวทวันนี้"}},
    {"type": "action", "action": {"type": "message", "label": "📊 รายงาน", "text": "รายงาน"}},
    {"type": "action", "action": {"type": "message", "label": "🔄 ท่าทดแทน", "text": "เครื่องไม่ว่าง มีท่าไหนเล่นแทนได้บ้าง"}},
]}


def ask_coach(user_id: str, question: str) -> list[dict]:
    rec = _ready(user_id)
    if not rec:
        return onboarding.current(user_id)
    show_loading(user_id)
    text, vids = coach.answer(user_id, rec, question)
    msgs: list[dict] = [{"type": "text", "text": text}]
    if vids:
        msgs.append(cards.video_buttons(vids))
    msgs[-1]["quickReply"] = QUICK_AFTER_COACH
    return msgs


def workout_today(user_id: str) -> list[dict]:
    rec = _ready(user_id)
    if not rec:
        return [text_msg("ตั้งค่าแผนให้เสร็จก่อนนะครับ 🙏")] + onboarding.current(user_id)
    log = daylog.get(user_id)
    ses = report.today_session(rec)
    if ses:
        started, done = bool(log.get("workout_started")), bool(log.get("workout_done"))
        card = cards.workout_card(ses, done=done, show_done_button=started)
        if started or done:
            return [card]
        return [card, {"type": "text", "text": "พร้อมเมื่อไรกด ▶️ เริ่มเล่นเวท ได้เลย 💪",
                       "quickReply": {"items": [{"type": "action", "action": {
                           "type": "postback", "label": "▶️ เริ่มเล่นเวท", "data": "rep=start",
                           "displayText": "เริ่มเล่นเวท"}}]}}]
    dtype = report.day_type(rec["plan"], daylog.thai_day(daylog.today()))
    if dtype == "run":
        return [text_msg("วันนี้เป็นวันวิ่งครับ 🏃 ไม่มีเวท"), cards.run_card(rec)]
    nxt = next_weight_day(rec)
    return [text_msg(f"วันนี้เป็นวันพักครับ 😴 พักให้กล้ามเนื้อฟื้นตัว\nเวทครั้งถัดไป: {nxt}")]


def next_weight_day(rec: dict) -> str:
    import datetime as _dt  # noqa: PLC0415
    today = daylog.today()
    for i in range(1, 8):
        d = today + _dt.timedelta(days=i)
        key = exercises.session_for_day(rec["plan"], daylog.thai_day(d))
        if key:
            return f"{daylog.thai_date(d)} ({exercises.SESSIONS[key]['name']})"
    return "-"


def _ready(user_id: str) -> dict | None:
    rec = store.get(user_id)
    return rec if rec and rec.get("onboarded") else None


def daily_report(user_id: str) -> list[dict]:
    rec = _ready(user_id)
    if not rec:
        return [text_msg("ตั้งค่าแผนให้เสร็จก่อนนะครับ 🙏")] + onboarding.current(user_id)
    return [report.report_card(rec, user_id)]


def log_food(user_id: str, food: dict) -> list[dict]:
    rec = _ready(user_id)
    if not rec:
        return [text_msg("ตั้งค่าแผนให้เสร็จก่อนนะครับ 🙏")] + onboarding.current(user_id)
    if not food.get("kcal"):
        return [text_msg("ใส่จำนวนแคลด้วยนะครับ เช่น  กิน ข้าวมันไก่ 600\n"
                         "(ระบบถ่ายรูปให้ AI ประเมินแคล กำลังมาเร็วๆ นี้)")]
    log = daylog.add_food(user_id, food)
    eaten, protein = daylog.totals(log)
    t = rec["plan"]["nutrition"]
    remain = t["kcal"] - eaten
    left = f"เหลืออีก {remain:,} kcal" if remain >= 0 else f"เกินเป้า {-remain:,} kcal"
    p_txt = f" · โปรตีน +{food['protein']} g" if food.get("protein") else ""
    return [{"type": "text",
             "text": (f"✅ บันทึก {food['name']} {food['kcal']:,} kcal{p_txt}\n"
                      f"วันนี้กินแล้ว {eaten:,} / {t['kcal']:,} kcal → {left}\n"
                      f"โปรตีน {protein} / {t['protein_g']} g"),
             "quickReply": {"items": [
                 {"type": "action", "action": {"type": "message", "label": "📊 รายงาน", "text": "รายงาน"}},
                 {"type": "action", "action": {"type": "message", "label": "↩️ ลบรายการนี้",
                                               "text": "ลบอาหารล่าสุด"}},
             ]}}]


def undo_food(user_id: str) -> list[dict]:
    if not _ready(user_id):
        return [text_msg("ตั้งค่าแผนให้เสร็จก่อนนะครับ 🙏")]
    removed, log = daylog.undo_food(user_id)
    if not removed:
        return [text_msg("วันนี้ยังไม่มีรายการอาหารให้ลบครับ")]
    eaten, _ = daylog.totals(log)
    return [text_msg(f"↩️ ลบ {removed['name']} {removed['kcal']:,} kcal แล้ว\nวันนี้กินแล้ว {eaten:,} kcal")]


def run_program(user_id: str, full: bool = False) -> list[dict]:
    rec = store.get(user_id)
    if not rec or not rec.get("onboarded"):
        return [text_msg("ตั้งค่าแผนให้เสร็จก่อนนะครับ 🙏")] + onboarding.current(user_id)
    run = (rec.get("plan") or {}).get("run")
    if not run:
        return [text_msg("โปรแกรมวิ่งมีให้สำหรับเป้าหมาย \"ลดน้ำหนัก\" ครับ\n"
                         "ถ้าอยากได้ พิมพ์ \"เริ่มใหม่\" แล้วเลือกเป้าหมายลดน้ำหนัก")]
    if full:
        return [text_msg(running.overview_text(run["week"]))]
    return [cards.run_card(rec)]


def on_postback(user_id: str, data: str) -> list[dict]:
    q = parse_qs(data)
    if "run" in q:
        return run_program(user_id, full=q["run"][0] == "all")
    if "rep" in q:
        action = q["rep"][0]
        if action == "food":
            return [text_msg(report.FOOD_HELP)]
        if action == "start":
            rec = _ready(user_id)
            if not rec:
                return onboarding.current(user_id)
            dtype = report.day_type(rec["plan"], daylog.thai_day(daylog.today()))
            if dtype == "rest":
                return [text_msg("วันนี้เป็นวันพักครับ 😴 พักให้เต็มที่ พรุ่งนี้ค่อยลุย")]
            log = daylog.set_workout_started(user_id)
            if dtype == "weights":
                ses = report.today_session(rec)
                return [text_msg("ลุยเลย! 🔥 วอร์มอัปก่อน แล้วเล่นตามการ์ดนี้ แตะที่ท่าเพื่อดูวิดีโอ"),
                        cards.workout_card(ses, done=bool(log.get("workout_done")))]
            return [text_msg("ลุยเลย! 🏃 เล่นเสร็จแล้วกลับมากด ✅ ในรายงานนะครับ"), cards.run_card(rec)]
        if action == "done":
            rec = _ready(user_id)
            if not rec:
                return onboarding.current(user_id)
            dtype = report.day_type(rec["plan"], daylog.thai_day(daylog.today()))
            if dtype == "rest":
                return [text_msg("วันนี้เป็นวันพักครับ 😴 พักให้เต็มที่ พรุ่งนี้ค่อยลุย")]
            daylog.set_workout_done(user_id, dtype)
            word = "เล่นเวท" if dtype == "weights" else "วิ่ง"
            return [text_msg(f"เยี่ยมมาก! 🎉 บันทึกว่า{word}เสร็จแล้ว"), report.report_card(rec, user_id)]
    if "del" in q:
        if q["del"][0] == "yes":
            store.delete(user_id)
            return [text_msg("ลบข้อมูลของคุณเรียบร้อยแล้ว 🗑\nถ้าอยากกลับมาใช้ พิมพ์ \"เริ่ม\" ได้ตลอดครับ")]
        return [text_msg("ยกเลิกแล้ว ข้อมูลยังอยู่ครบครับ 👍")]

    out = onboarding.handle_postback(user_id, data)
    return out if out is not None else [text_msg("ปุ่มนี้หมดอายุแล้วครับ")]


def on_image(user_id: str) -> list[dict]:
    rec = store.get(user_id)
    if not rec or not rec.get("onboarded"):
        return [text_msg("ตั้งค่าแผนให้เสร็จก่อนนะครับ แล้วค่อยส่งรูปอาหาร 📸")] + onboarding.current(user_id)
    return [text_msg("ได้รูปแล้วครับ 📸 ระบบประเมินแคลอรี่จากรูปกำลังพัฒนาอยู่ เร็วๆ นี้!")]


def handle_event(ev: dict) -> None:
    src = ev.get("source", {})
    if src.get("type") != "user":
        return  # ยังไม่รองรับกลุ่ม
    user_id = src["userId"]
    token = ev.get("replyToken", "")
    etype = ev.get("type")
    detail = ""
    if etype == "message":
        m = ev.get("message", {})
        detail = m.get("type", "") + (f" '{m.get('text', '')[:30]}'" if m.get("type") == "text" else "")
    elif etype == "postback":
        detail = ev.get("postback", {}).get("data", "")
    redelivery = ev.get("deliveryContext", {}).get("isRedelivery")
    print(f"[event] {etype} {detail} user={user_id[:8]}… redelivery={redelivery}")

    if etype == "follow":
        msgs = onboarding.start(user_id)
    elif etype == "postback":
        msgs = on_postback(user_id, ev["postback"]["data"])
    elif etype == "message":
        m = ev["message"]
        if m["type"] == "text":
            msgs = on_text(user_id, m["text"])
        elif m["type"] == "image":
            msgs = on_image(user_id)
        else:
            msgs = [text_msg("ตอนนี้รองรับข้อความและรูปภาพครับ 🙏")]
    else:
        return

    if msgs and token:
        send(token, user_id, msgs)


# ---------- routes ----------
@app.get("/")
def health():
    return {"ok": True, "bot": "cool-trainer", "store": "redis" if store.USE_REDIS else "file"}


@app.get("/diag")
def diag():
    """เช็กว่า access token เป็นของ OA ไหน (ไม่แสดง token) — userId ต้องตรงกับ destination ใน log"""
    r = requests.get(f"{API}/info", headers=AUTH, timeout=10)
    if r.status_code != 200:
        return {"token_ok": False, "status": r.status_code, "detail": r.text[:200]}
    info = r.json()
    return {"token_ok": True, "bot_userId": info.get("userId"), "basicId": info.get("basicId"),
            "displayName": info.get("displayName"), "chatMode": info.get("chatMode")}


@app.get("/validate-cards")
def validate_cards():
    """ส่งการ์ดตัวอย่างให้ LINE ตรวจรูปแบบ (ไม่ได้ส่งหาใคร) — ใช้เช็กหลังแก้ cards.py"""
    sample = {
        "profile": {"sex": "f", "age": 28, "height": 165, "weight": 58, "goal": "lose", "run_ability": "5",
                    "exp": "lt6", "place": "home_db", "days": 3, "notify_hour": 7, "health_caution": False},
    }
    import nutrition  # noqa: PLC0415
    t = nutrition.targets(sample["profile"])
    sample["plan"] = {"nutrition": t, "split": "Full body", "weekdays": ["จ", "พ", "ศ"],
                      "run": running.build_plan(sample["profile"], ["จ", "พ", "ศ"], t["bmi"])}
    out = {}
    for name, msg in [("consent", cards.consent()), ("plan_summary", cards.plan_summary(sample)),
                      ("run_card", cards.run_card(sample)),
                      ("report", report.report_card(sample, "U_validate_sample")),
                      ("workout", cards.workout_card(exercises.build_session("push", sample["profile"]))),
                      ("video_buttons", cards.video_buttons(["bb_bench", "pushup"]))]:
        r = requests.post(f"{API}/message/validate/reply", headers=AUTH,
                          json={"messages": [msg]}, timeout=10)
        out[name] = "ok" if r.status_code == 200 else r.json()
    return out


@app.post("/callback")
async def callback(request: Request, x_line_signature: str = Header(default="")):
    body = await request.body()
    if not verify_signature(body, x_line_signature):
        raise HTTPException(status_code=400, detail="bad signature")
    payload = json.loads(body)
    print(f"[callback] destination={payload.get('destination', '')} events={len(payload.get('events', []))}")
    for ev in payload.get("events", []):
        try:
            handle_event(ev)  # serverless: ทำให้เสร็จก่อนตอบ 200
        except Exception as e:
            print(f"[event] error: {e!r}")
    return "OK"
