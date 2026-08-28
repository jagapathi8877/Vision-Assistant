/**
 * TTS Module — cost-routed text-to-speech.
 * 
 * Browser TTS (free) → ambient alerts, emergency
 * Sarvam TTS (paid)  → on-demand responses (scene description, OCR)
 */

const TTS = (() => {
    let _lastSpokenText = '';
    let _isSpeaking = false;
    const _queue = [];

    function _setWaveSpeaking(speaking) {
        const waveBox = document.getElementById('audio-wave-box');
        if (waveBox) {
            if (speaking) {
                waveBox.classList.add('audio-speaking');
            } else {
                waveBox.classList.remove('audio-speaking');
            }
        }
    }

    /** Speak using browser's built-in speech synthesis (free) */
    function speakBrowser(text) {
        return new Promise((resolve) => {
            if (!window.speechSynthesis) {
                console.warn('[TTS] Browser speech synthesis not available');
                resolve();
                return;
            }

            // Cancel any current speech
            window.speechSynthesis.cancel();

            const utterance = new SpeechSynthesisUtterance(text);
            utterance.lang = 'en-US';
            utterance.rate = 1.0;
            utterance.pitch = 1.0;
            utterance.volume = 1.0;

            utterance.onend = () => {
                _isSpeaking = false;
                _setWaveSpeaking(false);
                resolve();
            };
            utterance.onerror = () => {
                _isSpeaking = false;
                _setWaveSpeaking(false);
                resolve();
            };

            _isSpeaking = true;
            _setWaveSpeaking(true);
            _lastSpokenText = text;
            window.speechSynthesis.speak(utterance);
        });
    }

    /** Speak using Sarvam TTS via backend (paid, higher quality) */
    async function speakSarvam(text) {
        try {
            _isSpeaking = true;
            _setWaveSpeaking(true);
            const audioData = await API.tts(text);

            if (!audioData || audioData.error) {
                // Sarvam failed — fall back to browser TTS
                console.warn('[TTS] Sarvam TTS failed, falling back to browser');
                return speakBrowser(text);
            }

            // Play the audio
            const audioContext = new (window.AudioContext || window.webkitAudioContext)();
            if (audioContext.state === 'suspended') {
                await audioContext.resume();
            }
            const audioBuffer = await audioContext.decodeAudioData(audioData);
            const source = audioContext.createBufferSource();
            source.buffer = audioBuffer;
            source.connect(audioContext.destination);

            return new Promise((resolve) => {
                source.onended = () => {
                    _isSpeaking = false;
                    _setWaveSpeaking(false);
                    resolve();
                };
                _lastSpokenText = text;
                source.start();
            });
        } catch (err) {
            console.error('[TTS] Sarvam playback error:', err);
            _isSpeaking = false;
            _setWaveSpeaking(false);
            // Fall back to browser TTS
            return speakBrowser(text);
        }
    }

    /** 
     * Speak text using the specified route.
     * @param {string} text - Text to speak
     * @param {'browser'|'sarvam'} route - Which TTS engine to use
     */
    async function speak(text, route = 'browser') {
        if (!text) return;

        if (route === 'sarvam') {
            await speakSarvam(text);
        } else {
            await speakBrowser(text);
        }

        // Update UI
        const el = document.getElementById('last-announcement-text');
        if (el) el.textContent = text;

        // Update screen reader
        const announcer = document.getElementById('sr-announcer');
        if (announcer) announcer.textContent = text;
    }

    /** Stop all speech immediately */
    function stop() {
        if (window.speechSynthesis) {
            window.speechSynthesis.cancel();
        }
        _isSpeaking = false;
        _setWaveSpeaking(false);
    }

    /** Repeat the last spoken text */
    function repeat() {
        if (_lastSpokenText) {
            speak(_lastSpokenText, 'browser');
        } else {
            speak('Nothing to repeat yet.', 'browser');
        }
    }

    return {
        speak,
        speakBrowser,
        speakSarvam,
        stop,
        repeat,
        get isSpeaking() { return _isSpeaking; },
        get lastSpokenText() { return _lastSpokenText; },
    };
})();
