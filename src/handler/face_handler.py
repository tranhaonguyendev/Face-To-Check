import os
from pathlib import Path
import site
import time


def _ensure_opencv_qt_fonts():
    
    font_candidates = (
        os.path.expanduser("~/.local/share/fonts"),
        "/usr/share/fonts/redhat-vf",
    )
    chosen_font_dir = next((path for path in font_candidates if os.path.isdir(path)), None)
    if chosen_font_dir is None:
        return

    qt_dirs = []
    user_site = site.getusersitepackages()
    if user_site:
        qt_dirs.append(Path(user_site) / "cv2" / "qt")

    for site_dir in site.getsitepackages():
        qt_dirs.append(Path(site_dir) / "cv2" / "qt")

    for qt_dir in qt_dirs:
        if not qt_dir.is_dir():
            continue

        fonts_dir = qt_dir / "fonts"
        if fonts_dir.exists():
            break

        try:
            fonts_dir.symlink_to(chosen_font_dir)
        except FileExistsError:
            break
        except OSError:
            try:
                fonts_dir.mkdir(parents=True, exist_ok=True)
                for font_name in os.listdir(chosen_font_dir):
                    source = Path(chosen_font_dir) / font_name
                    target = fonts_dir / font_name
                    if source.is_file() and not target.exists():
                        target.symlink_to(source)
            except OSError:
                pass
        break


_ensure_opencv_qt_fonts()

if os.environ.get("WAYLAND_DISPLAY") and not os.environ.get("QT_QPA_PLATFORM"):
    os.environ["QT_QPA_PLATFORM"] = "xcb"

if not os.environ.get("QT_QPA_FONTDIR"):
    for font_dir in (
        os.path.expanduser("~/.local/share/fonts"),
        "/usr/share/fonts/redhat-vf",
    ):
        if os.path.isdir(font_dir):
            os.environ["QT_QPA_FONTDIR"] = font_dir
            break

import cv2

from src.libs.dlib_face import get_face_locations, get_face_encodings, distance_compare_faces
from src.libs.json_config import load_config


CONFIG = load_config()
FACE_CAPTURE_MIN_SIZE = CONFIG["FACE_CAPTURE_MIN_SIZE"]
FACE_CAPTURE_STABLE_FRAMES = CONFIG["FACE_CAPTURE_STABLE_FRAMES"]
WEBCAM_DEVICE_ID = CONFIG["WEBCAM_DEVICE_ID"]
WINDOW_TITLE_REGISTER = CONFIG["WINDOW_TITLE_REGISTER"]


class FaceHandler:
    def __init__(self):
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )
        self.known_face_encodings = []
        self.known_face_names = []
        self.last_face_locations = []

    def _close_windows(self):
        
        try:
            cv2.destroyAllWindows()
        except cv2.error:
            pass

    def _detect_faces_for_preview(self, rgb_frame):
        
        if self.face_cascade.empty():
            return []

        preview_scale = 0.5
        small_frame = cv2.resize(rgb_frame, (0, 0), fx=preview_scale, fy=preview_scale)
        gray_frame = cv2.cvtColor(small_frame, cv2.COLOR_RGB2GRAY)
        faces = self.face_cascade.detectMultiScale(
            gray_frame,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(
                max(FACE_CAPTURE_MIN_SIZE // 2, 30),
                max(FACE_CAPTURE_MIN_SIZE // 2, 30),
            ),
        )

        return [
            (
                int(y / preview_scale),
                int((x + width) / preview_scale),
                int((y + height) / preview_scale),
                int(x / preview_scale),
            )
            for x, y, width, height in faces
        ]

    def _normalize_face_locations(self, face_locations, image_shape, padding_ratio=0.2):
        
        height, width = image_shape[:2]
        normalized = []

        for top, right, bottom, left in face_locations:
            face_height = max(bottom - top, 1)
            face_width = max(right - left, 1)
            pad_y = int(face_height * padding_ratio)
            pad_x = int(face_width * padding_ratio)

            normalized.append(
                (
                    max(top - pad_y, 0),
                    min(right + pad_x, width),
                    min(bottom + pad_y, height),
                    max(left - pad_x, 0),
                )
            )

        normalized.sort(key=lambda box: (box[2] - box[0]) * (box[1] - box[3]), reverse=True)
        return normalized

    def get_preview_face_locations(self, rgb_frame):
        return self._normalize_face_locations(
            self._detect_faces_for_preview(rgb_frame),
            rgb_frame.shape,
        )
        
    def capture_face(self, timeout=None, window_title=None):
        
        window_title = window_title or WINDOW_TITLE_REGISTER

        cap = cv2.VideoCapture(WEBCAM_DEVICE_ID)
        if not cap.isOpened():
            print("Cannot open webcam")
            return None

        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_FPS, 30)
        try:
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        except Exception:
            pass

        deadline = time.monotonic() + timeout if timeout is not None else None
        stable_frames = 0
        face_image = None
        prompt_shown = False
        display_enabled = bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))
        print("Camera đang quét liên tục. Nhấn ESC để hủy.")
        
        while True:
            if deadline is not None and time.monotonic() >= deadline:
                break

            ret, frame = cap.read()
            if not ret:
                break
                
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            face_locations = self._detect_faces_for_preview(rgb_frame)
            face_detected = len(face_locations) > 0
            
            
            for top, right, bottom, left in face_locations:
                cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)

            if len(face_locations) > 1:
                print("Phát hiện nhiều khuôn mặt. Đóng camera để tránh đăng ký sai.")
                cap.release()
                self._close_windows()
                self.last_face_locations = []
                return None
            
            if face_detected:
                face_image = rgb_frame
                self.last_face_locations = self._normalize_face_locations(
                    face_locations,
                    rgb_frame.shape,
                )
                stable_frames += 1
                if not prompt_shown:
                    print("Mặt đã được nhận dạng! Giữ yên trong giây lát để hệ thống tự chụp")
                    prompt_shown = True
            else:
                stable_frames = 0
                self.last_face_locations = []
            
            key = -1
            if display_enabled:
                try:
                    cv2.imshow(window_title, frame)
                    key = cv2.waitKey(1) & 0xFF
                except cv2.error:
                    display_enabled = False
            
            if key == 27:  
                break
            elif face_detected and stable_frames >= FACE_CAPTURE_STABLE_FRAMES:
                print("Đã tự động chụp khuôn mặt")
                cap.release()
                self._close_windows()
                return face_image
        
        cap.release()
        self._close_windows()
        return None
    
    def get_face_encoding(self, face_image):
        
        try:
            encodings = []

            if self.last_face_locations:
                encodings = get_face_encodings(face_image, self.last_face_locations)

            if len(encodings) == 0:
                preview_locations = self._normalize_face_locations(
                    self._detect_faces_for_preview(face_image),
                    face_image.shape,
                )
                if preview_locations:
                    self.last_face_locations = preview_locations
                    encodings = get_face_encodings(face_image, preview_locations)

            if len(encodings) == 0:
                encodings = get_face_encodings(face_image)

            if len(encodings) > 0:
                return encodings[0]
            return None
        except Exception:
            return None
    
    def compare_faces(self, face_encoding, known_encodings, tolerance=0.6):
        
        try:
            match_index, distance = distance_compare_faces(face_encoding, known_encodings, tolerance=tolerance)
            return match_index, distance
        except:
            return None, float('inf')
    
    def detect_faces_in_image(self, image_path):
        
        try:
            image = cv2.imread(image_path)
            if image is None:
                return False
            rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            face_locations = self._detect_faces_for_preview(rgb_image)
            return len(face_locations) > 0
        except Exception:
            return False
