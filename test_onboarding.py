"""
test_onboarding.py — จำลองแชต onboarding บนเครื่อง ไม่ต้องต่อ LINE

    python test_onboarding.py

จะเก็บข้อมูลลง users.json (ไฟล์ทดสอบ) และพิมพ์ข้อความที่บอทตอบ
พร้อมบันทึก Flex JSON ไว้ในโฟลเดอร์ preview/ เอาไปวางใน Flex Simulator ได้
"""
from __future__ import annotations

import json
import os

os.environ.pop("KV_REST_API_URL", None)
os.environ.pop("UPSTASH_REDIS_REST_URL", None)

import nutrition  # noqa: E402
import onboarding  # noqa: E402
import store  # noqa: E402

PREVIEW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "preview")
os.makedirs(PREVIEW, exist_ok=True)


def show(msgs, tag=""):
    flex_i = 0
    for m in msgs:
        if m["type"] == "text":
            qr = [i["action"]["label"] for i in m.get("quickReply", {}).get("items", [])]
            print("  🤖", m["text"].replace("\n", "\n     "))
            if qr:
                print("     [" + "] [".join(qr) + "]")
        elif m["type"] == "flex":
            flex_i += 1
            name = f"{tag or 'card'}{'' if flex_i == 1 else '_' + str(flex_i)}.json"
            with open(os.path.join(PREVIEW, name), "w", encoding="utf-8") as f:
                json.dump(m["contents"], f, ensure_ascii=False, indent=2)
            print(f"  🤖 [Flex: {m['altText']}] → preview/{name}")


def run(uid, answers, tag):
    print(f"\n===== {tag} =====")
    store.delete(uid)
    show(onboarding.start(uid), f"{tag}_consent")
    for kind, val in answers:
        print(f"  🙂 {val}")
        if kind == "pb":
            out = onboarding.handle_postback(uid, val)
        else:
            out = onboarding.handle_text(uid, val)
        show(out, f"{tag}_summary")
    rec = store.get(uid)
    assert rec["onboarded"], "onboarding ต้องเสร็จ"
    return rec


def flow(sex, age, body, goal, exp="lt6", place="gym", days="3", hour="07", health="none", run="none"):
    steps = [
        ("pb", "ob=consent&v=yes"),
        ("pb", f"ob=sex&v={sex}"),
        ("tx", str(age)),
        ("tx", body),
        ("pb", f"ob=goal&v={goal}"),
    ]
    if goal == "lose":
        steps.append(("pb", f"ob=run&v={run}"))
    return steps + [
        ("pb", f"ob=exp&v={exp}"),
        ("pb", f"ob=place&v={place}"),
        ("pb", f"ob=days&v={days}"),
        ("pb", f"ob=time&v={hour}"),
        ("pb", f"ob=health&v={health}"),
    ]


if __name__ == "__main__":
    # 1) ผู้หญิง ลดน้ำหนัก (มีพิมพ์ผิด + กดปุ่มเก่าแทรก)
    uid = "U_test_female"
    store.delete(uid)
    print("\n===== ผู้หญิง ลดน้ำหนัก + พิมพ์ผิด =====")
    show(onboarding.start(uid))
    for kind, val in [("pb", "ob=consent&v=yes"), ("pb", "ob=sex&v=f"), ("tx", "สวัสดี"),
                      ("tx", "อายุ 10 ขวบ"), ("tx", "อายุ 28 ปี"), ("tx", "สูงมาก"), ("tx", "58 165"),
                      ("pb", "ob=sex&v=m")]:
        print(f"  🙂 {val}")
        show(onboarding.handle_postback(uid, val) if kind == "pb" else onboarding.handle_text(uid, val))
    assert store.get(uid)["profile"]["height"] == 165, "สลับส่วนสูง/น้ำหนักให้อัตโนมัติ"
    assert store.get(uid)["profile"]["sex"] == "f", "ปุ่มเก่าต้องไม่เปลี่ยนค่า"

    assert store.get(uid)["profile"]["age"] == 28, "อายุพิมพ์เป็นตัวเลข"
    f = run(uid, flow("f", 28, "165 58", "lose", place="home_db", run="5"), "female_lose")
    print("  ", f["plan"]["nutrition"])
    print("   run:", f["plan"]["run"])
    assert f["plan"]["run"]["week"] == 3 and f["plan"]["run"]["days"] == ["อ", "พฤ", "ส"]

    # 2) ผู้ชาย ลดไขมัน+สร้างกล้าม
    m = run("U_test_male", flow("m", 30, "175 82", "recomp", exp="6to24", days="4"), "male_recomp")
    print("  ", m["plan"]["nutrition"])
    assert m["plan"]["run"] is None, "ไม่ใช่ลดน้ำหนัก ไม่ต้องมีโปรแกรมวิ่ง"

    # 3) อายุต่ำกว่า 18 + เลือกลดน้ำหนัก → ต้องไม่ลดแคล
    k = run("U_test_minor", flow("f", 16, "158 50", "lose"), "minor")
    nk = k["plan"]["nutrition"]
    assert nk["kcal"] >= nk["tdee"] - 10, "เด็กต้องไม่ถูกลดแคล"
    print("  ", nk)

    # 4) ผู้หญิงตัวเล็ก ลดน้ำหนัก → ต้องไม่ต่ำกว่า 1,200
    s = nutrition.targets({"sex": "f", "age": 50, "height": 150, "weight": 45,
                           "goal": "lose", "days": 2})
    assert s["kcal"] >= 1200, s
    print("\n===== หญิงตัวเล็ก 45 กก. =====\n  ", s)

    # 5) น้ำหนักมาก → จำกัดการลดไม่เกิน ~1%/สัปดาห์ และโปรตีนไม่สูงเกินจริง
    h = nutrition.targets({"sex": "m", "age": 30, "height": 170, "weight": 120,
                           "goal": "lose", "days": 3})
    assert -h["weekly_kg"] <= 1.2 + 0.01, h
    print("\n===== ชาย 120 กก. =====\n  ", h)

    # 6) มีข้อสุขภาพ
    c = run("U_test_caution", flow("m", 45, "170 90", "lose", health="some", run="15"), "caution")
    nc = c["plan"]["nutrition"]
    assert c["plan"]["run"]["week"] == 5, "วิ่งได้ 15 นาที เริ่มสัปดาห์ 5"
    assert nc["kcal"] >= round(nc["tdee"] * 0.9 / 10) * 10 - 10, nc
    print("  ", nc)

    # 7) แก้ไขแผน → ไม่ต้องยินยอมซ้ำ
    print("\n===== แก้ไขแผน =====")
    show(onboarding.handle_postback("U_test_male", "ob=restart"))
    assert store.get("U_test_male")["step"] == "sex"

    # 8) น้ำหนักมาก + ยังวิ่งไม่ไหว → เริ่มจากเดินเร็ว
    b = run("U_test_bmi", flow("f", 35, "160 85", "lose", run="none"), "walk_first")
    assert b["plan"]["run"]["week"] == 0, b["plan"]["run"]
    print("   run:", b["plan"]["run"])

    print("\n✅ ผ่านทุกเคส")
