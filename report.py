"""
report.py — การ์ด "รายงานวันนี้" (พิมพ์ "รายงาน")

แสดง: วันนี้เล่นอะไร (เวท/วิ่ง/พัก) + เสร็จหรือยัง, กินไปเท่าไร / เหลือเท่าไร,
โปรตีน, รายการอาหารวันนี้, ความคืบหน้าทั้งสัปดาห์ และปุ่มบันทึก
"""
from __future__ import annotations

import cards
import daylog
import exercises
import running

RED = cards.DAY_WEIGHT
BLUE = cards.DAY_RUN
REST = cards.DAY_REST
REST_TEXT = cards.DAY_REST_TEXT
DARK, MUTED, GRAY = cards.DARK, cards.MUTED, cards.GRAY
WARN = "#DC2626"
OK = "#16A34A"
_t = cards._t

PROTEIN_PER_100G_CHICKEN = 31  # อกไก่ 100 g ≈ โปรตีน 31 g


def today_session(rec: dict) -> dict | None:
    key = exercises.session_for_day(rec["plan"], daylog.thai_day(daylog.today()))
    return exercises.build_session(key, rec["profile"]) if key else None


def day_type(plan: dict, day: str) -> str:
    if day in plan["weekdays"]:
        return "weights"
    if day in ((plan.get("run") or {}).get("days") or []):
        return "run"
    return "rest"


def _bar(value: int, target: int, color: str) -> dict:
    pct = 0 if target <= 0 else min(100, round(value / target * 100))
    fill = {"type": "box", "layout": "vertical", "width": f"{max(pct, 1)}%", "height": "10px",
            "backgroundColor": color, "cornerRadius": "5px", "contents": []}
    return {"type": "box", "layout": "vertical", "height": "10px", "backgroundColor": GRAY,
            "cornerRadius": "5px", "margin": "sm", "contents": [fill]}


def _workout_section(rec: dict, dtype: str, log: dict) -> list[dict]:
    plan = rec["plan"]
    done = log.get("workout_done")
    if done:
        status_text, status_color = "✅ เสร็จแล้ว", OK
    elif log.get("workout_started"):
        status_text, status_color = "🔥 กำลังเล่น", RED
    else:
        status_text, status_color = "⏳ ยังไม่เริ่ม", MUTED
    status = _t(status_text, size="xs", weight="bold", color=status_color, align="end", flex=0)

    if dtype == "weights":
        ses = today_session(rec)
        color, icon, title = RED, "🏋️", f"เวท · {ses['name']}"
        detail = f"{ses['th']} · {len(ses['items'])} ท่า · ~{ses['minutes']} นาที"
    elif dtype == "run":
        ses = running.session(plan["run"]["week"])
        color, icon, title = BLUE, "🏃", ses["title"]
        detail = "เดินวอร์ม 5 นาที → ช่วงหลัก → เดินคูลดาวน์ 5 นาที"
    else:
        color, icon, title = REST_TEXT, "😴", "วันพัก"
        detail = "พักให้กล้ามเนื้อฟื้นตัว เดินเล่นเบาๆ ได้ นอนให้พอ 7–9 ชม."
        status = None

    return [
        cards._section("💪 ออกกำลังกายวันนี้"),
        {"type": "box", "layout": "horizontal", "margin": "md", "paddingAll": "12px",
         "cornerRadius": "12px", "backgroundColor": REST if dtype == "rest" else "#F9FAFB",
         "borderWidth": "2px", "borderColor": color, "spacing": "md", "contents": [
             _t(icon, size="xl", flex=0, gravity="center"),
             {"type": "box", "layout": "vertical", "flex": 1, "contents": [
                 _t(title, size="sm", weight="bold", color=DARK),
                 _t(detail, size="xxs", color=MUTED, margin="xs"),
             ]},
         ] + ([status] if status else [])},
    ]


def _week_progress(rec: dict, user_id: str, today) -> dict:
    plan = rec["plan"]
    dates = daylog.week_dates(today)
    logs = daylog.get_many(user_id, dates)
    chips = []
    for d, lg in zip(dates, logs):
        day = daylog.thai_day(d)
        dtype = day_type(plan, day)
        bg = {"weights": RED, "run": BLUE, "rest": REST}[dtype]
        fg = REST_TEXT if dtype == "rest" else "#FFFFFF"
        if dtype == "rest":
            mark = "😴"
        elif lg.get("workout_done"):
            mark = "✅"
        elif d < today:
            mark = "✖️"
        else:
            mark = "·"
        chip = {"type": "box", "layout": "vertical", "flex": 1, "backgroundColor": bg,
                "cornerRadius": "8px", "paddingTop": "6px", "paddingBottom": "6px",
                "contents": [_t(day, size="xs", weight="bold", color=fg, align="center"),
                             _t(mark, size="xs", align="center", color=fg)]}
        if d == today:
            chip["borderWidth"] = "3px"
            chip["borderColor"] = DARK
        chips.append(chip)
    planned = sum(1 for d in dates if day_type(plan, daylog.thai_day(d)) != "rest")
    done = sum(1 for d, lg in zip(dates, logs)
               if day_type(plan, daylog.thai_day(d)) != "rest" and lg.get("workout_done"))
    return {"type": "box", "layout": "vertical", "contents": [
        cards._section(f"📅 สัปดาห์นี้  {done}/{planned} ครั้ง"),
        {"type": "box", "layout": "horizontal", "spacing": "xs", "margin": "md", "contents": chips},
    ]}


def report_card(rec: dict, user_id: str) -> dict:
    plan = rec["plan"]
    t = plan["nutrition"]
    now = daylog.today()
    day = daylog.thai_day(now)
    dtype = day_type(plan, day)
    log = daylog.get(user_id, now)
    eaten, protein = daylog.totals(log)
    target_kcal, target_p = t["kcal"], t["protein_g"]
    remain = target_kcal - eaten
    p_remain = max(0, target_p - protein)

    if remain >= 0:
        remain_label, remain_value, remain_color = "เหลือกินได้อีก", f"{remain:,}", cards.GREEN_DARK
    else:
        remain_label, remain_value, remain_color = "เกินเป้าแล้ว", f"{-remain:,}", WARN

    type_chip = {"weights": ("วันเวท 🏋️", RED), "run": ("วันวิ่ง 🏃", BLUE),
                 "rest": ("วันพัก 😴", REST)}[dtype]

    # รายการอาหาร (5 รายการล่าสุด)
    food_rows: list[dict] = []
    for f in log["food"][-5:]:
        extra = f" · P{f['protein']}" if f.get("protein") else ""
        food_rows.append({"type": "box", "layout": "horizontal", "contents": [
            _t(f"• {f['name']}", size="xs", color=DARK, flex=3),
            _t(f"{f['kcal']:,} kcal{extra}", size="xs", color=MUTED, flex=2, align="end"),
        ]})
    if not food_rows:
        food_rows.append(_t("ยังไม่ได้บันทึก — พิมพ์เช่น  กิน ข้าวมันไก่ 600", size="xs", color=MUTED))
    elif len(log["food"]) > 5:
        food_rows.insert(0, _t(f"(แสดง 5 จาก {len(log['food'])} รายการล่าสุด)", size="xxs", color=MUTED))

    # คำแนะนำสั้นๆ
    tips = []
    if p_remain >= 15:
        grams = round(p_remain / PROTEIN_PER_100G_CHICKEN * 100 / 10) * 10
        tips.append(f"โปรตีนยังขาด {p_remain} g ≈ อกไก่ประมาณ {grams} g")
    if remain < 0:
        tips.append("วันนี้เกินเป้าแล้ว ไม่เป็นไร พรุ่งนี้กลับมาตามแผน ไม่ต้องอดชดเชย")
    elif eaten == 0:
        tips.append("เริ่มบันทึกมื้อแรกได้เลย ยิ่งบันทึกครบ รายงานยิ่งแม่น")
    if dtype != "rest" and not log.get("workout_done"):
        tips.append("กด ▶️ เริ่ม เพื่อดูท่าวันนี้ เล่นเสร็จกด ✅ เพื่อนับความต่อเนื่อง"
                    if not log.get("workout_started") else "เล่นเสร็จแล้วกด ✅ ด้านล่าง เพื่อนับความต่อเนื่อง")

    body = [
        # แคลอรี่
        _t("🍽 พลังงานวันนี้", size="sm", weight="bold", color=DARK),
        {"type": "box", "layout": "horizontal", "margin": "md", "contents": [
            {"type": "box", "layout": "vertical", "flex": 1, "contents": [
                _t(remain_label, size="xs", color=MUTED),
                {"type": "box", "layout": "baseline", "spacing": "sm", "contents": [
                    _t(remain_value, size="3xl", weight="bold", color=remain_color, flex=0),
                    _t("kcal", size="sm", color=MUTED, flex=0),
                ]},
            ]},
            {"type": "box", "layout": "vertical", "flex": 0, "justifyContent": "flex-end", "contents": [
                _t(f"กินแล้ว {eaten:,}", size="xs", color=DARK, align="end"),
                _t(f"เป้า {target_kcal:,}", size="xs", color=MUTED, align="end"),
            ]},
        ]},
        _bar(eaten, target_kcal, WARN if remain < 0 else cards.GREEN),
        # โปรตีน
        {"type": "box", "layout": "horizontal", "margin": "lg", "contents": [
            _t("🥩 โปรตีน", size="xs", color=DARK, flex=1),
            _t(f"{protein} / {target_p} g", size="xs", weight="bold", color=DARK, align="end", flex=1),
        ]},
        _bar(protein, target_p, cards.MACRO_COLORS["protein"]),
        # อาหาร
        cards._section("📝 กินอะไรไปแล้ว"),
        {"type": "box", "layout": "vertical", "spacing": "xs", "margin": "sm", "contents": food_rows},
        {"type": "separator", "margin": "xl"},
        *_workout_section(rec, dtype, log),
        {"type": "separator", "margin": "xl"},
        _week_progress(rec, user_id, now),
    ]
    if tips:
        body.append({"type": "box", "layout": "vertical", "margin": "xl", "paddingAll": "12px",
                     "cornerRadius": "12px", "backgroundColor": "#F3F4F6", "spacing": "xs",
                     "contents": [_t("💡 " + tip, size="xs", color=DARK) for tip in tips]})

    footer = []
    if dtype != "rest" and not log.get("workout_done"):
        word = "เล่นเวท" if dtype == "weights" else "วิ่ง"
        if log.get("workout_started"):
            footer.append({"type": "button", "style": "primary", "height": "sm", "color": cards.GREEN,
                           "action": {"type": "postback", "label": f"✅ {word}เสร็จแล้ว",
                                      "data": "rep=done", "displayText": f"{word}เสร็จแล้ว"}})
        else:
            footer.append({"type": "button", "style": "secondary", "height": "sm",
                           "action": {"type": "postback", "label": f"▶️ เริ่ม{word}",
                                      "data": "rep=start", "displayText": f"เริ่ม{word}"}})
    footer.append({"type": "button", "style": "secondary", "height": "sm",
                   "action": {"type": "postback", "label": "🍽 บันทึกอาหาร",
                              "data": "rep=food", "displayText": "บันทึกอาหาร"}})

    return {
        "type": "flex", "altText": f"รายงานวันนี้: กินแล้ว {eaten:,}/{target_kcal:,} kcal",
        "contents": {
            "type": "bubble", "size": "giga",
            "header": {"type": "box", "layout": "vertical", "backgroundColor": DARK,
                       "paddingAll": "20px", "spacing": "sm", "contents": [
                           _t("📊 รายงานวันนี้", size="xl", weight="bold", color="#FFFFFF"),
                           {"type": "box", "layout": "horizontal", "spacing": "sm", "contents": [
                               _t(daylog.thai_date(now), size="sm", color="#D1D5DB", flex=0,
                                  gravity="center"),
                               {"type": "box", "layout": "vertical", "flex": 0,
                                "backgroundColor": type_chip[1], "cornerRadius": "12px",
                                "paddingStart": "10px", "paddingEnd": "10px",
                                "paddingTop": "2px", "paddingBottom": "2px",
                                "contents": [_t(type_chip[0], size="xs", weight="bold",
                                                color=REST_TEXT if dtype == "rest" else "#FFFFFF")]},
                           ]},
                       ]},
            "body": {"type": "box", "layout": "vertical", "paddingAll": "20px", "contents": body},
            "footer": {"type": "box", "layout": "vertical", "spacing": "sm", "paddingAll": "16px",
                       "contents": footer},
        },
    }


FOOD_HELP = (
    "🍽 บันทึกอาหาร พิมพ์แบบนี้ได้เลย\n"
    "• กิน 450\n"
    "• กิน ข้าวมันไก่ 600\n"
    "• กิน อกไก่ 250 p30   (p30 = โปรตีน 30 กรัม)\n"
    "\nพิมพ์ \"ลบอาหารล่าสุด\" ถ้าบันทึกผิด\n"
    "📸 ถ่ายรูปให้ AI ประเมินแคล กำลังมาเร็วๆ นี้"
)
