/**
 * Awareness Loop — background continuous detection.
 * Captures frames at 1fps, sends to backend, speaks alerts via browser TTS.
 */

const AwarenessLoop = (() => {
    let _intervalId = null;
    let _isRunning = false;
    let _intervalMs = 1000; // 1 frame per second

    /** Start the awareness loop */
    function start() {
        if (_isRunning) return;

        _isRunning = true;
        _intervalId = setInterval(_processFrame, _intervalMs);

        const statusEl = document.getElementById('awareness-status');
        if (statusEl) statusEl.textContent = 'Active';

        console.log('[AWARENESS] Loop started');
    }

    /** Stop the awareness loop */
    function stop() {
        if (_intervalId) {
            clearInterval(_intervalId);
            _intervalId = null;
        }
        _isRunning = false;

        const statusEl = document.getElementById('awareness-status');
        if (statusEl) statusEl.textContent = 'Paused';

        console.log('[AWARENESS] Loop stopped');
    }

    /** Toggle the awareness loop */
    function toggle() {
        if (_isRunning) {
            stop();
        } else {
            start();
        }
        return _isRunning;
    }

    /** Process a single frame through the pipeline */
    async function _processFrame() {
        if (!Camera.isActive) return;
        if (TTS.isSpeaking) return; // Don't interrupt current speech

        const frame = Camera.captureFrame();
        if (!frame) return;

        try {
            const event = await API.processFrame(frame);
            if (!event) return;

            // Update debug panel
            DebugPanel.addEvent(event);

            // Update detection count
            const countEl = document.getElementById('detection-count');
            if (countEl && event.source_frame_id) {
                // Will be updated with actual count from detection results
            }

            // Speak if the event cleared the filter
            if (event.should_speak && event.message) {
                await TTS.speak(event.message, event.tts_route || 'browser');
            }
        } catch (err) {
            console.error('[AWARENESS] Frame processing error:', err);
        }
    }

    return {
        start,
        stop,
        toggle,
        get isRunning() { return _isRunning; },
    };
})();
