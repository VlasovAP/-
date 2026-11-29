import os
import secrets
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def local_secret(instance):
    path = Path(instance) / 'secret.key'
    if not path.exists():
        try:
            with path.open('x', encoding='utf-8') as f:
                f.write(secrets.token_hex(32))
        except FileExistsError:
            pass
    return path.read_text(encoding='utf-8').strip()

def configure(app):
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    (ROOT / 'database').mkdir(exist_ok=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get('SECRET_KEY') or local_secret(app.instance_path),
        SQLALCHEMY_DATABASE_URI=os.environ.get('DATABASE_URL') or 'sqlite:///' + (ROOT / 'database/music.db').as_posix(),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        UPLOAD_FOLDER=str(ROOT / 'uploads'),
        MAX_CONTENT_LENGTH=32 * 1024 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Lax',
        SESSION_COOKIE_SECURE=os.environ.get('COOKIE_SECURE') == '1',
    )
