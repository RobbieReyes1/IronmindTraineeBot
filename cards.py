"""
cards.py — Flex Message ที่ใช้ในบอท

ลองดูหน้าตาได้ที่ LINE Flex Message Simulator:
https://developers.line.biz/flex-simulator/  (วาง JSON จาก preview_cards.py)
"""
from __future__ import annotations

import os

PRIVACY_URL = os.getenv("PRIVACY_URL", "https://example.com/privacy")

GREEN = "#16A34A"
DARK = "#111827"
MUTED = "#6B7280"
LIGHT = "#F3F4F6"

GOAL_TEXT = {
    "lose": "ลดน้ำหนัก",
    "gain": "เพิ่มกล้าม",
    "recomp": "ลดไขมัน + สร้างกล้าม",
    "fit": "แข็งแรงขึ้น",
}
PLACE_TEXT = {"gym": "ยิม", "home_db": "บ้าน (ดัมเบล)", "home_bw": "บ้าน (ตัวเปล่า)"}


def _t(text, **kw) -> dict:
    d = {"type": "text", "text": str(text), "wrap": True}
    d.update(kw)
    return d


def _row(label: str, value: str) -> dict:
    return {"type": "box", "layout": "horizontal", "contents": [
        _t(label, size="sm", color=MUTED, flex=2),
        _t(value, size="sm", color=DARK, weight="bold", flex=3, align="end"),
    ]}


def _macro(label: str, value: str) -> dict:
    return {"type": "box", "layout": "vertical", "flex": 1, "backgroundColor": LIGHT,
            "cornerRadius": "8px", "paddingAll": "8px", "contents": [
                _t(value, size="md", weight="bold", color=DARK, align="center"),
                _t(label, size="xxs", color=MUTED, align="center"),
            ]}


def consent() -> dict:
    return {
        "type": "flex", "altText": "ขอความยินยอมก่อนเริ่ม",
        "contents": {
            "type": "bubble",
            "body": {"type": "box", "layout": "vertical", "spacing": "md", "contents": [
                _t("ก่อนเริ่ม 🔒", weight="bold", size="lg", color=DARK),
                _t("เพื่อจัดแผนให้เหมาะกับคุณ ผมจะขอเก็บข้อมูลร่างกายและสุขภาพเบื้องต้น "
                   "(เพศ อายุ ส่วนสูง น้ำหนัก เป้าหมาย และข้อคัดกรองสุขภาพ)",
                   size="sm", color=DARK),
                _t("• ใช้เพื่อวางแผนให้คุณเท่านั้น ไม่ขายหรือส่งต่อ\n"
                   "• ลบได้ทุกเมื่อ โดยพิมพ์ \"ลบข้อมูล\"\n"
                   "• คำแนะนำไม่ใช่การวินิจฉัยทางการแพทย์",
                   size="xs", color=MUTED),
            ]},
            "footer": {"type": "box", "layout": "vertical", "spacing": "sm", "contents": [
                {"type": "button", "style": "primary", "color": GREEN,
                 "action": {"type": "postback", "label": "✅ ยินยอม เริ่มเลย",
                            "data": "ob=consent&v=yes", "displayText": "ยินยอม เริ่มเลย"}},
                {"type": "button", "style": "secondary",
                 "action": {"type": "postback", "label": "ไว้ก่อน",
                            "data": "ob=consent&v=no", "displayText": "ไว้ก่อน"}},
                {"type": "button", "style": "link", "height": "sm",
                 "action": {"type": "uri", "label": "อ่านนโยบายข้อมูล",
                            "uri": PRIVACY_URL}},
            ]},
        },
    }


def plan_summary(rec: dict) -> dict:
    p, plan = rec["profile"], rec["plan"]
    t = plan["nutrition"]

    wk = t["weekly_kg"]
    if wk <= -0.05:
        pace = f"ลดประมาณ {abs(wk):.1f} กก./สัปดาห์"
    elif wk >= 0.05:
        pace = f"เพิ่มประมาณ {wk:.1f} กก./สัปดาห์"
    else:
        pace = "คงน้ำหนัก"

    body = [
        _t("🎯 แผนของคุณพร้อมแล้ว!", weight="bold", size="lg", color=DARK),
        _t(f"{GOAL_TEXT[p['goal']]} · {pace}", size="sm", color=GREEN, weight="bold"),
        {"type": "separator", "margin": "md"},
        _t("🍽 ต่อวัน", size="sm", weight="bold", color=DARK, margin="md"),
        {"type": "box", "layout": "horizontal", "spacing": "sm", "contents": [
            _macro("kcal", f"{t['kcal']:,}"),
            _macro("โปรตีน", f"{t['protein_g']} g"),
            _macro("คาร์บ", f"{t['carbs_g']} g"),
            _macro("ไขมัน", f"{t['fat_g']} g"),
        ]},
        {"type": "separator", "margin": "md"},
        _t("🏋️ ออกกำลังกาย", size="sm", weight="bold", color=DARK, margin="md"),
        _row("โปรแกรม", f"{plan['split']}"),
        _row("วัน", " / ".join(plan["weekdays"])),
        _row("ที่", PLACE_TEXT[p["place"]]),
        _row("การ์ดเช้า", f"{p['notify_hour']:02d}:00 น."),
    ]
    for note in t.get("notes", []):
        body.append(_t(f"ℹ️ {note}", size="xxs", color=MUTED, margin="sm"))
    body.append(_t("ตัวเลขเป็นค่าประมาณ ระบบจะปรับให้ตามผลจริงทุกสัปดาห์",
                   size="xxs", color=MUTED, margin="md"))

    return {
        "type": "flex", "altText": f"แผนของคุณ: {t['kcal']:,} kcal · โปรตีน {t['protein_g']} g",
        "contents": {
            "type": "bubble",
            "body": {"type": "box", "layout": "vertical", "spacing": "sm", "contents": body},
            "footer": {"type": "box", "layout": "vertical", "spacing": "sm", "contents": [
                {"type": "button", "style": "primary", "color": GREEN,
                 "action": {"type": "postback", "label": "เริ่มเลย 💪",
                            "data": "ob=start", "displayText": "เริ่มเลย"}},
                {"type": "button", "style": "secondary",
                 "action": {"type": "postback", "label": "แก้ไขแผน (ตอบใหม่)",
                            "data": "ob=restart", "displayText": "แก้ไขแผน"}},
            ]},
        },
    }
