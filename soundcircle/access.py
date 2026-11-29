from functools import wraps
from flask import abort, redirect, url_for
from flask_login import current_user, login_required


def approved_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if current_user.status != 'approved':
            return redirect(url_for('music.waiting'))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if current_user.role != 'admin' or current_user.status != 'approved':
            abort(403)
        return view(*args, **kwargs)
    return wrapped
