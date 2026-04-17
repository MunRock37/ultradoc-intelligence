const API_URL = 'http://localhost:8000'; // Make sure backend is running here
let currentDocId = null;
const MAX_ANSWER_CHARS = 900;

// DOM Elements
const elements = {
    dropZone: document.getElementById('drop-zone'),
    fileInput: document.getElementById('file-input'),
    browseBtn: document.getElementById('browse-btn'),
    uploadStatus: document.getElementById('upload-status'),
    docInfo: document.getElementById('doc-info'),
    
    qaPanel: document.getElementById('qa-panel'),
    extractPanel: document.getElementById('extract-panel'),
    
    questionInput: document.getElementById('question-input'),
    askBtn: document.getElementById('ask-btn'),
    qaLoading: document.getElementById('qa-loading'),
    answerContainer: document.getElementById('answer-container'),
    answerText: document.getElementById('answer-text'),
    confidenceBadge: document.getElementById('confidence-badge'),
    sourceScore: document.getElementById('source-score'),
    sourceList: document.getElementById('source-list'),
    
    extractBtn: document.getElementById('extract-btn'),
    extractLoading: document.getElementById('extract-loading'),
    extractResults: document.getElementById('extract-results'),
    extractTableBody: document.getElementById('extract-table-body'),
    extractNote: document.getElementById('extract-note')
};

function normalizeAnswer(answer) {
    if (!answer) return '';
    // Remove common markdown formatting artifacts for cleaner display.
    return answer
        .replace(/\*\*(.*?)\*\*/g, '$1')
        .replace(/`([^`]+)`/g, '$1')
        .replace(/\s{2,}/g, ' ')
        .trim();
}

function truncateAnswer(answer) {
    if (answer.length <= MAX_ANSWER_CHARS) return answer;
    return `${answer.slice(0, MAX_ANSWER_CHARS)}...`;
}

// --- Upload Implementation ---
elements.browseBtn.addEventListener('click', () => elements.fileInput.click());

elements.fileInput.addEventListener('change', (e) => {
    if (e.target.files.length) handleFileUpload(e.target.files[0]);
});

elements.dropZone.addEventListener('dragover', (e) => {
    e.preventDefault();
    elements.dropZone.classList.add('dragover');
});

elements.dropZone.addEventListener('dragleave', () => {
    elements.dropZone.classList.remove('dragover');
});

elements.dropZone.addEventListener('drop', (e) => {
    e.preventDefault();
    elements.dropZone.classList.remove('dragover');
    if (e.dataTransfer.files.length) handleFileUpload(e.dataTransfer.files[0]);
});

async function handleFileUpload(file) {
    elements.dropZone.classList.add('hidden');
    elements.uploadStatus.classList.remove('hidden');
    elements.docInfo.classList.add('hidden');
    
    const formData = new FormData();
    formData.append('file', file);
    
    try {
        const response = await fetch(`${API_URL}/upload`, {
            method: 'POST',
            body: formData
        });
        
        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.detail || 'Upload failed');
        }
        
        const data = await response.json();
        
        // Success
        currentDocId = data.doc_id;
        
        // Update UI
        document.getElementById('doc-type-badge').textContent = data.file_type.toUpperCase();
        document.getElementById('doc-filename').textContent = data.filename;
        document.getElementById('doc-id-display').textContent = data.doc_id.substring(0, 8) + '...';
        document.getElementById('doc-chunks').textContent = data.num_chunks;
        
        elements.uploadStatus.classList.add('hidden');
        elements.docInfo.classList.remove('hidden');
        
        // Enable Panels
        elements.qaPanel.classList.remove('disabled');
        elements.extractPanel.classList.remove('disabled');
        
    } catch (error) {
        alert("Upload Error: " + error.message);
        elements.dropZone.classList.remove('hidden');
        elements.uploadStatus.classList.add('hidden');
    }
}

// --- Q&A Implementation ---
elements.askBtn.addEventListener('click', askQuestion);
elements.questionInput.addEventListener('keypress', (e) => {
    if(e.key === 'Enter') askQuestion();
});

async function askQuestion() {
    const question = elements.questionInput.value.trim();
    if (!question || !currentDocId) return;
    
    elements.qaLoading.classList.remove('hidden');
    elements.answerContainer.classList.add('hidden');
    
    try {
        const response = await fetch(`${API_URL}/ask`, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                doc_id: currentDocId,
                question: question
            })
        });
        
        if (!response.ok) throw new Error('Ask failed');
        
        const data = await response.json();
        
        // Render
        const cleanedAnswer = normalizeAnswer(data.answer);
        elements.answerText.textContent = truncateAnswer(cleanedAnswer);
        
        // Badge
        elements.confidenceBadge.textContent = `${data.confidence_label} CONFIDENCE`;
        elements.confidenceBadge.className = 'badge ' + data.confidence_label.toLowerCase();
        
        if (data.source_chunks && data.source_chunks.length > 0) {
            elements.sourceScore.textContent = data.source_chunks[0].similarity_score.toFixed(2);
            
            elements.sourceList.innerHTML = data.source_chunks.map(chunk => `
                <div class="chunk-item">
                    ${chunk.text.replace(/</g, "&lt;").replace(/>/g, "&gt;")}
                    <div class="chunk-meta">Idx: ${chunk.chunk_index} | Sim: ${chunk.similarity_score.toFixed(3)}</div>
                </div>
            `).join('');
        } else {
            elements.sourceScore.textContent = 'None';
            elements.sourceList.innerHTML = '<div class="chunk-item">No relevant chunks found.</div>';
        }
        
    } catch (error) {
        alert("Error: " + error.message);
    } finally {
        elements.qaLoading.classList.add('hidden');
        elements.answerContainer.classList.remove('hidden');
    }
}

// --- Extraction Implementation ---
elements.extractBtn.addEventListener('click', async () => {
    if (!currentDocId) return;
    
    elements.extractLoading.classList.remove('hidden');
    elements.extractResults.classList.add('hidden');
    elements.extractBtn.disabled = true;
    
    try {
        const response = await fetch(`${API_URL}/extract`, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ doc_id: currentDocId })
        });
        
        if (!response.ok) throw new Error('Extraction failed');
        
        const data = await response.json();
        
        // Render Table
        elements.extractTableBody.innerHTML = Object.entries(data).map(([key, value]) => {
            const displayKey = key.split('_').map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ');
            const displayValue = value === null ? '<span style="color:var(--text-muted)">—</span>' : value;
            
            return `
                <tr>
                    <td>${displayKey}</td>
                    <td>${displayValue}</td>
                </tr>
            `;
        }).join('');

        const values = Object.values(data);
        const nonNullCount = values.filter(v => v !== null && `${v}`.trim() !== '').length;
        if (nonNullCount < 3) {
            elements.extractNote.textContent = 'This document may not be a logistics shipment document. Extraction fields are mostly unavailable.';
            elements.extractNote.classList.remove('hidden');
        } else {
            elements.extractNote.classList.add('hidden');
            elements.extractNote.textContent = '';
        }
        
        elements.extractResults.classList.remove('hidden');
        
    } catch (error) {
        alert("Error: " + error.message);
    } finally {
        elements.extractLoading.classList.add('hidden');
        elements.extractBtn.disabled = false;
    }
});
