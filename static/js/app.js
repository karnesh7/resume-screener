// Toggle between text and file input
document.querySelectorAll('.toggle-btn').forEach(btn => {
    btn.addEventListener('click', function() {
        const target = this.dataset.target;
        const parent = this.closest('.form-group');
        
        // Update button states
        parent.querySelectorAll('.toggle-btn').forEach(b => b.classList.remove('active'));
        this.classList.add('active');
        
        // Show/hide input modes
        parent.querySelectorAll('.input-mode').forEach(mode => {
            mode.style.display = 'none';
        });
        document.getElementById(target).style.display = 'block';
    });
});

// File input display handlers
document.getElementById('resumeFileInput')?.addEventListener('change', function(e) {
    const fileName = e.target.files[0]?.name || 'No file chosen';
    document.getElementById('resumeFileName').textContent = fileName;
});

document.getElementById('jobDescriptionFile')?.addEventListener('change', function(e) {
    const fileName = e.target.files[0]?.name || 'No file chosen';
    this.nextElementSibling.textContent = fileName;
});

// Upload form handler with dual input support
document.getElementById('uploadForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const uploadBtn = document.getElementById('uploadBtn');
    const btnText = uploadBtn.querySelector('.btn-text');
    const loader = uploadBtn.querySelector('.loader');
    
    // Show loading state
    uploadBtn.disabled = true;
    btnText.textContent = 'Analyzing...';
    loader.style.display = 'inline-block';
    
    try {
        const formData = new FormData();
        
        // Handle Job Description (text OR file)
        const jdTextActive = document.getElementById('jdText').style.display !== 'none';
        if (jdTextActive) {
            const jdText = document.getElementById('jobDescriptionText').value.trim();
            if (!jdText) {
                throw new Error('Please enter a job description');
            }
            formData.append('job_description', jdText);
        } else {
            const jdFile = document.getElementById('jobDescriptionFile').files[0];
            if (!jdFile) {
                throw new Error('Please upload a job description file');
            }
            formData.append('job_description_file', jdFile);
        }
        
        // Handle Resume (file OR text)
        const resumeFileActive = document.getElementById('resumeFile').style.display !== 'none';
        if (resumeFileActive) {
            const resumeFile = document.getElementById('resumeFileInput').files[0];
            if (!resumeFile) {
                throw new Error('Please upload a resume file');
            }
            formData.append('file', resumeFile);
        } else {
            const resumeText = document.getElementById('resumeTextInput').value.trim();
            if (!resumeText) {
                throw new Error('Please enter resume text');
            }
            formData.append('resume_text', resumeText);
        }
        
        const response = await fetch('/upload-resume', {
            method: 'POST',
            body: formData
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Upload failed');
        }
        
        const data = await response.json();
        displayResult(data);
        
        // Refresh shortlisted candidates
        setTimeout(() => loadShortlisted(), 1000);
        
        // Reset form
        document.getElementById('uploadForm').reset();
        document.getElementById('resumeFileName').textContent = 'No file chosen';
        document.querySelectorAll('.file-name').forEach(el => el.textContent = 'No file chosen');
        
    } catch (error) {
        alert('Error: ' + error.message);
    } finally {
        uploadBtn.disabled = false;
        btnText.textContent = 'Analyze Resume';
        loader.style.display = 'none';
    }
});

// Display analysis result
function displayResult(data) {
    const resultCard = document.getElementById('resultCard');
    const matchAnalysis = data.match_analysis;
    const structuredData = data.structured_data;
    
    // Show result card
    resultCard.style.display = 'block';
    resultCard.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    
    // Set candidate name
    document.getElementById('candidateName').textContent = data.candidate_name;
    
    // Set score with color coding
    const scoreBadge = document.getElementById('scoreBadge');
    scoreBadge.textContent = matchAnalysis.score.toFixed(1);
    scoreBadge.className = 'score-badge';
    if (matchAnalysis.score >= 7.5) {
        scoreBadge.classList.add('high');
    } else if (matchAnalysis.score >= 5) {
        scoreBadge.classList.add('medium');
    } else {
        scoreBadge.classList.add('low');
    }
    
    // Set structured data
    document.getElementById('experience').textContent = 
        structuredData.experience_years > 0 
            ? `${structuredData.experience_years} years` 
            : 'Not specified';
    document.getElementById('education').textContent = structuredData.education;
    
    // Display skills
    const skillsList = document.getElementById('skillsList');
    skillsList.innerHTML = '';
    if (structuredData.skills && structuredData.skills.length > 0) {
        structuredData.skills.forEach(skill => {
            const skillTag = document.createElement('span');
            skillTag.className = 'skill-tag';
            skillTag.textContent = skill;
            skillsList.appendChild(skillTag);
        });
    } else {
        skillsList.innerHTML = '<span style="color: #999;">No skills extracted</span>';
    }
    
    // Set justification
    document.getElementById('justification').textContent = matchAnalysis.justification;
    
    // Set strengths
    const strengthsList = document.getElementById('strengthsList');
    strengthsList.innerHTML = '';
    matchAnalysis.strengths.forEach(strength => {
        const li = document.createElement('li');
        li.textContent = strength;
        strengthsList.appendChild(li);
    });
    
    // Set gaps
    const gapsList = document.getElementById('gapsList');
    gapsList.innerHTML = '';
    matchAnalysis.gaps.forEach(gap => {
        const li = document.createElement('li');
        li.textContent = gap;
        gapsList.appendChild(li);
    });
}

// Load shortlisted candidates
async function loadShortlisted() {
    const minScore = document.getElementById('minScore').value;
    
    try {
        const response = await fetch(`/shortlisted?min_score=${minScore}`);
        const data = await response.json();
        
        const listContainer = document.getElementById('shortlistedList');
        
        if (data.candidates.length === 0) {
            listContainer.innerHTML = '<p class="empty-state">No candidates match the criteria.</p>';
            return;
        }
        
        listContainer.innerHTML = '';
        data.candidates.forEach(candidate => {
            const card = createCandidateCard(candidate);
            listContainer.appendChild(card);
        });
        
    } catch (error) {
        console.error('Error loading shortlisted candidates:', error);
    }
}

// Create candidate card element
function createCandidateCard(candidate) {
    const card = document.createElement('div');
    card.className = 'candidate-card';
    
    const skillsHTML = candidate.skills.slice(0, 5).map(skill => 
        `<span class="skill-tag">${skill}</span>`
    ).join('');
    
    card.innerHTML = `
        <div class="candidate-header">
            <span class="candidate-name">${candidate.candidate_name}</span>
            <span class="candidate-score">${candidate.score}</span>
        </div>
        <div class="candidate-info">
            <strong>File:</strong> ${candidate.filename}
        </div>
        <div class="candidate-info">
            <strong>Experience:</strong> ${candidate.experience_years} years | 
            <strong>Education:</strong> ${candidate.education}
        </div>
        <div class="candidate-info">
            <strong>Justification:</strong> ${candidate.justification}
        </div>
        ${skillsHTML ? `<div class="candidate-skills">${skillsHTML}</div>` : ''}
    `;
    
    return card;
}

// Load shortlisted candidates on page load
document.addEventListener('DOMContentLoaded', () => {
    loadShortlisted();
});
