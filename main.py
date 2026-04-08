import sys
import argparse

from env.config import WINDOW_TITLE_TEST
from src.handler.face_handler import FaceHandler
from src.handler.mongo_handler import MongoHandler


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
    
    
    mongo = MongoHandler()
    if not mongo.is_connected():
        return False
    
    
    encodings, info = mongo.get_all_faces()
    
    if len(encodings) == 0:
        print("Không có khuôn mặt nào được đăng ký trong hệ thống!")
        mongo.close()
        return False
    
    print(f"Đã tải {len(encodings)} khuôn mặt từ cơ sở dữ liệu\n")
    print("Hãy nhìn vào camera...")
    
    
    face_handler = FaceHandler()
    face_image = face_handler.capture_face(window_title=WINDOW_TITLE_TEST)
    
    if face_image is None:
        print("Không thể nhận dạng mặt!")
        mongo.close()
        return False
    
    
    encoding = face_handler.get_face_encoding(face_image)
    if encoding is None:
        print("Không thể tạo mã hóa mặt!")
        mongo.close()
        return False
    
    
    match_index, distance = face_handler.compare_faces(encoding, encodings)
    
    if match_index is not None and distance < 0.6:
        matched_info = info[match_index]
        name = matched_info['name']
        student_id = matched_info['student_id']
        print(f"báo danh thành công cho {name} với số báo danh {student_id}")
        mongo.close()
        return True
    else:
        print("Không tìm thấy khuôn mặt trong hệ thống!")
        mongo.close()
        return False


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


if __name__ == '__main__':
    main()
