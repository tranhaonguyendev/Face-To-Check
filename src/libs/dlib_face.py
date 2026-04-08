"""
Face recognition using dlib directly (bypasses face_recognition warnings)
"""
import numpy as np
from pathlib import Path
import os
import site
import sys
import dlib


def _resolve_models_path():
    
    candidates = []
    env_path = Path(
        os.environ.get("FACE_RECOGNITION_MODELS_PATH", "")
    ) if os.environ.get("FACE_RECOGNITION_MODELS_PATH") else None
    if env_path is not None:
        candidates.append(env_path)

    user_site = site.getusersitepackages()
    if user_site:
        candidates.append(Path(user_site) / "face_recognition_models" / "models")

    for site_dir in site.getsitepackages():
        candidates.append(Path(site_dir) / "face_recognition_models" / "models")

    candidates.append(
        Path.home()
        / ".local"
        / "lib"
        / f"python{sys.version_info.major}.{sys.version_info.minor}"
        / "site-packages"
        / "face_recognition_models"
        / "models"
    )

    for candidate in candidates:
        if candidate.exists():
            return candidate

    return candidates[0] if candidates else Path("face_recognition_models/models")



MODELS_PATH = _resolve_models_path()


try:
    detector = dlib.cnn_face_detection_model_v1(str(MODELS_PATH / 'mmod_human_face_detector.dat'))
    shape_predictor = dlib.shape_predictor(str(MODELS_PATH / 'shape_predictor_68_face_landmarks.dat'))
    face_encoder = dlib.face_recognition_model_v1(str(MODELS_PATH / 'dlib_face_recognition_resnet_model_v1.dat'))
except Exception as e:
    print(f"Error loading models: {e}")
    detector = None
    shape_predictor = None
    face_encoder = None


def get_face_locations(image):
    
    if detector is None:
        return []

    
    detections = detector(image, 1)
    
    locations = []
    for detection in detections:
        rect = detection.rect
        top = rect.top()
        right = rect.right()
        bottom = rect.bottom()
        left = rect.left()
        locations.append((top, right, bottom, left))
    
    return locations


def get_face_encodings(image, face_locations=None):
    
    if face_encoder is None or shape_predictor is None:
        return []

    
    if face_locations is None:
        face_locations = get_face_locations(image)
    
    encodings = []
    for top, right, bottom, left in face_locations:
        
        rect = dlib.rectangle(left, top, right, bottom)
        
        
        landmarks = shape_predictor(image, rect)
        
        
        encoding = np.array(face_encoder.compute_face_descriptor(image, landmarks, 1))
        encodings.append(encoding)
    
    return encodings


def distance_compare_faces(face_encoding, known_encodings, tolerance=0.6):
    
    if not known_encodings or face_encoding is None:
        return None, float('inf')
    
    known_encodings = np.array(known_encodings)
    distances = np.linalg.norm(known_encodings - face_encoding, axis=1)
    
    best_match_index = np.argmin(distances)
    best_distance = distances[best_match_index]
    
    if best_distance <= tolerance:
        return best_match_index, best_distance
    
    return None, best_distance
