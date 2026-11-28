from flask import Flask, render_template, request, jsonify, redirect, url_for, session, send_from_directory
from werkzeug.utils import secure_filename
from datetime import datetime
import sqlite3
import random
import os

app = Flask(__name__)
app.secret_key = 'mezun_layihesi_gizli_acar_2026'

DB_NAME = 'tehsil_portali.db'
UPLOAD_FOLDER = 'uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS user (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fin_code TEXT UNIQUE NOT NULL,
        full_name TEXT NOT NULL,
        email TEXT DEFAULT 'insan@example.com',
        phone TEXT DEFAULT '+994 50 000 00 00',
        password_hash TEXT NOT NULL
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS application (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tracking_code TEXT UNIQUE NOT NULL,
        service_name TEXT NOT NULL,
        app_type TEXT DEFAULT 'Ərizə',
        subject TEXT NOT NULL,
        note TEXT NOT NULL,
        status TEXT DEFAULT 'Müraciət edildi',
        created_at TEXT NOT NULL
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS debt_invoice (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        invoice_no TEXT NOT NULL,
        subject TEXT NOT NULL,
        debt_type TEXT NOT NULL,
        created_date TEXT NOT NULL,
        due_date TEXT NOT NULL,
        amount REAL NOT NULL,
        is_paid INTEGER DEFAULT 0
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS document_file (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        filename TEXT NOT NULL,
        uploaded_at TEXT NOT NULL
    )''')
    
    user = c.execute("SELECT * FROM user").fetchone()
    if not user:
        c.execute("INSERT INTO user (fin_code, full_name, password_hash) VALUES (?, ?, ?)",
                  ('6KB1235', 'Khalida Bakhshaliyeva', '12345'))
        
    debt = c.execute("SELECT * FROM debt_invoice").fetchone()
    if not debt:
        c.execute("INSERT INTO debt_invoice (invoice_no, subject, debt_type, created_date, due_date, amount) VALUES (?, ?, ?, ?, ?, ?)",
                  ("INV-2026-101", "Python Backend", "Alt qrup", "10.09.2026", "30.11.2026", 120.00))
    conn.commit()
    conn.close()

init_db()

@app.route('/')
@app.route('/home')
def home():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('home.html', active_page='home')

@app.route('/senedler')
def senedler():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('senedler.html', active_page='senedler')

@app.route('/ödenş')
def ödenş():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('ödenş.html', active_page='ödenş')

@app.route('/mektub')
def mektub():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('mektub.html', active_page='mektub')

@app.route('/tenzimlendirme')
def tenzimlendirme():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('tenzimlendirme.html', active_page='tenzimlendirme')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        ad = request.form.get('full_name', 'İstifadəçi').strip()
        session['user_id'] = 1
        session['user_name'] = ad if ad else 'İstifadəçi'
        return redirect(url_for('home'))
            
    return render_template('index.html')


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/api/muraciet', methods=['POST'])
def create_application():
    data = request.json
    code = f"PRJ-{random.randint(10000, 99999)}"
    now = datetime.now().strftime('%d.%m.%Y %H:%M')
    conn = get_db()
    conn.execute("INSERT INTO application (tracking_code, service_name, app_type, subject, note, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                 (code, data.get('service_name', 'Ümumi'), data.get('app_type', 'Ərizə'), data.get('subject', 'Müraciət'), data.get('note', ''), now))
    conn.commit()
    conn.close()
    return jsonify({'status': 'ok', 'tracking_code': code})

@app.route('/api/muracietler', methods=['GET'])
def get_applications():
    conn = get_db()
    items = conn.execute("SELECT * FROM application ORDER BY id DESC").fetchall()
    conn.close()
    return jsonify([dict(i) for i in items])

@app.route('/api/borclar', methods=['GET'])
def get_debts():
    conn = get_db()
    debts = conn.execute("SELECT * FROM debt_invoice").fetchall()
    conn.close()
    result = []
    for d in debts:
        item = dict(d)
        item['is_paid'] = bool(item['is_paid'])
        result.append(item)
    return jsonify(result)

@app.route('/api/borclar/ode/<int:debt_id>', methods=['POST'])
def pay_debt(debt_id):
    conn = get_db()
    conn.execute("UPDATE debt_invoice SET is_paid = 1 WHERE id = ?", (debt_id,))
    conn.commit()
    conn.close()
    return jsonify({'status': 'ok'})

@app.route('/uploads/<path:filename>')
def uploaded_file(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

@app.route('/api/fayl-yukle', methods=['POST'])
def upload_document():
    file = request.files.get('file')
    title = request.form.get('title', 'Adsız sənəd')
    if file and file.filename:
        filename = secure_filename(file.filename)
        file.save(os.path.join(UPLOAD_FOLDER, filename))
        now = datetime.now().strftime('%d.%m.%Y %H:%M')
        conn = get_db()
        conn.execute("INSERT INTO document_file (title, filename, uploaded_at) VALUES (?, ?, ?)", (title, filename, now))
        conn.commit()
        conn.close()
        return jsonify({'status': 'ok'})
    return jsonify({'status': 'error'}), 400

@app.route('/api/fayllar', methods=['GET'])
def list_documents():
    conn = get_db()
    docs = conn.execute("SELECT * FROM document_file ORDER BY id DESC").fetchall()
    conn.close()
    return jsonify([dict(d) for d in docs])

@app.route('/api/fayllar/<int:doc_id>', methods=['DELETE'])
def delete_document(doc_id):
    conn = get_db()
    conn.execute("DELETE FROM document_file WHERE id = ?", (doc_id,))
    conn.commit()
    conn.close()
    return jsonify({'status': 'ok'})

@app.route('/api/ayarlar', methods=['GET', 'POST'])
def settings_api():
    conn = get_db()
    if request.method == 'POST':
        data = request.json
        if 'email' in data:
            conn.execute("UPDATE user SET email = ? WHERE id = 1", (data['email'],))
        if 'phone' in data:
            conn.execute("UPDATE user SET phone = ? WHERE id = 1", (data['phone'],))
        conn.commit()
        conn.close()
        return jsonify({'status': 'ok'})
    user = conn.execute("SELECT * FROM user WHERE id = 1").fetchone()
    conn.close()
    return jsonify({'email': user['email'], 'phone': user['phone']})

if __name__ == '__main__':
    app.run(debug=True, port=5000)
