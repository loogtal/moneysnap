from datetime import datetime, timedelta, timezone

BANGKOK = timezone(timedelta(hours=7))


def now_th() -> datetime:
    """เวลาไทยแบบไม่มี timezone ให้ตรงกับคอลัมน์ transaction_date"""
    return datetime.now(BANGKOK).replace(tzinfo=None)
