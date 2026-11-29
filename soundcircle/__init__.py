from pathlib import Path
from flask import Flask, render_template, request
from flask_wtf.csrf import CSRFError
from sqlalchemy import event
from .config import configure
from .extensions import db, login, csrf
from .migrations import upgrade_legacy


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    configure(app)
    if test_config:
        app.config.update(test_config)
    Path(app.config['UPLOAD_FOLDER']).mkdir(parents=True, exist_ok=True)
    db.init_app(app)
    login.init_app(app)
    csrf.init_app(app)
    login.login_view = 'auth.login_view'
    login.login_message = 'Войдите, чтобы продолжить.'
    from .models import User
    from .routes import auth, music, community, admin, chat
    for module in (auth, music, community, admin, chat):
        app.register_blueprint(module.bp)
    from .cli import register_commands
    register_commands(app)

    @login.user_loader
    def load_user(user_id):
        try:
            return db.session.get(User, int(user_id))
        except (ValueError, TypeError):
            return None

    @app.route('/')
    def index():
        return render_template('index.html')

    @app.context_processor
    def shared():
        return {'status_names': {'pending': 'На проверке', 'approved': 'Одобрено', 'rejected': 'Отклонено'}}

    @app.after_request
    def security_headers(response):
        response.headers.setdefault('X-Content-Type-Options', 'nosniff')
        response.headers.setdefault('X-Frame-Options', 'DENY')
        response.headers.setdefault('Referrer-Policy', 'same-origin')
        response.headers.setdefault('Content-Security-Policy', "default-src 'self'; img-src 'self' blob:; media-src 'self' blob:; style-src 'self'; script-src 'self'; frame-ancestors 'none'; form-action 'self'")
        if request.endpoint != 'static':
            response.headers['Cache-Control'] = 'private, no-store'
        return response

    @app.errorhandler(CSRFError)
    def csrf_error(error):
        return render_template('error.html', code=400, message='Форма устарела. Обновите страницу и попробуйте ещё раз.'), 400

    for code, message in [(400, 'Некорректный запрос.'), (403, 'Доступ запрещён.'), (404, 'Страница или файл не найдены.'), (413, 'Файл слишком большой. Максимум для аудио — 30 МБ.')]:
        app.register_error_handler(code, lambda error, code=code, message=message: (render_template('error.html', code=code, message=message), code))

    with app.app_context():
        if db.engine.url.get_backend_name() != 'sqlite':
            raise RuntimeError('Эта версия поддерживает SQLite.')
        database = db.engine.url.database
        if database and database != ':memory:':
            upgrade_legacy(database)
        @event.listens_for(db.engine, 'connect')
        def set_sqlite_options(connection, record):
            connection.create_function('casefold', 1, lambda value: value.casefold() if value is not None else None, deterministic=True)
            connection.execute('PRAGMA foreign_keys=ON')
            connection.execute('PRAGMA busy_timeout=5000')
        db.create_all()
    return app
