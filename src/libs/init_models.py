#!/usr/bin/env python3
"""
Initialize face recognition models - run this first
"""
import os
import sys
from pathlib import Path

def setup_models():
    
    
    models_dir = Path.home() / '.local/lib/python3.14/site-packages/face_recognition_models/models'
    
    if not models_dir.exists():
        print(f"Models directory not found: {models_dir}")
        print("Please install face_recognition_models first:")
        print("  pip3 install setuptools --break-system-packages")
        return False
    
    
    os.environ['FACE_RECOGNITION_MODELS_PATH'] = str(models_dir)
    
    
    model_files = list(models_dir.glob('*.dat'))
    print(f"Models found at: {models_dir}")
    print(f"  Models: {len(model_files)} files")
    for f in model_files:
        print(f"    - {f.name}")
    
    
    try:
        import face_recognition.api
        
        
        face_recognition.api.FACE_DETECTOR_MODEL_PATH = str(models_dir / 'mmod_human_face_detector.dat')
        face_recognition.api.FACE_ENCODER_MODEL_PATH = str(models_dir / 'dlib_face_recognition_resnet_model_v1.dat')
        face_recognition.api.SHAPE_PREDICTOR_MODEL_PATH = str(models_dir / 'shape_predictor_68_face_landmarks.dat')
        
        print("Models initialized successfully!")
        return True
    except Exception as e:
        print(f"Error initializing models: {e}")
        return False

if __name__ == '__main__':
    success = setup_models()
    sys.exit(0 if success else 1)
