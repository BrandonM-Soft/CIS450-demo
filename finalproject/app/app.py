"""Flask web server for the Emotion Recognition Web Application."""

import base64
import gc
import os
import threading
import cv2
from flask import Flask, jsonify, render_template, request

from emotion_processor import EmotionProcessor


app = Flask(__name__)

# Bound upload payload size to prevent memory spikes in a 512 MB container.
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

# Single-job lock: only one analysis request can run at a time (no request queue).
_job_lock = threading.Lock()
_processor: EmotionProcessor | None = None


def get_processor() -> EmotionProcessor:
    """Lazily initialize the singleton EmotionProcessor when first needed."""
    global _processor
    if _processor is None:
        _processor = EmotionProcessor()
    return _processor


@app.route("/", methods=["GET"])
def home():
    """Serve the main Emotion Recognition web interface."""
    return render_template("index.html")


@app.route("/status", methods=["GET"])
def status():
    """Report whether the server is ready or currently busy with another job."""
    busy = _job_lock.locked()
    return jsonify({
        "busy": busy,
        "status": "busy" if busy else "ready",
    })


@app.route("/analyze", methods=["POST"])
def analyze():
    """Accept one captured frame, detect emotion, adjust image, and return result."""
    if not _job_lock.acquire(blocking=False):
        return (
            jsonify({
                "error": "Service is currently busy processing another job. Please wait.",
                "busy": True,
            }),
            503,
        )

    try:
        uploaded_file = request.files.get("file")
        if uploaded_file is None or uploaded_file.filename == "":
            return jsonify({"error": "No image frame was provided."}), 400

        image_bytes = uploaded_file.read()
        if not image_bytes:
            return jsonify({"error": "Uploaded image is empty."}), 400

        processor = get_processor()
        result = processor.analyze_image(image_bytes)

        success, encoded_buffer = cv2.imencode(
            ".jpg",
            result.image,
            [int(cv2.IMWRITE_JPEG_QUALITY), 90],
        )
        if not success:
            return jsonify({"error": "Failed to encode processed image."}), 500

        encoded_image = base64.b64encode(encoded_buffer.tobytes()).decode("ascii")

        return jsonify({
            "emotion": result.emotion,
            "confidence": round(result.confidence, 4),
            "effect": result.effect,
            "message": result.message,
            "image": f"data:image/jpeg;base64,{encoded_image}",
        })
    except ValueError as err:
        return jsonify({"error": str(err)}), 400
    except Exception as err:
        return jsonify({"error": f"Processing failed: {err}"}), 500
    finally:
        _job_lock.release()
        gc.collect()


if __name__ == "__main__":
    # Pre-load models at startup so the first user request is fast and RAM stays predictable.
    get_processor()
    port = int(os.environ.get("PORT", 80))
    app.run(host="0.0.0.0", port=port, threaded=True)
