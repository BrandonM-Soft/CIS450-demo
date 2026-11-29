# Agent Development Log — Emotion Recognition Web Application

## Files Created and Modified

Created in `finalproject/app/`:
- `app.py`: Flask web server adapted from `template/app.py` with `/`, `/status`, and `/analyze` routes, a non-blocking single-job lock (`_job_lock`), and a 5 MB upload cap.
- `emotion_processor.py`: Original face-detection, emotion-classification, and color-adjustment logic written from scratch using OpenCV (`cv2.FaceDetectorYN` + YuNet ONNX) and OpenCV DNN (`cv2.dnn.readNetFromONNX` + MobileFaceNet FER ONNX).
- `requirements.txt`: Python dependencies (`flask`, `opencv-python-headless`, `numpy`).
- `Dockerfile`: Container build instructions based on `template/Dockerfile` (`python:3.11-slim`) that install Python dependencies and download the YuNet and MobileFaceNet FER ONNX models into `/app/models/`.
- `THIRD_PARTY_NOTICES.md`: License and attribution notices for Flask, OpenCV, NumPy, YuNet (MIT), and OpenCV Zoo Facial Expression Recognition (Apache-2.0).
- `templates/index.html`: Web-UI layout ordered top to bottom as specified in `SPEC.md`, plus result details and error feedback.
- `static/style.css`: Clean styling for the layout, green/red status indicator, video/image frames, and capture button.
- `static/script.js`: Browser webcam capture (`getUserMedia` + offscreen `<canvas>`), `/status` polling, `/analyze` submission, and result/error rendering.

Modified in `finalproject/`:
- `AGENT_DEV_LOG.md`: Added this summary per `AGENTS.md`.
- `LICENSE` was preserved unchanged.

## Behavior Implemented

1. **Clarified Deviations & Design Decisions** (confirmed before implementation):
   - Used `template/` as a structural base while writing all emotion-recognition logic from scratch without copying from `emotion/`.
   - Replaced `Deepface` (and TensorFlow) with OpenCV's built-in DNN engine running OpenCV Zoo's `face_detection_yunet_2023mar.onnx` (~227 KB, MIT) and `facial_expression_recognition_mobilefacenet_2022july.onnx` (~4.57 MB, Apache-2.0) to satisfy the strict `< 512 MB` RAM constraint.
   - Added detected emotion label, confidence, applied effect, and status/error messages below the resulting photo frame.
2. **Emotion Analysis and Image Alterations (`emotion_processor.py`)**:
   - Detects faces with YuNet and aligns the largest detected face to `112x112` using 5 facial landmarks (`cv2.estimateAffinePartial2D` + `cv2.warpAffine`).
   - Classifies 7 expressions (`angry`, `disgust`, `fearful`, `happy`, `neutral`, `sad`, `surprised`).
   - Applies `EMOTION_THRESHOLD = 0.45` and colorizes the image based on the recognized expression via `EMOTION_COLOR_MAP` and `_colorize_image`:
     - `angry` -> Red (`hue=0, saturation=190`)
     - `disgust` -> Green (`hue=60, saturation=185`)
     - `fearful` -> Purple (`hue=140, saturation=185`)
     - `happy` -> Yellow (`hue=28, saturation=190`)
     - `neutral` (or all non-neutral scores `< 45%`) -> Grey (grayscale)
     - `sad` -> Blue (`hue=110, saturation=190`)
     - `surprised` -> Orange (`hue=14, saturation=200`)
     - No face detected: returns the image unchanged with an explanatory message.
3. **Web-UI and Concurrency Control (`app.py`, `templates/`, `static/`)**:
   - Displays the project title, a green/red status indicator polling `/status`, the live webcam feed, a large capture button, and a result photo frame that starts blank until an image returns from the server.
   - Enforces one active analysis job at a time via `threading.Lock().acquire(blocking=False)` and rejects concurrent requests with HTTP `503`.

## Manual Testing Instructions

1. Build the container image from `finalproject/app/`:
   ```bash
   docker build -t emotion-app .
   ```
2. Run the container with a strict 512 MB RAM cap:
   ```bash
   docker run --rm --memory=512m --memory-swap=512m -p 8080:80 emotion-app
   ```
3. Open `http://localhost:8080` in a modern desktop browser and grant webcam permission.
4. Verify the status indicator is green (`Ready`), click **Capture & Analyze Emotion**, confirm the indicator turns red (`Busy`) while processing, and verify the returned image is colorized for the detected emotion (angry -> red, disgust -> green, fearful -> purple, happy -> yellow, neutral -> grey, sad -> blue, surprised -> orange; no face -> unchanged).
5. To verify single-job rejection, open two browser tabs or send concurrent `POST /analyze` requests and verify the second request returns HTTP `503` while the status indicator shows red.

## Checks Run, Assumptions, and Known Limitations

- **Checks actually run**: `python3 -m py_compile` succeeded on `app.py` and `emotion_processor.py`.
- **Checks NOT run**: Container image build (`docker build` / `podman build`), runtime memory verification under `512m`, model inference accuracy checks, and live browser webcam UI tests were **not executed** because container testing was skipped per user instruction.
- **Deviation from `SPEC.md`**: Uses OpenCV DNN + OpenCV Zoo ONNX models instead of `Deepface` in order to stay under the 512 MB RAM limit.
- **Browser HTTPS requirement**: `navigator.mediaDevices.getUserMedia` works on `http://localhost`, but remote cloud deployments require HTTPS for browser webcam access.
- **Single-process deployment**: The app uses an in-memory `threading.Lock()` in a single Flask process (`threaded=True`), so running multiple worker processes would not share the global busy lock.
