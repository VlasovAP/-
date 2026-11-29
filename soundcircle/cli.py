import click
from werkzeug.security import generate_password_hash
from email_validator import validate_email, EmailNotValidError
from .extensions import db
from .models import User


def register_commands(app):
    @app.cli.command('create-admin')
    def create_admin():
        username = click.prompt('Никнейм').strip()
        try:
            email = validate_email(click.prompt('Email').strip(), check_deliverability=False).normalized.lower()
        except EmailNotValidError as exc:
            raise click.ClickException('Некорректный email') from exc
        if not 3 <= len(username) <= 30 or len(email) > 120:
            raise click.ClickException('Никнейм: 3–30 символов; email: до 120.')
        if User.query.filter(db.or_(db.func.casefold(User.username) == username.casefold(), User.email == email)).first():
            raise click.ClickException('Никнейм или email занят.')
        password = click.prompt('Пароль', hide_input=True, confirmation_prompt=True)
        if not 12 <= len(password) <= 128:
            raise click.ClickException('Пароль: 12–128 символов.')
        db.session.add(User(username=username, email=email, password=generate_password_hash(password), role='admin', status='approved'))
        db.session.commit()
        click.echo('Администратор создан.')
