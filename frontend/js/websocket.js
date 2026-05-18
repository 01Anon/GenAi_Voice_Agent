/**
 * ═══════════════════════════════════════════════════════════════
 * WebSocket Client Manager
 * ═══════════════════════════════════════════════════════════════
 * Manages the WebSocket connection to the FastAPI backend.
 * Handles reconnection, message routing, and binary audio data.
 */

class WebSocketManager {
    /**
     * @param {string} url - WebSocket URL (e.g., "ws://localhost:8000/ws/voice")
     * @param {object} callbacks - Event handler callbacks
     */
    constructor(url, callbacks = {}) {
        this.url = url;
        this.ws = null;
        this.callbacks = callbacks;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        this.reconnectDelay = 2000; // ms
        this.isConnected = false;
    }

    /**
     * Establish WebSocket connection with automatic reconnection.
     */
    connect() {
        try {
            this.ws = new WebSocket(this.url);
            this.ws.binaryType = 'arraybuffer'; // For receiving audio data

            this.ws.onopen = () => {
                console.log('✅ WebSocket connected');
                this.isConnected = true;
                this.reconnectAttempts = 0;
                if (this.callbacks.onConnect) {
                    this.callbacks.onConnect();
                }
            };

            this.ws.onmessage = (event) => {
                this._handleMessage(event);
            };

            this.ws.onclose = (event) => {
                console.log('🔌 WebSocket disconnected', event.code);
                this.isConnected = false;
                if (this.callbacks.onDisconnect) {
                    this.callbacks.onDisconnect();
                }
                // Auto-reconnect unless intentionally closed
                if (event.code !== 1000) {
                    this._attemptReconnect();
                }
            };

            this.ws.onerror = (error) => {
                console.error('❌ WebSocket error:', error);
                if (this.callbacks.onError) {
                    this.callbacks.onError(error);
                }
            };
        } catch (error) {
            console.error('Failed to create WebSocket:', error);
            this._attemptReconnect();
        }
    }

    /**
     * Route incoming WebSocket messages to appropriate handlers.
     * Binary messages = audio data, Text messages = JSON control messages.
     */
    _handleMessage(event) {
        // Binary data = audio response from TTS
        if (event.data instanceof ArrayBuffer) {
            console.log(`🔊 Received audio: ${event.data.byteLength} bytes`);
            if (this.callbacks.onAudio) {
                this.callbacks.onAudio(event.data);
            }
            return;
        }

        // Text data = JSON message
        try {
            const data = JSON.parse(event.data);
            console.log(`📨 WS Message [${data.type}]:`, data);

            switch (data.type) {
                case 'transcript':
                    if (this.callbacks.onTranscript) {
                        this.callbacks.onTranscript(data.text);
                    }
                    break;

                case 'response':
                    if (this.callbacks.onResponse) {
                        this.callbacks.onResponse(data.text);
                    }
                    break;

                case 'status':
                    if (this.callbacks.onStatus) {
                        this.callbacks.onStatus(data.message);
                    }
                    break;

                case 'error':
                    if (this.callbacks.onServerError) {
                        this.callbacks.onServerError(data.message);
                    }
                    break;

                default:
                    console.warn('Unknown message type:', data.type);
            }
        } catch (e) {
            console.error('Failed to parse WS message:', e);
        }
    }

    /**
     * Send audio data (binary) to the server for processing.
     * @param {ArrayBuffer|Blob} audioData - Raw audio data
     */
    async sendAudio(audioData) {
        if (!this.isConnected) {
            console.warn('Cannot send audio: WebSocket not connected');
            return;
        }

        // Convert Blob to ArrayBuffer if needed
        if (audioData instanceof Blob) {
            audioData = await audioData.arrayBuffer();
        }

        this.ws.send(audioData);
        console.log(`🎤 Sent audio: ${audioData.byteLength} bytes`);
    }

    /**
     * Send a text chat message via WebSocket.
     * @param {string} text - User's text message
     */
    sendText(text) {
        if (!this.isConnected) {
            console.warn('Cannot send text: WebSocket not connected');
            return;
        }

        this.ws.send(JSON.stringify({
            type: 'text_chat',
            text: text
        }));
    }

    /**
     * Send configuration to the server (e.g., voice selection).
     * @param {object} config - Configuration object
     */
    sendConfig(config) {
        if (!this.isConnected) return;

        this.ws.send(JSON.stringify({
            type: 'config',
            ...config
        }));
    }

    /**
     * Clear conversation history on the server.
     */
    clearHistory() {
        if (!this.isConnected) return;

        this.ws.send(JSON.stringify({ type: 'clear_history' }));
    }

    /**
     * Attempt to reconnect with exponential backoff.
     */
    _attemptReconnect() {
        if (this.reconnectAttempts >= this.maxReconnectAttempts) {
            console.error('Max reconnection attempts reached');
            if (this.callbacks.onMaxReconnectFailed) {
                this.callbacks.onMaxReconnectFailed();
            }
            return;
        }

        this.reconnectAttempts++;
        const delay = this.reconnectDelay * this.reconnectAttempts;
        console.log(`🔄 Reconnecting in ${delay}ms (attempt ${this.reconnectAttempts}/${this.maxReconnectAttempts})`);

        setTimeout(() => this.connect(), delay);
    }

    /**
     * Gracefully close the WebSocket connection.
     */
    disconnect() {
        if (this.ws) {
            this.ws.close(1000, 'Client disconnected');
            this.ws = null;
            this.isConnected = false;
        }
    }
}

// Export for use in app.js
window.WebSocketManager = WebSocketManager;
