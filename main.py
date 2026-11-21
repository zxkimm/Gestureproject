import cv2
import time
import serial
import mediapipe as mp
import time
import math
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision
from collections import deque

# --- Setup: build options, then create the landmarker ---
options = vision.HandLandmarkerOptions(
    # The model file you downloaded in Stage 1 (path is relative to where you run from)
    base_options=mp_python.BaseOptions(model_asset_path="models/hand_landmarker.task"),
    # VIDEO = webcam frames with increasing timestamps, so it can track between frames
    running_mode=vision.RunningMode.VIDEO,
    num_hands=2,
    min_hand_detection_confidence=0.4,
    min_hand_presence_confidence=0.4,
    min_tracking_confidence=0.4
)
landmarker = vision.HandLandmarker.create_from_options(options)

cap = cv2.VideoCapture(1, cv2.CAP_MSMF) 
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
start = time.monotonic()  # monotonic never jumps backwards, unlike the system clock
hand_connections = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (0, 9), (9, 10), (10, 11), (11, 12),
    (0, 13), (13, 14), (14, 15), (15, 16),
    (0, 17), (17, 18), (18, 19), (19, 20)   
]
Extend_Ratio = 1.05
def dist(p1, p2):
    return math.hypot(p2.x - p1.x, p2.y - p1.y)
def is_finger_extended(hand, tip, pip):
    wrist = hand[0]
    return dist(hand[tip],wrist)> dist(hand[pip],wrist) * Extend_Ratio
def is_thumb_extended(hand):
    return dist(hand[4],hand[17])> dist(hand[3],hand[17]) * 1.
def count_extended_fingers(hand):
    return [
        is_thumb_extended(hand),
        is_finger_extended(hand, 8, 6),
        is_finger_extended(hand, 12, 10),
        is_finger_extended(hand, 16, 14),
        is_finger_extended(hand, 20, 18)
    ]
Gestures = {
    "Fist": (None, 0, 0, 0, 0),
    "One": (None, 1, 0, 0, 0),
    "Two": (None, 1, 1, 0, 0),
    "Three": (None, 1, 1, 1, 0),
    "Four": (None, 1, 1, 1, 1),
    "Five": (1, 1, 1, 1, 1),
    "Rock": (None, 1, 0, 0, 1),
    "Middle Finger": (None, 0, 1, 0, 0),
}
def recognize(fingers):
    best_name ="Unknown"
    best_specificity = -1
    for name, pattern in Gestures.items():
        matches = all (want is None or bool(want) == state
                for want, state in zip(pattern, fingers))
        if matches:
            specificity = sum(1 for want in pattern if want is not None)
            if specificity > best_specificity:
                best_name = name
                best_specificity = specificity
    return best_name
   
history = deque(maxlen=15)#remember the last 15 frames of recognized gestures, to smooth out recognition
prev_time = time.monotonic()

#Authorisation part
AUTHORIZED = {"Five"}
HOLD_SECONDS = 1.0
COOLDOWN_SECONDS = 3.0
RESULT_SECONDS = 3.0

candidate = None
candidate_since = 0.0
cooldown_until = 0.0
status = "Waiting for gesture"
status_until = 0.0
armed = True
Port = "COM3"
Baud = 115200
esp = None

def open_esp():
    global esp
    try:
        esp = serial.Serial(Port, Baud, timeout=0.2)
        time.sleep(2) 
        esp.reset_input_buffer()
        print(f"Connected to ESP on {Port} at {Baud} baud.")
    except serial.SerialException as e:
         esp = None 
         print(f"Failed to connect to ESP: {e}")

def send_to_esp(cmd):
    global esp
    if esp is  None:
        return False
    try:
        esp.write((cmd+ "\n").encode())
        return True
    except serial.SerialException:
        esp = None
        print("Lost connection to ESP.")
        return False
open_esp()

while True:
    success, img = cap.read()
    if not success:           # camera failed: stop instead of crashing on a None image
        break
    img = cv2.flip(img, 1)      # mirror image, so it feels like a mirror

    imageRGB = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)   # OpenCV is BGR, MediaPipe wants RGB

    # --- Detect ---
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=imageRGB)
    timestamp_ms = int((time.monotonic() - start) * 1000)   # seconds -> milliseconds
    result = landmarker.detect_for_video(mp_image, timestamp_ms)
    h,w =img.shape[:2]
    for hand_landmarks in result.hand_landmarks:
        points = []
        for i in range(21):
            x = int(hand_landmarks[i].x * w)
            y = int(hand_landmarks[i].y * h)
            points.append((x, y))
            cv2.circle(img, (x, y), 5, (0, 255, 0), -1)
        for a, b in hand_connections:
            cv2.line(img, points[a], points[b], (0, 255, 0), 2)
   
    for hand_number, handedness in enumerate(result.handedness):
        fingers = count_extended_fingers(result.hand_landmarks[hand_number])
        labels = ["T", "I", "M", "R", "P"]
        text = " ".join(f"{l} = {int(f)}" for l, f in zip (labels, fingers))
        cv2.putText(img, text, (10, 130), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
        cv2.putText(img, f"Fingers: {sum(fingers)}", (10, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2) 

    if result.hand_landmarks:
        current = recognize(count_extended_fingers(result.hand_landmarks[0]))
        history.append(current)
    else:
        current = None
        history.clear()
    if current and len(history)>0:
        confidence = history.count(current) / len(history)
        cv2.putText(img, f"Gesture: {current} ({confidence:.0%})", (10, 80), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)        
    # --- Results: result.hand_landmarks is a list with one entry per detected hand ---

    t_now = time.monotonic()
    fps = 1 / max(t_now - prev_time , 1e-6)
    prev_time = t_now
    cv2.putText(img, f"FPS: {fps:.0f}", (10, 170), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)

    if not result.hand_landmarks:
        cv2.putText(img, "No hands detected", (10, 250), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 255), 2)


    now = time.monotonic()
    if current is None:
        candidate = None
        armed = True
    elif current == "Unknown":
        candidate = None
    else:
        if current != candidate:
            candidate = current
            candidate_since = now
        held = now - candidate_since
        if armed and now >= cooldown_until and held >= HOLD_SECONDS:
            status = "Access Granted" if candidate in AUTHORIZED else "Access Denied"
            send_to_esp("OK" if status == "Access Granted" else "Deny")
            status_until = now + RESULT_SECONDS
            cooldown_until = now + COOLDOWN_SECONDS
            armed = False
            candidate = None
    
    if now >= status_until:
        status = "Locked"
    colour = {"Locked": (0, 0, 255), "Access Granted": (0, 255, 0), "Access Denied": (0, 255, 255)}[status]
    cv2.putText(img, status, (10, 210), cv2.FONT_HERSHEY_SIMPLEX, 1.2, colour, 3)
    cv2.imshow("Image", img)
    if cv2.waitKey(1) & 0xFF == ord("q"):   # press Q in the video window to quit
        break

landmarker.close()
if esp is not None:
    esp.close()
cap.release()
cv2.destroyAllWindows()