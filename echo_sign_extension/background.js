const BACKEND_URL = "http://127.0.0.1:5000/process_frame";

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
    if (msg.type === "PROCESS_FRAME") {
        fetch(BACKEND_URL, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ image: msg.image })
        })
        .then(res => res.json())
        .then(data => sendResponse(data))
        .catch(err => sendResponse({ error: err.toString() }));
        return true;
    }
});
