/**
 * Emergency Module — works without any AI/network dependency.
 * Immediate local alert + best-effort backend notification.
 */

const Emergency = (() => {

    /** Trigger emergency mode */
    async function trigger() {
        console.log('[EMERGENCY] ⚠️ EMERGENCY TRIGGERED');

        // 1. Immediate local actions (no network needed)
        _playAlertSound();
        _vibrate();

        // Speak via browser TTS (free, instant, no API dependency)
        await TTS.speakBrowser('Emergency mode activated. Sending alert.');

        // 2. Update UI
        const statusText = document.getElementById('status-text');
        if (statusText) {
            statusText.textContent = '🆘 EMERGENCY ACTIVE';
            statusText.style.color = '#ff1744';
        }

        // 3. Best-effort: notify backend
        try {
            const response = await API.emergency();
            if (response && response.status === 'triggered') {
                await TTS.speakBrowser(response.message || 'Emergency contact notified.');
            }
        } catch (err) {
            console.error('[EMERGENCY] Backend notification failed (expected if offline):', err);
            await TTS.speakBrowser('Could not reach server, but local alert is active.');
        }

        // Add to debug panel
        if (typeof DebugPanel !== 'undefined') {
            DebugPanel.addEvent({
                event_type: 'emergency',
                priority: 5,
                message: 'Emergency triggered',
                should_speak: true,
                tts_route: 'browser',
            });
        }
    }

    /** Play alert sound (using Web Audio API) */
    function _playAlertSound() {
        try {
            const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
            const oscillator = audioCtx.createOscillator();
            const gainNode = audioCtx.createGain();

            oscillator.connect(gainNode);
            gainNode.connect(audioCtx.destination);

            oscillator.type = 'square';
            oscillator.frequency.value = 800;
            gainNode.gain.value = 0.3;

            oscillator.start();

            // Siren effect: alternate between two frequencies
            let high = true;
            const sirenInterval = setInterval(() => {
                oscillator.frequency.value = high ? 600 : 800;
                high = !high;
            }, 300);

            // Stop after 2 seconds
            setTimeout(() => {
                clearInterval(sirenInterval);
                oscillator.stop();
                audioCtx.close();
            }, 2000);
        } catch (err) {
            console.warn('[EMERGENCY] Could not play alert sound:', err);
        }
    }

    /** Vibrate device if supported */
    function _vibrate() {
        if (navigator.vibrate) {
            navigator.vibrate([300, 100, 300, 100, 500]);
        }
    }

    return {
        trigger,
    };
})();
