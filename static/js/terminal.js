// Terminal commands list and data
const HELP_TEXT = `
Available commands:
  <span class="highlight">profile</span>        - Display basic intro & contact details
  <span class="highlight">education</span>      - Show educational qualification & academic path
  <span class="highlight">experience</span>     - Detail work experience & roles
  <span class="highlight">projects</span>       - List key mechanical & AI/ML projects
  <span class="highlight">skills</span>         - Show technical skills & tool proficiencies
  <span class="highlight">certificates</span>   - View professional licenses & certifications (alias: <span class="highlight">certification</span>, <span class="highlight">certifications</span>)
  <span class="highlight">contact</span>        - Send a message to Shivesh via interactive shell
  <span class="highlight">clear</span>          - Clear the terminal screen
  <span class="highlight">help</span>           - Show this menu
`;

const PROFILE_DATA = `
<p class="section-title">Shivesh Raj - System Design and Architect</p>
<p>I am a Mechanical Engineer passionate about making processes smarter, faster, and more efficient through automation and digital transformation. With hands-on experience in Docker, Kubernetes, CI/CD pipelines, and cloud platforms (OCI & GCP), I specialize in bridging the gap between mechanical systems and cloud-native software solutions.</p>
<p><strong>Location:</strong> Pune, Maharashtra, India</p>
<p><strong>Email:</strong> shiveshraj5902@gmail.com | rajshivesh@yahoo.com</p>
<p><strong>Phone:</strong> +91 6203117487</p>
<p><strong>LinkedIn:</strong> <a href="https://www.linkedin.com/in/shivesh-raj-b14b3b151" target="_blank" class="highlight">linkedin.com/in/shivesh-raj-b14b3b151</a></p>
<p><strong>GitHub:</strong> <a href="https://github.com" target="_blank" class="highlight">github.com (ML & CAD Customization Repos)</a></p>
<p><strong>Vision:</strong> To leverage my engineering background and cloud expertise to drive impactful automation, optimize workflows, and contribute to smarter, more sustainable industries.</p>
`;

const EDUCATION_DATA = `
<p class="section-title">Education History</p>
<div class="card">
    <div class="card-title">Bachelor of Technology in Mechanical Engineering</div>
    <div class="card-subtitle">Shri Mata Vaishno Devi University (SMVDU) | Nov 2020 - Aug 2024</div>
    <p>CGPA: 7.7 / 10.0</p>
    <p>Specialization: Machine Learning integration with CAD automation, Engineering Mechanics, Heat Transfer, Strength of Materials.</p>
</div>
<div class="card">
    <div class="card-title">Intermediate (Science)</div>
    <div class="card-subtitle">Sri Chaitanya Junior College, Ameenpur | July 2018 - March 2020</div>
    <p>Focus: Physics, Chemistry, and Mathematics.</p>
</div>
`;

const EXPERIENCE_DATA = `
<p class="section-title">Professional Experience</p>
<div class="card">
    <div class="card-title">Associate System Architect</div>
    <div class="card-subtitle">Forbes Marshall | Aug 2025 - Present (Pune, India)</div>
    <p>• Responsible for designing systems to automate the Sales and Engineering workflows.</p>
    <p>• Integrating cross-functional teams and deploying containerized applications on OCI Container Instances & Oracle Kubernetes Engine (OKE).</p>
    <p>• Designing dashboards, containerizing Django applications, and benchmarking platform performance.</p>
</div>
<div class="card">
    <div class="card-title">System Architect</div>
    <div class="card-subtitle">Forbes Marshall | May 2025 - Aug 2025 (Pune, India)</div>
    <p>• Designed automated sales-engineering pipelines and integrated containerized applications.</p>
</div>
<div class="card">
    <div class="card-title">Graduate Trainee</div>
    <div class="card-subtitle">Forbes Marshall | Aug 2024 - May 2025 (Pune, India)</div>
    <p>• Analyzed performance data for client plants to benchmark effect of custom engineering designs.</p>
    <p>• Developed several analytics dashboards for the Energy Services Division.</p>
</div>
<div class="card">
    <div class="card-title">Research Assistant</div>
    <div class="card-subtitle">Indian Institute of Technology (IIT), Guwahati | Jul 2022 - Nov 2022</div>
    <p>• Calculated and optimized stiffness of mechanical materials with different degrees of freedom using Python and finite element data.</p>
</div>
<div class="card">
    <div class="card-title">ML Developer Intern</div>
    <div class="card-subtitle">NVIDIA | Oct 2021 - Feb 2022</div>
    <p>• Developed AI models related to scientific papers to test and showcase for prior GPU Technology Conference (GTC) events.</p>
</div>
`;

const PROJECTS_DATA = `
<p class="section-title">Key Projects</p>
<div class="card">
    <div class="card-title">Sample Webapp (Engineering Dashboard)</div>
    <p>Minimal Django-based dashboard with Docker support. Scaled and deployed on OCI Container Instances, OKE (Oracle Kubernetes), Minikube, and GCP Cloud Run/GKE.</p>
    <p><strong>Skills:</strong> Django, Docker, Kubernetes, GCP, OCI, CI/CD</p>
</div>
<div class="card">
    <div class="card-title">PCB Defect Detector</div>
    <p>Computer Vision model trained to detect defects in PCB boards (mouseholes, missing wires, short circuits). Trained using YOLOv5 under Ultralytics environment.</p>
    <p><strong>Skills:</strong> PyTorch, YOLOv5, OpenCV, Computer Vision</p>
</div>
<div class="card">
    <div class="card-title">Predictive Maintenance Model</div>
    <p>Time-series regression model predicting fluid pressure failures in mechanical systems before the failure date. Developed using TensorFlow.</p>
    <p><strong>Skills:</strong> TensorFlow, Time Series, Data Visualization</p>
</div>
<div class="card">
    <div class="card-title">CAD Query Automation</div>
    <p>CAD model of Bearing Pillow Block built via programmatic scripts using Python's CADQuery module, enabling parametric exports without GUI interaction.</p>
    <p><strong>Skills:</strong> CAD/CAM, Cad Customization, Python</p>
</div>
<div class="card">
    <div class="card-title">Soccer Player Agent (Unity ML Agents)</div>
    <p>Reinforcement learning agent trained to navigate and score in a simulated soccer environment using Unity ML-Agents and PyTorch.</p>
    <p><strong>Skills:</strong> Unity ML-Agents, Reinforcement Learning, PyTorch</p>
</div>
`;

const SKILLS_DATA = `
<p class="section-title">Skills & Expertise</p>
<div class="table-container">
    <table class="terminal-table">
        <thead>
            <tr>
                <th>Category</th>
                <th>Tools & Technologies</th>
            </tr>
        </thead>
        <tbody>
            <tr>
                <td><strong>Cloud & DevOps</strong></td>
                <td>Docker, Kubernetes (OKE, GKE), Jenkins, GitHub Actions, OCI, GCP, CI/CD pipelines</td>
            </tr>
            <tr>
                <td><strong>AI & Machine Learning</strong></td>
                <td>TensorFlow, PyTorch, YOLOv5, RAG (Retrieval-Augmented Gen), NLP, Scikit-learn, Valohai (MLOps)</td>
            </tr>
            <tr>
                <td><strong>CAD/CAM & Engineering</strong></td>
                <td>CADQuery, FreeCAD, AutoCAD, TinkerCAD, Engineering Mechanics, Heat Transfer</td>
            </tr>
            <tr>
                <td><strong>Databases & Storage</strong></td>
                <td>SQL, SQLite, Neo4j (Graph DB), CockroachDB, MongoDB Basics, Dremio</td>
            </tr>
            <tr>
                <td><strong>Languages & Frameworks</strong></td>
                <td>Python, SQL, Django, Flask, FastAPI, OSINT techniques</td>
            </tr>
        </tbody>
    </table>
</div>
`;

const CERTIFICATES_DATA = `
<p class="section-title">Licenses & Certifications</p>
<div class="card">
    <div class="card-title">Mastering Retrieval-Augmented Generation (RAG)</div>
    <p>Issued by: Neo4j (Sep 2025) | ID: 130da8be-8194-4a3d-9036-090f616fd8b0</p>
</div>
<div class="card">
    <div class="card-title">Crash Course: Kubernetes & Docker for Beginners</div>
    <p>Issued by: KodeKloud (Sep 2025) | ID: 1ec14f1e-3cd3-4952-a350-fc938ce5c3aa</p>
</div>
<div class="card">
    <div class="card-title">Introduction to OSINT</div>
    <p>Issued by: Security Blue Team (Nov 2025) | ID: 431407948</p>
</div>
<div class="card">
    <div class="card-title">Professional ML Engineer Study Guide & GCP Essentials</div>
    <p>Issued by: Google Cloud Skills Boost (Oct 2025)</p>
</div>
<div class="card">
    <div class="card-title">#MLOpsGenius Certificate</div>
    <p>Issued by: Valohai (Mar 2023)</p>
</div>
<div class="card">
    <div class="card-title">Getting Started with SQL & CockroachDB Serverless</div>
    <p>Issued by: Cockroach Labs (Sep 2022)</p>
</div>
<p class="tip">Type <span class="highlight">skills</span> to view associated technologies.</p>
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

// Certificate Pagination State
let certPageState = {
    currentPage: 1,
    limit: 6,
    hasMore: false
};

// Autocomplete logic
terminalInput.addEventListener('input', () => {
    const val = terminalInput.value.toLowerCase().trim();
    if (contactState.active || !val) {
        autocompleteSuggestion.textContent = '';
        return;
    }
    
    const match = COMMANDS.find(cmd => cmd.startsWith(val));
    if (match && match !== val) {
        // Show matching part as suggestion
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

// Run command entered in input or via buttons
function runQuickCommand(cmd) {
    terminalInput.value = cmd;
    executeCommand(cmd);
    terminalInput.value = '';
    autocompleteSuggestion.textContent = '';
}

// Typing speed configuration helper
function isInstant() {
    const speedOptions = document.getElementsByName('speed');
    for (let option of speedOptions) {
        if (option.checked && option.value === 'instant') return true;
    }
    return false;
}

// Append new output lines to terminal
function appendOutput(promptCmd, htmlResponse) {
    // Create command container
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
    
    // Create response container
    const content = document.createElement('div');
    content.className = 'output-content';
    terminalOutput.appendChild(content);
    
    if (isInstant()) {
        content.innerHTML = htmlResponse;
        terminalBody.scrollTop = terminalBody.scrollHeight;
    } else {
        typeWriterHTML(content, htmlResponse);
    }
}

// Text typing effect for HTML tags
function typeWriterHTML(element, htmlString) {
    let index = 0;
    let currentText = "";
    
    // Quick and dirty parser that handles simple tags inside the response
    // For portfolio terminal, let's stream character by character but keep tags intact
    const interval = setInterval(() => {
        if (index >= htmlString.length) {
            clearInterval(interval);
            terminalBody.scrollTop = terminalBody.scrollHeight;
            return;
        }
        
        if (htmlString[index] === '<') {
            // Find end of tag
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

// Dispatcher logic
function executeCommand(rawCmd) {
    const cmd = rawCmd.trim();
    if (!cmd && !contactState.active) return;
    
    if (!contactState.active) {
        commandHistory.push(cmd);
        historyIndex = -1;
    }
    
    // If in contact wizard mode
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
            appendOutput(cmd, PROFILE_DATA);
            break;
        case 'education':
            appendOutput(cmd, EDUCATION_DATA);
            break;
        case 'experience':
            appendOutput(cmd, EXPERIENCE_DATA);
            break;
        case 'projects':
            appendOutput(cmd, PROJECTS_DATA);
            break;
        case 'skills':
            appendOutput(cmd, SKILLS_DATA);
            break;
        case 'certificates':
        case 'certification':
        case 'certifications':
            fetchAndShowCertificates(cmd, 1);
            break;
        case 'next':
            if (certPageState.hasMore) {
                fetchAndShowCertificates(cmd, certPageState.currentPage + 1);
            } else {
                appendOutput(cmd, '<span class="error-text">No more pages of certifications available.</span>');
            }
            break;
        case 'clear':
            terminalOutput.innerHTML = '';
            break;
        case 'contact':
            startContactWizard();
            break;
        default:
            appendOutput(cmd, `<span class="error-text">Command not found: '${cmd}'. Type 'help' for options.</span>`);
    }
}

function fetchAndShowCertificates(cmd, page = 1) {
    certPageState.currentPage = page;
    
    // Create output line
    const cmdLine = document.createElement('div');
    cmdLine.className = 'output-line';
    
    const promptUser = document.createElement('span');
    promptUser.className = 'prompt-user';
    promptUser.textContent = 'guest@shivesh-portfolio:~$';
    
    const entered = document.createElement('span');
    entered.className = 'command-entered';
    entered.textContent = cmd;
    
    cmdLine.appendChild(promptUser);
    cmdLine.appendChild(entered);
    terminalOutput.appendChild(cmdLine);
    
    // Create response container
    const content = document.createElement('div');
    content.className = 'output-content';
    content.innerHTML = `<p class="highlight">Querying mainframe database for certifications (Page ${page})...</p>`;
    terminalOutput.appendChild(content);
    terminalBody.scrollTop = terminalBody.scrollHeight;
    
    fetch(`/api/certificates?page=${page}&limit=${certPageState.limit}`)
        .then(response => response.json())
        .then(data => {
            certPageState.hasMore = data.has_more;
            
            let html = `<p class="section-title">Licenses & Certifications (Page ${data.page} of ${Math.ceil(data.total / data.limit)})</p>`;
            html += '<div class="table-container"><table class="terminal-table">';
            html += '<thead><tr><th>Certification Title</th><th>Issuer</th><th>Date</th><th>Skills Covered</th></tr></thead><tbody>';
            
            data.certificates.forEach(c => {
                const credSuffix = c.credential_id ? `<br><span class="tip" style="font-size:10px;">ID: ${c.credential_id}</span>` : '';
                html += `<tr>
                    <td><strong>${c.title}</strong>${credSuffix}</td>
                    <td>${c.issuer}</td>
                    <td>${c.date_issued}</td>
                    <td><span class="highlight">${c.skills || 'N/A'}</span></td>
                </tr>`;
            });
            
            html += '</tbody></table></div>';
            
            if (data.has_more) {
                html += `<p class="tip">Type <span class="highlight">next</span> or click <a href="#" class="highlight" onclick="event.preventDefault(); runQuickCommand('next');">[Next Page]</a> to load more certifications.</p>`;
            } else {
                html += '<p class="tip">All credentials successfully verified against public registrars.</p>';
            }
            
            if (isInstant()) {
                content.innerHTML = html;
                terminalBody.scrollTop = terminalBody.scrollHeight;
            } else {
                typeWriterHTML(content, html);
            }
        })
        .catch(err => {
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
    terminalInput.placeholder = "Enter your name...";
}

function handleContactWizard(input) {
    const clean = input.trim();
    
    if (clean.toLowerCase() === 'exit') {
        contactState.active = false;
        appendOutput(input, '<span class="error-text">Contact wizard aborted.</span>');
        terminalInput.placeholder = "Type a command...";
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
        terminalInput.placeholder = "Enter your email...";
    } else if (contactState.step === 2) {
        // Basic email regex check
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        if (!emailRegex.test(clean)) {
            appendOutput(clean, '<span class="error-text">Invalid email format. Please enter your Email:</span>');
            return;
        }
        contactState.email = clean;
        contactState.step = 3;
        appendOutput(input, '<p class="highlight">Please enter your Message:</p>');
        terminalInput.placeholder = "Enter your message...";
    } else if (contactState.step === 3) {
        if (!clean) {
            appendOutput('', '<span class="error-text">Message cannot be empty. Please enter your Message:</span>');
            return;
        }
        contactState.message = clean;
        appendOutput(input, '<p class="highlight">Submitting your message to mainframe...</p>');
        
        // Post request to Flask Server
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
                appendOutput('', `<p class="error-text">✗ ERROR: Delivery failed. Details: ${data.error || 'Unknown error'}</p>`);
            }
            contactState.active = false;
            terminalInput.placeholder = "Type a command...";
        })
        .catch(err => {
            appendOutput('', `<p class="error-text">✗ ERROR: Network failure. Please try again later.</p>`);
            contactState.active = false;
            terminalInput.placeholder = "Type a command...";
        });
    }
}
