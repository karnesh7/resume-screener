// ================================================
// Utilities
// ================================================
function showToast(message, type = 'success') {
    const container = document.getElementById('toastContainer');
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `<div class="toast-dot"></div><span>${message}</span>`;
    container.appendChild(toast);
    setTimeout(() => {
        toast.classList.add('toast-out');
        setTimeout(() => toast.remove(), 320);
    }, 3500);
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
    if (score >= 5)   return 'var(--amber)';
    return 'var(--red)';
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
   Drag & Drop
═══════════════════════════════════════════ */
function setupDropZone(zoneId, inputId, previewId, fileNameId) {
    const zone  = document.getElementById(zoneId);
    const input = document.getElementById(inputId);
    if (!zone || !input) return;

    zone.addEventListener('dragover',  e => { e.preventDefault(); zone.classList.add('drag-over'); });
    zone.addEventListener('dragleave', () => zone.classList.remove('drag-over'));
    zone.addEventListener('drop', e => {
        e.preventDefault();
        zone.classList.remove('drag-over');
        const file = e.dataTransfer.files[0];
        if (file) attachFile(file, previewId, fileNameId, zone);
    });
    input.addEventListener('change', e => {
        const file = e.target.files[0];
        if (file) attachFile(file, previewId, fileNameId, zone);
    });
}

function attachFile(file, previewId, fileNameId, zone) {
    document.getElementById(fileNameId).textContent = file.name;
    document.getElementById(previewId).style.display = 'flex';
    zone.style.display = 'none';
}

function clearFile(type) {
    if (type === 'jd') {
        document.getElementById('jdFilePreview').style.display = 'none';
        document.getElementById('jdDropZone').style.display    = 'block';
        document.getElementById('jobDescriptionFile').value    = '';
    } else {
        document.getElementById('resumeFilePreview').style.display = 'none';
        document.getElementById('resumeDropZone').style.display    = 'block';
        document.getElementById('resumeFileInput').value           = '';
    }
}

setupDropZone('jdDropZone',     'jobDescriptionFile', 'jdFilePreview',     'jdFileName');
setupDropZone('resumeDropZone', 'resumeFileInput',    'resumeFilePreview', 'resumeFileName');

/* ═══════════════════════════════════════════
   Score Ring
═══════════════════════════════════════════ */
function animateScoreRing(score) {
    const fill = document.getElementById('scoreRingFill');
    const text = document.getElementById('scoreBadge');
    const circ = 175.9; // 2 * π * 28
    fill.style.strokeDashoffset = circ * (1 - score / 10);
    fill.style.stroke = scoreColor(score);
    text.textContent  = score.toFixed(1);
    text.style.color  = scoreColor(score);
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

    // Score ring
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
   Form Submit
═══════════════════════════════════════════ */
document.getElementById('uploadForm').addEventListener('submit', async e => {
    e.preventDefault();

    const btn     = document.getElementById('uploadBtn');
    const btnText = btn.querySelector('.btn-text');
    const loader  = btn.querySelector('.loader');
    const btnIcon = btn.querySelector('.btn-icon');

    btn.disabled           = true;
    btnText.textContent    = 'Analyzing…';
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

        // Resume
        const resumeFileActive = document.getElementById('resumeFile').style.display !== 'none';
        if (resumeFileActive) {
            const file = document.getElementById('resumeFileInput').files[0];
            if (!file) throw new Error('Please upload a resume PDF');
            formData.append('file', file);
        } else {
            const txt = document.getElementById('resumeTextInput').value.trim();
            if (!txt) throw new Error('Please enter resume text');
            formData.append('resume_text', txt);
        }

        const res = await fetch('/upload-resume', { method: 'POST', body: formData });
        if (!res.ok) {
            const err = await res.json();
            throw new Error(err.detail || 'Upload failed');
        }

        const data = await res.json();
        displayResult(data);
        showToast(
            `${data.candidate_name} — ${data.match_analysis.score.toFixed(1)}/10`,
            'success'
        );

        // Refresh leaderboard after a short delay
        setTimeout(loadShortlisted, 800);

        // Reset file inputs
        clearFile('jd');
        clearFile('resume');

    } catch (err) {
        showToast(err.message, 'error');
    } finally {
        btn.disabled           = false;
        btnText.textContent    = 'Analyze Resume';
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
   Init
═══════════════════════════════════════════ */
document.addEventListener('DOMContentLoaded', loadShortlisted);