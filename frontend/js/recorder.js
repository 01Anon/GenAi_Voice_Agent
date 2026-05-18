/**
 * ═══════════════════════════════════════════════════════════════
 * Microphone Recorder Module
 * ═══════════════════════════════════════════════════════════════
 * Handles microphone permissions, audio recording via MediaRecorder,
 * and produces audio blobs ready for WebSocket transmission.
 * 
 * Uses the Web Audio API + MediaRecorder for cross-browser support.
 */

class AudioRecorder {
    constructor() {
        this.mediaRecorder = null;
        this.audioStream = null;
        this.audioChunks = [];
        this.isRecording = false;
        this.onRecordingComplete = null; // Callback: (blob) => {}
        this.onRecordingStart = null;    // Callback: () => {}
        this.onRecordingStop = null;     // Callback: () => {}
        this.onError = null;             // Callback: (error) => {}
    }

    /**
     * Request microphone permission and initialize the recorder.
     * @returns {boolean} True if microphone access was granted
     */
    async initialize() {
        try {
            // Request microphone access
            this.audioStream = await navigator.mediaDevices.getUserMedia({
                audio: true
            });

            console.log('🎤 Microphone access granted');
            return true;
        } catch (error) {
            console.error('❌ Microphone access denied:', error);
            if (this.onError) {
                this.onError(`Microphone access denied: ${error.message}`);
            }
            return false;
        }
    }

    /**
     * Start recording audio from the microphone.
     * Records until stopRecording() is called.
     */
    async startRecording() {
        // Initialize if not already done
        if (!this.audioStream) {
            const success = await this.initialize();
            if (!success) return;
        }

        // Reset chunks
        this.audioChunks = [];

        // Determine the best supported MIME type
        const mimeType = this._getSupportedMimeType();

        try {
            this.mediaRecorder = new MediaRecorder(this.audioStream, {
                mimeType: mimeType,
                audioBitsPerSecond: 128000,
            });

            // Collect audio data chunks
            this.mediaRecorder.ondataavailable = (event) => {
                if (event.data.size > 0) {
                    this.audioChunks.push(event.data);
                }
            };

            // Handle recording completion
            this.mediaRecorder.onstop = () => {
                const audioBlob = new Blob(this.audioChunks, { type: mimeType });
                console.log(`📦 Recording complete: ${(audioBlob.size / 1024).toFixed(1)} KB`);

                if (this.onRecordingComplete) {
                    this.onRecordingComplete(audioBlob);
                }

                this.isRecording = false;
                if (this.onRecordingStop) {
                    this.onRecordingStop();
                }
            };

            this.mediaRecorder.onerror = (event) => {
                console.error('MediaRecorder error:', event.error);
                if (this.onError) {
                    this.onError(`Recording error: ${event.error.message}`);
                }
            };

            // Start recording — collect data every 250ms
            this.mediaRecorder.start(250);
            this.isRecording = true;

            console.log(`🔴 Recording started (${mimeType})`);
            if (this.onRecordingStart) {
                this.onRecordingStart();
            }
        } catch (error) {
            console.error('Failed to start recording:', error);
            if (this.onError) {
                this.onError(`Failed to start recording: ${error.message}`);
            }
        }
    }

    /**
     * Stop the current recording.
     * Triggers onRecordingComplete callback with the audio blob.
     */
    stopRecording() {
        if (this.mediaRecorder && this.isRecording) {
            this.mediaRecorder.stop();
            console.log('⏹️ Recording stopped');
        }
    }

    /**
     * Determine the best supported MIME type for recording.
     * Prefers WebM/Opus (smaller files), falls back to WAV.
     * @returns {string} Supported MIME type
     */
    _getSupportedMimeType() {
        const types = [
            'audio/webm;codecs=opus',
            'audio/webm',
            'audio/ogg;codecs=opus',
            'audio/mp4',
            'audio/wav',
        ];

        for (const type of types) {
            if (MediaRecorder.isTypeSupported(type)) {
                return type;
            }
        }

        // Fallback — let browser decide
        return '';
    }

    /**
     * Release microphone resources.
     */
    destroy() {
        if (this.audioStream) {
            this.audioStream.getTracks().forEach((track) => track.stop());
            this.audioStream = null;
        }
        this.mediaRecorder = null;
        console.log('🎤 Recorder destroyed');
    }
}

// Export for use in app.js
window.AudioRecorder = AudioRecorder;
