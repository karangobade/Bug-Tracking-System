import os
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

app = Flask(__name__)
app.config['SECRET_KEY'] = 'change-this-secret-key-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///bugtracker.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ---------------------- MODELS ----------------------

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    bugs_created = db.relationship('Bug', backref='reporter', lazy=True, foreign_keys='Bug.reporter_id')


class Bug(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), nullable=False, default='Open')       # Open, In Progress, Resolved, Closed
    priority = db.Column(db.String(20), nullable=False, default='Medium')   # Low, Medium, High, Critical
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    reporter_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)


# ---------------------- AUTH HELPERS ----------------------

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to continue.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


# ---------------------- AUTH ROUTES ----------------------

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')

        if not username or not password:
            flash('Username and password are required.', 'danger')
            return redirect(url_for('register'))

        if password != confirm:
            flash('Passwords do not match.', 'danger')
            return redirect(url_for('register'))

        if User.query.filter_by(username=username).first():
            flash('Username already taken.', 'danger')
            return redirect(url_for('register'))

        user = User(username=username, password_hash=generate_password_hash(password))
        db.session.add(user)
        db.session.commit()

        flash('Account created! Please log in.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password_hash, password):
            session['user_id'] = user.id
            session['username'] = user.username
            flash(f'Welcome back, {user.username}!', 'success')
            return redirect(url_for('dashboard'))

        flash('Invalid username or password.', 'danger')
        return redirect(url_for('login'))

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))


# ---------------------- DASHBOARD ----------------------

@app.route('/')
@login_required
def dashboard():
    status_filter = request.args.get('status', 'All')
    priority_filter = request.args.get('priority', 'All')

    query = Bug.query

    if status_filter != 'All':
        query = query.filter_by(status=status_filter)
    if priority_filter != 'All':
        query = query.filter_by(priority=priority_filter)

    bugs = query.order_by(Bug.created_at.desc()).all()

    stats = {
        'total': Bug.query.count(),
        'open': Bug.query.filter_by(status='Open').count(),
        'in_progress': Bug.query.filter_by(status='In Progress').count(),
        'resolved': Bug.query.filter_by(status='Resolved').count(),
        'closed': Bug.query.filter_by(status='Closed').count(),
    }

    return render_template(
        'dashboard.html',
        bugs=bugs,
        stats=stats,
        status_filter=status_filter,
        priority_filter=priority_filter
    )


# ---------------------- BUG CRUD ----------------------

@app.route('/bug/new', methods=['GET', 'POST'])
@login_required
def new_bug():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        priority = request.form.get('priority', 'Medium')

        if not title or not description:
            flash('Title and description are required.', 'danger')
            return redirect(url_for('new_bug'))

        bug = Bug(
            title=title,
            description=description,
            priority=priority,
            status='Open',
            reporter_id=session['user_id']
        )
        db.session.add(bug)
        db.session.commit()

        flash('Bug reported successfully!', 'success')
        return redirect(url_for('dashboard'))

    return render_template('bug_form.html', bug=None)


@app.route('/bug/<int:bug_id>')
@login_required
def view_bug(bug_id):
    bug = Bug.query.get_or_404(bug_id)
    return render_template('bug_detail.html', bug=bug)


@app.route('/bug/<int:bug_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_bug(bug_id):
    bug = Bug.query.get_or_404(bug_id)

    if request.method == 'POST':
        bug.title = request.form.get('title', '').strip()
        bug.description = request.form.get('description', '').strip()
        bug.priority = request.form.get('priority', bug.priority)
        bug.status = request.form.get('status', bug.status)

        if not bug.title or not bug.description:
            flash('Title and description are required.', 'danger')
            return redirect(url_for('edit_bug', bug_id=bug.id))

        db.session.commit()
        flash('Bug updated successfully!', 'success')
        return redirect(url_for('view_bug', bug_id=bug.id))

    return render_template('bug_form.html', bug=bug)


@app.route('/bug/<int:bug_id>/delete', methods=['POST'])
@login_required
def delete_bug(bug_id):
    bug = Bug.query.get_or_404(bug_id)
    db.session.delete(bug)
    db.session.commit()
    flash('Bug deleted.', 'info')
    return redirect(url_for('dashboard'))


@app.route('/bug/<int:bug_id>/status', methods=['POST'])
@login_required
def quick_status_update(bug_id):
    bug = Bug.query.get_or_404(bug_id)
    new_status = request.form.get('status')
    if new_status in ['Open', 'In Progress', 'Resolved', 'Closed']:
        bug.status = new_status
        db.session.commit()
        flash(f'Status updated to {new_status}.', 'success')
    return redirect(request.referrer or url_for('dashboard'))


# ---------------------- MAIN ----------------------

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
