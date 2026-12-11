"""
nutrition.py — คำนวณเป้าแคลอรี่ / โปรตีน / ไขมัน / คาร์บ จากโปรไฟล์ (ไม่ใช้ AI)

สูตร:
- BMR: Mifflin-St Jeor
- TDEE = BMR × ตัวคูณกิจกรรม (ประมาณจากจำนวนวันที่เล่นต่อสัปดาห์)
- ปรับตามเป้าหมาย แล้วบังคับใช้ "เพดานความปลอดภัย":
    * แคลขั้นต่ำ: หญิง 1,200 / ชาย 1,500
    * ลดไม่เกิน ~1% ของน้ำหนักตัวต่อสัปดาห์
    * อายุต่ำกว่า 18 → ไม่ลดแคล (กินเท่าที่ใช้)
    * มีข้อสุขภาพที่ต้องระวัง → ลดแคลไม่เกิน 10%
"""
from __future__ import annotations

KCAL_PER_KG = 7700          # พลังงานโดยประมาณของไขมัน 1 กก.
MIN_KCAL = {"f": 1200, "m": 1500}

ACTIVITY = {2: 1.375, 3: 1.45, 4: 1.5, 5: 1.55}

# ปรับแคลจาก TDEE (สัดส่วน)
GOAL_ADJ = {
    "lose": -0.20,    # ลดน้ำหนัก
    "gain": +0.08,    # เพิ่มกล้าม
    "recomp": -0.10,  # ลดไขมันไปพร้อมสร้างกล้าม
    "fit": 0.0,       # แข็งแรงขึ้น
}

# โปรตีน กรัม/กก.
PROTEIN_PER_KG = {"lose": 1.6, "gain": 1.8, "recomp": 1.8, "fit": 1.4}


def bmr(sex: str, weight: float, height: float, age: int) -> float:
    base = 10 * weight + 6.25 * height - 5 * age
    return base + 5 if sex == "m" else base - 161


def _round10(x: float) -> int:
    return int(round(x / 10.0) * 10)


def targets(p: dict) -> dict:
    """p = profile: sex, age, height, weight, goal, days, minor, health_caution"""
    sex, w, h, age = p["sex"], float(p["weight"]), float(p["height"]), int(p["age"])
    goal = p["goal"]

    b = bmr(sex, w, h, age)
    tdee = b * ACTIVITY.get(int(p["days"]), 1.45)

    adj = GOAL_ADJ[goal]
    notes: list[str] = []
    if p.get("minor") and adj < 0:
        adj = 0.0
        notes.append("อายุต่ำกว่า 18 ปี จึงไม่ลดแคลอรี่ เน้นกินให้พอและออกกำลังกาย")
    if p.get("health_caution") and adj < -0.10:
        adj = -0.10
        notes.append("มีข้อสุขภาพที่ต้องระวัง จึงลดแคลอรี่แบบค่อยเป็นค่อยไป")

    kcal = tdee * (1 + adj)

    # ลดไม่เกิน ~1% น้ำหนักตัว/สัปดาห์
    max_deficit = 0.01 * w * KCAL_PER_KG / 7
    if tdee - kcal > max_deficit:
        kcal = tdee - max_deficit

    # แคลขั้นต่ำ
    floor = MIN_KCAL[sex]
    if kcal < floor:
        kcal = floor
        if tdee > floor:
            notes.append(f"ตั้งพลังงานขั้นต่ำไว้ที่ {floor:,} kcal เพื่อความปลอดภัย")
    if kcal > tdee and adj <= 0:  # กรณี TDEE ต่ำกว่าขั้นต่ำ ไม่ให้กลายเป็นกินเกิน
        kcal = max(tdee, floor)

    # โปรตีน: ถ้า BMI > 30 คิดจากน้ำหนักที่ BMI 25 (กันตัวเลขสูงเกินจริง)
    bmi = w / (h / 100) ** 2
    w_protein = 25 * (h / 100) ** 2 if bmi > 30 else w
    protein = PROTEIN_PER_KG[goal] * w_protein

    kcal = _round10(kcal)
    fat = kcal * 0.25 / 9
    carbs = max(0.0, (kcal - protein * 4 - fat * 9) / 4)

    weekly_kg = (kcal - tdee) * 7 / KCAL_PER_KG  # ติดลบ = ลด

    return {
        "bmr": _round10(b),
        "tdee": _round10(tdee),
        "kcal": kcal,
        "protein_g": int(round(protein)),
        "fat_g": int(round(fat)),
        "carbs_g": int(round(carbs)),
        "weekly_kg": round(weekly_kg, 2),
        "bmi": round(bmi, 1),
        "notes": notes,
    }
