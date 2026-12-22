// Terminal commands list and data
const HELP_TEXT = `
Available commands:
  <span class="highlight">profile</span>        - Display basic intro & contact details
  <span class="highlight">education</span>      - Show educational qualification & academic path
  <span class="highlight">experience</span>     - Detail work experience & roles
  <span class="highlight">projects</span>       - List key mechanical, cloud & AI/ML projects (10 per page)
  <span class="highlight">skills</span>         - Show technical skills & tool proficiencies
  <span class="highlight">certificates</span>   - View professional licenses & certifications (alias: <span class="highlight">certification</span>, <span class="highlight">certifications</span>)
  <span class="highlight">contact</span>        - Send a message to Shivesh via interactive shell
  <span class="highlight">clear</span>          - Clear the terminal screen
  <span class="highlight">help</span>           - Show this menu
`;

// Terminal elements
const terminalBody = document.getElementById('terminal-body');
const terminalInput = document.getElementById('terminal-input');
const terminalOutput = document.getElementById('terminal-output');
const autocompleteSuggestion = document.getElementById('autocomplete-suggestion');

// State variables
let commandHistory = [];
let historyIndex = -1;
const COMMANDS = ['help', 'profile', 'education', 'experience', 'projects', 'skills', 'certificates', 'certification', 'certifications', 'contact', 'clear', 'next'];

// Interactive Contact Form State
let contactState = {
    active: false,
    step: 0,
    name: '',
    email: '',
    message: ''
};

// Pagination state for projects and certificates
let activePagedSection = null; // 'projects' | 'certificates'
let projectPageState = {
    currentPage: 1,
    limit: 10,
    hasMore: false
};
let certPageState = {
    currentPage: 1,
    limit: 8,
    hasMore: false
};

function escapeHtml(value) {
    if (value === null || value === undefined) return '';
    return String(value)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

// Autocomplete logic
terminalInput.addEventListener('input', () => {
    const val = terminalInput.value.toLowerCase().trim();
    if (contactState.active || !val) {
        autocompleteSuggestion.textContent = '';
        return;
    }

    const match = COMMANDS.find(cmd => cmd.startsWith(val));
    if (match && match !== val) {
        const remaining = match.substring(val.length);
        autocompleteSuggestion.textContent = terminalInput.value + remaining;
    } else {
        autocompleteSuggestion.textContent = '';
    }
});

// Event listener for inputs
terminalInput.addEventListener('keydown', (e) => {
    if (e.key === 'Tab') {
        e.preventDefault();
        if (autocompleteSuggestion.textContent) {
            terminalInput.value = autocompleteSuggestion.textContent;
            autocompleteSuggestion.textContent = '';
        }
    } else if (e.key === 'Enter') {
        const val = terminalInput.value;
        executeCommand(val);
        terminalInput.value = '';
        autocompleteSuggestion.textContent = '';
    } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        if (commandHistory.length > 0) {
            if (historyIndex === -1) historyIndex = commandHistory.length;
            historyIndex = Math.max(0, historyIndex - 1);
            terminalInput.value = commandHistory[historyIndex];
        }
    } else if (e.key === 'ArrowDown') {
        e.preventDefault();
        if (commandHistory.length > 0) {
            if (historyIndex !== -1) {
                historyIndex = Math.min(commandHistory.length - 1, historyIndex + 1);
                terminalInput.value = commandHistory[historyIndex];
            }
        }
    }
});

function runQuickCommand(cmd) {
    terminalInput.value = cmd;
    executeCommand(cmd);
    terminalInput.value = '';
    autocompleteSuggestion.textContent = '';
}

function isInstant() {
    const speedOptions = document.getElementsByName('speed');
    for (let option of speedOptions) {
        if (option.checked && option.value === 'instant') return true;
    }
    return false;
}

function createCommandBlock(promptCmd, initialHtml = '') {
    const cmdLine = document.createElement('div');
    cmdLine.className = 'output-line';

    const promptUser = document.createElement('span');
    promptUser.className = 'prompt-user';
    promptUser.textContent = contactState.active ? `contact-wizard [step ${contactState.step}/3]:` : 'guest@shivesh-portfolio:~$';

    const entered = document.createElement('span');
    entered.className = 'command-entered';
    entered.textContent = promptCmd;

    cmdLine.appendChild(promptUser);
    cmdLine.appendChild(entered);
    terminalOutput.appendChild(cmdLine);

    const content = document.createElement('div');
    content.className = 'output-content';
    if (initialHtml) {
        content.innerHTML = initialHtml;
    }
    terminalOutput.appendChild(content);
    terminalBody.scrollTop = terminalBody.scrollHeight;
    return content;
}

function renderHtml(content, htmlResponse) {
    if (isInstant()) {
        content.innerHTML = htmlResponse;
        terminalBody.scrollTop = terminalBody.scrollHeight;
    } else {
        typeWriterHTML(content, htmlResponse);
    }
}

function appendOutput(promptCmd, htmlResponse) {
    const content = createCommandBlock(promptCmd);
    renderHtml(content, htmlResponse);
}

function typeWriterHTML(element, htmlString) {
    let index = 0;
    let currentText = '';

    const interval = setInterval(() => {
        if (index >= htmlString.length) {
            clearInterval(interval);
            terminalBody.scrollTop = terminalBody.scrollHeight;
            return;
        }

        if (htmlString[index] === '<') {
            const endTag = htmlString.indexOf('>', index);
            if (endTag !== -1) {
                currentText += htmlString.substring(index, endTag + 1);
                index = endTag + 1;
            } else {
                currentText += htmlString[index];
                index++;
            }
        } else {
            currentText += htmlString[index];
            index++;
        }

        element.innerHTML = currentText;
        terminalBody.scrollTop = terminalBody.scrollHeight;
    }, 5);
}

function executeCommand(rawCmd) {
    const cmd = rawCmd.trim();
    if (!cmd && !contactState.active) return;

    if (!contactState.active) {
        commandHistory.push(cmd);
        historyIndex = -1;
    }

    if (contactState.active) {
        handleContactWizard(cmd);
        return;
    }

    const parsed = cmd.toLowerCase();

    switch (parsed) {
        case 'help':
            appendOutput(cmd, HELP_TEXT);
            break;
        case 'profile':
            fetchAndRender(cmd, '/api/profile', 'profile', formatProfile);
            break;
        case 'education':
            fetchAndRender(cmd, '/api/education', 'education history', formatEducation);
            break;
        case 'experience':
            fetchAndRender(cmd, '/api/experience', 'experience records', formatExperience);
            break;
        case 'projects':
            fetchAndShowProjects(cmd, 1);
            break;
        case 'skills':
            fetchAndRender(cmd, '/api/skills', 'skills matrix', formatSkills);
            break;
        case 'certificates':
        case 'certification':
        case 'certifications':
            fetchAndShowCertificates(cmd, 1);
            break;
        case 'next':
            if (activePagedSection === 'projects' && projectPageState.hasMore) {
                fetchAndShowProjects(cmd, projectPageState.currentPage + 1);
            } else if (activePagedSection === 'certificates' && certPageState.hasMore) {
                fetchAndShowCertificates(cmd, certPageState.currentPage + 1);
            } else if (projectPageState.hasMore) {
                fetchAndShowProjects(cmd, projectPageState.currentPage + 1);
            } else if (certPageState.hasMore) {
                fetchAndShowCertificates(cmd, certPageState.currentPage + 1);
            } else {
                appendOutput(cmd, '<span class="error-text">No more pages available.</span>');
            }
            break;
        case 'clear':
            terminalOutput.innerHTML = '';
            break;
        case 'contact':
            startContactWizard();
            break;
        default:
            appendOutput(cmd, `<span class="error-text">Command not found: '${escapeHtml(cmd)}'. Type 'help' for options.</span>`);
    }
}

function fetchAndRender(cmd, endpoint, label, formatter) {
    const content = createCommandBlock(cmd, `<p class="highlight">Querying CockroachDB mainframe for ${escapeHtml(label)}...</p>`);
    fetch(endpoint)
        .then(res => {
            if (!res.ok) throw new Error(`HTTP ${res.status}`);
            return res.json();
        })
        .then(data => {
            renderHtml(content, formatter(data));
        })
        .catch(() => {
            content.innerHTML = `<p class="error-text">✗ ERROR: Failed to retrieve ${escapeHtml(label)} from database.</p>`;
        });
}

function formatProfile(p) {
    const linkedin = p.linkedin_url
        ? `<p><strong>LinkedIn:</strong> <a href="${escapeHtml(p.linkedin_url)}" target="_blank" class="highlight">${escapeHtml(p.linkedin_url.replace(/^https?:\/\/(www\.)?/, ''))}</a></p>`
        : '';
    const github = p.github_url
        ? `<p><strong>GitHub:</strong> <a href="${escapeHtml(p.github_url)}" target="_blank" class="highlight">${escapeHtml(p.github_url.replace(/^https?:\/\/(www\.)?/, ''))}</a></p>`
        : '';
    return `
        <p class="section-title">${escapeHtml(p.full_name)} - ${escapeHtml(p.headline)}</p>
        <p>${escapeHtml(p.bio)}</p>
        ${p.location ? `<p><strong>Location:</strong> ${escapeHtml(p.location)}</p>` : ''}
        ${p.email ? `<p><strong>Email:</strong> ${escapeHtml(p.email)}</p>` : ''}
        ${p.phone ? `<p><strong>Phone:</strong> ${escapeHtml(p.phone)}</p>` : ''}
        ${linkedin}
        ${github}
        ${p.vision ? `<p><strong>Vision:</strong> ${escapeHtml(p.vision)}</p>` : ''}
    `;
}

function formatEducation(data) {
    const items = data.education || [];
    let html = '<p class="section-title">Education History</p>';
    items.forEach(item => {
        html += `<div class="card">
            <div class="card-title">${escapeHtml(item.degree)}</div>
            <div class="card-subtitle">${escapeHtml(item.institution)}${item.period ? ` | ${escapeHtml(item.period)}` : ''}</div>
            ${item.cgpa_or_grade ? `<p>${escapeHtml(item.cgpa_or_grade)}</p>` : ''}
            ${item.details ? `<p>${escapeHtml(item.details)}</p>` : ''}
        </div>`;
    });
    return html;
}

function formatExperience(data) {
    const items = data.experience || [];
    let html = '<p class="section-title">Professional Experience</p>';
    items.forEach(item => {
        const highlights = Array.isArray(item.highlights) ? item.highlights : [];
        const bullets = highlights.map(h => `<p>• ${escapeHtml(h)}</p>`).join('');
        html += `<div class="card">
            <div class="card-title">${escapeHtml(item.role)}</div>
            <div class="card-subtitle">${escapeHtml(item.company)}${item.period_location ? ` | ${escapeHtml(item.period_location)}` : ''}</div>
            ${bullets}
        </div>`;
    });
    return html;
}

function fetchAndShowProjects(cmd, page = 1) {
    activePagedSection = 'projects';
    projectPageState.currentPage = page;
    const content = createCommandBlock(cmd, `<p class="highlight">Querying CockroachDB project cache (Page ${page})...</p>`);

    fetch(`/api/projects?page=${page}&limit=${projectPageState.limit}`)
        .then(res => {
            if (!res.ok) throw new Error(`HTTP ${res.status}`);
            return res.json();
        })
        .then(data => {
            projectPageState.hasMore = Boolean(data.has_more);
            const items = data.projects || [];
            const totalPages = Math.max(1, Math.ceil((data.total || items.length) / (data.limit || projectPageState.limit)));
            let html = `<p class="section-title">Key Projects (Page ${data.page} of ${totalPages} | Total: ${data.total})</p>`;

            items.forEach(item => {
                const links = [];
                if (item.repo_url) links.push(`<a href="${escapeHtml(item.repo_url)}" target="_blank" class="highlight">[Repo]</a>`);
                if (item.demo_url) links.push(`<a href="${escapeHtml(item.demo_url)}" target="_blank" class="highlight">[Demo]</a>`);
                const highlights = Array.isArray(item.highlights) ? item.highlights : [];
                const bullets = highlights.map(h => `<p>• ${escapeHtml(h)}</p>`).join('');
                html += `<div class="card">
                    <div class="card-title">${escapeHtml(item.title)} ${links.join(' ')}</div>
                    ${item.category || item.period ? `<div class="card-subtitle">${escapeHtml([item.category, item.period].filter(Boolean).join(' | '))}</div>` : ''}
                    <p>${escapeHtml(item.description)}</p>
                    ${item.objective ? `<p><strong>Objective:</strong> ${escapeHtml(item.objective)}</p>` : ''}
                    ${bullets}
                    ${item.skills ? `<p><strong>Tech Stack:</strong> ${escapeHtml(item.skills)}</p>` : ''}
                </div>`;
            });

            if (data.has_more) {
                html += `<p class="tip">Type <span class="highlight">next</span> or click <a href="#" class="highlight" onclick="event.preventDefault(); activePagedSection='projects'; runQuickCommand('next');">[Next Page]</a> to load remaining projects.</p>`;
            } else {
                html += '<p class="tip">End of project registry.</p>';
            }

            renderHtml(content, html);
        })
        .catch(() => {
            content.innerHTML = '<p class="error-text">✗ ERROR: Failed to retrieve projects from database.</p>';
        });
}

function formatSkills(data) {
    const items = data.skills || [];
    let html = '<p class="section-title">Skills & Expertise</p>';
    html += '<div class="table-container"><table class="terminal-table"><thead><tr><th>Category</th><th>Tools & Technologies</th></tr></thead><tbody>';
    items.forEach(item => {
        html += `<tr><td><strong>${escapeHtml(item.category)}</strong></td><td>${escapeHtml(item.tools)}</td></tr>`;
    });
    html += '</tbody></table></div>';
    return html;
}

function fetchAndShowCertificates(cmd, page = 1) {
    activePagedSection = 'certificates';
    certPageState.currentPage = page;
    const content = createCommandBlock(cmd, `<p class="highlight">Querying mainframe database for certifications (Page ${page})...</p>`);

    fetch(`/api/certificates?page=${page}&limit=${certPageState.limit}`)
        .then(response => {
            if (!response.ok) throw new Error(`HTTP ${response.status}`);
            return response.json();
        })
        .then(data => {
            certPageState.hasMore = Boolean(data.has_more);

            let html = `<p class="section-title">Licenses & Certifications (Page ${data.page} of ${Math.max(1, Math.ceil(data.total / data.limit))} | Total: ${data.total})</p>`;
            html += '<div class="table-container"><table class="terminal-table">';
            html += '<thead><tr><th>Certification Title</th><th>Issuer</th><th>Date</th><th>Skills Covered</th></tr></thead><tbody>';

            data.certificates.forEach(c => {
                const credId = c.credential_id ? `ID: ${escapeHtml(c.credential_id)}` : '';
                const credUrl = c.credential_url ? `<a href="${escapeHtml(c.credential_url)}" target="_blank" class="highlight">[Verify]</a>` : '';
                const credMeta = [credId, credUrl].filter(Boolean).join(' ');
                const credSuffix = credMeta ? `<br><span class="tip" style="font-size:10px;">${credMeta}</span>` : '';
                const dateCol = c.expiry_date ? `${escapeHtml(c.date_issued)}<br><span class="tip" style="font-size:10px;">Exp: ${escapeHtml(c.expiry_date)}</span>` : escapeHtml(c.date_issued);
                html += `<tr>
                    <td><strong>${escapeHtml(c.title)}</strong>${credSuffix}</td>
                    <td>${escapeHtml(c.issuer)}</td>
                    <td>${dateCol}</td>
                    <td><span class="highlight">${escapeHtml(c.skills || 'N/A')}</span></td>
                </tr>`;
            });

            html += '</tbody></table></div>';

            if (data.has_more) {
                html += `<p class="tip">Type <span class="highlight">next</span> or click <a href="#" class="highlight" onclick="event.preventDefault(); activePagedSection='certificates'; runQuickCommand('next');">[Next Page]</a> to load more certifications.</p>`;
            } else {
                html += '<p class="tip">All credentials successfully verified against public registrars.</p>';
            }

            renderHtml(content, html);
        })
        .catch(() => {
            content.innerHTML = '<p class="error-text">✗ ERROR: Failed to retrieve certification database. Mainframe offline.</p>';
        });
}

// Interactive contact form implementation
function startContactWizard() {
    contactState.active = true;
    contactState.step = 1;
    contactState.name = '';
    contactState.email = '';
    contactState.message = '';

    appendOutput('contact', `
        <p class="section-title">Interactive Contact Portal</p>
        <p>You have entered the communication wizard. Enter 'exit' at any time to cancel.</p>
        <p class="highlight">Please enter your Name:</p>
    `);
    terminalInput.placeholder = 'Enter your name...';
}

function handleContactWizard(input) {
    const clean = input.trim();

    if (clean.toLowerCase() === 'exit') {
        contactState.active = false;
        appendOutput(input, '<span class="error-text">Contact wizard aborted.</span>');
        terminalInput.placeholder = 'Type a command...';
        return;
    }

    if (contactState.step === 1) {
        if (!clean) {
            appendOutput('', '<span class="error-text">Name cannot be empty. Please enter your Name:</span>');
            return;
        }
        contactState.name = clean;
        contactState.step = 2;
        appendOutput(input, '<p class="highlight">Please enter your Email:</p>');
        terminalInput.placeholder = 'Enter your email...';
    } else if (contactState.step === 2) {
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        if (!emailRegex.test(clean)) {
            appendOutput(clean, '<span class="error-text">Invalid email format. Please enter your Email:</span>');
            return;
        }
        contactState.email = clean;
        contactState.step = 3;
        appendOutput(input, '<p class="highlight">Please enter your Message:</p>');
        terminalInput.placeholder = 'Enter your message...';
    } else if (contactState.step === 3) {
        if (!clean) {
            appendOutput('', '<span class="error-text">Message cannot be empty. Please enter your Message:</span>');
            return;
        }
        contactState.message = clean;
        appendOutput(input, '<p class="highlight">Submitting your message to mainframe...</p>');

        fetch('/api/contact', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                name: contactState.name,
                email: contactState.email,
                message: contactState.message
            })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                appendOutput('', `<p class="success-text">✓ SUCCESS: Connection established. Message delivered.</p>`);
            } else {
                appendOutput('', `<p class="error-text">✗ ERROR: Delivery failed. Details: ${escapeHtml(data.error || 'Unknown error')}</p>`);
            }
            contactState.active = false;
            terminalInput.placeholder = 'Type a command...';
        })
        .catch(() => {
            appendOutput('', `<p class="error-text">✗ ERROR: Network failure. Please try again later.</p>`);
            contactState.active = false;
            terminalInput.placeholder = 'Type a command...';
        });
    }
}
