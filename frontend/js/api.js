/**
 * API Client — communicates with the FastAPI backend.
 * All backend calls go through this module.
 */

const API = (() => {
    const BASE_URL = window.location.hostname === 'localhost'
        ? 'http://localhost:8000'
        : 'https://vision-assistant-lie1.onrender.com';

    async function _fetch(endpoint, options = {}) {
        try {
            const response = await fetch(`${BASE_URL}${endpoint}`, {
                ...options,
                headers: {
                    'Content-Type': 'application/json',
                    ...(options.headers || {}),
                },
            });

            if (!response.ok) {
                console.error(`[API] ${endpoint} failed: ${response.status}`);
                return null;
            }

            // Check if response is JSON or binary
            const contentType = response.headers.get('content-type') || '';
            if (contentType.includes('audio/')) {
                return await response.arrayBuffer();
            }
            return await response.json();
        } catch (err) {
            console.error(`[API] ${endpoint} error:`, err);
            return null;
        }
    }

    return {
        /** Health check */
        async health() {
            return _fetch('/health');
        },

        /** Process frame through full awareness pipeline */
        async processFrame(frameBase64) {
            return _fetch('/api/process-frame', {
                method: 'POST',
                body: JSON.stringify({ frame: frameBase64 }),
            });
        },

        /** Process a voice command */
        async processCommand(text, frameBase64 = '') {
            return _fetch('/api/process-command', {
                method: 'POST',
                body: JSON.stringify({ text, frame: frameBase64 }),
            });
        },

        /** VLM analyze — direct Gemini Vision analysis */
        async vlmAnalyze(frameBase64, mode = 'scene', question = '') {
            return _fetch('/api/vlm/analyze', {
                method: 'POST',
                body: JSON.stringify({ frame: frameBase64, mode, question }),
            });
        },

        /** Speech-to-text (send audio file) */
        async stt(audioBlob) {
            const formData = new FormData();
            formData.append('file', audioBlob, 'recording.wav');
            try {
                const response = await fetch(`${BASE_URL}/api/stt`, {
                    method: 'POST',
                    body: formData,
                });
                return await response.json();
            } catch (err) {
                console.error('[API] STT error:', err);
                return null;
            }
        },

        /** Text-to-speech (returns audio ArrayBuffer) */
        async tts(text) {
            return _fetch('/api/tts', {
                method: 'POST',
                body: JSON.stringify({ text, lang: 'en' }),
            });
        },

        /** Trigger emergency */
        async emergency() {
            return _fetch('/api/emergency', {
                method: 'POST',
                body: JSON.stringify({
                    timestamp: new Date().toISOString(),
                }),
            });
        },

        /** Get debug key pool status */
        async debugKeys() {
            return _fetch('/api/debug/keys');
        },
    };
})();
