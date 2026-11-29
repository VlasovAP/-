from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import current_user, login_user, logout_user, login_required
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy.exc import IntegrityError
from email_validator import validate_email, EmailNotValidError
from ..extensions import db
from ..models import User

bp = Blueprint('auth', __name__)


def destination(user):
    if user.role == 'admin' and user.status == 'approved':
        return url_for('admin.panel')
    return url_for('music.catalog' if user.status == 'approved' else 'music.waiting')


@bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(destination(current_user))
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        try:
            email = validate_email(email, check_deliverability=False).normalized.lower()
        except EmailNotValidError:
            email = ''
        if not 3 <= len(username) <= 30 or not email or len(email) > 120:
            flash('Укажите корректный email и никнейм длиной 3–30 символов.')
        elif not 8 <= len(password) <= 128 or password != request.form.get('confirm_password'):
            flash('Пароль должен содержать 8–128 символов; пароли должны совпадать.')
        elif User.query.filter(db.or_(db.func.casefold(User.username) == username.casefold(), User.email == email)).first():
            flash('Никнейм или email уже занят.')
        else:
            user = User(username=username, email=email, password=generate_password_hash(password))
            db.session.add(user)
            try:
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
                flash('Никнейм или email уже занят.')
            else:
                login_user(user)
                return redirect(url_for('music.waiting'))
    return render_template('register.html')


@bp.route('/login', methods=['GET', 'POST'])
def login_view():
    if current_user.is_authenticated:
        return redirect(destination(current_user))
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        user = User.query.filter_by(email=email).first()
        if user and len(password) <= 128 and check_password_hash(user.password, password):
            login_user(user)
            return redirect(destination(user))
        flash('Неверный email или пароль.')
    return render_template('login.html')


@bp.post('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))
