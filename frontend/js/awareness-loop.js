/**
 * Awareness Loop — background continuous detection.
 * Captures frames at 1fps, sends to backend, speaks alerts via browser TTS.
 */

const AwarenessLoop = (() => {
    let _intervalId = null;
    let _isRunning = false;
    let _intervalMs = 8000; // 8 seconds to prevent exhausting API quota
    let _lastFrameData = null;

    /** Start the awareness loop */
    function start() {
        if (_isRunning) return;

        _isRunning = true;
        _intervalId = setInterval(_processFrame, _intervalMs);

        const statusEl = document.getElementById('awareness-status');
        if (statusEl) statusEl.textContent = 'Active';

        console.log('[AWARENESS] Background awareness loop active (8s interval)');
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

        console.log('[AWARENESS] Background loop paused');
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

    /** Simple motion / pixel change detection */
    function _hasSignificantChange(frameBase64) {
        if (!_lastFrameData) {
            _lastFrameData = frameBase64.substring(0, 500);
            return true;
        }
        const sample = frameBase64.substring(0, 500);
        const changed = sample !== _lastFrameData;
        _lastFrameData = sample;
        return changed;
    }

    /** Process a single frame through the pipeline */
    async function _processFrame() {
        if (!Camera.isActive) return;
        if (TTS.isSpeaking) return;

        const frame = Camera.captureFrame();
        if (!frame) return;

        // Skip if frame has not changed to preserve API quota
        if (!_hasSignificantChange(frame)) return;

        try {
            const event = await API.processFrame(frame);
            if (!event) return;

            // Update debug panel
            DebugPanel.addEvent(event);
            if (event.objects) {
                DebugPanel.updateDetection(event);
            }

            // Update detection count in camera header
            const countEl = document.getElementById('detection-count');
            if (countEl && event.objects) {
                const count = event.objects.length;
                countEl.textContent = `${count} object${count === 1 ? '' : 's'}`;
            }

            // Update visual bounding box overlay
            _renderDetectionOverlay(event.objects || []);

            // Speak if the event cleared the filter and not already speaking
            if (event.should_speak && event.message && !TTS.isSpeaking) {
                await TTS.speak(event.message, event.tts_route || 'browser');
            }
        } catch (err) {
            console.error('[AWARENESS] Frame processing error:', err);
        }
    }

    /** Render bounding boxes over the camera view */
    function _renderDetectionOverlay(objects) {
        const overlay = document.getElementById('detection-overlay');
        if (!overlay) return;

        if (!objects || objects.length === 0) {
            overlay.innerHTML = '';
            return;
        }

        overlay.innerHTML = objects.map(obj => {
            if (!obj.bbox || obj.bbox.length < 4) return '';
            const [x1, y1, x2, y2] = obj.bbox;
            const left = (x1 * 100).toFixed(1);
            const top = (y1 * 100).toFixed(1);
            const width = ((x2 - x1) * 100).toFixed(1);
            const height = ((y2 - y1) * 100).toFixed(1);

            return `
                <div class="detection-box" style="left: ${left}%; top: ${top}%; width: ${width}%; height: ${height}%;">
                    <span class="detection-label">${obj.label} ${(obj.conf * 100).toFixed(0)}%</span>
                </div>
            `;
        }).join('');
    }

    return {
        start,
        stop,
        toggle,
        get isRunning() { return _isRunning; },
    };
})();
