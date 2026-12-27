import uuid
from pathlib import Path
from typing import Optional

import httpx
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Form
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Transaction, User
from backend.auth_utils import get_current_user
from backend.services.ocr_service import extract_slip_data
from backend.services.category_service import categorize

router = APIRouter()
UPLOAD_DIR = Path(__file__).resolve().parent.parent.parent / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
MAX_UPLOAD_BYTES = 20 * 1024 * 1024  # 20 MB


@router.post("/scan")
async def scan_slip(
    file: UploadFile = File(...),
    hint: Optional[str] = Form(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if file.content_type and not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="ต้องอัปโหลดไฟล์รูปภาพเท่านั้น")

    suffix = Path(file.filename).suffix if file.filename else ".jpg"
    if not suffix or suffix.lower() not in (".jpg", ".jpeg", ".png", ".webp", ".gif"):
        suffix = ".jpg"
    file_path = UPLOAD_DIR / f"{uuid.uuid4()}{suffix}"

    raw = await file.read()
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="ไฟล์ใหญ่เกินไป (สูงสุด 20 MB)")
    with file_path.open("wb") as buffer:
        buffer.write(raw)

    try:
        slip_data = extract_slip_data(str(file_path), hint=hint or None)
    except RuntimeError as e:
        file_path.unlink(missing_ok=True)
        msg = str(e)
        status = 429 if ("429" in msg or "โควต้า" in msg or "quota" in msg.lower()) else 503
        raise HTTPException(status_code=status, detail=msg)
    except httpx.HTTPStatusError as e:
        file_path.unlink(missing_ok=True)
        if e.response.status_code == 429:
            raise HTTPException(status_code=429, detail="Gemini API เกินโควต้า กรุณารอ 1 นาทีแล้วลองใหม่")
        raise HTTPException(status_code=500, detail=f"Gemini API error: {e.response.status_code}")
    except Exception as e:
        file_path.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail="วิเคราะห์สลิปไม่สำเร็จ")
    finally:
        # สลิปมีข้อมูลส่วนบุคคล: ลบรูปทันทีหลังอ่านเสร็จ
        file_path.unlink(missing_ok=True)

    category = categorize(slip_data.get("raw_text", ""))
    duplicate = db.query(Transaction.id).filter(
        Transaction.user_id == current_user.id,
        Transaction.amount == slip_data.get("amount", 0.0),
        Transaction.transaction_date == slip_data.get("transaction_date"),
        Transaction.sender_name == slip_data.get("sender_name"),
        Transaction.receiver_name == slip_data.get("receiver_name"),
    ).first() is not None

    transaction = Transaction(
        user_id=current_user.id,
        sender_name=slip_data.get("sender_name"),
        receiver_name=slip_data.get("receiver_name"),
        amount=slip_data.get("amount", 0.0),
        bank_name=slip_data.get("bank_name"),
        transaction_date=slip_data.get("transaction_date"),
        transaction_type=slip_data.get("transaction_type", "expense"),
        category=category,
        note=None,
    )
    db.add(transaction)
    db.commit()
    db.refresh(transaction)

    return {
        "id": transaction.id,
        "sender_name": transaction.sender_name,
        "receiver_name": transaction.receiver_name,
        "amount": transaction.amount,
        "bank_name": transaction.bank_name,
        "transaction_date": transaction.transaction_date.isoformat() if transaction.transaction_date else None,
        "transaction_type": transaction.transaction_type,
        "category": transaction.category,
        "possible_duplicate": duplicate,
    }
