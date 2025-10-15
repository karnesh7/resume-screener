// File input display
document.getElementById('resumeFile').addEventListener('change', function(e) {
    const fileName = e.target.files[0]?.name || 'No file chosen';
    document.querySelector('.file-name').textContent = fileName;
});

// Upload form handler
document.getElementById('uploadForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const form = e.target;
    const formData = new FormData(form);
    const uploadBtn = document.getElementById('uploadBtn');
    const btnText = uploadBtn.querySelector('.btn-text');
    const loader = uploadBtn.querySelector('.loader');
    
    // Show loading state
    uploadBtn.disabled = true;
    btnText.textContent = 'Analyzing...';
    loader.style.display = 'inline-block';
    
    try {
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
        form.reset();
        document.querySelector('.file-name').textContent = 'No file chosen';
        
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
