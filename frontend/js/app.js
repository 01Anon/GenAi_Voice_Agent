/**
 * ═══════════════════════════════════════════════════════════════
 * NOVA — Main Application Controller
 * ═══════════════════════════════════════════════════════════════
 * Orchestrates all modules: WebSocket, Recorder, Upload.
 * Manages the chat UI, message rendering, and audio playback.
 */

const API_BASE = 'http://localhost:8000';
const WS_URL = 'ws://localhost:8000/ws/voice';

document.addEventListener('DOMContentLoaded', () => {
    // ── DOM Element References ────────────────────────────────
    const chatMessages = document.getElementById('chat-messages');
    const chatContainer = document.getElementById('chat-container');
    const textInput = document.getElementById('text-input');
    const btnSend = document.getElementById('btn-send');
    const btnMic = document.getElementById('btn-mic');
    const btnSettings = document.getElementById('btn-settings');
    const btnModalClose = document.getElementById('btn-modal-close');
    const modalOverlay = document.getElementById('modal-overlay');
    const statusBar = document.getElementById('status-bar');
    const statusBarText = document.getElementById('status-bar-text');
    const connectionStatus = document.getElementById('connection-status');
    const voiceList = document.getElementById('voice-list');
    
    const btnTheme = document.getElementById('btn-theme');
    const iconSun = document.getElementById('icon-sun');
    const iconMoon = document.getElementById('icon-moon');

    // ── Theme Logic ───────────────────────────────────────────
    const currentTheme = localStorage.getItem('theme') || 'dark';
    if (currentTheme === 'light') {
        document.body.classList.add('light-theme');
        iconSun.style.display = 'none';
        iconMoon.style.display = 'block';
    }

    if (btnTheme) {
        btnTheme.addEventListener('click', () => {
            document.body.classList.toggle('light-theme');
            const isLight = document.body.classList.contains('light-theme');
            localStorage.setItem('theme', isLight ? 'light' : 'dark');
            iconSun.style.display = isLight ? 'none' : 'block';
            iconMoon.style.display = isLight ? 'block' : 'none';
        });
    }

    // ── Application State ─────────────────────────────────────
    let selectedVoice = null;
    let isProcessing = false;

    // ── WebSocket Setup ───────────────────────────────────────
    const wsManager = new WebSocketManager(WS_URL, {
        onConnect: () => {
            connectionStatus.classList.add('connected');
            connectionStatus.querySelector('.status-text').textContent = 'Connected';
            if (selectedVoice) {
                wsManager.sendConfig({ voice: selectedVoice });
            }
        },
        onDisconnect: () => {
            connectionStatus.classList.remove('connected');
            connectionStatus.querySelector('.status-text').textContent = 'Disconnected';
        },
        onTranscript: (text) => {
            // Show what the user said (from STT)
            addMessage('user', text);
            showStatus('🧠 Thinking...');
        },
        onResponse: (text) => {
            // Show AI response text
            addMessage('assistant', text);
            showStatus('🔊 Generating voice...');
        },
        onAudio: (audioData) => {
            // Play the TTS audio response
            playAudio(audioData);
            hideStatus();
            isProcessing = false;
        },
        onStatus: (message) => {
            if (message.includes('Ready') || message.includes('complete')) {
                hideStatus();
                isProcessing = false;
            } else {
                showStatus(message);
            }
        },
        onServerError: (message) => {
            addSystemMessage(`⚠️ ${message}`);
            hideStatus();
            isProcessing = false;
        },
        onError: () => {
            hideStatus();
            isProcessing = false;
        },
        onMaxReconnectFailed: () => {
            addSystemMessage('❌ Connection lost. Please refresh the page.');
        }
    });

    // Connect on page load
    wsManager.connect();

    // ── Audio Recorder Setup ──────────────────────────────────
    const recorder = new AudioRecorder();

    recorder.onRecordingComplete = (audioBlob) => {
        // Send recorded audio to server via WebSocket
        if (wsManager.isConnected) {
            wsManager.sendAudio(audioBlob);
            showStatus('🎤 Transcribing...');
            isProcessing = true;
        } else {
            addSystemMessage('⚠️ Not connected to server. Please wait...');
        }
    };

    recorder.onError = (error) => {
        addSystemMessage(`🎤 ${error}`);
    };

    // ── Voice Uploader Setup ──────────────────────────────────
    const uploader = new VoiceUploader({
        uploadZone: document.getElementById('upload-zone'),
        fileInput: document.getElementById('voice-file-input'),
        progressContainer: document.getElementById('upload-progress'),
        progressFill: document.getElementById('progress-fill'),
        progressText: document.getElementById('progress-text'),
    }, (result) => {
        // Refresh voice list on successful upload
        refreshVoiceList();
    });

    // ── Event Listeners ───────────────────────────────────────

    // Send text message
    btnSend.addEventListener('click', sendTextMessage);
    textInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendTextMessage();
        }
    });

    // Auto-resize textarea and toggle send button style
    textInput.addEventListener('input', () => {
        textInput.style.height = 'auto';
        textInput.style.height = Math.min(textInput.scrollHeight, 120) + 'px';
        btnSend.classList.toggle('has-text', textInput.value.trim().length > 0);
    });

    // Mic button — press and hold to record
    btnMic.addEventListener('mousedown', startRecording);
    btnMic.addEventListener('mouseup', stopRecording);
    btnMic.addEventListener('mouseleave', stopRecording);
    btnMic.addEventListener('touchstart', (e) => { e.preventDefault(); startRecording(); });
    btnMic.addEventListener('touchend', (e) => { e.preventDefault(); stopRecording(); });

    // Settings modal
    btnSettings.addEventListener('click', () => {
        modalOverlay.classList.add('active');
        refreshVoiceList();
    });
    btnModalClose.addEventListener('click', () => modalOverlay.classList.remove('active'));
    modalOverlay.addEventListener('click', (e) => {
        if (e.target === modalOverlay) modalOverlay.classList.remove('active');
    });

    // ── Core Functions ────────────────────────────────────────

    function sendTextMessage() {
        const text = textInput.value.trim();
        if (!text || isProcessing) return;

        addMessage('user', text);
        textInput.value = '';
        textInput.style.height = 'auto';
        btnSend.classList.remove('has-text');

        if (wsManager.isConnected) {
            wsManager.sendText(text);
            showStatus('🧠 Thinking...');
            isProcessing = true;
        } else {
            // Fallback to REST API if WebSocket is not connected
            sendViaRest(text);
        }
    }

    async function sendViaRest(text) {
        showStatus('🧠 Thinking...');
        isProcessing = true;
        try {
            const res = await fetch(`${API_BASE}/api/chat`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: text, voice_name: selectedVoice }),
            });
            const data = await res.json();
            if (res.ok) {
                addMessage('assistant', data.response);
                if (data.audio_url) {
                    const lastMsg = chatMessages.lastElementChild;
                    const audioSrc = data.audio_url.startsWith('http')
                        ? data.audio_url
                        : `${API_BASE}${data.audio_url}`;
                    appendAudioToMessage(lastMsg, audioSrc);
                }
            } else {
                addSystemMessage(`⚠️ ${data.detail || 'Request failed'}`);
            }
        } catch (err) {
            addSystemMessage(`❌ Network error: ${err.message}`);
        }
        hideStatus();
        isProcessing = false;
    }

    function startRecording() {
        if (isProcessing) return;
        btnMic.classList.add('recording');
        recorder.startRecording();
    }

    function stopRecording() {
        if (recorder.isRecording) {
            btnMic.classList.remove('recording');
            recorder.stopRecording();
        }
    }

    // ── UI Helper Functions ───────────────────────────────────

    function addMessage(role, text) {
        const msgDiv = document.createElement('div');
        msgDiv.className = `message ${role}-message`;

        const avatarHTML = role === 'assistant'
            ? `<div class="message-avatar"><svg viewBox="0 0 32 32" fill="none"><circle cx="16" cy="16" r="14" fill="url(#ag2)"/><path d="M10 20 L10 12 L16 16 L22 12 L22 20" stroke="white" stroke-width="1.5" stroke-linecap="round"/><defs><linearGradient id="ag2" x1="0" y1="0" x2="32" y2="32"><stop offset="0%" stop-color="#8b5cf6"/><stop offset="100%" stop-color="#06b6d4"/></linearGradient></defs></svg></div>`
            : `<div class="message-avatar">You</div>`;

        msgDiv.innerHTML = `
            ${avatarHTML}
            <div class="message-content">
                <div class="message-sender">${role === 'assistant' ? 'NOVA' : 'You'}</div>
                <div class="message-text">${escapeHTML(text)}</div>
            </div>
        `;

        chatMessages.appendChild(msgDiv);
        scrollToBottom();
    }

    function addSystemMessage(text) {
        const msgDiv = document.createElement('div');
        msgDiv.className = 'message assistant-message';
        msgDiv.innerHTML = `
            <div class="message-avatar"><svg viewBox="0 0 32 32" fill="none"><circle cx="16" cy="16" r="14" fill="url(#ag2)"/><path d="M10 20 L10 12 L16 16 L22 12 L22 20" stroke="white" stroke-width="1.5" stroke-linecap="round"/><defs><linearGradient id="ag2" x1="0" y1="0" x2="32" y2="32"><stop offset="0%" stop-color="#8b5cf6"/><stop offset="100%" stop-color="#06b6d4"/></linearGradient></defs></svg></div>
            <div class="message-content">
                <div class="message-sender">System</div>
                <div class="message-text">${text}</div>
            </div>
        `;
        chatMessages.appendChild(msgDiv);
        scrollToBottom();
    }

    function appendAudioToMessage(msgElement, audioSrc) {
        const content = msgElement.querySelector('.message-content');
        if (!content) return;
        const audioDiv = document.createElement('div');
        audioDiv.className = 'message-audio';
        audioDiv.innerHTML = `<audio controls src="${audioSrc}"></audio>`;
        content.appendChild(audioDiv);
    }

    function playAudio(arrayBuffer) {
        const blob = new Blob([arrayBuffer], { type: 'audio/wav' });
        const url = URL.createObjectURL(blob);

        // Add audio player to last assistant message
        const assistantMsgs = chatMessages.querySelectorAll('.assistant-message');
        const lastAssistant = assistantMsgs[assistantMsgs.length - 1];
        if (lastAssistant) {
            appendAudioToMessage(lastAssistant, url);
        }

        // Auto-play
        const audio = new Audio(url);
        audio.play().catch((err) => console.warn('Auto-play blocked:', err));
    }

    function showStatus(message) {
        statusBarText.textContent = message;
        statusBar.classList.add('active');
    }

    function hideStatus() {
        statusBar.classList.remove('active');
    }

    function scrollToBottom() {
        requestAnimationFrame(() => {
            chatContainer.scrollTop = chatContainer.scrollHeight;
        });
    }

    function escapeHTML(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    // ── Voice List Management ─────────────────────────────────

    function refreshVoiceList() {
        loadVoiceList(
            voiceList,
            selectedVoice,
            (voiceName) => {
                // Select voice
                selectedVoice = voiceName;
                wsManager.sendConfig({ voice: voiceName });
                refreshVoiceList();
                addSystemMessage(`🎙️ Voice set to: ${voiceName}`);
            },
            async (voiceName) => {
                // Delete voice
                if (!confirm(`Delete voice "${voiceName}"?`)) return;
                try {
                    await fetch(`${API_BASE}/api/voices/${voiceName}`, { method: 'DELETE' });
                    if (selectedVoice === voiceName) selectedVoice = null;
                    refreshVoiceList();
                } catch (err) {
                    alert('Failed to delete voice');
                }
            }
        );
    }

    // ── Cleanup on page unload ────────────────────────────────
    window.addEventListener('beforeunload', () => {
        recorder.destroy();
        wsManager.disconnect();
    });
});