/**
 * Camera Module — capture frames from device camera.
 * Uses rear camera (environment) by default for mobile.
 */

const Camera = (() => {
    let _stream = null;
    let _video = null;
    let _canvas = null;
    let _ctx = null;
    let _isActive = false;

    /** Initialize camera with rear-facing preference */
    async function start() {
        _video = document.getElementById('camera-feed');
        _canvas = document.getElementById('camera-canvas');
        _ctx = _canvas.getContext('2d');

        try {
            _stream = await navigator.mediaDevices.getUserMedia({
                video: {
                    facingMode: 'environment',   // rear camera
                    width: { ideal: 640 },
                    height: { ideal: 480 },
                },
                audio: false,
            });

            _video.srcObject = _stream;
            await _video.play();

            // Set canvas to match video
            _canvas.width = _video.videoWidth || 640;
            _canvas.height = _video.videoHeight || 480;

            _isActive = true;

            // Hide overlay
            const overlay = document.getElementById('camera-overlay');
            if (overlay) overlay.classList.add('hidden');

            console.log('[CAMERA] Started successfully');
            return true;
        } catch (err) {
            console.error('[CAMERA] Failed to start:', err);
            _isActive = false;
            return false;
        }
    }

    /** Stop camera */
    function stop() {
        if (_stream) {
            _stream.getTracks().forEach(track => track.stop());
            _stream = null;
        }
        _isActive = false;

        const overlay = document.getElementById('camera-overlay');
        if (overlay) overlay.classList.remove('hidden');

        console.log('[CAMERA] Stopped');
    }

    /** Toggle camera on/off */
    async function toggle() {
        if (_isActive) {
            stop();
            return false;
        } else {
            return await start();
        }
    }

    /**
     * Capture current frame as base64 JPEG.
     * @returns {string|null} Base64-encoded JPEG, or null if camera not active
     */
    function captureFrame() {
        if (!_isActive || !_video || !_ctx) return null;

        // Draw current video frame to canvas
        _canvas.width = _video.videoWidth || 640;
        _canvas.height = _video.videoHeight || 480;
        _ctx.drawImage(_video, 0, 0, _canvas.width, _canvas.height);

        // Convert to base64 JPEG (quality 0.6 for bandwidth)
        return _canvas.toDataURL('image/jpeg', 0.6);
    }

    return {
        start,
        stop,
        toggle,
        captureFrame,
        get isActive() { return _isActive; },
    };
})();
