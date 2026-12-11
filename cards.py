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


ORANGE = "#EA580C"
ORANGE_LIGHT = "#FFF7ED"
GREEN_DARK = "#14532D"
GREEN_LIGHT = "#DCFCE7"
GRAY = "#E5E7EB"
ALL_DAYS = ["จ", "อ", "พ", "พฤ", "ศ", "ส", "อา"]

# สีแถบตาราง 7 วัน
DAY_WEIGHT = "#DC2626"     # เวท = แดง
DAY_RUN = "#2563EB"        # วิ่ง/เดิน = น้ำเงิน
DAY_REST = "#BBF7D0"       # พัก = เขียวอ่อน
DAY_REST_TEXT = "#166534"

MACRO_COLORS = {"protein": "#2563EB", "carbs": "#F59E0B", "fat": "#EC4899"}


def _section(title: str) -> dict:
    return _t(title, size="sm", weight="bold", color=DARK, margin="xl")


def _macro_block(label: str, grams: int, color: str) -> dict:
    return {"type": "box", "layout": "vertical", "flex": 1, "spacing": "xs", "contents": [
        {"type": "box", "layout": "horizontal", "spacing": "sm", "contents": [
            {"type": "box", "layout": "vertical", "width": "8px", "height": "8px",
             "cornerRadius": "4px", "backgroundColor": color, "offsetTop": "5px", "contents": []},
            _t(label, size="xs", color=MUTED),
        ]},
        _t(f"{grams} g", size="lg", weight="bold", color=DARK),
    ]}


def _macro_bar(t: dict) -> dict:
    """แถบสัดส่วนพลังงานจากโปรตีน / คาร์บ / ไขมัน"""
    kc = {"protein": t["protein_g"] * 4, "carbs": t["carbs_g"] * 4, "fat": t["fat_g"] * 9}
    total = sum(kc.values()) or 1
    parts = []
    for k in ("protein", "carbs", "fat"):
        flex = max(1, round(kc[k] / total * 100))
        parts.append({"type": "box", "layout": "vertical", "flex": flex, "height": "8px",
                      "backgroundColor": MACRO_COLORS[k], "contents": []})
    return {"type": "box", "layout": "horizontal", "cornerRadius": "4px", "margin": "md",
            "spacing": "xs", "contents": parts}


def _week_strip(weight_days: list[str], run_days: list[str]) -> dict:
    chips = []
    for d in ALL_DAYS:
        if d in weight_days:
            bg, fg, icon = DAY_WEIGHT, "#FFFFFF", "🏋️"
        elif d in run_days:
            bg, fg, icon = DAY_RUN, "#FFFFFF", "🏃"
        else:
            bg, fg, icon = DAY_REST, DAY_REST_TEXT, "😴"
        chips.append({"type": "box", "layout": "vertical", "flex": 1, "backgroundColor": bg,
                      "cornerRadius": "8px", "paddingTop": "6px", "paddingBottom": "6px",
                      "contents": [_t(d, size="xs", weight="bold", color=fg, align="center"),
                                   _t(icon, size="xs", align="center")]})
    return {"type": "box", "layout": "horizontal", "spacing": "xs", "margin": "md", "contents": chips}


def plan_summary(rec: dict) -> dict:
    p, plan = rec["profile"], rec["plan"]
    t = plan["nutrition"]
    run = plan.get("run") or {}

    wk = t["weekly_kg"]
    if wk <= -0.05:
        pace = f"ลดประมาณ {abs(wk):.1f} กก./สัปดาห์"
    elif wk >= 0.05:
        pace = f"เพิ่มประมาณ {wk:.1f} กก./สัปดาห์"
    else:
        pace = "คงน้ำหนัก"

    legend = "🏋️ เวท   😴 พัก" if not run else "🏋️ เวท   🏃 วิ่ง/เดิน   😴 พัก"

    body = [
        # พลังงานต่อวัน
        _t("🍽 พลังงานต่อวัน", size="sm", weight="bold", color=DARK),
        {"type": "box", "layout": "baseline", "spacing": "sm", "margin": "sm", "contents": [
            _t(f"{t['kcal']:,}", size="4xl", weight="bold", color=GREEN_DARK, flex=0),
            _t("kcal", size="md", color=MUTED, flex=0),
        ]},
        _macro_bar(t),
        {"type": "box", "layout": "horizontal", "margin": "md", "contents": [
            _macro_block("โปรตีน", t["protein_g"], MACRO_COLORS["protein"]),
            _macro_block("คาร์บ", t["carbs_g"], MACRO_COLORS["carbs"]),
            _macro_block("ไขมัน", t["fat_g"], MACRO_COLORS["fat"]),
        ]},
        {"type": "separator", "margin": "xl"},
        # ตารางสัปดาห์
        _section("📅 ตารางสัปดาห์นี้"),
        _week_strip(plan["weekdays"], run.get("days", [])),
        _t(legend, size="xxs", color=MUTED, margin="sm", align="center"),
        {"type": "box", "layout": "vertical", "margin": "lg", "spacing": "sm", "contents": [
            _row("โปรแกรมเวท", plan["split"]),
            _row("ที่", PLACE_TEXT[p["place"]]),
            _row("การ์ดเช้า", f"{p['notify_hour']:02d}:00 น."),
        ]},
    ]
    for note in t.get("notes", []):
        body.append(_t(f"ℹ️ {note}", size="xxs", color=MUTED, margin="md"))
    body.append(_t("ตัวเลขเป็นค่าประมาณ ระบบจะปรับให้ตามผลจริงทุกสัปดาห์",
                   size="xxs", color=MUTED, margin="lg"))

    return {
        "type": "flex", "altText": f"แผนของคุณ: {t['kcal']:,} kcal · โปรตีน {t['protein_g']} g",
        "contents": {
            "type": "bubble", "size": "giga",
            "header": {"type": "box", "layout": "vertical", "backgroundColor": GREEN_DARK,
                       "paddingAll": "20px", "spacing": "sm", "contents": [
                           _t("แผนของคุณพร้อมแล้ว 🎯", size="xl", weight="bold", color="#FFFFFF"),
                           {"type": "box", "layout": "horizontal", "spacing": "sm", "contents": [
                               {"type": "box", "layout": "vertical", "flex": 0, "backgroundColor": GREEN,
                                "cornerRadius": "12px", "paddingStart": "10px", "paddingEnd": "10px",
                                "paddingTop": "2px", "paddingBottom": "2px",
                                "contents": [_t(GOAL_TEXT[p["goal"]], size="xs", color="#FFFFFF", weight="bold")]},
                               _t(pace, size="xs", color=GREEN_LIGHT, gravity="center"),
                           ]},
                       ]},
            "body": {"type": "box", "layout": "vertical", "paddingAll": "20px", "contents": body},
            "footer": {"type": "box", "layout": "vertical", "spacing": "sm", "paddingAll": "16px", "contents": [
                {"type": "button", "style": "primary", "color": GREEN, "height": "md",
                 "action": {"type": "postback", "label": "เริ่มเลย 💪",
                            "data": "ob=start", "displayText": "เริ่มเลย"}},
                {"type": "button", "style": "link", "height": "sm", "color": MUTED,
                 "action": {"type": "postback", "label": "แก้ไขแผน (ตอบใหม่)",
                            "data": "ob=restart", "displayText": "แก้ไขแผน"}},
            ]},
        },
    }


def run_card(rec: dict) -> dict:
    import running  # noqa: PLC0415

    run = rec["plan"]["run"]
    week = run["week"]
    ses = running.session(week)
    week_label = "สัปดาห์เริ่มต้น" if week == 0 else f"สัปดาห์ที่ {week} จาก {running.LAST_WEEK}"

    steps = [
        ("1", "วอร์มอัป", "เดินเร็ว 5 นาที"),
        ("2", "ช่วงหลัก", ses["title"]),
        ("3", "คูลดาวน์", "เดินช้าๆ 5 นาที + ยืดเหยียด"),
    ]
    step_rows = []
    for num, name, text in steps:
        step_rows.append({"type": "box", "layout": "horizontal", "spacing": "md", "contents": [
            {"type": "box", "layout": "vertical", "width": "24px", "height": "24px", "flex": 0,
             "cornerRadius": "12px", "backgroundColor": ORANGE if num == "2" else GRAY,
             "justifyContent": "center",
             "contents": [_t(num, size="xs", weight="bold", align="center",
                             color="#FFFFFF" if num == "2" else MUTED)]},
            {"type": "box", "layout": "vertical", "contents": [
                _t(name, size="xxs", color=MUTED),
                _t(text, size="sm", weight="bold" if num == "2" else "regular", color=DARK),
            ]},
        ]})

    body = [
        _t("ครั้งนี้ทำแบบนี้", size="sm", weight="bold", color=DARK),
        {"type": "box", "layout": "vertical", "backgroundColor": ORANGE_LIGHT, "cornerRadius": "12px",
         "paddingAll": "14px", "margin": "md", "contents": [
             _t(ses["title"], size="lg", weight="bold", color=ORANGE),
             _t(ses["detail"], size="xs", color=MUTED, margin="xs"),
         ]},
        {"type": "box", "layout": "vertical", "spacing": "md", "margin": "lg", "contents": step_rows},
        {"type": "separator", "margin": "xl"},
        _section("📅 วันวิ่ง/เดิน"),
        _t("  ·  ".join(run["days"]) + f"  (สัปดาห์ละ {len(run['days'])} ครั้ง)",
           size="md", weight="bold", color=DARK, margin="sm"),
        _section("💡 ง่ายๆ แค่นี้"),
        _t("• ความเร็วแค่ \"พอพูดเป็นประโยคได้\" ไม่ต้องเร็ว\n"
           "• ทำครบทุกครั้งในสัปดาห์ + รู้สึกไหว → ขึ้นสัปดาห์ถัดไป\n"
           "• ยังเหนื่อยมาก → ทำสัปดาห์เดิมซ้ำได้\n"
           "• เจ็บข้อ เจ็บหน้าอก หน้ามืด → หยุดทันที",
           size="xs", color=DARK, margin="sm"),
    ]
    if run.get("reason"):
        body.append(_t(f"ℹ️ {run['reason']}", size="xxs", color=MUTED, margin="md"))

    return {
        "type": "flex", "altText": f"โปรแกรมวิ่ง: {ses['title']}",
        "contents": {
            "type": "bubble", "size": "giga",
            "header": {"type": "box", "layout": "vertical", "backgroundColor": ORANGE,
                       "paddingAll": "20px", "spacing": "xs", "contents": [
                           _t("🏃 โปรแกรมวิ่งลดไขมัน", size="xl", weight="bold", color="#FFFFFF"),
                           _t(f"{week_label} · ครั้งละ ~30 นาที", size="xs", color=ORANGE_LIGHT),
                       ]},
            "body": {"type": "box", "layout": "vertical", "paddingAll": "20px", "contents": body},
            "footer": {"type": "box", "layout": "vertical", "paddingAll": "16px", "contents": [
                {"type": "button", "style": "secondary", "height": "sm",
                 "action": {"type": "postback", "label": "ดูโปรแกรมทั้ง 8 สัปดาห์",
                            "data": "run=all", "displayText": "ดูโปรแกรมวิ่งทั้งหมด"}},
            ]},
        },
    }


def workout_card(session: dict, done: bool = False, show_done_button: bool = True) -> dict:
    """การ์ดเวทวันนี้: ท่า เซ็ต×ครั้ง พัก + ปุ่มดูวิดีโอแต่ละท่า"""
    import exercises  # noqa: PLC0415

    rows = []
    for i, it in enumerate(session["items"], 1):
        rows.append({"type": "box", "layout": "horizontal", "spacing": "md", "paddingAll": "10px",
                     "cornerRadius": "10px", "backgroundColor": "#F9FAFB",
                     "action": {"type": "uri", "label": "วิธีเล่น", "uri": it["video"]},
                     "contents": [
                         {"type": "box", "layout": "vertical", "width": "26px", "height": "26px", "flex": 0,
                          "cornerRadius": "13px", "backgroundColor": DAY_WEIGHT, "justifyContent": "center",
                          "contents": [_t(str(i), size="xs", weight="bold", color="#FFFFFF", align="center")]},
                         {"type": "box", "layout": "vertical", "flex": 1, "contents": [
                             _t(it["th"], size="sm", weight="bold", color=DARK),
                             _t(f"{it['en']} · {it['muscle']}", size="xxs", color=MUTED),
                             {"type": "box", "layout": "horizontal", "spacing": "sm", "margin": "sm", "contents": [
                                 _t(f"{it['sets']} เซ็ต × {it['reps']}", size="xs", weight="bold",
                                    color=DAY_WEIGHT, flex=0),
                                 _t(f"พัก {it['rest']}", size="xxs", color=MUTED, flex=0, gravity="center"),
                             ]},
                         ]},
                         _t("▶️", size="lg", flex=0, gravity="center"),
                     ]})

    body = [
        _t(exercises.warmup_text(session["key"]), size="xs", color=MUTED, wrap=True),
        {"type": "box", "layout": "vertical", "spacing": "sm", "margin": "lg", "contents": rows},
        _t("แตะที่ท่าเพื่อดูวิดีโอวิธีเล่น", size="xxs", color=MUTED, align="center", margin="md"),
        {"type": "box", "layout": "vertical", "margin": "lg", "paddingAll": "12px", "cornerRadius": "12px",
         "backgroundColor": "#F3F4F6", "spacing": "xs", "contents": [
             _t("💡 เลือกน้ำหนักที่ทำครบทุกครั้ง โดยยังเหลือแรงอีก 1–2 ครั้ง", size="xs", color=DARK),
             _t("💡 ทำได้ครบเลขบนสุดทุกเซ็ต → ครั้งหน้าเพิ่มน้ำหนักนิดหน่อย", size="xs", color=DARK),
             _t("💬 สงสัยท่าไหน พิมพ์ถามโค้ชได้เลย เช่น \"เบนช์เพรสเล่นยังไง\"", size="xs", color=DARK),
         ]},
    ]
    footer = []
    if done:
        footer.append(_t("✅ วันนี้เล่นเสร็จแล้ว เก่งมาก!", size="sm", weight="bold", color=GREEN, align="center"))
    elif show_done_button:
        footer.append({"type": "button", "style": "primary", "color": GREEN, "height": "sm",
                       "action": {"type": "postback", "label": "✅ เล่นเวทเสร็จแล้ว",
                                  "data": "rep=done", "displayText": "เล่นเวทเสร็จแล้ว"}})
    card = {
        "type": "bubble", "size": "giga",
        "header": {"type": "box", "layout": "vertical", "backgroundColor": DAY_WEIGHT,
                   "paddingAll": "20px", "spacing": "xs", "contents": [
                       _t(f"🏋️ {session['name']}", size="xl", weight="bold", color="#FFFFFF"),
                       _t(f"{session['th']} · {len(session['items'])} ท่า · ~{session['minutes']} นาที",
                          size="xs", color="#FEE2E2"),
                   ]},
        "body": {"type": "box", "layout": "vertical", "paddingAll": "20px", "contents": body},
    }
    if footer:
        card["footer"] = {"type": "box", "layout": "vertical", "paddingAll": "16px", "contents": footer}
    return {"type": "flex", "altText": f"เวทวันนี้: {session['name']}", "contents": card}


def video_buttons(ex_ids: list[str]) -> dict:
    """การ์ดเล็กปุ่มวิดีโอ ใช้แนบท้ายคำตอบของโค้ช"""
    import exercises  # noqa: PLC0415

    return {
        "type": "flex", "altText": "วิดีโอวิธีเล่น",
        "contents": {"type": "bubble", "size": "kilo", "body": {
            "type": "box", "layout": "vertical", "spacing": "sm", "paddingAll": "14px", "contents": [
                _t("🎬 วิดีโอวิธีเล่น", size="sm", weight="bold", color=DARK),
                *[{"type": "button", "style": "secondary", "height": "sm",
                   "action": {"type": "uri", "label": f"▶️ {exercises.EX[i]['th']}"[:20],
                              "uri": exercises.video_url(i)}} for i in ex_ids],
            ]}},
    }
