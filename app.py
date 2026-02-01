import cv2
import numpy as np
import tensorflow as tf
from flask import Flask, jsonify, request
from flask_cors import CORS
import mediapipe as mp
import base64
import time

from mediapipe.tasks import python
from mediapipe.tasks.python import vision

app = Flask(__name__)
CORS(app)

MODEL_PATH = "echo_sign_model.h5"
TASK_PATH = "hand_landmarker.task"

ACTIONS = [
    "Alright",
    "GoodAfternoon",
    "Good Morning",
    "Hello",
    "How are you"
]

SEQUENCE_LENGTH = 30
FEATURES = 63          
THRESHOLD = 0.4       
FRAME_INTERVAL = 0.08 

# ---------------- STATE ----------------
sequence = []
last_frame_time = 0

# ---------------- LOAD MODEL ----------------
print("⏳ Loading GRU model...")
model = tf.keras.models.load_model(MODEL_PATH)
model.predict(np.zeros((1, SEQUENCE_LENGTH, FEATURES)), verbose=0)
print("✅ GRU model loaded")

# ---------------- MEDIAPIPE ----------------
print("⏳ Loading MediaPipe HandLandmarker...")
base_options = python.BaseOptions(model_asset_path=TASK_PATH)
options = vision.HandLandmarkerOptions(
    base_options=base_options,
    num_hands=1
)
detector = vision.HandLandmarker.create_from_options(options)
print("✅ MediaPipe HandLandmarker loaded")

# ---------------- HELPERS ----------------
def base64_to_image(data):
    encoded = data.split(",")[1]
    img = base64.b64decode(encoded)
    np_img = np.frombuffer(img, np.uint8)
    image = cv2.imdecode(np_img, cv2.IMREAD_COLOR)
    return image

# ---------------- ROUTES ----------------
@app.route("/", methods=["GET"])
def home():
    return "EchoSign Backend Running (Single Hand)"

@app.route("/process_frame", methods=["POST"])
def process_frame():
    global sequence, last_frame_time

    print("📥 Frame received")

    # FPS throttle
    now = time.time()
    if now - last_frame_time < FRAME_INTERVAL:
        print("⏱️ Frame skipped")
        return jsonify({"label": "None", "confidence": 0.0})
    last_frame_time = now

    data = request.json
    if not data or "image" not in data:
        print("❌ No image in request")
        return jsonify({"label": "None", "confidence": 0.0})

    # Decode image
    try:
        image = base64_to_image(data["image"])
    except Exception as e:
        print("❌ Image decode error:", e)
        return jsonify({"label": "None", "confidence": 0.0})

    image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

    mp_image = mp.Image(
        image_format=mp.ImageFormat.SRGB,
        data=image_rgb
    )

    # MediaPipe detection
    result = detector.detect(mp_image)

    if not result.hand_landmarks:
        print("✋ No hand detected — clearing sequence")
        sequence.clear()
        return jsonify({"label": "None", "confidence": 0.0})

    print("✋ Hand detected")

    # Extract landmarks
    hand = result.hand_landmarks[0]
    wrist = hand[0]

    frame_data = []
    for lm in hand:
        frame_data.extend([
            lm.x - wrist.x,
            lm.y - wrist.y,
            lm.z - wrist.z
        ])

    if len(frame_data) != FEATURES:
        print("⚠️ Feature size mismatch:", len(frame_data))
        return jsonify({"label": "None", "confidence": 0.0})

    # Sequence update
    sequence.append(frame_data)
    sequence = sequence[-SEQUENCE_LENGTH:]
    print(f"🧠 Sequence length: {len(sequence)}")

    if len(sequence) < SEQUENCE_LENGTH:
        return jsonify({"label": "None", "confidence": 0.0})

    # Prediction
    input_data = np.expand_dims(sequence, axis=0)
    res = model.predict(input_data, verbose=0)[0]

    idx = int(np.argmax(res))
    confidence = float(res[idx])

    print(f"🎯 Prediction: {ACTIONS[idx]} ({confidence:.2f})")

    if confidence >= THRESHOLD:
        return jsonify({
            "label": ACTIONS[idx],
            "confidence": round(confidence * 100, 2)
        })

    return jsonify({"label": "None", "confidence": 0.0})

# ---------------- START ----------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
