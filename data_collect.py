import cv2
import mediapipe as mp
import os
import csv
import numpy as np
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

# --- CONFIGURATION ---
ROOT_DIR = "INCLUDE/Greetings"
OUTPUT_CSV = "sign_dataset.csv"
FIXED_FRAME_COUNT = 30  # We will sample exactly 30 frames per video
# ---------------------


base_options = python.BaseOptions(model_asset_path='hand_landmarker.task')
options = vision.HandLandmarkerOptions(base_options=base_options, num_hands=1)
detector = vision.HandLandmarker.create_from_options(options)

def get_landmarks(frame):
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    result = detector.detect(mp_image)
    if result.hand_landmarks:
        landmarks = result.hand_landmarks[0]
        wrist = landmarks[0]
        # Normalize relative to wrist
        return [val for lm in landmarks for val in [lm.x - wrist.x, lm.y - wrist.y, lm.z - wrist.z]]
    return None

# Prepare CSV
header = ['word', 'video_id', 'frame_id'] + [f'coord_{i}' for i in range(63)]
with open(OUTPUT_CSV, 'w', newline='') as f:
    csv.writer(f).writerow(header)

# Iterate through each word folder (Hello, Good Morning, etc.)
for word_label in os.listdir(ROOT_DIR):
    word_path = os.path.join(ROOT_DIR, word_label)
    if not os.path.isdir(word_path): continue
    
    print(f"Processing Word: {word_label}")
    
    for vid_id, video_file in enumerate(os.listdir(word_path)):
        if not video_file.lower().endswith(('.mov', '.mp4')): continue
        
        video_full_path = os.path.join(word_path, video_file)
        cap = cv2.VideoCapture(video_full_path)
        
        # Calculate sampling rate to get exactly 30 frames
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        skip_rate = max(1, total_frames // FIXED_FRAME_COUNT)
        
        frames_extracted = 0
        current_frame = 0
        
        while frames_extracted < FIXED_FRAME_COUNT:
            ret, frame = cap.read()
            if not ret: break
            
            # Only process every Nth frame to span the whole video duration
            if current_frame % skip_rate == 0 and frames_extracted < FIXED_FRAME_COUNT:
                coords = get_landmarks(frame)
                
                # If hand is missing, we use zeros to maintain sequence length
                if coords is None:
                    coords = [0] * 63
                
                with open(OUTPUT_CSV, 'a', newline='') as f:
                    csv.writer(f).writerow([word_label, vid_id, frames_extracted] + coords)
                
                frames_extracted += 1
            
            current_frame += 1
        cap.release()

print("Extraction Complete! Your CSV is ready for the GRU model.")