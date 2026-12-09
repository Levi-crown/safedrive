<div align="center">

<img src="assets/banner.svg" alt="SafeDrive: a car drives at night; when the driver's eyes close, the LCD switches to ALERT! DROWSY!" width="100%" />

<p>
  <img src="https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/MediaPipe-Face%20Landmarker-0097A7?logo=google&logoColor=white" alt="MediaPipe" />
  <img src="https://img.shields.io/badge/OpenCV-camera-5C3EE8?logo=opencv&logoColor=white" alt="OpenCV" />
  <img src="https://img.shields.io/badge/ESP8266-NodeMCU-E7352C?logo=espressif&logoColor=white" alt="ESP8266" />
  <img src="https://img.shields.io/badge/Arduino-IDE-00979D?logo=arduino&logoColor=white" alt="Arduino" />
</p>

</div>

## What it does

SafeDrive is my second year school activity.

A camera watches the driver's eyes. The PC measures how open they are (Eye Aspect Ratio, from MediaPipe face landmarks). If the eyes stay closed for about 2 seconds, the PC sends a request over WiFi to an ESP8266. The ESP8266 turns on an LED and a buzzer and shows `ALERT! DROWSY!` on a 16x2 LCD. When the eyes open again, it goes back to `Status: Normal / Drive Safe!`.

```mermaid
flowchart LR
    A[Camera] --> B[safedrive_detection.py<br/>MediaPipe + EAR]
    B -- "GET /api/alert?state=drowsy" --> C[ESP8266]
    B -- "GET /api/alert?state=normal" --> C
    C --> D[LED + Buzzer]
    C --> E[16x2 I2C LCD]
```

## Photos

<div align="center">
  <img src="assets/hardware.jpg" alt="ESP8266 with the 16x2 LCD showing Status: Normal, Drive Safe!" width="45%" />
  &nbsp;
  <img src="assets/phone-setup.jpg" alt="Phone standing in front of the SafeDrive board, used as the camera" width="45%" />
</div>

## Camera

A built-in laptop webcam works best: it is already connected, has steady video and needs no extra app.

No webcam? Use your phone as the camera, like in the second photo. Install a phone-as-webcam app such as [DroidCam](https://www.dev47apps.com/) or [Iriun Webcam](https://iriun.com/) on the phone and on the PC. Then set `CAMERA_INDEX` in `safedrive_detection.py` to `1` (or `2`) so the program uses the phone instead of camera `0`. Stand the phone in front of the driver at eye level.

## Hardware

| Part | Pin on NodeMCU |
| --- | --- |
| 16x2 LCD with I2C backpack (`0x27`) | SDA to `D2`, SCL to `D1` |
| LED | `D3` |
| Buzzer | `D4` |

The PC and the ESP8266 must be on the same WiFi network.

## Quick start

### 1. Flash the ESP8266

1. Open `safedrive/safedrive.ino` in the Arduino IDE.
2. Install the ESP8266 board package (Boards Manager, search `esp8266`) and the `LiquidCrystal I2C` library by Frank de Brabander.
3. At the top of the sketch, set:
   - `ssid` and `password` to your WiFi.
   - `local_IP` to a free address on your network, and `gateway` to your router's address. Example: router `192.168.1.1`, ESP `192.168.1.100`.
4. Select **NodeMCU 1.0 (ESP-12E Module)**, pick the port, and upload.

After it connects, the LCD shows the ESP's IP address.

### 2. Run the detector

1. Open this folder in VS Code.
2. In `safedrive_detection.py`, set `ESP_IP` to the same IP as `local_IP`, for example `http://192.168.1.100`.
3. Press **Run** (the play button at the top right).

The first run creates a `.venv` folder, installs the packages from `requirements.txt` and downloads the face model. This takes a few minutes. Later runs start right away.

Press `q` in the camera window to quit.

You need Python 3 (from [python.org](https://www.python.org/downloads/), with "Add to PATH" checked) and the VS Code Python extension. VS Code suggests the extension when you open the folder.

## Settings

All in `safedrive_detection.py`:

| Setting | What it does |
| --- | --- |
| `ESP_IP` | Address of the ESP8266. Must match `local_IP` in the sketch. |
| `CAMERA_INDEX` | `0` for the built-in webcam. Try `1` or `2` for a phone webcam. |
| `EAR_THRESHOLD` | Lower it if the program thinks your eyes are closed when they are open. |
| `FPS` | The alert fires after `FPS * 2` frames with closed eyes. |
