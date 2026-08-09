// ================================================
// Utilities & Notifications
// ================================================
function showToast(message, type = 'success', duration = 3800) {
    const container = document.getElementById('toastContainer');
    if (!container) return;

    const toast = document.createElement('div');
    toast.className = `toast ${type}`;

    let iconSvg = '';
    if (type === 'success') {
        iconSvg = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M20 6L9 17l-5-5"/></svg>';
    } else if (type === 'error') {
        iconSvg = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>';
    } else if (type === 'warning') {
        iconSvg = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>';
    } else {
        iconSvg = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>';
    }

    toast.innerHTML = `
        <div class="toast-icon">${iconSvg}</div>
        <div class="toast-message">${message}</div>
        <button type="button" class="toast-close" title="Dismiss">×</button>
    `;

    const closeBtn = toast.querySelector('.toast-close');
    const removeToast = () => {
        toast.classList.add('toast-out');
        setTimeout(() => toast.remove(), 320);
    };
    closeBtn.addEventListener('click', removeToast);

    container.appendChild(toast);
    if (duration > 0) {
        setTimeout(removeToast, duration);
    }
}

function formatFileSize(bytes) {
    if (!bytes || bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
}

function getInitials(name) {
    return (name || '?').split(' ').slice(0, 2)
        .map(w => w[0] || '').join('').toUpperCase() || '?';
}

const AVATAR_PALETTE = ['#7c3aed','#2563eb','#059669','#b45309','#be185d','#0891b2','#4f46e5'];
function avatarColor(name) {
    let h = 0;
    for (const c of (name || '')) h = c.charCodeAt(0) + ((h << 5) - h);
    return AVATAR_PALETTE[Math.abs(h) % AVATAR_PALETTE.length];
}

function scoreColor(score) {
    if (score >= 7.5) return 'var(--green)';
    if (score >= 5.0) return 'var(--amber)';
    return 'var(--red)';
}

function getScoreTier(score) {
    if (score >= 7.5) return { label: 'Strong Fit', className: 'tier-strong', color: 'var(--green)' };
    if (score >= 5.0) return { label: 'Moderate Fit', className: 'tier-moderate', color: 'var(--amber)' };
    return { label: 'Low Fit', className: 'tier-low', color: 'var(--red)' };
}

/* ═══════════════════════════════════════════
   JD Persistence & Session Memory
═══════════════════════════════════════════ */
const JD_STORAGE_KEY = 'resume_screener_saved_jd';

function initJdPersistence() {
    const jdTextarea = document.getElementById('jobDescriptionText');
    const clearBtn = document.getElementById('clearJdBtn');
    const notice = document.getElementById('jdPersistNotice');
    if (!jdTextarea) return;

    // Restore on initial load
    const saved = localStorage.getItem(JD_STORAGE_KEY);
    if (saved && saved.trim()) {
        jdTextarea.value = saved;
        if (clearBtn) clearBtn.style.display = 'inline-block';
        if (notice) notice.style.display = 'inline-flex';
    }

    // Save automatically on input
    jdTextarea.addEventListener('input', () => {
        const val = jdTextarea.value;
        if (val.trim()) {
            localStorage.setItem(JD_STORAGE_KEY, val);
            if (clearBtn) clearBtn.style.display = 'inline-block';
            if (notice) notice.style.display = 'inline-flex';
        } else {
            localStorage.removeItem(JD_STORAGE_KEY);
            if (clearBtn) clearBtn.style.display = 'none';
            if (notice) notice.style.display = 'none';
        }
    });

    if (clearBtn) {
        clearBtn.addEventListener('click', () => {
            jdTextarea.value = '';
            localStorage.removeItem(JD_STORAGE_KEY);
            clearBtn.style.display = 'none';
            if (notice) notice.style.display = 'none';
            showToast('Job description cleared', 'info', 2000);
        });
    }
}

/* ═══════════════════════════════════════════
   Input Mode Toggle
═══════════════════════════════════════════ */
document.querySelectorAll('.toggle-btn').forEach(btn => {
    btn.addEventListener('click', function () {
        const target = this.dataset.target;
        const group = this.closest('.form-group');
        group.querySelectorAll('.toggle-btn').forEach(b => b.classList.remove('active'));
        this.classList.add('active');
        group.querySelectorAll('.input-mode').forEach(m => (m.style.display = 'none'));
        document.getElementById(target).style.display = 'block';
    });
});

/* ═══════════════════════════════════════════
   Drag & Drop and Multi-File Queue
═══════════════════════════════════════════ */
let selectedResumeFiles = [];

function renderResumeFileQueue() {
    const queueWrap = document.getElementById('resumeFileQueue');
    const dropZone = document.getElementById('resumeDropZone');
    const listEl = document.getElementById('resumeFileList');
    const countEl = document.getElementById('fileQueueCount');
    const btnText = document.querySelector('#uploadBtn .btn-text');

    if (!queueWrap || !dropZone || !listEl) return;

    if (selectedResumeFiles.length === 0) {
        queueWrap.style.display = 'none';
        dropZone.style.display = 'block';
        if (btnText) btnText.textContent = 'Analyze Resume';
        return;
    }

    dropZone.style.display = 'none';
    queueWrap.style.display = 'block';

    const count = selectedResumeFiles.length;
    countEl.textContent = `${count} PDF file${count > 1 ? 's' : ''} queued`;

    if (btnText) {
        btnText.textContent = count > 1 ? `Analyze ${count} Resumes` : 'Analyze Resume';
    }

    listEl.innerHTML = '';
    selectedResumeFiles.forEach((file, index) => {
        const item = document.createElement('div');
        item.className = 'file-queue-item';
        item.innerHTML = `
            <div class="file-queue-item-info">
                <svg class="file-queue-item-icon" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/>
                </svg>
                <span class="file-queue-item-name" title="${file.name}">${file.name}</span>
                <span class="file-queue-item-size">${formatFileSize(file.size)}</span>
            </div>
            <button type="button" class="file-queue-item-remove" onclick="removeResumeFile(${index})" title="Remove file">×</button>
        `;
        listEl.appendChild(item);
    });
}

function addResumeFiles(fileList) {
    const pdfs = Array.from(fileList).filter(f => f.name.toLowerCase().endsWith('.pdf'));
    if (pdfs.length === 0) {
        showToast('Please select valid PDF files only', 'error');
        return;
    }

    // Add unique files by name
    pdfs.forEach(file => {
        if (!selectedResumeFiles.some(f => f.name === file.name && f.size === file.size)) {
            selectedResumeFiles.push(file);
        }
    });

    renderResumeFileQueue();
}

function removeResumeFile(index) {
    selectedResumeFiles.splice(index, 1);
    renderResumeFileQueue();
}

function clearAllResumeFiles() {
    selectedResumeFiles = [];
    const input = document.getElementById('resumeFileInput');
    if (input) input.value = '';
    renderResumeFileQueue();
}

function triggerMoreFiles() {
    const input = document.getElementById('resumeFileInput');
    if (input) input.click();
}

// JD Drop Zone Setup
const jdDropZone = document.getElementById('jdDropZone');
const jdFileInput = document.getElementById('jobDescriptionFile');
if (jdDropZone && jdFileInput) {
    jdDropZone.addEventListener('dragover', e => { e.preventDefault(); jdDropZone.classList.add('drag-over'); });
    jdDropZone.addEventListener('dragleave', () => jdDropZone.classList.remove('drag-over'));
    jdDropZone.addEventListener('drop', e => {
        e.preventDefault();
        jdDropZone.classList.remove('drag-over');
        const file = e.dataTransfer.files[0];
        if (file) attachJdFile(file);
    });
    jdFileInput.addEventListener('change', e => {
        const file = e.target.files[0];
        if (file) attachJdFile(file);
    });
}

function attachJdFile(file) {
    document.getElementById('jdFileName').textContent = file.name;
    document.getElementById('jdFilePreview').style.display = 'flex';
    document.getElementById('jdDropZone').style.display = 'none';
}

function clearFile(type) {
    if (type === 'jd') {
        document.getElementById('jdFilePreview').style.display = 'none';
        document.getElementById('jdDropZone').style.display = 'block';
        document.getElementById('jobDescriptionFile').value = '';
    } else {
        clearAllResumeFiles();
    }
}

// Resume Drop Zone Setup
const resumeDropZone = document.getElementById('resumeDropZone');
const resumeFileInput = document.getElementById('resumeFileInput');
if (resumeDropZone && resumeFileInput) {
    resumeDropZone.addEventListener('dragover', e => { e.preventDefault(); resumeDropZone.classList.add('drag-over'); });
    resumeDropZone.addEventListener('dragleave', () => resumeDropZone.classList.remove('drag-over'));
    resumeDropZone.addEventListener('drop', e => {
        e.preventDefault();
        resumeDropZone.classList.remove('drag-over');
        if (e.dataTransfer.files && e.dataTransfer.files.length) {
            addResumeFiles(e.dataTransfer.files);
        }
    });
    resumeFileInput.addEventListener('change', e => {
        if (e.target.files && e.target.files.length) {
            addResumeFiles(e.target.files);
        }
    });
}

/* ═══════════════════════════════════════════
   Score Ring & Threshold Visualisation
═══════════════════════════════════════════ */
function animateScoreRing(score) {
    const fill = document.getElementById('scoreRingFill');
    const text = document.getElementById('scoreBadge');
    const tierPill = document.getElementById('scoreTierPill');
    const circ = 175.9; // 2 * π * 28

    const tier = getScoreTier(score);

    fill.style.strokeDashoffset = circ * (1 - score / 10);
    fill.style.stroke = tier.color;
    text.textContent  = score.toFixed(1);
    text.style.color  = tier.color;

    if (tierPill) {
        tierPill.textContent = tier.label;
        tierPill.className = `score-tier-pill ${tier.className}`;
    }
}

/* ═══════════════════════════════════════════
   Display Analysis Result
═══════════════════════════════════════════ */
function displayResult(data) {
    const analysis = data.match_analysis || {
        score: data.score,
        justification: data.justification,
        strengths: data.strengths,
        gaps: data.gaps
    };
    const sd = data.structured_data || {
        candidate_name: data.candidate_name,
        experience_years: data.experience_years,
        education: data.education,
        seniority_level: data.seniority_level,
        work_history_summary: data.work_history_summary,
        projects_summary: data.projects_summary,
        skills: data.skills,
        email: data.email,
        phone: data.phone
    };
    const name = data.candidate_name || sd.candidate_name || 'Unknown';

    // Avatar
    const avatar = document.getElementById('resultAvatar');
    avatar.textContent   = getInitials(name);
    avatar.style.background = avatarColor(name);

    document.getElementById('candidateName').textContent = name;

    // Meta row
    document.getElementById('experience').textContent =
        sd.experience_years > 0 ? `${sd.experience_years} yrs exp` : 'Exp. N/A';
    document.getElementById('education').textContent = sd.education || 'Education N/A';

    const chip = document.getElementById('seniorityChip');
    if (sd.seniority_level) {
        chip.textContent  = sd.seniority_level;
        chip.style.display = 'inline';
    } else {
        chip.style.display = 'none';
    }

    const timeBadge = document.getElementById('screenedTime');
    if (timeBadge) {
        timeBadge.textContent = data.time_ago || 'Screened just now';
        timeBadge.style.display = 'inline';
    }

    // Contact info
    const contactWrap = document.getElementById('resultContact');
    const emailEl = document.getElementById('resultEmail');
    const phoneEl = document.getElementById('resultPhone');
    let hasContact = false;
    if (sd.email) {
        emailEl.textContent = `✉ ${sd.email}`;
        emailEl.style.display = 'inline-flex';
        hasContact = true;
    } else {
        emailEl.style.display = 'none';
    }
    if (sd.phone) {
        phoneEl.textContent = `📞 ${sd.phone}`;
        phoneEl.style.display = 'inline-flex';
        hasContact = true;
    } else {
        phoneEl.style.display = 'none';
    }
    if (contactWrap) {
        contactWrap.style.display = hasContact ? 'flex' : 'none';
    }

    // Score ring & tier
    animateScoreRing(analysis.score);

    // Skills
    const skillsEl = document.getElementById('skillsList');
    skillsEl.innerHTML = '';
    if (sd.skills && sd.skills.length) {
        sd.skills.forEach(s => {
            const tag = document.createElement('span');
            tag.className   = 'skill-tag';
            tag.textContent = s;
            skillsEl.appendChild(tag);
        });
    } else {
        skillsEl.innerHTML = '<span style="color:var(--text-dim);font-size:.8rem;">None detected</span>';
    }

    // Work history
    document.getElementById('workHistory').textContent =
        sd.work_history_summary || 'No work history summary available.';

    // Projects summary
    const projSection = document.getElementById('projectsSection');
    const projSummary = document.getElementById('projectsSummary');
    if (projSection && projSummary) {
        if (sd.projects_summary && sd.projects_summary.trim()) {
            projSummary.textContent = sd.projects_summary;
            projSection.style.display = 'flex';
        } else {
            projSection.style.display = 'none';
        }
    }

    // Justification
    document.getElementById('justification').textContent = analysis.justification;

    // Strengths
    const sl = document.getElementById('strengthsList');
    sl.innerHTML = '';
    (analysis.strengths || []).forEach(s => {
        const li = document.createElement('li');
        li.textContent = s;
        sl.appendChild(li);
    });

    // Gaps
    const gl = document.getElementById('gapsList');
    gl.innerHTML = '';
    (analysis.gaps || []).forEach(g => {
        const li = document.createElement('li');
        li.textContent = g;
        gl.appendChild(li);
    });

    const card = document.getElementById('resultCard');
    card.style.display = 'block';
    card.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

async function loadCandidateDetails(resumeId) {
    try {
        const res = await fetch(`/resume/${resumeId}`);
        if (!res.ok) throw new Error('Could not fetch candidate details');
        const data = await res.json();
        displayResult(data);
    } catch (err) {
        showToast(err.message, 'error');
    }
}

/* ═══════════════════════════════════════════
   Form Submit (Single & Batch Upload)
═══════════════════════════════════════════ */
document.getElementById('uploadForm').addEventListener('submit', async e => {
    e.preventDefault();

    const btn     = document.getElementById('uploadBtn');
    const btnText = btn.querySelector('.btn-text');
    const loader  = btn.querySelector('.loader');
    const btnIcon = btn.querySelector('.btn-icon');

    const originalBtnText = btnText.textContent;
    btn.disabled           = true;
    loader.style.display   = 'inline-block';
    btnIcon.style.display  = 'none';

    try {
        const formData = new FormData();

        // Job description
        const jdTextActive = document.getElementById('jdText').style.display !== 'none';
        if (jdTextActive) {
            const txt = document.getElementById('jobDescriptionText').value.trim();
            if (!txt) throw new Error('Please enter a job description');
            formData.append('job_description', txt);
        } else {
            const file = document.getElementById('jobDescriptionFile').files[0];
            if (!file) throw new Error('Please upload a job description file');
            formData.append('job_description_file', file);
        }

        // Resume: Single file, Multi-file batch, or Text mode
        const resumeFileActive = document.getElementById('resumeFile').style.display !== 'none';
        
        if (resumeFileActive) {
            if (selectedResumeFiles.length === 0) {
                throw new Error('Please select at least one resume PDF file');
            }

            if (selectedResumeFiles.length === 1) {
                // Single PDF
                btnText.textContent = 'Analyzing candidate…';
                formData.append('file', selectedResumeFiles[0]);

                const res = await fetch('/upload-resume', { method: 'POST', body: formData });
                if (!res.ok) {
                    const err = await res.json().catch(() => ({ detail: 'Upload failed' }));
                    throw new Error(err.detail || 'Upload failed');
                }

                const data = await res.json();
                displayResult(data);
                showToast(`${data.candidate_name} scored ${data.match_analysis.score.toFixed(1)}/10`, 'success');
                clearAllResumeFiles();

            } else {
                // Batch multi-PDF upload
                const total = selectedResumeFiles.length;
                btnText.textContent = `Screening ${total} candidates…`;

                selectedResumeFiles.forEach(file => {
                    formData.append('files', file);
                });

                const res = await fetch('/batch-upload', { method: 'POST', body: formData });
                if (!res.ok) {
                    const err = await res.json().catch(() => ({ detail: 'Batch upload failed' }));
                    throw new Error(err.detail || 'Batch upload failed');
                }

                const data = await res.json();
                if (data.candidates && data.candidates.length > 0) {
                    // Display top ranked candidate
                    displayResult(data.candidates[0]);
                    showToast(
                        `Screened ${data.total_processed} candidates! Top fit: ${data.candidates[0].candidate_name} (${data.candidates[0].score}/10)`,
                        'success',
                        4500
                    );
                }

                if (data.failed_files && data.failed_files.length > 0) {
                    showToast(`${data.failed_files.length} file(s) could not be processed`, 'warning', 4000);
                }

                clearAllResumeFiles();
            }

        } else {
            // Text Resume mode
            const txt = document.getElementById('resumeTextInput').value.trim();
            if (!txt) throw new Error('Please enter resume text');
            btnText.textContent = 'Analyzing resume…';
            formData.append('resume_text', txt);

            const res = await fetch('/upload-resume', { method: 'POST', body: formData });
            if (!res.ok) {
                const err = await res.json().catch(() => ({ detail: 'Upload failed' }));
                throw new Error(err.detail || 'Upload failed');
            }

            const data = await res.json();
            displayResult(data);
            showToast(`${data.candidate_name} scored ${data.match_analysis.score.toFixed(1)}/10`, 'success');
        }

        // Refresh candidate leaderboard
        setTimeout(loadShortlisted, 600);

    } catch (err) {
        showToast(err.message, 'error');
    } finally {
        btn.disabled           = false;
        btnText.textContent    = selectedResumeFiles.length > 1 ? `Analyze ${selectedResumeFiles.length} Resumes` : 'Analyze Resume';
        loader.style.display   = 'none';
        btnIcon.style.display  = 'inline';
    }
});

/* ═══════════════════════════════════════════
   Candidate Card
═══════════════════════════════════════════ */
function createCandidateCard(candidate, rank) {
    const card    = document.createElement('div');
    card.className = 'candidate-card';
    card.setAttribute('role', 'button');
    card.setAttribute('tabindex', '0');
    card.title = 'Click to view candidate details';

    const initials  = getInitials(candidate.candidate_name);
    const bgColor   = avatarColor(candidate.candidate_name);
    const color     = scoreColor(candidate.score);
    const tier      = getScoreTier(candidate.score);
    const barWidth  = `${Math.round(candidate.score * 10)}%`;
    const exp       = candidate.experience_years > 0 ? `${candidate.experience_years} yrs` : '—';
    const edu       = candidate.education || '—';
    const timeAgo   = candidate.time_ago || '';
    const seniority = candidate.seniority_level
        ? `<span class="candidate-seniority">${candidate.seniority_level}</span>`
        : '';

    let rankClass = '';
    if (rank === 1) rankClass = 'rank-1';
    else if (rank === 2) rankClass = 'rank-2';
    else if (rank === 3) rankClass = 'rank-3';

    const chips = (candidate.skills || []).slice(0, 4)
        .map(s => `<span class="skill-tag">${s}</span>`).join('');

    card.innerHTML = `
        <div class="candidate-rank-row">
            <div class="candidate-rank ${rankClass}">#${rank}</div>
            ${timeAgo ? `<span class="candidate-time">${timeAgo}</span>` : ''}
        </div>
        <div class="candidate-top">
            <div class="candidate-avatar" style="background:${bgColor}">${initials}</div>
            <div class="candidate-info-block">
                <div class="candidate-name-row">
                    <span class="candidate-name-text">${candidate.candidate_name}</span>
                    ${seniority}
                </div>
                <div class="candidate-sub">${exp} · ${edu}</div>
            </div>
        </div>
        <div class="score-bar-row">
            <div class="score-bar-bg">
                <div class="score-bar-fill" style="width:${barWidth}; background:${color};"></div>
            </div>
            <span class="score-num" style="color:${color}">${candidate.score.toFixed(1)}</span>
            <span class="candidate-tier-pill ${tier.className}">${tier.label}</span>
        </div>
        ${chips ? `<div class="candidate-chips">${chips}</div>` : ''}
    `;

    card.addEventListener('click', () => {
        if (candidate.id) loadCandidateDetails(candidate.id);
    });

    return card;
}

/* ═══════════════════════════════════════════
   Load Leaderboard + Update Stats
═══════════════════════════════════════════ */
async function loadShortlisted() {
    const minScore = parseFloat(document.getElementById('minScore').value) || 0;

    try {
        // Fetch all candidates (min=0) so we can compute stats and filter locally
        const res  = await fetch('/shortlisted?min_score=0');
        const data = await res.json();
        const all  = data.candidates || [];
        const shown = all.filter(c => c.score >= minScore);

        // Update leaderboard list
        const list = document.getElementById('shortlistedList');
        if (!shown.length) {
            list.innerHTML = `
                <div class="empty-state">
                    <div class="empty-icon">
                        <svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round">
                            <path d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/>
                        </svg>
                    </div>
                    <p>No candidates match</p>
                    <span>Try lowering the minimum score</span>
                </div>`;
        } else {
            list.innerHTML = '';
            shown.forEach((c, i) => list.appendChild(createCandidateCard(c, i + 1)));
        }

        // Update stat counters
        const total = all.length;
        const shortlisted = shown.length;
        const avg = total > 0
            ? all.reduce((s, c) => s + c.score, 0) / total : 0;
        const top = total > 0
            ? Math.max(...all.map(c => c.score)) : 0;

        animateCounter('totalResumes',     total,       0);
        animateCounter('avgScore',         avg,         1);
        animateCounter('shortlistedCount', shortlisted, 0);
        animateCounter('topScore',         top,         1);

    } catch (err) {
        console.error('Error loading candidates:', err);
    }
}

/* ═══════════════════════════════════════════
   Counter Animation (rAF-based)
═══════════════════════════════════════════ */
function animateCounter(id, end, decimals = 0, duration = 750) {
    const el = document.getElementById(id);
    if (!el) return;
    const start     = parseFloat(el.textContent) || 0;
    if (start === end) { el.textContent = end.toFixed(decimals); return; }
    const startTime = performance.now();

    function tick(now) {
        const p      = Math.min((now - startTime) / duration, 1);
        const eased  = p < 0.5 ? 2*p*p : -1+(4-2*p)*p; // ease-in-out quad
        el.textContent = (start + (end - start) * eased).toFixed(decimals);
        if (p < 1) requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
}

/* ═══════════════════════════════════════════
   CSV Export
═══════════════════════════════════════════ */
async function exportCsvReport() {
    const minScore = parseFloat(document.getElementById('minScore').value) || 0;
    try {
        showToast('Preparing CSV report…', 'info', 2000);
        const res = await fetch(`/export-csv?min_score=${minScore}`);
        if (!res.ok) throw new Error('Failed to export CSV report');

        const blob = await res.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.style.display = 'none';
        a.href = url;

        const disposition = res.headers.get('content-disposition');
        let filename = 'candidates_screening_report.csv';
        if (disposition && disposition.includes('filename=')) {
            filename = disposition.split('filename=')[1].replace(/["']/g, '').trim();
        }
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        a.remove();

        showToast('Candidates report exported successfully!', 'success');
    } catch (err) {
        showToast(err.message || 'Error exporting CSV', 'error');
    }
}

/* ═══════════════════════════════════════════
   Init
═══════════════════════════════════════════ */
document.addEventListener('DOMContentLoaded', () => {
    initJdPersistence();
    loadShortlisted();
});