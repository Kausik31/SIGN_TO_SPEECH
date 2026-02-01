import cv2
import numpy as np
import tensorflow as tf
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

# --- SETTINGS ---
MODEL_PATH = 'echo_sign_model.h5'
TASK_PATH = 'hand_landmarker.task'
# Replace these with your actual 5 word labels in the EXACT order they appeared in your CSV
ACTIONS = ['Alright', 'GoodAfternoon' , 'Good Morning', 'Hello', 'How are you'] 
THRESHOLD = 0.7  # Only show result if confidence is > 70%
# ----------------

# 1. Load the GRU Model
model = tf.keras.models.load_model(MODEL_PATH)

# 2. Setup MediaPipe
base_options = python.BaseOptions(model_asset_path=TASK_PATH)
options = vision.HandLandmarkerOptions(base_options=base_options, num_hands=1)
detector = vision.HandLandmarker.create_from_options(options)

# 3. Initialize Buffer
sequence = []
cap = cv2.VideoCapture(0)

print("Starting Webcam... Press 'q' to exit.")

while cap.isOpened():
    ret, frame = cap.read()
    if not ret: break
    frame = cv2.flip(frame, 1) # Mirror view
    
    # Process Landmarks
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    result = detector.detect(mp_image)
    
    if result.hand_landmarks:
        landmarks = result.hand_landmarks[0]
        wrist = landmarks[0]
        
        # Normalize (Exactly as we did in training)
        current_frame_coords = []
        for lm in landmarks:
            current_frame_coords.extend([lm.x - wrist.x, lm.y - wrist.y, lm.z - wrist.z])
        
        sequence.append(current_frame_coords)
        sequence = sequence[-30:] # Keep only last 30 frames
        
        # Prediction
        if len(sequence) == 30:
            res = model.predict(np.expand_dims(sequence, axis=0), verbose=0)[0]
            action_idx = np.argmax(res)
            confidence = res[action_idx]
            
            if confidence > THRESHOLD:
                label = f"{ACTIONS[action_idx]} ({round(confidence*100)}%)"
                cv2.putText(frame, label, (10, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
    else:
        # If no hand is detected, we slowly clear the buffer or add "null" frames
        if len(sequence) > 0:
            sequence.pop(0)

    cv2.imshow('EchoSign Real-Time Test', frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()