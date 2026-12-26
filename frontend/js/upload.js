/**
 * Voice File Upload Module
 * Handles drag-and-drop and file browser uploads.
 */

const UPLOAD_API_BASE = 'http://localhost:8000';

class VoiceUploader {
    constructor(elements, onUploadComplete) {
        this.elements = elements;
        this.onUploadComplete = onUploadComplete;
        this._setupEventListeners();
    }

    _setupEventListeners() {
        const { uploadZone, fileInput } = this.elements;
        uploadZone.addEventListener('click', () => fileInput.click());
        fileInput.addEventListener('change', (e) => {
            if (e.target.files.length > 0) this.uploadFile(e.target.files[0]);
        });
        uploadZone.addEventListener('dragover', (e) => { e.preventDefault(); uploadZone.classList.add('drag-over'); });
        uploadZone.addEventListener('dragleave', () => uploadZone.classList.remove('drag-over'));
        uploadZone.addEventListener('drop', (e) => {
            e.preventDefault();
            uploadZone.classList.remove('drag-over');
            if (e.dataTransfer.files.length > 0) this.uploadFile(e.dataTransfer.files[0]);
        });
    }

    async uploadFile(file) {
        const { progressContainer, progressFill, progressText } = this.elements;
        const validTypes = ['.wav', '.mp3', '.flac', '.ogg', '.m4a'];
        const ext = '.' + file.name.split('.').pop().toLowerCase();
        if (!validTypes.includes(ext)) { alert(`Invalid type "${ext}". Accepted: ${validTypes.join(', ')}`); return; }
        if (file.size > 50 * 1024 * 1024) { alert('File too large. Max: 50 MB'); return; }

        progressContainer.classList.add('active');
        progressFill.style.width = '0%';
        progressText.textContent = 'Uploading...';

        try {
            const formData = new FormData();
            formData.append('file', file);
            const result = await new Promise((resolve, reject) => {
                const xhr = new XMLHttpRequest();
                xhr.upload.addEventListener('progress', (e) => {
                    if (e.lengthComputable) {
                        const pct = Math.round((e.loaded / e.total) * 100);
                        progressFill.style.width = `${pct}%`;
                        progressText.textContent = `Uploading... ${pct}%`;
                    }
                });
                xhr.addEventListener('load', () => {
                    if (xhr.status >= 200 && xhr.status < 300) resolve(JSON.parse(xhr.responseText));
                    else { try { reject(new Error(JSON.parse(xhr.responseText).detail)); } catch { reject(new Error(`HTTP ${xhr.status}`)); } }
                });
                xhr.addEventListener('error', () => reject(new Error('Network error')));
                xhr.open('POST', `${UPLOAD_API_BASE}/api/upload-voice`);
                xhr.send(formData);
            });
            progressFill.style.width = '100%';
            progressText.textContent = `✅ ${result.message}`;
            if (this.onUploadComplete) this.onUploadComplete(result);
            setTimeout(() => progressContainer.classList.remove('active'), 3000);
        } catch (error) {
            progressFill.style.width = '100%';
            progressFill.style.background = 'var(--accent-red)';
            progressText.textContent = `❌ ${error.message}`;
            setTimeout(() => { progressContainer.classList.remove('active'); progressFill.style.background = ''; }, 4000);
        }
        this.elements.fileInput.value = '';
    }
}

async function loadVoiceList(listContainer, selectedVoice, onSelect, onDelete) {
    try {
        const res = await fetch(`${UPLOAD_API_BASE}/api/voices`);
        const data = await res.json();
        if (data.voices.length === 0) { listContainer.innerHTML = '<div class="voice-empty">No voice profiles uploaded yet</div>'; return; }
        listContainer.innerHTML = data.voices.map((v) => `
            <div class="voice-item ${v.name === selectedVoice ? 'selected' : ''}" data-name="${v.name}">
                <div class="voice-item-info">
                    <span class="voice-item-name">🎙️ ${v.name}</span>
                    <span class="voice-item-meta">${(v.size_bytes / 1024).toFixed(0)} KB</span>
                </div>
                <div class="voice-item-actions">
                    <button class="voice-btn select-btn ${v.name === selectedVoice ? 'active' : ''}" data-action="select" data-name="${v.name}">${v.name === selectedVoice ? '✓ Selected' : 'Select'}</button>
                    <button class="voice-btn delete-btn" data-action="delete" data-name="${v.name}">Delete</button>
                </div>
            </div>`).join('');
        listContainer.querySelectorAll('.voice-btn').forEach((btn) => {
            btn.addEventListener('click', (e) => {
                e.stopPropagation();
                if (btn.dataset.action === 'select') onSelect(btn.dataset.name);
                if (btn.dataset.action === 'delete') onDelete(btn.dataset.name);
            });
        });
    } catch (error) {
        listContainer.innerHTML = '<div class="voice-empty">Failed to load voices</div>';
    }
}

window.VoiceUploader = VoiceUploader;
window.loadVoiceList = loadVoiceList;