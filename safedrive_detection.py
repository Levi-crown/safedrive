import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ESP_IP = "http://192.168.1.100"  # example: set to your ESP8266 static IP
EAR_THRESHOLD = 0.25
FPS = 60
CAMERA_INDEX = 0  # 0 = built-in webcam; try 1 or 2 for a phone used as a webcam

HERE = Path(__file__).resolve().parent
VENV = HERE / ".venv"
MODEL_PATH = HERE / "face_landmarker.task"
MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/face_landmarker/"
             "face_landmarker/float16/1/face_landmarker.task")


def bootstrap():
    """First run: create .venv, install requirements, download the face model."""
    if Path(sys.prefix).resolve() != VENV.resolve():
        venv_python = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        if not venv_python.exists():
            print("Creating virtual environment in .venv ...")
            subprocess.check_call([sys.executable, "-m", "venv", str(VENV)])
        sys.exit(subprocess.call([str(venv_python), __file__, *sys.argv[1:]]))

    try:
        import cv2, mediapipe, numpy, requests  # noqa: F401
    except ImportError:
        print("Installing missing packages (first run only) ...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r",
                               str(HERE / "requirements.txt")])

    if not MODEL_PATH.exists():
        print("Downloading face landmark model ...")
        urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)


bootstrap()

import cv2
import mediapipe as mp
import numpy as np
import requests
from mediapipe.tasks.python import BaseOptions, vision

face_landmarker = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
    base_options=BaseOptions(model_asset_path=str(MODEL_PATH)),
    running_mode=vision.RunningMode.VIDEO,
    num_faces=1,
    min_face_detection_confidence=0.7,
    min_tracking_confidence=0.7,
))

LEFT_EYE_CORE = [33, 160, 158, 133, 153, 144]
RIGHT_EYE_CORE = [362, 385, 387, 263, 373, 380]

closed_frames = 0
alert_active = False
ear_buffer = []

def send_alert_to_esp(state):
    """Send alert command to ESP8266"""
    try:
        url = f"{ESP_IP}/api/alert?state={state}"
        response = requests.get(url, timeout=1)
        response.close()
        print(f"Sent {state.upper()} → ESP8266 [{response.status_code}]")
        return True
    except Exception as e:
        print(f" ESP8266 not reachable: {e}")
        return False


def calculate_ear(eye_points, landmarks):
    """Compute Eye Aspect Ratio (EAR)"""
    try:
        p1, p2, p3, p4, p5, p6 = [landmarks[i] for i in eye_points]
        v1 = np.sqrt((p2.x - p6.x)**2 + (p2.y - p6.y)**2)
        v2 = np.sqrt((p3.x - p5.x)**2 + (p3.y - p5.y)**2)
        h = np.sqrt((p1.x - p4.x)**2 + (p1.y - p4.y)**2)
        if h == 0:
            return 0.0
        return (v1 + v2) / (2.0 * h)
    except:
        return 0.0


def get_eye_state(landmarks):
    """Return True if eyes open (robust to one-eye occlusion)"""
    left_ear = calculate_ear(LEFT_EYE_CORE, landmarks)
    right_ear = calculate_ear(RIGHT_EYE_CORE, landmarks)


    if left_ear < 0.1 and right_ear > 0.15:
        avg = right_ear
    elif right_ear < 0.1 and left_ear > 0.15:
        avg = left_ear
    else:
        avg = (left_ear + right_ear) / 2.0


    if 0 < avg < 1:
        ear_buffer.append(avg)
    if len(ear_buffer) > 3:
        ear_buffer.pop(0)
    smoothed = np.mean(ear_buffer) if ear_buffer else avg

    print(f"EAR(L,R,avg): {left_ear:.3f}, {right_ear:.3f}, {smoothed:.3f}  |  {'OPEN' if smoothed > EAR_THRESHOLD else 'CLOSED'}")
    return smoothed > EAR_THRESHOLD, smoothed


def draw_eye_contours(frame, landmarks, eye_indices, color):
    """Draw small points and outline for the eyes"""
    h, w = frame.shape[:2]
    pts = []
    for idx in eye_indices:
        x, y = int(landmarks[idx].x * w), int(landmarks[idx].y * h)
        pts.append((x, y))
        cv2.circle(frame, (x, y), 1, color, -1)
    if len(pts) > 2:
        cv2.polylines(frame, [np.array(pts, np.int32)], True, color, 1)


def main():
    global closed_frames, alert_active

    cap = cv2.VideoCapture(CAMERA_INDEX)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    send_alert_to_esp("normal")
    print("\n SafeDrive started — press 'q' to quit.\n")
    start = time.monotonic()

    while True:
        ret, frame = cap.read()
        if not ret:
            print(" Cannot access camera")
            break

        frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        timestamp_ms = int((time.monotonic() - start) * 1000)
        results = face_landmarker.detect_for_video(image, timestamp_ms)

        if results.face_landmarks:
            for landmarks in results.face_landmarks:
                eyes_open, ear = get_eye_state(landmarks)
                draw_eye_contours(frame, landmarks, LEFT_EYE_CORE, (0, 255, 0))
                draw_eye_contours(frame, landmarks, RIGHT_EYE_CORE, (255, 0, 0))

                
                if not eyes_open:
                    closed_frames += 1
                    if closed_frames >= FPS * 2:  
                        if not alert_active:
                            send_alert_to_esp("drowsy")
                            alert_active = True
                        cv2.putText(frame, "DROWSY ALERT!", (30, 100),
                                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 3)
                    elif closed_frames >= FPS:
                        cv2.putText(frame, "Eyes Closed...", (30, 100),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 165, 255), 2)
                else:
                    if alert_active:
                        send_alert_to_esp("normal")
                        alert_active = False
                    closed_frames = 0

                
                status = "DROWSY" if alert_active else "OPEN" if eyes_open else "CLOSED"
                color = (0, 0, 255) if alert_active else (0, 255, 0) if eyes_open else (0, 165, 255)

                cv2.putText(frame, f"Status: {status}", (30, 40),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
                cv2.putText(frame, f"EAR: {ear:.3f}", (30, 70),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        else:
            cv2.putText(frame, "No Face Detected", (30, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
            if alert_active:
                send_alert_to_esp("normal")
                alert_active = False
            closed_frames = 0

        cv2.imshow("SafeDrive Drowsiness Detection", frame)

    
        if cv2.waitKey(1) & 0xFF == ord('q'):
            send_alert_to_esp("normal")
            break

    cap.release()
    cv2.destroyAllWindows()
    print(" System stopped")

if __name__ == "__main__":
    main()
