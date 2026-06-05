from flask import Flask, render_template, abort, jsonify, request, redirect, url_for, session, flash
from functools import wraps
import json, os, re

app = Flask(__name__)
app.secret_key = 'change-this-secret-key'
DATA_FILE = os.path.join(app.root_path, 'static', 'data', 'tutorials.json')

USERS = {
    'user': {'password': 'user123', 'role': 'user'},
    'admin': {'password': 'admin123', 'role': 'admin'}
}


def load_tutorials():
    with open(DATA_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_tutorials(data):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def slugify(text):
    text = text.lower().strip()
    text = re.sub(r'[^a-z0-9]+', '-', text)
    return text.strip('-') or 'tutorial'


def current_user():
    return {
        'username': session.get('username'),
        'role': session.get('role')
    }


@app.context_processor
def inject_user():
    return {'current_user': current_user()}


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get('username'):
            flash('Please login first.', 'warning')
            return redirect(url_for('login'))
        return fn(*args, **kwargs)
    return wrapper


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get('username'):
            flash('Please login first.', 'warning')
            return redirect(url_for('login'))
        if session.get('role') != 'admin':
            flash('Admin access only.', 'danger')
            return redirect(url_for('home'))
        return fn(*args, **kwargs)
    return wrapper


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip().lower()
        password = request.form.get('password', '').strip()
        user = USERS.get(username)
        if user and user['password'] == password:
            session['username'] = username
            session['role'] = user['role']
            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('home'))
        flash('Invalid username or password.', 'danger')
    return render_template('login.html', title='Login')


@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.', 'success')
    return redirect(url_for('login'))


@app.route('/')
@login_required
def home():
    tutorials = load_tutorials()
    boards = {}
    for t in tutorials:
        boards.setdefault(t['board'], []).append(t)
    return render_template('index.html', boards=boards, tutorials=tutorials)


@app.route('/tutorial/<slug>')
@login_required
def tutorial(slug):
    tutorials = load_tutorials()
    item = next((t for t in tutorials if t['slug'] == slug), None)
    if not item:
        abort(404)
    board_items = [t for t in tutorials if t['board'] == item['board']]
    related = [t for t in board_items if t['slug'] != slug][:10]
    item.setdefault('learn_more', [
        'Understand the hardware requirement for this tutorial.',
        'Build the circuit connection step by step.',
        'Upload or run the source code.',
        'Check the final output and working result.'
    ])
    return render_template('tutorial.html', item=item, related=related, board_items=board_items)


@app.route('/category/<path:board>')
@login_required
def category(board):
    tutorials = load_tutorials()
    filtered = [t for t in tutorials if t['board'].lower() == board.lower()]
    return render_template('category.html', board=board, tutorials=filtered)


@app.route('/admin')
@admin_required
def admin_dashboard():
    tutorials = load_tutorials()
    boards = sorted(set(t['board'] for t in tutorials))
    return render_template('admin.html', title='Admin Dashboard', tutorials=tutorials, boards=boards)


def build_tutorial_from_form(existing_slug=None):
    tutorials = load_tutorials()
    title = request.form.get('title', '').strip()
    board = request.form.get('board', '').strip()
    slug = existing_slug or slugify(title)
    if not existing_slug:
        existing_slugs = {t['slug'] for t in tutorials}
        base_slug = slug
        count = 2
        while slug in existing_slugs:
            slug = f"{base_slug}-{count}"
            count += 1
    item = {
        'board': board,
        'title': title,
        'slug': slug,
        'image': request.form.get('image') or request.form.get('circuit') or 'images/default_project.svg',
        'circuit': request.form.get('circuit') or 'images/default_circuit.svg',
        'output': request.form.get('output') or 'images/default_output.svg',
        'description': request.form.get('description') or 'This tutorial explains the project with circuit, source code and output.',
        'components': [x.strip() for x in request.form.get('components','').splitlines() if x.strip()],
        'steps': [x.strip() for x in request.form.get('steps','').splitlines() if x.strip()],
        'language': request.form.get('language') or 'Arduino / Python',
        'code': request.form.get('code') or '// paste your code here',
        'working': request.form.get('working') or 'After uploading the program, verify the project output using the connected hardware and serial monitor.',
        'learn_more': [x.strip() for x in request.form.get('learn_more','').splitlines() if x.strip()]
    }
    if not item['components']:
        item['components'] = ['Controller Board', 'Sensor / Module', 'Jumper Wires', 'Power Supply']
    if not item['steps']:
        item['steps'] = ['Connect VCC to power pin.', 'Connect GND to ground.', 'Connect signal pin to GPIO.', 'Upload code and test output.']
    if not item['learn_more']:
        item['learn_more'] = ['Project introduction', 'Component connection', 'Program uploading', 'Output verification']
    return item


@app.route('/add-tutorial', methods=['GET', 'POST'])
@admin_required
def add_tutorial():
    saved = None
    if request.method == 'POST':
        tutorials = load_tutorials()
        item = build_tutorial_from_form()
        tutorials.append(item)
        save_tutorials(tutorials)
        saved = item['slug']
        flash('Tutorial added successfully.', 'success')
    return render_template('add.html', saved=saved, mode='add')


@app.route('/admin/edit/<slug>', methods=['GET', 'POST'])
@admin_required
def edit_tutorial(slug):
    tutorials = load_tutorials()
    item = next((t for t in tutorials if t['slug'] == slug), None)
    if not item:
        abort(404)
    if request.method == 'POST':
        updated = build_tutorial_from_form(existing_slug=slug)
        for i, t in enumerate(tutorials):
            if t['slug'] == slug:
                tutorials[i] = updated
                break
        save_tutorials(tutorials)
        flash('Tutorial updated successfully.', 'success')
        return redirect(url_for('admin_dashboard'))
    return render_template('add.html', saved=None, mode='edit', item=item)


@app.route('/admin/delete/<slug>', methods=['POST'])
@admin_required
def delete_tutorial(slug):
    tutorials = load_tutorials()
    tutorials = [t for t in tutorials if t['slug'] != slug]
    save_tutorials(tutorials)
    flash('Tutorial deleted successfully.', 'success')
    return redirect(url_for('admin_dashboard'))


@app.route('/api/tutorials')
@login_required
def api_tutorials():
    tutorials = load_tutorials()
    q = request.args.get('q', '').lower().strip()
    board = request.args.get('board', '').lower().strip()
    if q:
        tutorials = [t for t in tutorials if q in t['title'].lower() or q in t['board'].lower() or q in t.get('description','').lower()]
    if board:
        tutorials = [t for t in tutorials if t['board'].lower() == board]
    return jsonify(tutorials)


if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5000)
