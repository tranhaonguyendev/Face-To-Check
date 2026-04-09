from pymongo import MongoClient
import numpy as np
from datetime import datetime

from src.libs.json_config import load_config


CONFIG = load_config()
MONGODB_COLLECTION = CONFIG["MONGODB_COLLECTION"]
MONGODB_CONNECTION_STRING = CONFIG["MONGODB_CONNECTION_STRING"]
MONGODB_DATABASE = CONFIG["MONGODB_DATABASE"]
ATTENDANCE_COLLECTION = CONFIG["ATTENDANCE_COLLECTION"]


class MongoHandler:
    def __init__(self, connection_string=None):
        self.connection_string = connection_string or MONGODB_CONNECTION_STRING
        self.client = None
        self.db = None
        self.collection = None
        self.attendance_collection = None
        self.connected = False
        self.connect()
    
    def connect(self):
        
        self.connected = False
        try:
            self.client = MongoClient(self.connection_string, serverSelectionTimeoutMS=5000)
            
            self.client.admin.command('ping')
            self.db = self.client[MONGODB_DATABASE]
            self.collection = self.db[MONGODB_COLLECTION]
            self.attendance_collection = self.db[ATTENDANCE_COLLECTION]
            self.connected = True
            print("Kết nối MongoDB thành công")
            return True
        except Exception as e:
            self.client = None
            self.db = None
            self.collection = None
            self.attendance_collection = None
            print(f"Lỗi kết nối MongoDB: {e}")
            return False

    def is_connected(self):
        
        return self.connected and self.collection is not None

    def _require_connection(self):
        
        if self.is_connected():
            return True

        print("MongoDB chưa sẵn sàng. Kiểm tra lại cấu hình kết nối.")
        return False
    
    def close(self):
        
        if self.client:
            self.client.close()

    def get_registered_count(self):
        if not self._require_connection():
            return 0

        try:
            return self.collection.count_documents({})
        except Exception as e:
            print(f"Lỗi đếm danh sách đã đăng ký: {e}")
            return 0
    
    def save_face(self, name, student_id, face_encoding):
        
        if not self._require_connection():
            return None

        try:
            
            encoding_list = face_encoding.tolist()
            
            doc = {
                'name': name,
                'student_id': student_id,
                'encoding': encoding_list,
                'created_at': datetime.utcnow()
            }
            
            result = self.collection.insert_one(doc)
            print(f"Lưu khuôn mặt thành công: {name} [{student_id}]")
            return result.inserted_id
        except Exception as e:
            print(f"Lỗi lưu khuôn mặt: {e}")
            return None
    
    def get_all_faces(self):
        
        if not self._require_connection():
            return [], []

        try:
            faces = list(self.collection.find())
            encodings = []
            info = []
            
            for face in faces:
                
                encoding = np.array(face['encoding'])
                encodings.append(encoding)
                info.append({
                    'name': face['name'],
                    'student_id': face['student_id'],
                    '_id': face['_id']
                })
            
            return encodings, info
        except Exception as e:
            print(f"Lỗi lấy dữ liệu khuôn mặt: {e}")
            return [], []

    def mark_attendance(self, name, student_id, distance=None):
        if not self._require_connection():
            return None

        try:
            now = datetime.now()
            attendance_date = now.strftime("%Y-%m-%d")
            payload = {
                "name": name,
                "student_id": student_id,
                "attendance_date": attendance_date,
                "checked_in_at": now,
            }
            if distance is not None:
                payload["distance"] = float(distance)

            self.attendance_collection.update_one(
                {"student_id": student_id, "attendance_date": attendance_date},
                {"$set": payload},
                upsert=True,
            )
            return payload
        except Exception as e:
            print(f"Lỗi lưu báo danh: {e}")
            return None

    def get_attendance_list(self, limit=50):
        if not self._require_connection():
            return []

        try:
            records = list(
                self.attendance_collection.find({}, {"_id": 0})
                .sort("checked_in_at", -1)
                .limit(limit)
            )
            return records
        except Exception as e:
            print(f"Lỗi lấy danh sách báo danh: {e}")
            return []

    def get_attendance_count_today(self):
        if not self._require_connection():
            return 0

        try:
            attendance_date = datetime.now().strftime("%Y-%m-%d")
            return self.attendance_collection.count_documents(
                {"attendance_date": attendance_date}
            )
        except Exception as e:
            print(f"Lỗi đếm danh sách báo danh: {e}")
            return 0
    
    def get_face_by_id(self, face_id):
        
        if not self._require_connection():
            return None

        try:
            from bson.objectid import ObjectId
            face = self.collection.find_one({'_id': ObjectId(face_id)})
            return face
        except Exception as e:
            print(f"Lỗi lấy thông tin khuôn mặt: {e}")
            return None
    
    def check_duplicate_registrant(self, student_id):
        
        if not self._require_connection():
            return False

        try:
            face = self.collection.find_one({'student_id': student_id})
            return face is not None
        except Exception:
            return False
