"""
running.py — โปรแกรมวิ่งลดไขมันแบบเดิน-วิ่งสลับ (สำหรับเป้าหมาย "ลดน้ำหนัก")

หลักการ:
- 8 สัปดาห์ สัปดาห์ละ 2–3 ครั้ง ครั้งละ ~30 นาที (รวมวอร์ม/คูลดาวน์)
- เริ่มสัปดาห์ไหน ดูจากว่าตอนนี้วิ่งต่อเนื่องได้นานแค่ไหน
- ทำครบทุกครั้งในสัปดาห์และรู้สึกไหว → ขึ้นสัปดาห์ถัดไป / เหนื่อยเกิน → ทำสัปดาห์เดิมซ้ำ
- วิ่งเบาๆ "พอพูดเป็นประโยคได้" (talk test) ไม่ต้องเร็ว
- น้ำหนักมาก (BMI ≥ 30), อายุ 60+, หรือมีข้อสุขภาพ → เริ่มจากเดินเร็วก่อน (ลดแรงกระแทกข้อเข่า)
"""
from __future__ import annotations

ALL_DAYS = ["จ", "อ", "พ", "พฤ", "ศ", "ส", "อา"]

# สัปดาห์ 0 = เดินเร็ว (ก่อนเริ่มวิ่ง)
WEEKS = {
    0: {"title": "เดินเร็ว 30 นาที", "detail": "เดินเร็วจนหายใจแรงขึ้น แต่ยังคุยได้", "run_min": 0},
    1: {"title": "วิ่ง 1 นาที + เดิน 2 นาที × 8 รอบ", "detail": "รวมวิ่ง 8 นาที", "run_min": 8},
    2: {"title": "วิ่ง 2 นาที + เดิน 2 นาที × 6 รอบ", "detail": "รวมวิ่ง 12 นาที", "run_min": 12},
    3: {"title": "วิ่ง 3 นาที + เดิน 2 นาที × 5 รอบ", "detail": "รวมวิ่ง 15 นาที", "run_min": 15},
    4: {"title": "วิ่ง 5 นาที + เดิน 2 นาที × 4 รอบ", "detail": "รวมวิ่ง 20 นาที", "run_min": 20},
    5: {"title": "วิ่ง 8 นาที + เดิน 2 นาที × 3 รอบ", "detail": "รวมวิ่ง 24 นาที", "run_min": 24},
    6: {"title": "วิ่ง 12 นาที + เดิน 2 นาที × 2 รอบ", "detail": "รวมวิ่ง 24 นาที", "run_min": 24},
    7: {"title": "วิ่ง 15 นาที + เดิน 1 นาที + วิ่ง 10 นาที", "detail": "รวมวิ่ง 25 นาที", "run_min": 25},
    8: {"title": "วิ่งต่อเนื่อง 30 นาที", "detail": "ความเร็วสบายๆ ไม่ต้องรีบ", "run_min": 30},
}
LAST_WEEK = 8

ABILITY_START = {"none": 1, "5": 3, "15": 5, "30": 8}

ABILITY_LABEL = {
    "none": "🚶 ยังวิ่งไม่ไหว",
    "5": "🏃 วิ่งได้ ~5 นาที",
    "15": "🏃 วิ่งได้ ~15 นาที",
    "30": "🏃 วิ่งได้ 30 นาที+",
}


def _run_days(weight_days: list[str]) -> list[str]:
    """เลือกวันวิ่งจากวันที่ไม่ได้เล่นเวท (สูงสุด 3 วัน) ไม่วิ่งติดกัน 2 วันถ้าเลี่ยงได้"""
    free = [d for d in ALL_DAYS if d not in weight_days]
    want = 3 if len(weight_days) <= 3 else 2
    picked: list[str] = []
    for d in free:
        i = ALL_DAYS.index(d)
        if picked and ALL_DAYS.index(picked[-1]) == i - 1:
            continue  # เว้นวันติดกัน
        picked.append(d)
        if len(picked) == want:
            break
    for d in free:  # ถ้ายังไม่พอ ค่อยเติมวันที่เหลือ
        if len(picked) == want:
            break
        if d not in picked:
            picked.append(d)
    return sorted(picked, key=ALL_DAYS.index)


def build_plan(profile: dict, weight_days: list[str], bmi: float) -> dict:
    ability = profile.get("run_ability", "none")
    week = ABILITY_START.get(ability, 1)
    walk_first = bool(profile.get("health_caution")) or bmi >= 30 or int(profile.get("age", 30)) >= 60
    reason = ""
    if walk_first and week <= 3:
        week = 0
        if profile.get("health_caution"):
            reason = "มีข้อสุขภาพที่ต้องระวัง เริ่มจากเดินเร็วก่อน"
        elif bmi >= 30:
            reason = "เริ่มจากเดินเร็วก่อน เพื่อถนอมข้อเข่า"
        else:
            reason = "เริ่มจากเดินเร็วก่อน ค่อยๆ เพิ่มความหนัก"
    return {"week": week, "days": _run_days(weight_days), "ability": ability, "reason": reason}


def session(week: int) -> dict:
    return WEEKS[max(0, min(LAST_WEEK, week))]


def overview_text(current: int) -> str:
    lines = ["🏃 โปรแกรมวิ่ง 8 สัปดาห์", "ทุกครั้ง: เดินวอร์ม 5 นาที → ช่วงหลัก → เดินคูลดาวน์ 5 นาที", ""]
    for w in range(0, LAST_WEEK + 1):
        mark = "👉" if w == current else ("✅" if w < current else "▫️")
        name = "เริ่มต้น" if w == 0 else f"สัปดาห์ {w}"
        lines.append(f"{mark} {name}: {WEEKS[w]['title']}")
    lines += ["", "ทำครบทุกครั้งในสัปดาห์และรู้สึกไหว → ขึ้นสัปดาห์ถัดไป",
              "ยังเหนื่อยมาก → ทำสัปดาห์เดิมซ้ำได้ ไม่ต้องรีบ",
              "เจ็บข้อ เจ็บหน้าอก หรือหน้ามืด → หยุดทันที"]
    return "\n".join(lines)
