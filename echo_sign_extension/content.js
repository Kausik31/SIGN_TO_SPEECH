

let capturing = false;
let selectedVideo = null;
let isProcessing = false;

/* ===== SENTENCE ENGINE ===== */
let stableLabel = null;
let stableCount = 0;
let sentence = [];
let lastWordTime = Date.now();

const STABILITY_FRAMES = 3;
const SENTENCE_PAUSE = 1500;

/* ===== SUBTITLE OVERLAY ===== */
const subtitleBox = document.createElement("div");
subtitleBox.style.position = "fixed";
subtitleBox.style.bottom = "90px";
subtitleBox.style.left = "50%";
subtitleBox.style.transform = "translateX(-50%)";
subtitleBox.style.background = "rgba(0,0,0,0.75)";
subtitleBox.style.color = "white";
subtitleBox.style.padding = "12px 20px";
subtitleBox.style.borderRadius = "10px";
subtitleBox.style.fontSize = "18px";
subtitleBox.style.fontFamily = "Arial, sans-serif";
subtitleBox.style.zIndex = "99999";
subtitleBox.style.display = "none";
document.body.appendChild(subtitleBox);

/* ===== FLOATING PANEL ===== */
const panel = document.createElement("div");
panel.style.position = "fixed";
panel.style.bottom = "20px";
panel.style.right = "20px";
panel.style.zIndex = "99999";
panel.style.background = "white";
panel.style.padding = "10px";
panel.style.borderRadius = "8px";
panel.innerHTML = `
  <b>EchoSign</b><br/>
  <button id="start">Start</button>
  <button id="stop" style="display:none">Stop</button>
`;
document.body.appendChild(panel);

document.getElementById("start").onclick = start;
document.getElementById("stop").onclick = stop;

/* ===== CONTROL ===== */
function start() {
    console.log("▶️ EchoSign started");

    const videos = [...document.querySelectorAll("video")];
    if (videos.length === 0) {
        alert("No video found");
        return;
    }

    selectedVideo = videos.reduce((a, b) =>
        a.videoWidth * a.videoHeight > b.videoWidth * b.videoHeight ? a : b
    );

    capturing = true;
    document.getElementById("start").style.display = "none";
    document.getElementById("stop").style.display = "block";
    captureLoop();
}

function stop() {
    console.log("⏹️ EchoSign stopped");
    capturing = false;
    isProcessing = false;
    resetSentence();

    document.getElementById("start").style.display = "block";
    document.getElementById("stop").style.display = "none";
}

/* ===== CAPTURE LOOP ===== */
function captureLoop() {
    if (!capturing) return;

    if (!selectedVideo || selectedVideo.videoWidth === 0) {
        requestAnimationFrame(captureLoop);
        return;
    }

    if (!isProcessing) {
        const canvas = document.createElement("canvas");
        canvas.width = selectedVideo.videoWidth;
        canvas.height = selectedVideo.videoHeight;
        const ctx = canvas.getContext("2d");

        ctx.drawImage(selectedVideo, 0, 0);
        const frame = canvas.toDataURL("image/jpeg", 0.5);

        isProcessing = true;

        chrome.runtime.sendMessage(
            { type: "PROCESS_FRAME", image: frame },
            res => {
                isProcessing = false;

                if (chrome.runtime.lastError) {
                    console.warn("⚠️ Message failed:", chrome.runtime.lastError);
                    stop();
                    return;
                }

                if (res && res.label) {
                    handlePrediction(res.label);
                }
            }
        );
    }

    requestAnimationFrame(captureLoop);
}

/* ===== SENTENCE LOGIC ===== */
function handlePrediction(label) {
    if (!label || label === "None") return;

    if (label === stableLabel) {
        stableCount++;
    } else {
        stableLabel = label;
        stableCount = 1;
    }

    if (stableCount === STABILITY_FRAMES) {
        if (sentence[sentence.length - 1] !== label) {
            sentence.push(label);
            lastWordTime = Date.now();

            subtitleBox.style.display = "block";
            subtitleBox.innerText = sentence.join(" ");
        }
    }

    if (Date.now() - lastWordTime > SENTENCE_PAUSE && sentence.length > 0) {
        speakSentence(sentence);
        resetSentence();
    }
}

function speakSentence(words) {
    let text = words.join(" ").toLowerCase();
    text = text.charAt(0).toUpperCase() + text.slice(1);

    console.log("🔊 Speaking:", text);

    speechSynthesis.cancel();
    speechSynthesis.speak(new SpeechSynthesisUtterance(text));

    setTimeout(() => {
        subtitleBox.style.display = "none";
        subtitleBox.innerText = "";
    }, 2000);
}

function resetSentence() {
    sentence = [];
    stableLabel = null;
    stableCount = 0;
}
