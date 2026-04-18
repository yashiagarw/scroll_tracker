let lastCaptureTime = 0;
const COOLDOWN_MS = 5000;
const BACKEND_URL = "http://localhost:8000/api/v1/capture";

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
    if (message.action === "TRIGGER_CAPTURE") {
        const now = Date.now();

        // Apply 2-second cooldown logic
        if (now - lastCaptureTime < COOLDOWN_MS) {
            console.log(`[Cooldown] Skipped capture for reason: ${message.payload.reason}`);
            return true;
        }

        lastCaptureTime = now;

        // Capture visible tab
        chrome.tabs.captureVisibleTab(null, { format: "jpeg", quality: 80 }, (dataUrl) => {
            if (chrome.runtime.lastError || !dataUrl) {
                console.error("Failed to capture screenshot:", chrome.runtime.lastError);
                return;
            }

            console.log(`[Capture] Taking screenshot for reason: ${message.payload.reason}`);

            // Prepare payload
            const payload = {
                screenshot: dataUrl,
                interaction_data: message.payload.interaction_data,
                reason: message.payload.reason,
                url: message.payload.interaction_data.url,
                timestamp: message.payload.timestamp
            };

            // Send to FastAPI backend
            fetch(BACKEND_URL, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify(payload)
            })
                .then(res => res.json())
                .then(data => console.log("Backend response:", data))
                .catch(err => console.error("Error sending to backend:", err));
        });
    }
    return true; // Keep message channel open for async response if needed
});
