console.log("AI Guard: Active and protecting.");

// 1. Create the Notification UI (Hidden initially)
const overlay = document.createElement('div');
overlay.id = 'ai-guard-notification';
overlay.className = 'ai-guard-overlay';
overlay.innerHTML = `
    <div class="ai-guard-header">
        <span>🛡️ Security Alert</span>
        <span style="cursor:pointer" onclick="document.getElementById('ai-guard-notification').style.display='none'">x</span>
    </div>
    <div id="ai-guard-msg">High Risk Detected!</div>
    <button id="ai-guard-action" class="ai-guard-btn">Dismiss</button>
`;
document.body.appendChild(overlay);

// 2. Intercept 'Enter' functionality
document.addEventListener('keydown', async (e) => {
    // Only care about hitting Enter in the chat box
    // (Selectors are heuristic, ChatGPT/Gemini use different ones)
    const target = e.target;

    // Check if it's the main text area
    const isChatInput = target.tagName === 'TEXTAREA' || target.getAttribute('contenteditable') === 'true';

    if (isChatInput && e.key === 'Enter' && !e.shiftKey) {

        // Grab values
        const text = target.value || target.innerText;

        if (!text || text.trim().length === 0) return;

        console.log("AI Guard: Checking...", text);

        // PAUSE SUBMISSION
        e.preventDefault();
        e.stopPropagation();

        // 3. Check Risk
        try {
            const res = await fetch('http://localhost:8000/v1/analyze', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ text: text })
            });
            const data = await res.json();

            if (!data.is_safe) {
                // BLOCK
                showNotification(data.risk_score);
            } else {
                // SAFE -> Allow through
                // Problem: We prevented default. We need to re-trigger or submit.
                // Simpler approach for demo: Just say "Safe" and let user press Enter again (bypass flag?)
                // Or try to programmatically click send.
                console.log("AI Guard: Safe.");

                // Allow bypass: We temporarily remove listener or set a flag?
                // Hacky but works for demo: Copy to clipboard and alert "Safe"? 
                // Better: Simply simulate the submit.

                // For now, let's just Alert "Safe" and let the user send it manually? 
                // No, that's annoying.
                // Let's rely on the user seeing a Green notification and then Re-Pressing Enter?
                // Actually, if we just stopped it, we can't easily re-fire the Trusted event.

                // Strategy: 
                // If Safe, do nothing? (Wait, we already prevented default!)

                // Let's try this:
                // We DON'T prevent default initially. We prevent default ONLY if risky?
                // But `await` is async. By the time we know, the event is gone.

                // Correct Pattern:
                // Always prevent default.
                // Analyze.
                // If safe, programmatically click the "Send" button.

                clickSendButton();
            }
        } catch (err) {
            console.error("AI Guard Error:", err);
            // Fail open or closed? Fail open for usability.
        }
    }
}, true); // Capture phase to beat page scripts

function showNotification(score) {
    const el = document.getElementById('ai-guard-notification');
    const msg = document.getElementById('ai-guard-msg');

    el.className = 'ai-guard-overlay ai-guard-risk-high';
    msg.innerText = `Prompt Blocked. Risk Score: ${score}. Contains prohibited keywords.`;
    el.style.display = 'block';
}

function clickSendButton() {
    // Try to find the send button
    // ChatGPT: data-testid="send-button"
    // Gemini: send-button (aria-label)

    let btn = document.querySelector('button[data-testid="send-button"]') ||
        document.querySelector('button[aria-label="Send message"]');

    if (btn) {
        // We need to bypass our own listener?
        // No, because click is not keydown.
        btn.click();
    } else {
        console.warn("AI Guard: Could not find send button to auto-submit.");
        alert("✅ Safe! You can press Send now.");
    }
}
