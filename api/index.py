# จุดเข้าของ Vercel — ทุก request ถูกส่งมาที่ไฟล์นี้ (ดู vercel.json)
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bot import app  # noqa: E402,F401
