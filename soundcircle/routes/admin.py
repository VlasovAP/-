from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import current_user
from ..access import admin_required
from ..extensions import db
from ..models import User, MusicSubmission, now, Message

bp = Blueprint('admin', __name__, url_prefix='/admin')


@bp.get('')
@admin_required
def panel():
    status = request.args.get('status', 'pending')
    if status not in {'pending', 'approved', 'rejected'}:
        status = 'pending'
    page = MusicSubmission.query.filter_by(status=status).order_by(MusicSubmission.created_at.asc() if status == 'pending' else MusicSubmission.id.desc()).paginate(per_page=20, error_out=False)
    counts = {s: User.query.filter_by(role='user', status=s).count() for s in ('pending', 'approved', 'rejected')}
    return render_template('admin.html', submissions=page.items, page=page, counts=counts, status=status)


@bp.post('/submission/<int:submission_id>/review')
@admin_required
def review(submission_id):
    track = db.get_or_404(MusicSubmission, submission_id)
    action = request.form.get('action')
    note = request.form.get('note', '').strip()
    if action not in {'approve', 'reject'} or len(note) > 1000 or (action == 'reject' and not note):
        flash('При отказе укажите причину (до 1000 символов).')
        return redirect(url_for('admin.panel'))
    if action == 'approve' and track.author.status == 'rejected':
        flash('Сначала восстановите возможность подачи заявки этому автору.')
        return redirect(url_for('admin.panel'))
    result = 'approved' if action == 'approve' else 'rejected'
    updated = MusicSubmission.query.filter_by(id=track.id, status='pending').update({'status': result, 'review_note': note, 'reviewed_at': now(), 'reviewer_id': current_user.id})
    if not updated:
        db.session.rollback()
        flash('Заявка уже рассмотрена.')
    else:
        User.query.filter_by(id=track.user_id, status='pending').update({'status': result})
        db.session.commit()
        flash('Решение сохранено.')
    return redirect(url_for('admin.panel'))


@bp.get('/users')
@admin_required
def users():
    page = User.query.filter_by(role='user').order_by(User.id.desc()).paginate(per_page=30, error_out=False)
    return render_template('admin_users.html', users=page.items, page=page)


@bp.post('/users/<int:user_id>/reopen')
@admin_required
def reopen(user_id):
    user = db.get_or_404(User, user_id)
    if user.role != 'user' or user.status != 'rejected':
        abort(400)
    user.status = 'pending'
    db.session.commit()
    flash('Автор может подать новую заявку.')
    return redirect(url_for('admin.users'))


@bp.post('/messages/<int:message_id>/delete')
@admin_required
def delete_message(message_id):
    msg = db.get_or_404(Message, message_id)
    if msg.recipient_id is not None:
        abort(403)
    db.session.delete(msg)
    db.session.commit()
    return redirect(url_for('chat.room'))
