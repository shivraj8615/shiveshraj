import os
import sqlite3
from flask import Flask, render_template, request, jsonify, g

app = Flask(__name__)
DATABASE = 'portfolio.db'

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

import re

def parse_certificates_file():
    filepath = 'extracted_certificates.txt'
    if not os.path.exists(filepath):
        return []
    
    with open(filepath, 'r', encoding='utf-8') as f:
        lines = [line.strip() for line in f.readlines()]
    
    start_idx = -1
    for i, line in enumerate(lines):
        if "Licenses & certifications" in line:
            start_idx = i + 1
            break
            
    if start_idx == -1:
        start_idx = 0
        
    certificates = []
    i = start_idx
    n = len(lines)
    while i < n:
        if lines[i] in ["Show credential", "Skills:"] or "Ad Options" in lines[i] or "Who your viewers also viewed" in lines[i] or "About" in lines[i]:
            i += 1
            continue
            
        found_issued = False
        issued_offset = -1
        for offset in range(1, 4):
            if i + offset < n and lines[i + offset].startswith("Issued"):
                found_issued = True
                issued_offset = offset
                break
                
        if found_issued:
            title = lines[i]
            issuer = lines[i+1] if issued_offset == 2 else lines[i+issued_offset-1]
            date_issued = lines[i+issued_offset].replace("Issued ", "").strip()
            
            credential_id = ""
            skills = ""
            
            idx = i + issued_offset + 1
            while idx < n:
                is_next_cert = False
                for next_offset in range(1, 4):
                    if idx + next_offset < n and lines[idx + next_offset].startswith("Issued"):
                        is_next_cert = True
                        break
                if is_next_cert:
                    break
                    
                if "Ad Options" in lines[idx] or "Who your viewers also viewed" in lines[idx] or "About" in lines[idx]:
                    break
                
                if lines[idx].startswith("Credential ID"):
                    credential_id = lines[idx].replace("Credential ID", "").strip()
                elif lines[idx] == "Skills:":
                    if idx + 1 < n:
                        skills = lines[idx+1].strip()
                        skills = re.sub(r',\s*\+\d+\s+skills?', '', skills)
                        skills = re.sub(r'\+\d+\s+skills?', '', skills).strip()
                        if skills.endswith(','):
                            skills = skills[:-1].strip()
                        idx += 1
                idx += 1
                
            certificates.append((title, issuer, date_issued, credential_id, skills))
            i = idx
        else:
            i += 1
            
    return certificates

def init_db():
    db = sqlite3.connect(DATABASE)
    cursor = db.cursor()
    
    # Message table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            message TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Certificates table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS certificates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            issuer TEXT NOT NULL,
            date_issued TEXT,
            credential_id TEXT,
            skills TEXT
        )
    ''')
    
    # Populating certificates from file if table is empty
    cursor.execute("SELECT COUNT(*) FROM certificates")
    if cursor.fetchone()[0] == 0:
        certs = parse_certificates_file()
        if certs:
            cursor.executemany(
                'INSERT INTO certificates (title, issuer, date_issued, credential_id, skills) VALUES (?, ?, ?, ?, ?)',
                certs
            )
            db.commit()
            print(f"Database initialized and seeded with {len(certs)} certificates.")
        else:
            print("Database initialized, but no certificates parsed from file.")
    db.close()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/contact', methods=['POST'])
def contact():
    data = request.get_json() or {}
    name = data.get('name', '').strip()
    email = data.get('email', '').strip()
    message = data.get('message', '').strip()
    
    if not name or not email or not message:
        return jsonify({'error': 'Name, email, and message are required.'}), 400
        
    db = get_db()
    cursor = db.cursor()
    cursor.execute(
        'INSERT INTO messages (name, email, message) VALUES (?, ?, ?)',
        (name, email, message)
    )
    db.commit()
    return jsonify({'success': True, 'message': 'Message sent successfully!'})

@app.route('/api/certificates', methods=['GET'])
def get_certificates():
    page = request.args.get('page', 1, type=int)
    limit = request.args.get('limit', 8, type=int)
    offset = (page - 1) * limit
    
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT COUNT(*) FROM certificates')
    total = cursor.fetchone()[0]
    
    cursor.execute('SELECT title, issuer, date_issued, credential_id, skills FROM certificates LIMIT ? OFFSET ?', (limit, offset))
    rows = cursor.fetchall()
    certs = [dict(row) for row in rows]
    
    has_more = (offset + len(certs)) < total
    return jsonify({
        'certificates': certs,
        'page': page,
        'limit': limit,
        'total': total,
        'has_more': has_more
    })

if __name__ == '__main__':
    init_db()
    # Run server on port 5000 in debug mode
    app.run(debug=True, port=5000)
