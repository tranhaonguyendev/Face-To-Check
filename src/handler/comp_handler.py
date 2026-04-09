import sys
import argparse

from src.handler.face_handler import FaceHandler
from src.handler.mongo_handler import MongoHandler
from src.libs.json_config import load_config


CONFIG = load_config()
WINDOW_TITLE_TEST = CONFIG["WINDOW_TITLE_TEST"]
FACE_RECOGNITION_TOLERANCE = CONFIG["FACE_RECOGNITION_TOLERANCE"]


def register_face(name, student_id):
    print(f"Tên: {name}")
    print(f"Số báo danh: {student_id}\n")
    
    
    mongo = MongoHandler()
    if not mongo.is_connected():
        return False
    
    
    if mongo.check_duplicate_registrant(student_id):
        print(f"Sinh viên với số báo danh {student_id} đã được đăng ký!")
        mongo.close()
        return False
    
    
    print("Hãy nhìn vào camera...")
    face_handler = FaceHandler()
    face_image = face_handler.capture_face()
    
    if face_image is None:
        print("Không thể nhận dạng mặt. Vui lòng thử lại!")
        mongo.close()
        return False
    
    
    encoding = face_handler.get_face_encoding(face_image)
    if encoding is None:
        print("Không thể tạo mã hóa mặt. Vui lòng thử lại!")
        mongo.close()
        return False
    
    
    result = mongo.save_face(name, student_id, encoding)
    mongo.close()
    
    return result is not None


def test_face():
    print(f"\n Kiểm tra nhận dạng mặt \n")

    result = run_attendance_scan()
    if result["success"]:
        attendee = result["attendee"]
        print(
            f"báo danh thành công cho {attendee['name']} với số báo danh {attendee['student_id']}"
        )
        return True

    print(result["message"])
    return False


def run_attendance_scan():
    mongo = MongoHandler()
    if not mongo.is_connected():
        return {"success": False, "message": "Không thể kết nối MongoDB!"}

    encodings, info = mongo.get_all_faces()
    if len(encodings) == 0:
        mongo.close()
        return {
            "success": False,
            "message": "Không có khuôn mặt nào được đăng ký trong hệ thống!",
        }

    print(f"Đã tải {len(encodings)} khuôn mặt từ cơ sở dữ liệu\n")
    print("Hãy nhìn vào camera...")

    face_handler = FaceHandler()
    face_image = face_handler.capture_face(window_title=WINDOW_TITLE_TEST)
    if face_image is None:
        mongo.close()
        return {"success": False, "message": "Không thể nhận dạng mặt!"}

    encoding = face_handler.get_face_encoding(face_image)
    if encoding is None:
        mongo.close()
        return {"success": False, "message": "Không thể tạo mã hóa mặt!"}

    match_index, distance = face_handler.compare_faces(encoding, encodings)

    if match_index is not None and distance < FACE_RECOGNITION_TOLERANCE:
        matched_info = info[match_index]
        name = matched_info['name']
        student_id = matched_info['student_id']
        attendance_record = mongo.mark_attendance(name, student_id, distance)
        mongo.close()
        if attendance_record is None:
            return {"success": False, "message": "Không thể lưu báo danh!"}

        return {
            "success": True,
            "message": f"Báo danh thành công cho {name}",
            "attendee": attendance_record,
        }

    mongo.close()
    return {"success": False, "message": "Không tìm thấy khuôn mặt trong hệ thống!"}


def run_attendance_scan_from_frame(frame_rgb):
    mongo = MongoHandler()
    if not mongo.is_connected():
        return {"success": False, "message": "Không thể kết nối MongoDB!"}

    encodings, info = mongo.get_all_faces()
    if len(encodings) == 0:
        mongo.close()
        return {
            "success": False,
            "message": "Không có khuôn mặt nào được đăng ký trong hệ thống!",
        }

    face_handler = FaceHandler()
    face_locations = face_handler.get_preview_face_locations(frame_rgb)

    if len(face_locations) == 0:
        mongo.close()
        return {"success": False, "message": "Không thấy khuôn mặt trong khung hình!"}

    if len(face_locations) > 1:
        mongo.close()
        return {"success": False, "message": "Chỉ để một khuôn mặt trong khung hình!"}

    face_handler.last_face_locations = face_locations
    encoding = face_handler.get_face_encoding(frame_rgb)
    if encoding is None:
        mongo.close()
        return {"success": False, "message": "Không thể tạo mã hóa mặt!"}

    match_index, distance = face_handler.compare_faces(encoding, encodings)
    if match_index is not None and distance < FACE_RECOGNITION_TOLERANCE:
        matched_info = info[match_index]
        attendance_record = mongo.mark_attendance(
            matched_info["name"],
            matched_info["student_id"],
            distance,
        )
        mongo.close()
        if attendance_record is None:
            return {"success": False, "message": "Không thể lưu báo danh!"}

        return {
            "success": True,
            "message": f"Báo danh thành công cho {attendance_record['name']}",
            "attendee": attendance_record,
        }

    mongo.close()
    return {"success": False, "message": "Khuôn mặt không đúng hoặc chưa đăng ký!"}


def main():
    parser = argparse.ArgumentParser(
        description='Face Recognition System',
        formatter_class=argparse.RawTextHelpFormatter
    )
    
    
    parser.add_argument(
        '--register',
        nargs=2,
        metavar=('TEN', 'SO_BAO_DANH'),
        help='Đăng ký khuôn mặt: python3 main.py --register [tên] [số báo danh]'
    )
    
    
    parser.add_argument(
        '-test', '--test',
        action='store_true',
        help='Kiểm tra nhận dạng mặt: python3 main.py -test'
    )
    
    args = parser.parse_args()
    
    try:
        if args.register:
            name, student_id = args.register
            success = register_face(name, student_id)
            sys.exit(0 if success else 1)
        
        elif args.test:
            success = test_face()
            sys.exit(0 if success else 1)
        
        else:
            parser.print_help()
            sys.exit(1)
    
    except KeyboardInterrupt:
        print("\n\nBị hủy bởi người dùng")
        sys.exit(1)
    except Exception as e:
        print(f"\nLỗi: {e}")
        sys.exit(1)
