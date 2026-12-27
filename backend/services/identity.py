"""ตรวจ token จาก Google/Apple ฝั่งเซิร์ฟเวอร์ ห้ามเชื่อ id ที่ client ส่งมาเฉย ๆ"""
import os

import httpx
import jwt
from fastapi import HTTPException

_apple_keys = jwt.PyJWKClient("https://appleid.apple.com/auth/keys")


def _fail():
    raise HTTPException(status_code=401, detail="ยืนยันตัวตนไม่สำเร็จ")


def verify_google(access_token: str) -> str:
    allowed = [c.strip() for c in os.environ.get("GOOGLE_CLIENT_IDS", "").split(",") if c.strip()]
    res = httpx.get("https://oauth2.googleapis.com/tokeninfo", params={"access_token": access_token}, timeout=10)
    info = res.json() if res.status_code == 200 else {}
    if not allowed or info.get("aud") not in allowed or not info.get("sub"):
        _fail()
    return info["sub"]


def verify_apple(identity_token: str) -> str:
    try:
        key = _apple_keys.get_signing_key_from_jwt(identity_token).key
        claims = jwt.decode(
            identity_token, key, algorithms=["RS256"], issuer="https://appleid.apple.com",
            audience=os.environ.get("APPLE_BUNDLE_ID", "com.liserosaliz.moneysnap"),
        )
        return claims["sub"]
    except (jwt.PyJWTError, KeyError):
        _fail()
