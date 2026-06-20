// ── Session ──────────────────────────────────────────────────────────────────
const sessionId = 'session-' + Math.random().toString(36).substring(2, 15);

// ── State elements ───────────────────────────────────────────────────────────
const stateEntry          = document.getElementById('state-entry');
const stateSuggestInput   = document.getElementById('state-suggest-input');
const stateCustomInput    = document.getElementById('state-custom-input');
const stateRecommendations = document.getElementById('state-recommendations');
const progressContainer   = document.getElementById('progress-container');
const statusText          = document.getElementById('status-text');
const recCardsContainer   = document.getElementById('recommendation-cards');

// ── Helpers ───────────────────────────────────────────────────────────────────
function showOnly(el) {
    [stateEntry, stateSuggestInput, stateCustomInput, stateRecommendations, progressContainer]
        .forEach(s => s.classList.add('hidden'));
    el.classList.remove('hidden');
}

function updateStatus(text) {
    statusText.textContent = text;
    document.querySelectorAll('.step').forEach(s => s.classList.remove('active'));
    const t = text.toLowerCase();
    if (t.includes('plan') || t.includes('recommend') || t.includes('curriculum'))
        document.getElementById('step-planner').classList.add('active');
    else if (t.includes('research') || t.includes('search'))
        document.getElementById('step-researcher').classList.add('active');
    else if (t.includes('judg') || t.includes('evaluat') || t.includes('check'))
        document.getElementById('step-judge').classList.add('active');
    else if (t.includes('writ') || t.includes('build') || t.includes('generat'))
        document.getElementById('step-builder').classList.add('active');
}

// ── Entry path buttons ───────────────────────────────────────────────────────
document.getElementById('path-suggest').addEventListener('click', () => {
    showOnly(stateSuggestInput);
});

document.getElementById('path-custom').addEventListener('click', () => {
    showOnly(stateCustomInput);
});

// ── Back buttons ──────────────────────────────────────────────────────────────
document.getElementById('back-from-suggest').addEventListener('click', () => showOnly(stateEntry));
document.getElementById('back-from-custom').addEventListener('click',  () => showOnly(stateEntry));
document.getElementById('back-from-recs').addEventListener('click',    () => showOnly(stateEntry));

// ── Example chips ─────────────────────────────────────────────────────────────
document.querySelectorAll('.chip').forEach(chip => {
    chip.addEventListener('click', () => {
        // Find the nearest input in the same state block and populate it
        const input = chip.closest('div[id^="state-"]').querySelector('input');
        if (input) input.value = chip.dataset.value;
    });
});

// ── PATH A: Suggest form → fetch recommendations from Curriculum Planner ─────
document.getElementById('suggest-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const area = document.getElementById('suggest-input').value.trim();
    if (!area) return;

    // Show progress while planner generates list
    showOnly(progressContainer);
    updateStatus('Curriculum Planner is generating project ideas...');

    try {
        const response = await fetch('/api/chat_stream', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                message: area,           // Planner detects vague input → Path A
                session_id: sessionId,
                mode: 'suggest'
            })
        });

        if (!response.ok) throw new Error(`HTTP error: ${response.status}`);

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';

        while (true) {
            const { value, done } = await reader.read();
            if (done) break;

            buffer += decoder.decode(value, { stream: true });
            const lines = buffer.split('\n');
            buffer = lines.pop();

            for (const line of lines) {
                if (!line.trim()) continue;
                try {
                    const data = JSON.parse(line);
                    if (data.type === 'progress') {
                        updateStatus(data.text);
                    } else if (data.type === 'recommendations') {
                        // Planner returned a list — render cards
                        renderRecommendationCards(data.projects);
                        showOnly(stateRecommendations);
                        return;
                    } else if (data.type === 'error') {
                        showError(data.text);
                        return;
                    }
                } catch (err) {
                    console.error('Parse error:', err, line);
                }
            }
        }
    } catch (err) {
        console.error('Error:', err);
        showError('Something went wrong. Please try again.');
    }
});

// ── PATH B: Custom form → send directly to pipeline ──────────────────────────
document.getElementById('custom-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const topic = document.getElementById('custom-input').value.trim();
    if (!topic) return;

    showOnly(progressContainer);
    updateStatus('Curriculum Planner is validating your project...');

    await streamTutorial(topic, 'custom');
});

// ── Recommendation card selection ─────────────────────────────────────────────
function renderRecommendationCards(projects) {
    recCardsContainer.innerHTML = '';

    projects.forEach((project, i) => {
        const card = document.createElement('div');
        card.className = 'rec-card';
        card.innerHTML = `
            <div class="rec-card-header">
                <span class="difficulty-badge difficulty-${project.difficulty.toLowerCase()}">${project.difficulty}</span>
            </div>
            <h3 class="rec-card-title">${project.title}</h3>
            <p class="rec-card-goal">${project.goal}</p>
            <div class="rec-card-tools">
                ${project.tools.map(t => `<span class="tool-chip">${t}</span>`).join('')}
            </div>
            <div class="rec-card-concepts">
                ${project.concepts.map(c => `<span class="concept-chip">${c}</span>`).join('')}
            </div>
        `;
        card.addEventListener('click', () => onCardSelected(project));
        recCardsContainer.appendChild(card);
    });
}

async function onCardSelected(project) {
    showOnly(progressContainer);
    updateStatus('Confirmed! Starting research for your selected project...');

    // Send the confirmed ProjectBrief back to the pipeline
    await streamTutorial(JSON.stringify(project), 'selected_brief');
}

// ── Core streaming function ───────────────────────────────────────────────────
async function streamTutorial(message, mode) {
    try {
        const response = await fetch('/api/chat_stream', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                message,
                session_id: sessionId,
                mode
            })
        });

        if (!response.ok) throw new Error(`HTTP error: ${response.status}`);

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';

        while (true) {
            const { value, done } = await reader.read();
            if (done) break;

            buffer += decoder.decode(value, { stream: true });
            const lines = buffer.split('\n');
            buffer = lines.pop();

            for (const line of lines) {
                if (!line.trim()) continue;
                try {
                    const data = JSON.parse(line);
                    if (data.type === 'progress') {
                        updateStatus(data.text);
                    } else if (data.type === 'result') {
                        localStorage.setItem('currentTutorial', data.text);
                        localStorage.setItem('currentBrief',   data.brief || '{}');
                        window.location.href = '/tutorial.html';
                        return;
                    } else if (data.type === 'out_of_scope') {
                        showOutOfScope(data.text);
                        return;
                    } else if (data.type === 'error') {
                        showError(data.text);
                        return;
                    }
                } catch (err) {
                    console.error('Parse error:', err, line);
                }
            }
        }
    } catch (err) {
        console.error('Error:', err);
        showError('Something went wrong. Please try again.');
    }
}

// ── Error / out-of-scope states ───────────────────────────────────────────────
function showError(message) {
    statusText.textContent = message || 'Something went wrong. Please refresh and try again.';
    document.querySelector('.spinner').style.display = 'none';
}

function showOutOfScope(message) {
    showOnly(stateEntry);
    // Show a dismissible banner
    const banner = document.createElement('div');
    banner.className = 'scope-banner';
    banner.innerHTML = `
        <strong>Out of scope:</strong> ${message}
        This generator only covers cloud computing, DevOps, and SRE topics.
        <button onclick="this.parentElement.remove()">✕</button>
    `;
    document.querySelector('.hero-section').prepend(banner);
}