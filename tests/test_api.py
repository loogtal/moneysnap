import io
import json
import os
import tempfile

os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/t.db"
os.environ["GOOGLE_API_KEY"] = "test"

import httpx
from fastapi.testclient import TestClient
from PIL import Image

import backend.services.ocr_service as ocr
from backend.main import app


def fake_post(url, **kwargs):
    text = json.dumps({"amount": "1,250.50", "date_str": "27/12/2026", "raw_text": "coffee"})
    body = {"candidates": [{"content": {"parts": [{"text": text}]}}]}
    return httpx.Response(200, json=body, request=httpx.Request("POST", url))


def test_main_flow(monkeypatch):
    monkeypatch.setattr(ocr.httpx, "post", fake_post)
    png = io.BytesIO()
    Image.new("RGB", (20, 20)).save(png, "PNG")
    with TestClient(app) as c:
        assert c.post("/api/auth/login", json={"provider": "google", "provider_id": "x" * 20}).status_code == 401
        token = c.post("/api/auth/login", json={"provider": "guest", "provider_id": "guest-test-0001"}).json()["token"]
        h = {"Authorization": f"Bearer {token}"}
        for expected in (False, True):
            r = c.post("/api/slips/scan", headers=h, files={"file": ("s.png", png.getvalue(), "image/png")})
            assert r.json()["amount"] == 1250.5 and r.json()["possible_duplicate"] is expected
        assert c.put("/api/budgets/food", headers=h, json={"amount": 500}).status_code == 200
        csv = "Date,Description,Debit,Credit\n27/12/2026,coffee,50,\n".encode()
        assert c.post("/api/transactions/import-csv", headers=h, files={"file": ("a.csv", csv)}).json()["imported"] == 1
        assert c.get("/api/transactions", headers=h).json()["total"] == 3
        for path in ("/api/auth/me", "/api/budgets", "/api/analysis/monthly"):
            assert c.get(path, headers=h).status_code == 200
        assert c.delete("/api/auth/me", headers=h).status_code == 200
        assert c.get("/api/auth/me", headers=h).status_code == 401
