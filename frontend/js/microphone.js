/**
 * Microphone Module — browser-based speech recognition.
 * Uses Web Speech API for free, instant command detection.
 */

const Microphone = (() => {
    let _recognition = null;
    let _isListening = false;
    let _onResult = null;

    /** Initialize speech recognition */
    function init(onResult) {
        _onResult = onResult;

        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!SpeechRecognition) {
            console.warn('[MIC] Speech recognition not supported in this browser');
            return false;
        }

        _recognition = new SpeechRecognition();
        _recognition.lang = 'en-US';
        _recognition.interimResults = false;
        _recognition.maxAlternatives = 1;
        _recognition.continuous = false;

        _recognition.onresult = (event) => {
            const text = event.results[0][0].transcript;
            const confidence = event.results[0][0].confidence;
            console.log(`[MIC] Recognized: "${text}" (confidence: ${(confidence * 100).toFixed(0)}%)`);

            if (_onResult) _onResult(text);

            _isListening = false;
            _updateUI(false);
        };

        _recognition.onerror = (event) => {
            console.error('[MIC] Recognition error:', event.error);
            _isListening = false;
            _updateUI(false);
        };

        _recognition.onend = () => {
            _isListening = false;
            _updateUI(false);
        };

        console.log('[MIC] Speech recognition initialized');
        return true;
    }

    /** Start listening */
    function startListening() {
        if (!_recognition) {
            console.warn('[MIC] Recognition not initialized');
            return;
        }
        if (_isListening) return;

        try {
            _recognition.start();
            _isListening = true;
            _updateUI(true);
            console.log('[MIC] Listening...');
        } catch (err) {
            console.error('[MIC] Failed to start:', err);
        }
    }

    /** Stop listening */
    function stopListening() {
        if (_recognition && _isListening) {
            _recognition.stop();
            _isListening = false;
            _updateUI(false);
        }
    }

    /** Update talk button UI */
    function _updateUI(listening) {
        const btn = document.getElementById('btn-talk');
        if (!btn) return;

        if (listening) {
            btn.classList.add('listening');
            btn.querySelector('.btn-label').textContent = 'Listening...';
        } else {
            btn.classList.remove('listening');
            btn.querySelector('.btn-label').textContent = 'Talk';
        }

        const statusText = document.getElementById('status-text');
        if (statusText) {
            statusText.textContent = listening ? '🎤 Listening...' : 'Ready';
        }
    }

    return {
        init,
        startListening,
        stopListening,
        get isListening() { return _isListening; },
    };
})();
