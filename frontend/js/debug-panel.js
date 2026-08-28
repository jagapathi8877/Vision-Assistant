/**
 * Debug Panel — developer observability.
 * Toggle with Ctrl+D.
 * Shows: key pool status, recent events, last detection.
 */

const DebugPanel = (() => {
    const MAX_EVENTS = 20;
    const _events = [];
    let _isVisible = false;

    /** Initialize debug panel */
    function init() {
        // Toggle with Ctrl+D
        document.addEventListener('keydown', (e) => {
            if (e.ctrlKey && e.key === 'd') {
                e.preventDefault();
                toggle();
            }
        });

        // Close button
        const closeBtn = document.getElementById('btn-close-debug');
        if (closeBtn) {
            closeBtn.addEventListener('click', () => toggle());
        }

        // Refresh key status periodically
        setInterval(_refreshKeyStatus, 5000);
    }

    /** Toggle debug panel visibility */
    function toggle() {
        const panel = document.getElementById('debug-panel');
        if (!panel) return;

        _isVisible = !_isVisible;
        if (_isVisible) {
            panel.classList.remove('hidden');
            _refreshKeyStatus();
        } else {
            panel.classList.add('hidden');
        }
    }

    /** Add an event to the debug log */
    function addEvent(event) {
        _events.unshift({
            ...event,
            _time: new Date().toLocaleTimeString(),
        });

        if (_events.length > MAX_EVENTS) {
            _events.pop();
        }

        if (_isVisible) {
            _renderEvents();
        }
    }

    /** Refresh key pool status from backend */
    async function _refreshKeyStatus() {
        if (!_isVisible) return;

        try {
            const data = await API.debugKeys();
            if (data && data.keys) {
                _renderKeys(data.keys);
            }
        } catch (err) {
            // Silent fail
        }
    }

    /** Render key pool status */
    function _renderKeys(keys) {
        const container = document.getElementById('debug-keys');
        if (!container) return;

        container.innerHTML = keys.map(k => {
            let cls = 'debug-key ';
            let label = `Key ${k.index}`;

            if (k.is_exhausted) {
                cls += 'exhausted';
                label += ' ✗';
            } else if (k.is_rate_limited) {
                cls += 'rate-limited';
                label += ` ⏳${k.cooldown_remaining_seconds}s`;
            } else {
                cls += 'active';
                label += ' ✓';
            }

            label += ` (${k.total_calls} calls)`;
            return `<span class="${cls}">${label}</span>`;
        }).join('');
    }

    /** Render recent events */
    function _renderEvents() {
        const container = document.getElementById('debug-events');
        if (!container) return;

        if (_events.length === 0) {
            container.innerHTML = '<p class="debug-empty">No events yet</p>';
            return;
        }

        container.innerHTML = _events.map(e => {
            const suppressed = !e.should_speak ? ' debug-event-suppressed' : '';
            return `
                <div class="debug-event-item${suppressed}">
                    <span class="debug-event-time">${e._time}</span>
                    <span class="debug-event-priority p${e.priority}">P${e.priority}</span>
                    <span class="debug-event-message">[${e.event_type}] ${e.message || '(silent)'}</span>
                </div>
            `;
        }).join('');
    }

    /** Update last detection info */
    function updateDetection(visionOutput) {
        const container = document.getElementById('debug-detection');
        if (!container) return;

        if (!visionOutput || !visionOutput.objects || visionOutput.objects.length === 0) {
            container.innerHTML = '<p class="debug-empty">No detections</p>';
            return;
        }

        container.innerHTML = visionOutput.objects.map(obj =>
            `<div>${obj.label} (${(obj.conf * 100).toFixed(0)}%) — ${obj.position}</div>`
        ).join('');
    }

    return {
        init,
        toggle,
        addEvent,
        updateDetection,
    };
})();
