/**
 * Interaction Loop — handles voice commands from the user.
 * Voice → browser STT → backend command processing → TTS response
 */

const InteractionLoop = (() => {

    /**
     * Process a recognized voice command.
     * Called by Microphone module when speech is recognized.
     */
    async function handleCommand(text) {
        console.log(`[INTERACTION] Command: "${text}"`);

        const statusText = document.getElementById('status-text');
        if (statusText) statusText.textContent = '🔄 Processing...';

        // Get current frame for context
        const frame = Camera.isActive ? Camera.captureFrame() : '';

        try {
            const response = await API.processCommand(text, frame);

            if (response && response.response_text) {
                // Speak the response
                await TTS.speak(response.response_text, response.tts_route || 'sarvam');

                // Add to debug panel
                DebugPanel.addEvent({
                    event_type: response.event_type || 'command',
                    priority: 2,
                    message: response.response_text,
                    should_speak: true,
                    tts_route: response.tts_route || 'sarvam',
                });
            }
        } catch (err) {
            console.error('[INTERACTION] Command processing error:', err);
            await TTS.speak('Sorry, I could not process that command. Please try again.', 'browser');
        }

        if (statusText) statusText.textContent = 'Ready';
    }

    return {
        handleCommand,
    };
})();
