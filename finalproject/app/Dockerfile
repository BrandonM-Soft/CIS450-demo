FROM python:3.11-slim

WORKDIR /app

# Install runtime dependencies needed by OpenCV and curl for downloading ONNX models.
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    curl \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Pre-download lightweight OpenCV Zoo ONNX models so container startup needs no network access.
RUN mkdir -p /app/models \
    && curl -fsSL -o /app/models/face_detection_yunet_2023mar.onnx \
        https://huggingface.co/opencv/face_detection_yunet/resolve/main/face_detection_yunet_2023mar.onnx \
    && curl -fsSL -o /app/models/facial_expression_recognition_mobilefacenet_2022july.onnx \
        https://huggingface.co/opencv/facial_expression_recognition/resolve/main/facial_expression_recognition_mobilefacenet_2022july.onnx \
    && test -s /app/models/face_detection_yunet_2023mar.onnx \
    && test -s /app/models/facial_expression_recognition_mobilefacenet_2022july.onnx

COPY . .

ENV PYTHONUNBUFFERED=1

EXPOSE 80

CMD ["python", "app.py"]
