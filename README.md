# Cool Trainer — โค้ชส่วนตัวใน LINE

ขั้นที่ 1: **Onboarding** (คำถามตอนสมัคร → คำนวณแผนแคล/โปรตีน → การ์ดสรุปแผน)

## โครงไฟล์

| ไฟล์ | หน้าที่ |
|---|---|
| `bot.py` | LINE webhook (`/callback`), แยกข้อความ/ปุ่ม/รูป, คำสั่ง "เริ่มใหม่" "แผนของฉัน" "ลบข้อมูล" |
| `onboarding.py` | คำถาม 9 ข้อ (state machine) ใช้ปุ่ม quick reply |
| `nutrition.py` | คำนวณ BMR/TDEE/แคล/โปรตีน พร้อมเพดานความปลอดภัย (ไม่ใช้ AI) |
| `cards.py` | Flex Message: การ์ดขอความยินยอม, การ์ดสรุปแผน (giga), การ์ดโปรแกรมวิ่ง |
| `report.py` | การ์ด "รายงานวันนี้": กินแล้ว/เหลือ, โปรตีน, รายการอาหาร, ออกกำลังกายวันนี้, ความคืบหน้าสัปดาห์ |
| `daylog.py` | บันทึกรายวัน (อาหาร + เล่นเสร็จ) ใน Redis key `cooltrainer:log:<user>:<วันที่>` และแปลงข้อความ "กิน ..." |
| `running.py` | โปรแกรมเดิน-วิ่ง 8 สัปดาห์ เลือกสัปดาห์เริ่มจากความฟิต + เลือกวันวิ่งจากวันว่าง |
| `store.py` | เก็บข้อมูลผู้ใช้ใน Upstash Redis (ไม่มี → ไฟล์ `users.json` สำหรับทดสอบ) |
| `test_onboarding.py` | จำลองแชตทั้ง flow + ตรวจเคสความปลอดภัย ไม่ต้องต่อ LINE |
| `api/index.py`, `vercel.json` | สำหรับ deploy ขึ้น Vercel |

## Flow คำถาม

ยินยอม (PDPA) → เพศ → อายุ (พิมพ์) → ส่วนสูง/น้ำหนัก (พิมพ์) → เป้าหมาย → [วิ่งได้นานแค่ไหน — เฉพาะลดน้ำหนัก] → ประสบการณ์ → ที่เล่น → วัน/สัปดาห์ → เวลาการ์ดเช้า → คัดกรองสุขภาพ → การ์ดสรุปแผน (+ การ์ดโปรแกรมวิ่ง ถ้าลดน้ำหนัก)

- พิมพ์แทนการกดปุ่ม → บอทถามข้อเดิมซ้ำ
- กดปุ่มเก่าที่ไม่ใช่ข้อปัจจุบัน → ไม่เปลี่ยนค่า ถามข้อปัจจุบันซ้ำ
- พิมพ์ส่วนสูง/น้ำหนักสลับกัน (`58 165`) → สลับให้เอง
- อายุต่ำกว่า 13 → ยังไม่รองรับ / ต่ำกว่า 18 → ไม่ลดแคล / มีข้อสุขภาพ → ลดแคลไม่เกิน 10% และแนะนำพบแพทย์
- แคลขั้นต่ำ หญิง 1,200 / ชาย 1,500 และลดไม่เกิน ~1% ของน้ำหนักตัวต่อสัปดาห์

## ติดตั้งบนเครื่อง (Windows)

1. ดับเบิลคลิก `setup_windows.bat` (สร้าง `.venv` + ลง package + สร้าง `token.env`)
2. ดับเบิลคลิก `test_onboarding.bat` → ต้องขึ้น `✅ ผ่านทุกเคส`
3. การ์ดตัวอย่างอยู่ในโฟลเดอร์ `preview/` → เปิดไฟล์ แล้ววาง JSON ใน https://developers.line.biz/flex-simulator/ เพื่อดูหน้าตา

## ตั้งค่า LINE OA ใหม่ (Cool Trainer)

1. https://manager.line.biz → **สร้างบัญชี LINE OA ใหม่** (ชื่อ Cool Trainer)
2. ใน OA Manager → ตั้งค่า → **Messaging API** → เปิดใช้งาน (เลือก Provider เดิมหรือสร้างใหม่ก็ได้)
3. ตั้งค่าการตอบกลับ: **ปิด** ข้อความตอบกลับอัตโนมัติ และ ข้อความทักทาย, **เปิด** Webhook
   (บอทส่งข้อความต้อนรับเองตอนมีคนเพิ่มเพื่อน)
4. https://developers.line.biz → channel ของ OA นี้
   - แท็บ Basic settings → คัดลอก **Channel secret**
   - แท็บ Messaging API → กด Issue **Channel access token (long-lived)**
5. ใส่ทั้งสองค่าใน `token.env`

## ทดสอบกับ LINE จริง (บนเครื่อง)

1. `run_local.bat`
2. เปิดอีกหน้าต่าง: `cloudflared tunnel --url http://localhost:8000`
3. LINE Developers → Messaging API → Webhook URL = `https://xxxx.trycloudflare.com/callback` → Verify → เปิด Use webhook
4. สแกน QR ของ OA เพิ่มเพื่อน → ควรได้ข้อความต้อนรับ + การ์ดยินยอม

## Deploy ขึ้น Vercel

1. สร้าง GitHub repo ใหม่ แล้ว push โฟลเดอร์นี้ขึ้นไป (`token.env` ถูก ignore ไว้แล้ว)
2. Vercel → New Project → import repo
3. Storage → สร้าง **Upstash Redis ใหม่** แยกจากบอทหุ้น → Connect กับโปรเจกต์ (จะได้ `KV_REST_API_URL`, `KV_REST_API_TOKEN` อัตโนมัติ)
4. Settings → Environment Variables → ใส่ `LINE_CHANNEL_ACCESS_TOKEN`, `LINE_CHANNEL_SECRET`, `PRIVACY_URL`
5. Redeploy → เปิด `https://<project>.vercel.app/` ต้องเห็น `"store": "redis"`
6. เปลี่ยน Webhook URL ใน LINE Developers เป็น `https://<project>.vercel.app/callback`
7. แก้โค้ดครั้งต่อไป → `push_update.bat`

> ⚠️ Vercel Hobby ห้ามใช้เชิงพาณิชย์ — ทดสอบได้ แต่ก่อนเก็บเงินต้องอัปเป็น Pro

## คำสั่งในแชต

- `รายงาน` → การ์ดสรุปวันนี้
- `กิน ข้าวมันไก่ 600` / `กิน อกไก่ 250 p30` → บันทึกอาหาร (p = โปรตีน กรัม)
- `ลบอาหารล่าสุด` → ลบรายการล่าสุด
- `แผนของฉัน`, `โปรแกรมวิ่ง`, `เริ่มใหม่`, `ลบข้อมูล`, `วิธีใช้`

## เช็กการ์ดหลังแก้ `cards.py`

เปิด `https://ironmantraineebot.vercel.app/validate-cards` → ทุกการ์ดต้องขึ้น `"ok"` (LINE ตรวจรูปแบบให้ ไม่ได้ส่งหาใคร)

## ยังไม่ได้ทำ (ขั้นถัดไป)

- [ ] Rich menu 2×3
- [ ] หน้านโยบายความเป็นส่วนตัวจริง (ตอนนี้ `PRIVACY_URL` เป็นลิงก์ตัวอย่าง)
- [ ] การ์ดเช้า (cron) / โปรแกรมเวทจริงตามแผน
- [ ] บันทึกเซ็ต, ถ่ายรูปอาหาร, ถามโค้ช AI, กราฟ
