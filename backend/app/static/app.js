// State management
let docState = {
    taskId: null,
    status: null,
    analysis: null,
    activeEndpoint: 'upload'
};

// Elements
const dropZone = document.getElementById('drop-zone');
const fileInput = document.getElementById('file-input');
const uploadSec = document.getElementById('upload-sec');
const heroSec = document.getElementById('hero-sec');
const progressSec = document.getElementById('progress-sec');
const dashboardSec = document.getElementById('dashboard-sec');

const progressBarFill = document.getElementById('progress-bar-fill');
const progressPercent = document.getElementById('progress-percent');
const stepUpload = document.getElementById('step-upload');
const stepParse = document.getElementById('step-parse');
const stepAi = document.getElementById('step-ai');
const stepIndex = document.getElementById('step-index');

const docTitle = document.getElementById('doc-title');
const docIdLabel = document.getElementById('doc-id-label');
const docSummary = document.getElementById('doc-summary');
const docTakeaways = document.getElementById('doc-takeaways');
const entitiesGrid = document.getElementById('entities-grid');
const chatMessages = document.getElementById('chat-messages');
const chatInput = document.getElementById('chat-input');
const chatSend = document.getElementById('chat-send');
const btnReupload = document.getElementById('btn-reupload');

const codeSnippet = document.getElementById('code-snippet');
const responseSnippet = document.getElementById('response-snippet');
const apiReqMethod = document.getElementById('api-req-method');
const apiReqUrl = document.getElementById('api-req-url');
const btnCopyCode = document.getElementById('btn-copy-code');
const apiStatusBadge = document.getElementById('api-status-badge');

// API status checking on load
async function checkApiStatus() {
    try {
        // Quick probe to check if the backend is live and whether Cohere API Key is configured
        // In this case, we can assume active since we set it, but we can verify task stores or configs if we exposed a status route.
        // We'll keep the badge active as the default.
    } catch (e) {
        console.error("Failed to connect to API server");
    }
}
checkApiStatus();

// Drag and drop events
['dragenter', 'dragover'].forEach(eventName => {
    dropZone.addEventListener(eventName, (e) => {
        e.preventDefault();
        dropZone.classList.add('dragover');
    }, false);
});

['dragleave', 'drop'].forEach(eventName => {
    dropZone.addEventListener(eventName, (e) => {
        e.preventDefault();
        dropZone.classList.remove('dragover');
    }, false);
});

dropZone.addEventListener('drop', (e) => {
    const dt = e.dataTransfer;
    const files = dt.files;
    if (files.length > 0) {
        handleFileSelect(files[0]);
    }
});

dropZone.addEventListener('click', () => {
    fileInput.click();
});

fileInput.addEventListener('change', (e) => {
    if (e.target.files.length > 0) {
        handleFileSelect(e.target.files[0]);
    }
});

function handleFileSelect(file) {
    if (file.type !== 'application/pdf') {
        alert('Invalid file format. Please upload a PDF.');
        return;
    }
    uploadFile(file);
}

// Upload file to FastAPI
async function uploadFile(file) {
    // Show progress container
    uploadSec.classList.add('hidden');
    heroSec.classList.add('hidden');
    progressSec.classList.remove('hidden');
    
    // Set UI progress to uploading
    updateProgress(15, 'upload');
    
    const formData = new FormData();
    formData.append('file', file);
    
    try {
        const response = await fetch('/api/v1/documents/upload', {
            method: 'POST',
            body: formData
        });
        
        if (!response.ok) {
            throw new Error(`Upload failed: ${response.statusText}`);
        }
        
        const data = await response.json();
        docState.taskId = data.task_id;
        
        // Update Sandbox for Upload
        updateSandbox('upload', null, data);
        
        updateProgress(35, 'parse');
        
        // Start polling for status
        pollTaskStatus(data.task_id);
    } catch (error) {
        console.error("Upload error:", error);
        alert(`Error: ${error.message}`);
        resetUI();
    }
}

function updateProgress(percentage, activeStep) {
    progressBarFill.style.width = `${percentage}%`;
    progressPercent.innerText = `${percentage}%`;
    
    // Reset steps
    const steps = [stepUpload, stepParse, stepAi, stepIndex];
    steps.forEach(s => s.classList.remove('active', 'completed'));
    
    if (activeStep === 'upload') {
        stepUpload.classList.add('active');
    } else if (activeStep === 'parse') {
        stepUpload.classList.add('completed');
        stepParse.classList.add('active');
    } else if (activeStep === 'ai') {
        stepUpload.classList.add('completed');
        stepParse.classList.add('completed');
        stepAi.classList.add('active');
    } else if (activeStep === 'index') {
        stepUpload.classList.add('completed');
        stepParse.classList.add('completed');
        stepAi.classList.add('completed');
        stepIndex.classList.add('active');
    }
}

// Polling status
async function pollTaskStatus(taskId) {
    const pollInterval = setInterval(async () => {
        try {
            const response = await fetch(`/api/v1/tasks/${taskId}`);
            if (!response.ok) {
                throw new Error(`Task fetch failed: ${response.statusText}`);
            }
            
            const task = await response.json();
            docState.status = task.status;
            
            // Update Sandbox for Task check
            updateSandbox('status', taskId, task);
            
            if (task.status === 'PROCESSING') {
                updateProgress(65, 'ai');
            } else if (task.status === 'COMPLETED') {
                clearInterval(pollInterval);
                updateProgress(100, 'index');
                
                // Add complete class to final step
                stepIndex.classList.add('completed');
                docState.analysis = task.analysis;
                
                setTimeout(() => {
                    renderDashboard(task);
                }, 800);
            } else if (task.status === 'FAILED') {
                clearInterval(pollInterval);
                alert(`Task execution failed: ${task.error}`);
                resetUI();
            }
        } catch (error) {
            console.error("Polling error:", error);
            clearInterval(pollInterval);
            alert(`Error checking document status: ${error.message}`);
            resetUI();
        }
    }, 1500);
}

function resetUI() {
    progressSec.classList.add('hidden');
    dashboardSec.classList.add('hidden');
    uploadSec.classList.remove('hidden');
    heroSec.classList.remove('hidden');
    fileInput.value = '';
    docState = { taskId: null, status: null, analysis: null, activeEndpoint: 'upload' };
}

// Render Dashboard UI
function renderDashboard(task) {
    progressSec.classList.add('hidden');
    dashboardSec.classList.remove('hidden');
    
    const analysis = task.analysis;
    docTitle.innerText = analysis.title || "Document Intel Report";
    docIdLabel.innerText = task.task_id;
    docSummary.innerText = analysis.summary;
    
    // Clear list
    docTakeaways.innerHTML = '';
    analysis.key_points.forEach(point => {
        const li = document.createElement('li');
        li.innerText = point;
        docTakeaways.appendChild(li);
    });
    
    // Render entities
    renderEntities(analysis.entities);
    
    // Reset Chat
    chatMessages.innerHTML = `
        <div class="chat-message system">
            <div class="avatar"><i class="fa-solid fa-robot"></i></div>
            <div class="message-bubble">
                Hello! I have fully indexed this document. Feel free to ask any questions. I'll provide structured answers, page references, and confidence scores.
            </div>
        </div>
    `;
}

// Render Entity Badges
function renderEntities(entities, filterCategory = 'all') {
    entitiesGrid.innerHTML = '';
    
    const filtered = filterCategory === 'all' 
        ? entities 
        : entities.filter(e => e.category.toLowerCase() === filterCategory.toLowerCase());
        
    if (filtered.length === 0) {
        entitiesGrid.innerHTML = '<div class="text-muted" style="grid-column: 1/-1; text-align: center; padding: 2rem;">No entities found in this category.</div>';
        return;
    }
    
    filtered.forEach(entity => {
        const card = document.createElement('div');
        card.className = 'entity-card';
        
        const catClass = entity.category.toLowerCase();
        
        card.innerHTML = `
            <div class="entity-top">
                <span class="entity-name">${escapeHTML(entity.name)}</span>
                <span class="entity-badge ${catClass}">${escapeHTML(entity.category)}</span>
            </div>
            <p class="entity-context">${escapeHTML(entity.context)}</p>
            <div class="entity-confidence">
                <i class="fa-solid fa-shield-halved"></i>
                <span>Confidence: ${Math.round(entity.confidence * 100)}%</span>
            </div>
        `;
        entitiesGrid.appendChild(card);
    });
}

// Filter chips
document.querySelectorAll('.filter-chip').forEach(chip => {
    chip.addEventListener('click', (e) => {
        document.querySelectorAll('.filter-chip').forEach(c => c.classList.remove('active'));
        chip.classList.add('active');
        const filter = chip.getAttribute('data-filter');
        if (docState.analysis) {
            renderEntities(docState.analysis.entities, filter);
        }
    });
});

// Tabs
document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
        document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
        
        btn.classList.add('active');
        const tabId = btn.getAttribute('data-tab');
        document.getElementById(tabId).classList.add('active');
    });
});

// Q&A Question submission
chatSend.addEventListener('click', handleChatQuery);
chatInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') {
        handleChatQuery();
    }
});

async function handleChatQuery() {
    const question = chatInput.value.trim();
    if (!question || !docState.taskId) return;
    
    // Disable inputs
    chatInput.value = '';
    chatInput.disabled = true;
    chatSend.disabled = true;
    
    // Append User message
    appendChatMessage('user', question);
    
    // Append Typing message
    const typingMessage = appendChatMessage('system typing', `<i class="fa-solid fa-ellipsis fa-bounce"></i> Thinking...`);
    
    try {
        const response = await fetch(`/api/v1/documents/${docState.taskId}/query`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ question: question })
        });
        
        if (!response.ok) {
            throw new Error(`Query failed: ${response.statusText}`);
        }
        
        const answer = await response.json();
        
        // Remove typing bubble
        typingMessage.remove();
        
        // Update Sandbox
        updateSandbox('query', docState.taskId, answer, { question });
        
        // Append Bot response
        const citationHtml = answer.citations.length > 0 
            ? `
                <div class="qa-citations">
                    <div class="citation-header">Source Citations:</div>
                    ${answer.citations.map(c => `
                        <div class="citation-item">
                            <span class="citation-page">Page ${c.page_number}</span>
                            <span>"${escapeHTML(c.snippet)}"</span>
                        </div>
                    `).join('')}
                </div>
            `
            : '';
            
        const confidenceColor = answer.confidence > 0.75 
            ? 'var(--color-date)' 
            : answer.confidence > 0.4 ? 'var(--color-money)' : 'var(--color-person)';
            
        const botHtml = `
            <div>${escapeHTML(answer.answer)}</div>
            <div class="qa-metric-row">
                <span class="qa-confidence-badge" style="background: rgba(255,255,255,0.03); color: ${confidenceColor};">
                    <i class="fa-solid fa-chart-pie"></i> ${Math.round(answer.confidence * 100)}% Confidence
                </span>
                <span>${escapeHTML(answer.explanation)}</span>
            </div>
            ${citationHtml}
        `;
        
        appendChatMessage('system', botHtml);
        
    } catch (e) {
        typingMessage.remove();
        appendChatMessage('system error', `Failed to retrieve answer: ${e.message}`);
    } finally {
        chatInput.disabled = false;
        chatSend.disabled = false;
        chatInput.focus();
    }
}

function appendChatMessage(sender, contentHtml) {
    const msgDiv = document.createElement('div');
    msgDiv.className = `chat-message ${sender}`;
    
    const icon = sender.includes('user') ? 'fa-user' : 'fa-robot';
    
    msgDiv.innerHTML = `
        <div class="avatar"><i class="fa-solid ${icon}"></i></div>
        <div class="message-bubble">${contentHtml}</div>
    `;
    
    chatMessages.appendChild(msgDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
    return msgDiv;
}

// API Sandbox code generator
document.querySelectorAll('.api-endpoint-btn').forEach(btn => {
    btn.addEventListener('click', () => {
        document.querySelectorAll('.api-endpoint-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        const endpoint = btn.getAttribute('data-endpoint');
        docState.activeEndpoint = endpoint;
        refreshSandboxUI();
    });
});

function updateSandbox(action, id, responseData, requestData = null) {
    if (!docState.apiData) docState.apiData = {};
    docState.apiData[action] = {
        id,
        request: requestData,
        response: responseData
    };
    if (docState.activeEndpoint === action) {
        refreshSandboxUI();
    }
}

function refreshSandboxUI() {
    const action = docState.activeEndpoint;
    const data = docState.apiData ? docState.apiData[action] : null;
    const id = docState.taskId || "{document_id}";
    
    let method = 'POST';
    let url = `/api/v1/documents/upload`;
    let curl = '';
    let responseStr = '{}';
    
    if (action === 'upload') {
        method = 'POST';
        url = `/api/v1/documents/upload`;
        curl = `curl -X POST "http://localhost:8000/api/v1/documents/upload" \\\n  -H "accept: application/json" \\\n  -H "Content-Type: multipart/form-data" \\\n  -F "file=@your_document.pdf"`;
        if (data) responseStr = JSON.stringify(data.response, null, 2);
    } else if (action === 'status') {
        method = 'GET';
        url = `/api/v1/tasks/${id}`;
        curl = `curl -X GET "http://localhost:8000/api/v1/tasks/${id}" \\\n  -H "accept: application/json"`;
        if (data) responseStr = JSON.stringify(data.response, null, 2);
    } else if (action === 'query') {
        method = 'POST';
        url = `/api/v1/documents/${id}/query`;
        const qText = data && data.request ? data.request.question : "What are the key clauses?";
        curl = `curl -X POST "http://localhost:8000/api/v1/documents/${id}/query" \\\n  -H "accept: application/json" \\\n  -H "Content-Type: application/json" \\\n  -d '{"question": "${qText}"}'`;
        if (data) responseStr = JSON.stringify(data.response, null, 2);
    }
    
    apiReqMethod.innerText = method;
    apiReqMethod.className = `method-badge ${method.toLowerCase()}`;
    apiReqUrl.innerText = url;
    codeSnippet.innerText = curl;
    responseSnippet.innerText = responseStr;
}

btnCopyCode.addEventListener('click', () => {
    navigator.clipboard.writeText(codeSnippet.innerText);
    const originalText = btnCopyCode.innerHTML;
    btnCopyCode.innerHTML = '<i class="fa-solid fa-check"></i> Copied!';
    setTimeout(() => {
        btnCopyCode.innerHTML = originalText;
    }, 2000);
});

btnReupload.addEventListener('click', resetUI);

// Helper to escape HTML characters
function escapeHTML(str) {
    return str.replace(/[&<>'"]/g, 
        tag => ({
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            "'": '&#39;',
            '"': '&quot;'
        }[tag] || tag)
    );
}
