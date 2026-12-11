"""
daylog.py — บันทึกรายวัน: อาหารที่กิน + ออกกำลังกายเสร็จหรือยัง

เก็บใน Redis key "cooltrainer:log:<userId>:<YYYY-MM-DD>" (หมดอายุเอง 120 วัน)
โครงสร้าง: {"food": [{"name", "kcal", "protein", "t"}], "workout_done": bool, "done_type": "weights"|"run"}

บันทึกอาหารด้วยการพิมพ์ (ก่อนมีระบบถ่ายรูป):
    กิน 450
    กิน ข้าวมันไก่ 600
    กิน อกไก่ 250 p30        (p30 หรือ โปรตีน 30 = โปรตีน 30 กรัม)
"""
from __future__ import annotations

import datetime as dt
import json
import re
import time
from zoneinfo import ZoneInfo

import store

TZ = ZoneInfo("Asia/Bangkok")
TTL = 120 * 24 * 3600
THAI_DAYS = ["จ", "อ", "พ", "พฤ", "ศ", "ส", "อา"]  # Monday = 0
THAI_MONTHS = ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.",
               "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."]


def today() -> dt.date:
    return dt.datetime.now(TZ).date()


def thai_day(d: dt.date) -> str:
    return THAI_DAYS[d.weekday()]


def thai_date(d: dt.date) -> str:
    return f"{thai_day(d)} {d.day} {THAI_MONTHS[d.month - 1]}"


def week_dates(d: dt.date) -> list[dt.date]:
    monday = d - dt.timedelta(days=d.weekday())
    return [monday + dt.timedelta(days=i) for i in range(7)]


def _key(user_id: str, d: dt.date) -> str:
    return f"cooltrainer:log:{user_id}:{d.isoformat()}"


def _empty() -> dict:
    return {"food": [], "workout_done": False}


def get(user_id: str, d: dt.date | None = None) -> dict:
    raw = store.kv_get(_key(user_id, d or today()))
    return json.loads(raw) if raw else _empty()


def get_many(user_id: str, dates: list[dt.date]) -> list[dict]:
    raws = store.kv_mget([_key(user_id, d) for d in dates])
    return [json.loads(r) if r else _empty() for r in raws]


def save(user_id: str, log: dict, d: dt.date | None = None) -> None:
    store.kv_set(_key(user_id, d or today()), json.dumps(log, ensure_ascii=False), TTL)


def totals(log: dict) -> tuple[int, int]:
    return (sum(int(f.get("kcal", 0)) for f in log["food"]),
            sum(int(f.get("protein", 0)) for f in log["food"]))


# ---------- อาหาร ----------
FOOD_RE = re.compile(r"^\s*(กิน|ทาน)\s*(.*)$")


def parse_food(text: str) -> dict | None:
    """คืน {"name", "kcal", "protein"} หรือ None ถ้าไม่ใช่ข้อความบันทึกอาหาร / หาแคลไม่เจอ"""
    m = FOOD_RE.match(text)
    if not m:
        return None
    rest = m.group(2).replace(",", "")
    protein = 0
    pm = re.search(r"(?:\bp|โปรตีน)\s*(\d+)\s*(?:g|กรัม)?", rest, re.IGNORECASE)
    if pm:
        protein = int(pm.group(1))
        rest = rest[:pm.start()] + rest[pm.end():]
    km = None
    for km in re.finditer(r"(\d+)\s*(?:kcal|แคล(?:อรี่)?|cal)?", rest, re.IGNORECASE):
        pass  # ใช้ตัวเลขตัวสุดท้าย
    if not km:
        return {"name": rest.strip(), "kcal": None, "protein": protein}
    kcal = int(km.group(1))
    name = (rest[:km.start()] + rest[km.end():]).strip() or "อาหาร"
    if not 1 <= kcal <= 3000 or protein > 300:
        return None
    return {"name": name[:40], "kcal": kcal, "protein": protein}


def add_food(user_id: str, item: dict) -> dict:
    log = get(user_id)
    log["food"].append({**item, "t": time.time()})
    save(user_id, log)
    return log


def undo_food(user_id: str) -> tuple[dict | None, dict]:
    log = get(user_id)
    removed = log["food"].pop() if log["food"] else None
    save(user_id, log)
    return removed, log


# ---------- ออกกำลังกาย ----------
def set_workout_started(user_id: str) -> dict:
    log = get(user_id)
    log["workout_started"] = True
    save(user_id, log)
    return log


def bump_ai(user_id: str) -> int:
    """นับจำนวนคำถาม AI วันนี้ คืนจำนวนหลังนับ"""
    log = get(user_id)
    log["ai_count"] = int(log.get("ai_count", 0)) + 1
    save(user_id, log)
    return log["ai_count"]


def set_workout_done(user_id: str, done_type: str) -> dict:
    log = get(user_id)
    log["workout_done"] = True
    log["done_type"] = done_type
    save(user_id, log)
    return log
