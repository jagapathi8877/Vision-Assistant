/**
 * App — Main application controller.
 * Wires all modules together and handles startup.
 */

const App = (() => {
    let _isInitialized = false;

    /** Initialize the application */
    async function init() {
        console.log('[APP] Initializing AITAM...');
        _updateStatus('Initializing...');

        // 1. Initialize debug panel
        DebugPanel.init();

        // 2. Check backend health
        _updateStatus('Connecting to backend...');
        const health = await API.health();

        if (health && health.status === 'ok') {
            _setConnectionStatus('connected', `● Connected (${health.keys_loaded} keys)`);
            console.log('[APP] Backend connected:', health);
        } else {
            _setConnectionStatus('error', '● Backend offline');
            _updateStatus('⚠️ Backend not available');
            console.error('[APP] Backend health check failed');
            // Continue anyway — emergency still works offline
        }

        // 3. Initialize speech recognition
        const micReady = Microphone.init((text) => {
            InteractionLoop.handleCommand(text);
        });

        // 4. Set up button handlers
        _setupButtons();

        // 5. Set up awareness toggle
        const awarenessSwitch = document.getElementById('awareness-switch');
        if (awarenessSwitch) {
            awarenessSwitch.addEventListener('change', () => {
                if (awarenessSwitch.checked) {
                    AwarenessLoop.start();
                } else {
                    AwarenessLoop.stop();
                }
            });
        }

        // 6. Announce ready
        _updateStatus('Ready');
        _isInitialized = true;

        // Speak startup announcement
        await TTS.speakBrowser('Assistant ready.');

        console.log('[APP] AITAM initialized successfully');
    }

    /** Set up all button click handlers */
    function _setupButtons() {
        // Talk button
        const btnTalk = document.getElementById('btn-talk');
        if (btnTalk) {
            btnTalk.addEventListener('click', () => {
                if (Microphone.isListening) {
                    Microphone.stopListening();
                } else {
                    Microphone.startListening();
                }
            });
        }

        // Emergency button
        const btnEmergency = document.getElementById('btn-emergency');
        if (btnEmergency) {
            btnEmergency.addEventListener('click', () => {
                Emergency.trigger();
            });
        }

        // Repeat button
        const btnRepeat = document.getElementById('btn-repeat');
        if (btnRepeat) {
            btnRepeat.addEventListener('click', () => {
                TTS.repeat();
            });
        }

        // Describe button — VLM scene analysis
        const btnDescribe = document.getElementById('btn-describe');
        if (btnDescribe) {
            btnDescribe.addEventListener('click', async () => {
                if (!Camera.isActive) {
                    await TTS.speakBrowser('Please enable the camera first.');
                    return;
                }
                _updateStatus('🔍 Analyzing surroundings...');
                const frame = Camera.captureFrame();
                const result = await API.vlmAnalyze(frame, 'scene');
                if (result && result.description) {
                    await TTS.speak(result.description, result.tts_route || 'sarvam');
                    _updateAnnouncement(result.description);
                }
                _updateStatus('Ready');
            });
        }

        // Currency button — VLM currency recognition
        const btnCurrency = document.getElementById('btn-currency');
        if (btnCurrency) {
            btnCurrency.addEventListener('click', async () => {
                if (!Camera.isActive) {
                    await TTS.speakBrowser('Please enable the camera and point at the currency note.');
                    return;
                }
                _updateStatus('💵 Identifying currency...');
                const frame = Camera.captureFrame();
                const result = await API.vlmAnalyze(frame, 'currency');
                if (result && result.description) {
                    await TTS.speak(result.description, result.tts_route || 'sarvam');
                    _updateAnnouncement(result.description);
                }
                _updateStatus('Ready');
            });
        }

        // Read Text button — VLM OCR
        const btnRead = document.getElementById('btn-read');
        if (btnRead) {
            btnRead.addEventListener('click', async () => {
                if (!Camera.isActive) {
                    await TTS.speakBrowser('Please enable the camera and point at the text.');
                    return;
                }
                _updateStatus('📖 Reading text...');
                const frame = Camera.captureFrame();
                const result = await API.vlmAnalyze(frame, 'ocr');
                if (result && result.description) {
                    await TTS.speak(result.description, result.tts_route || 'sarvam');
                    _updateAnnouncement(result.description);
                }
                _updateStatus('Ready');
            });
        }

        // Stop/Quiet button
        const btnStop = document.getElementById('btn-stop');
        if (btnStop) {
            btnStop.addEventListener('click', () => {
                TTS.stop();
                AwarenessLoop.stop();
                _updateStatus('🔇 Quiet mode');
                document.getElementById('awareness-switch').checked = false;
                document.getElementById('awareness-status').textContent = 'Paused';

                // Resume after 60 seconds
                setTimeout(() => {
                    AwarenessLoop.start();
                    document.getElementById('awareness-switch').checked = true;
                    document.getElementById('awareness-status').textContent = 'Active';
                    _updateStatus('Ready');
                }, 60000);
            });
        }

        // Camera toggle
        const btnCamera = document.getElementById('btn-toggle-camera');
        if (btnCamera) {
            btnCamera.addEventListener('click', async () => {
                const active = await Camera.toggle();
                btnCamera.textContent = active ? '📷 Camera On' : '📷 Camera Off';

                if (active) {
                    const awarenessSwitch = document.getElementById('awareness-switch');
                    if (awarenessSwitch && awarenessSwitch.checked) {
                        AwarenessLoop.start();
                    }
                    _updateStatus('Camera active — ready');
                } else {
                    AwarenessLoop.stop();
                    _updateStatus('Camera off');
                }
            });
        }

        // Camera overlay click
        const overlay = document.getElementById('camera-overlay');
        if (overlay) {
            overlay.addEventListener('click', async () => {
                await Camera.start();
                if (Camera.isActive) {
                    const awarenessSwitch = document.getElementById('awareness-switch');
                    if (awarenessSwitch && awarenessSwitch.checked) {
                        AwarenessLoop.start();
                    }
                    _updateStatus('Camera active — ready');
                }
            });
        }
    }

    /** Update status display */
    function _updateStatus(text) {
        const el = document.getElementById('status-text');
        if (el) el.textContent = text;
    }

    /** Update last announcement display */
    function _updateAnnouncement(text) {
        const el = document.getElementById('last-announcement-text');
        if (el) el.textContent = text;
        const sr = document.getElementById('sr-announcer');
        if (sr) sr.textContent = text;
    }

    /** Update connection status badge */
    function _setConnectionStatus(status, text) {
        const el = document.getElementById('connection-status');
        if (!el) return;

        el.className = `status-badge status-${status}`;
        el.textContent = text;
    }

    return {
        init,
    };
})();

// Auto-initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    App.init();
});
