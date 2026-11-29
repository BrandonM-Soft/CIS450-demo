// Client-side webcam capture, status polling, and emotion analysis UI logic.

const statusIndicator = document.getElementById("status-indicator");
const statusText = document.getElementById("status-text");
const webcamVideo = document.getElementById("webcam");
const cameraMessage = document.getElementById("camera-message");
const captureButton = document.getElementById("capture-btn");
const resultImage = document.getElementById("result-image");
const resultDetails = document.getElementById("result-details");
const emotionLabel = document.getElementById("emotion-label");
const emotionConfidence = document.getElementById("emotion-confidence");
const emotionEffect = document.getElementById("emotion-effect");
const resultMessage = document.getElementById("result-message");
const errorMessage = document.getElementById("error-message");

let cameraReady = false;
let serverBusy = false;
let isSubmitting = false;

function updateControls() {
    // Only allow capture when the webcam is active and the server is ready.
    captureButton.disabled = !(cameraReady && !serverBusy && !isSubmitting);
}

function setStatusDisplay(busy, customText = "") {
    serverBusy = busy;
    statusIndicator.classList.toggle("status-busy", busy);
    statusIndicator.classList.toggle("status-ready", !busy);

    if (customText) {
        statusText.textContent = customText;
    } else if (busy) {
        statusText.textContent = "Busy — currently processing a job";
    } else {
        statusText.textContent = "Ready — service is ready to receive input";
    }

    updateControls();
}

function showError(text) {
    errorMessage.textContent = text;
    errorMessage.hidden = false;
}

function clearError() {
    errorMessage.textContent = "";
    errorMessage.hidden = true;
}

async function startWebcam() {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        cameraMessage.textContent =
            "Webcam access is unavailable in this browser context (requires localhost or HTTPS).";
        cameraMessage.classList.add("error-text");
        return;
    }

    try {
        const stream = await navigator.mediaDevices.getUserMedia({
            video: { width: { ideal: 640 }, height: { ideal: 480 } },
            audio: false,
        });
        webcamVideo.srcObject = stream;
        webcamVideo.addEventListener("loadedmetadata", () => {
            cameraReady = true;
            cameraMessage.textContent = "";
            cameraMessage.classList.remove("error-text");
            updateControls();
        });
    } catch (err) {
        cameraMessage.textContent = `Unable to access webcam: ${err.message}`;
        cameraMessage.classList.add("error-text");
    }
}

async function pollServerStatus() {
    if (isSubmitting) {
        return;
    }

    try {
        const response = await fetch("/status", { cache: "no-store" });
        if (!response.ok) {
            return;
        }
        const data = await response.json();
        setStatusDisplay(Boolean(data.busy));
    } catch {
        // Keep current UI state if a temporary network poll fails.
    }
}

function captureFrameBlob() {
    return new Promise((resolve, reject) => {
        const width = webcamVideo.videoWidth;
        const height = webcamVideo.videoHeight;
        if (!width || !height) {
            reject(new Error("Webcam frame is not ready yet."));
            return;
        }

        const canvas = document.createElement("canvas");
        canvas.width = width;
        canvas.height = height;
        const context = canvas.getContext("2d");
        context.drawImage(webcamVideo, 0, 0, width, height);

        canvas.toBlob(
            (blob) => {
                if (blob) {
                    resolve(blob);
                } else {
                    reject(new Error("Failed to capture image from webcam."));
                }
            },
            "image/jpeg",
            0.9
        );
    });
}

async function handleCaptureClick() {
    if (!cameraReady || isSubmitting || serverBusy) {
        return;
    }

    clearError();
    isSubmitting = true;
    setStatusDisplay(true, "Busy — analyzing captured frame...");

    try {
        const frameBlob = await captureFrameBlob();
        const formData = new FormData();
        formData.append("file", frameBlob, "capture.jpg");

        const response = await fetch("/analyze", {
            method: "POST",
            body: formData,
        });
        const payload = await response.json();

        if (!response.ok) {
            showError(payload.error || "Server rejected the request.");
            if (response.status === 503) {
                setStatusDisplay(true);
            }
            return;
        }

        // Display the processed image and emotion details once returned by the server.
        resultImage.src = payload.image;
        resultImage.hidden = false;

        emotionLabel.textContent = payload.emotion;
        emotionConfidence.textContent = `${(payload.confidence * 100).toFixed(1)}%`;
        emotionEffect.textContent = payload.effect;
        resultMessage.textContent = payload.message;
        resultDetails.hidden = false;
    } catch (err) {
        showError(err.message || "Error sending image for analysis.");
    } finally {
        isSubmitting = false;
        await pollServerStatus();
        updateControls();
    }
}

captureButton.addEventListener("click", handleCaptureClick);

startWebcam();
pollServerStatus();
setInterval(pollServerStatus, 2000);
