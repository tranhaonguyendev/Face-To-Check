import argparse
import base64
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool
from starlette.staticfiles import StaticFiles

from src.handler.comp_handler import (
    register_face,
    run_attendance_scan_from_frame,
    test_face,
)
from src.handler.mongo_handler import MongoHandler
from src.libs.json_config import load_config


CONFIG = load_config()
WEB_HOST = CONFIG["WEB_HOST"]
WEB_PORT = CONFIG["WEB_PORT"]
PUBLIC_DIR = Path(__file__).resolve().parent / "src" / "apps" / "public"

app = FastAPI(title="Face2Get Attendance")
app.mount("/static", StaticFiles(directory=PUBLIC_DIR), name="static")


class ScanPayload(BaseModel):
    image: str


def _serialize_attendance(records):
    serialized = []
    for record in records:
        checked_in_at = record.get("checked_in_at")
        if isinstance(checked_in_at, datetime):
            checked_in_at = checked_in_at.strftime("%H:%M:%S %d-%m-%Y")

        serialized.append(
            {
                "name": record.get("name", ""),
                "student_id": record.get("student_id", ""),
                "attendance_date": record.get("attendance_date", ""),
                "checked_in_at": checked_in_at or "",
            }
        )
    return serialized


def _serialize_attendee(record):
    if not record:
        return None
    return _serialize_attendance([record])[0]


def _get_dashboard_data():
    mongo = MongoHandler()
    if not mongo.is_connected():
        return {
            "connected": False,
            "attendance": [],
        }

    payload = {
        "connected": True,
        "attendance": _serialize_attendance(mongo.get_attendance_list()),
    }
    mongo.close()
    return payload


@app.get("/", response_class=FileResponse)
async def home():
    return FileResponse(PUBLIC_DIR / "index.html")


@app.get("/api/dashboard", response_class=JSONResponse)
async def dashboard():
    return JSONResponse(_get_dashboard_data())


@app.post("/api/scan", response_class=JSONResponse)
async def scan_attendance(payload: ScanPayload):
    try:
        encoded_image = payload.image.split(",", 1)[1]
        image_bytes = base64.b64decode(encoded_image)
        buffer = np.frombuffer(image_bytes, dtype=np.uint8)
        frame_bgr = cv2.imdecode(buffer, cv2.IMREAD_COLOR)
        if frame_bgr is None:
            return JSONResponse(
                {"success": False, "message": "Ảnh gửi lên không hợp lệ!"},
                status_code=400,
            )

        frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
    except Exception:
        return JSONResponse(
            {"success": False, "message": "Không đọc được ảnh từ camera!"},
            status_code=400,
        )

    result = await run_in_threadpool(run_attendance_scan_from_frame, frame_rgb)
    if result.get("attendee"):
        result["attendee"] = _serialize_attendee(result["attendee"])
    return JSONResponse(result)


def main():
    parser = argparse.ArgumentParser(description="Face2Get")
    parser.add_argument(
        "-js-register",
        nargs=2,
        metavar=("TEN", "SO_BAO_DANH"),
        help="Đăng ký khuôn mặt",
    )
    parser.add_argument(
        "-test",
        "--test",
        action="store_true",
        help="Kiểm tra nhận dạng mặt",
    )
    parser.add_argument(
        "--serve",
        action="store_true",
        help="Mở website báo danh",
    )
    args = parser.parse_args()

    if args.register:
        name, student_id = args.register
        raise SystemExit(0 if register_face(name, student_id) else 1)

    if args.test:
        raise SystemExit(0 if test_face() else 1)

    try:
        import uvicorn
    except ModuleNotFoundError:
        print('Chưa có "uvicorn". Cài bằng: pip install uvicorn')
        raise SystemExit(1)

    uvicorn.run("main:app", host=WEB_HOST, port=WEB_PORT, reload=False)


if __name__ == "__main__":
    main()
