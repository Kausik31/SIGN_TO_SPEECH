const video = document.getElementById("webcam");
const canvasElement = document.getElementById("output_canvas");
const canvasCtx = canvasElement.getContext("2d");
const statusDiv = document.getElementById("status");
const labelSpan = document.getElementById("label");
const confidenceSpan = document.getElementById("confidence");
const cameraButton = document.getElementById("cameraButton");

let webcamRunning = false;
let isProcessing = false; // Flag to prevent flooding the backend

// Base URL for the local backend
const BACKEND_URL = "http://127.0.0.1:5000/process_frame";

// We no longer load Local MediaPipe here. We depend on the backend.
statusDiv.innerText = "Ready. Enable Camera to start.";

// Enable Cam
cameraButton.addEventListener("click", enableCam);

function enableCam(event) {
    if (webcamRunning === true) {
        webcamRunning = false;
        cameraButton.innerText = "ENABLE PREDICTIONS";
    } else {
        webcamRunning = true;
        cameraButton.innerText = "DISABLE PREDICTIONS";

        const constraints = {
            video: { width: 640, height: 480 } // Optimize size for transmission
        };

        navigator.mediaDevices.getUserMedia(constraints).then((stream) => {
            video.srcObject = stream;
            video.addEventListener("loadeddata", predictWebcam);
        }).catch((err) => {
            console.error("Error accessing camera:", err);
            webcamRunning = false;
            cameraButton.innerText = "ENABLE PREDICTIONS";
            statusDiv.innerText = "Camera blocked! Check permissions.";
            alert("Camera access denied! \n1. Right-click extension icon > Options/Manage Extension.\n2. Allow Camera access.\n3. Reload extension.");
        });
    }
}

async function predictWebcam() {
    canvasElement.style.width = video.videoWidth;
    canvasElement.style.height = video.videoHeight;
    canvasElement.width = video.videoWidth;
    canvasElement.height = video.videoHeight;

    if (webcamRunning === true) {
        // Draw the video frame to the canvas (hidden processing or visible overlay)
        // We need to draw it to a temp canvas or the visible one to extract dataUrl
        // Let's clear the visible canvas first
        canvasCtx.clearRect(0, 0, canvasElement.width, canvasElement.height);

        // We draw the video onto the canvas to capture it. 
        // Note: The canvas is mirrored via CSS, but the drawImage draws raw.
        canvasCtx.drawImage(video, 0, 0, canvasElement.width, canvasElement.height);

        // Only send if not currently waiting for a response (Simple flow control)
        if (!isProcessing) {
            isProcessing = true;
            const imageBase64 = canvasElement.toDataURL('image/jpeg', 0.8); // Compress slightly

            // Clear canvas after capture so we can draw landmarks on top of clear if we wanted, 
            // OR keep the video frame. The user CSS mirrors the canvas.
            // Let's keep the frame for now, or clear it if the user wants just landmarks.
            // Usually we want to clear keypoints from previous frame.
            canvasCtx.clearRect(0, 0, canvasElement.width, canvasElement.height);

            try {
                const response = await fetch(BACKEND_URL, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ image: imageBase64 })
                });

                if (response.ok) {
                    const data = await response.json();
                    labelSpan.innerText = data.label;
                    confidenceSpan.innerText = data.confidence + "%";

                    if (data.label !== "None") {
                        statusDiv.innerText = "Detecting: " + data.label;

                        // Speak if new label and enough time passed (simple debounce)
                        speakLabel(data.label);
                    } else {
                        statusDiv.innerText = "Scanning...";
                    }

                    // Draw Backend Landmarks if available
                    if (data.landmarks && data.landmarks.length > 0) {
                        drawLandmarks(data.landmarks);
                    }
                } else {
                    console.warn("Backend error", response.status);
                }
            } catch (err) {
                console.error("Fetch error:", err);
                statusDiv.innerText = "Backend disconnected?";
            } finally {
                isProcessing = false;
            }
        }

        window.requestAnimationFrame(predictWebcam);
    }
}

let lastLabel = "";
let lastSpeakTime = 0;

function speakLabel(label) {
    const now = Date.now();
    // Speak only if label changed OR it's been 3 seconds since last speak
    if (label !== lastLabel || (now - lastSpeakTime > 3000)) {
        lastLabel = label;
        lastSpeakTime = now;

        const utterance = new SpeechSynthesisUtterance(label);
        utterance.rate = 1;
        window.speechSynthesis.speak(utterance);
    }
}

function drawLandmarks(landmarks) {
    canvasCtx.fillStyle = "#00FF00";
    for (const lm of landmarks) {
        const x = lm.x * canvasElement.width;
        const y = lm.y * canvasElement.height;
        canvasCtx.beginPath();
        canvasCtx.arc(x, y, 4, 0, 2 * Math.PI);
        canvasCtx.fill();
    }
}
