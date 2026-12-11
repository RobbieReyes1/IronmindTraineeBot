"""
store.py — เก็บข้อมูลผู้ใช้ (โปรไฟล์, ขั้น onboarding, แผน)

บน Vercel ใช้ Upstash Redis (ตั้ง env):
    KV_REST_API_URL + KV_REST_API_TOKEN
    (หรือ UPSTASH_REDIS_REST_URL + UPSTASH_REDIS_REST_TOKEN)
ถ้าไม่ได้ตั้ง → เก็บลงไฟล์ users.json (ใช้ทดสอบบนเครื่องเท่านั้น)

โครงสร้าง: Redis hash "cooltrainer:users"  field = LINE userId, value = JSON
"""
from __future__ import annotations

import json
import os
import time

import requests

KEY = "cooltrainer:users"
FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "users.json")

_REDIS_URL = (os.getenv("KV_REST_API_URL") or os.getenv("UPSTASH_REDIS_REST_URL") or "").rstrip("/")
_REDIS_TOKEN = os.getenv("KV_REST_API_TOKEN") or os.getenv("UPSTASH_REDIS_REST_TOKEN") or ""
USE_REDIS = bool(_REDIS_URL and _REDIS_TOKEN)

if not USE_REDIS:
    print("[store] ไม่พบ Redis env → ใช้ไฟล์ users.json (ทดสอบเท่านั้น)")


def _redis(*cmd):
    r = requests.post(_REDIS_URL, headers={"Authorization": f"Bearer {_REDIS_TOKEN}"},
                      json=list(cmd), timeout=10)
    r.raise_for_status()
    return r.json().get("result")


def _load_file() -> dict:
    try:
        with open(FILE, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def _save_file(data: dict) -> None:
    with open(FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def get(user_id: str) -> dict | None:
    if USE_REDIS:
        raw = _redis("HGET", KEY, user_id)
        return json.loads(raw) if raw else None
    return _load_file().get(user_id)


def save(user_id: str, rec: dict) -> None:
    rec["updated"] = time.time()
    if USE_REDIS:
        _redis("HSET", KEY, user_id, json.dumps(rec, ensure_ascii=False))
        return
    data = _load_file()
    data[user_id] = rec
    _save_file(data)


def delete(user_id: str) -> bool:
    """ลบข้อมูลทั้งหมดของผู้ใช้ (สิทธิ์ตาม PDPA)"""
    if USE_REDIS:
        return bool(_redis("HDEL", KEY, user_id))
    data = _load_file()
    existed = data.pop(user_id, None) is not None
    _save_file(data)
    return existed


def new_user() -> dict:
    return {"step": "consent", "profile": {}, "plan": None,
            "onboarded": False, "created": time.time()}


# ---------- key-value ทั่วไป (บันทึกรายวัน ฯลฯ) ----------
KV_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kv.json")


def _kv_load() -> dict:
    try:
        with open(KV_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def kv_get(key: str) -> str | None:
    if USE_REDIS:
        return _redis("GET", key)
    return _kv_load().get(key)


def kv_mget(keys: list[str]) -> list[str | None]:
    if not keys:
        return []
    if USE_REDIS:
        return _redis("MGET", *keys) or [None] * len(keys)
    data = _kv_load()
    return [data.get(k) for k in keys]


def kv_set(key: str, value: str, ttl: int | None = None) -> None:
    if USE_REDIS:
        if ttl:
            _redis("SET", key, value, "EX", ttl)
        else:
            _redis("SET", key, value)
        return
    data = _kv_load()
    data[key] = value
    with open(KV_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
