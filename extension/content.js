// Variables to track state
let lastScrollY = window.scrollY;
let scrollSpeed = 0;
let lastScrollTime = Date.now();
let lastMousePos = { x: 0, y: 0 };

// Timers for triggers
let scrollStopTimer;
let mouseIdleTimer;

// Get current snapshot of behavioral data
function getInteractionData() {
    return {
        url: window.location.href,
        scroll_depth: window.scrollY,
        max_scroll_depth: document.documentElement.scrollHeight,
        scroll_speed: scrollSpeed,
        mouse_position: lastMousePos
    };
}

// Send trigger to background to evaluate screenshot capture
function triggerCapture(reason, specificData = {}) {
    chrome.runtime.sendMessage({
        action: "TRIGGER_CAPTURE",
        payload: {
            reason: reason,
            timestamp: Date.now(),
            interaction_data: {
                ...getInteractionData(),
                ...specificData
            }
        }
    });
}

// 1. Initial Page Load Trigger
window.addEventListener("load", () => {
    triggerCapture("initial_load");
});

// 2. Click Events Tracker
document.addEventListener("click", (e) => {
    // Basic element serialization
    let targetElement = e.target.tagName;
    if (e.target.id) targetElement += `#${e.target.id}`;
    if (e.target.className && typeof e.target.className === 'string') {
        const classes = e.target.className.split(' ').slice(0, 2).join('.');
        if (classes) targetElement += `.${classes}`;
    }

    const clickData = {
        click_target: targetElement,
        click_x: e.clientX,
        click_y: e.clientY,
        click_type: "left_click"
    };

    triggerCapture("click", { click_data: clickData });
});

// 3. Scroll tracking and Scroll Pause Detection
let isScrolling = false;

window.addEventListener("scroll", () => {
    const currentY = window.scrollY;
    const now = Date.now();
    const timeDiff = now - lastScrollTime;

    if (timeDiff > 0) {
        scrollSpeed = Math.abs(currentY - lastScrollY) / timeDiff; // px per ms
    }

    lastScrollY = currentY;
    lastScrollTime = now;
    isScrolling = true;

    // Clear the timeout while the user is still actively scrolling
    clearTimeout(scrollStopTimer);
    
    // Set a timeout to detect when the scrolling stops
    scrollStopTimer = setTimeout(() => {
        isScrolling = false;
        console.log("Scroll paused → capture triggered");
        
        // Send a message to background.js
        chrome.runtime.sendMessage({
            action: "TRIGGER_CAPTURE",
            payload: {
                reason: "scroll_pause",
                interaction_data: {
                    scroll_depth: window.scrollY,
                    url: window.location.href,
                    speed_before_stop: scrollSpeed // Optional extra data
                },
                timestamp: new Date().toISOString()
            }
        });
    }, 1500); // Trigger after 1.5 seconds of no scrolling
});

// 4. Mouse Dwell/Idle Trigger (>1.5s)
document.addEventListener("mousemove", (e) => {
    lastMousePos = { x: e.clientX, y: e.clientY };

    // Reset mouse idle timer
    clearTimeout(mouseIdleTimer);
    mouseIdleTimer = setTimeout(() => {
        triggerCapture("mouse_idle", {
            mouse_pause_data: { x: lastMousePos.x, y: lastMousePos.y, dwell_time_ms: 1500 }
        });
    }, 1500);
});
