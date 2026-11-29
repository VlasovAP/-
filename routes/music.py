from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import current_user, login_required
from sqlalchemy import or_
from ..access import approved_required
from ..extensions import db
from ..models import User, MusicSubmission, Like
from ..media import store_audio, audio_response

bp = Blueprint('music', __name__)


def published():
    return MusicSubmission.query.join(User, MusicSubmission.user_id == User.id).filter(MusicSubmission.status == 'approved', User.status == 'approved', User.role == 'user')


def liked_ids():
    return {row.track_id for row in Like.query.filter_by(user_id=current_user.id)}


@bp.get('/waiting')
@login_required
def waiting():
    if current_user.status == 'approved':
        return redirect(url_for('admin.panel' if current_user.role == 'admin' else 'music.catalog'))
    submission = MusicSubmission.query.filter_by(user_id=current_user.id).order_by(MusicSubmission.id.desc()).first()
    return render_template('waiting.html', submission=submission)


@bp.route('/upload-music', methods=['GET', 'POST'])
@login_required
def upload():
    if current_user.role != 'user':
        abort(403)
    if current_user.status not in {'pending', 'approved'}:
        return redirect(url_for('music.waiting'))
    if current_user.status == 'pending' and MusicSubmission.query.filter_by(user_id=current_user.id, status='pending').first():
        return redirect(url_for('music.waiting'))
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        genre = request.form.get('genre', '').strip()
        description = request.form.get('description', '').strip()
        file = request.files.get('music')
        if not 1 <= len(title) <= 120 or len(genre) > 80 or len(description) > 1500 or not file or request.form.get('rights') != 'yes':
            flash('Заполните название, выберите аудио и подтвердите права. Жанр — до 80, описание — до 1500 символов.')
        else:
            try:
                filename, original, path = store_audio(file)
            except ValueError as exc:
                flash(str(exc))
            else:
                track = MusicSubmission(user_id=current_user.id, filename=filename, original_filename=original, title=title, genre=genre, description=description)
                try:
                    db.session.add(track)
                    db.session.commit()
                except Exception:
                    db.session.rollback()
                    path.unlink(missing_ok=True)
                    raise
                flash('Трек отправлен на проверку.')
                return redirect(url_for('music.waiting' if current_user.status == 'pending' else 'music.my_tracks'))
    return render_template('upload_music.html')


@bp.get('/catalog')
@approved_required
def catalog():
    q = request.args.get('q', '').strip()[:100]
    genre = request.args.get('genre', '').strip()[:80]
    query = published()
    if q:
        query = query.filter(or_(db.func.casefold(MusicSubmission.title).contains(q.casefold(), autoescape=True), db.func.casefold(MusicSubmission.original_filename).contains(q.casefold(), autoescape=True), db.func.casefold(User.username).contains(q.casefold(), autoescape=True)))
    if genre:
        query = query.filter(db.func.casefold(MusicSubmission.genre).contains(genre.casefold(), autoescape=True))
    page = query.order_by(MusicSubmission.created_at.desc(), MusicSubmission.id.desc()).paginate(per_page=18, error_out=False)
    return render_template('catalog.html', tracks=page.items, page=page, liked=liked_ids(), q=q, genre=genre)


@bp.get('/my-tracks')
@approved_required
def my_tracks():
    tracks = MusicSubmission.query.filter_by(user_id=current_user.id).order_by(MusicSubmission.id.desc()).paginate(per_page=20, error_out=False)
    return render_template('my_tracks.html', tracks=tracks.items, page=tracks)


@bp.get('/favorites')
@approved_required
def favorites():
    page = published().join(Like, Like.track_id == MusicSubmission.id).filter(Like.user_id == current_user.id).order_by(MusicSubmission.id.desc()).paginate(per_page=18, error_out=False)
    return render_template('favorites.html', tracks=page.items, liked=liked_ids(), page=page)


@bp.get('/audio/<int:track_id>')
@login_required
def audio(track_id):
    track = db.get_or_404(MusicSubmission, track_id)
    is_admin = current_user.role == 'admin' and current_user.status == 'approved'
    visible = current_user.status == 'approved' and track.status == 'approved' and track.author.status == 'approved' and track.author.role == 'user'
    if not (is_admin or current_user.id == track.user_id or visible):
        abort(403)
    return audio_response(track)


@bp.post('/tracks/<int:track_id>/like')
@approved_required
def like(track_id):
    track = published().filter(MusicSubmission.id == track_id).first_or_404()
    key = (current_user.id, track.id)
    existing = db.session.get(Like, key)
    if existing:
        db.session.delete(existing)
    else:
        db.session.add(Like(user_id=key[0], track_id=key[1]))
    db.session.commit()
    target = request.form.get('return_to')
    if target == 'artist':
        return redirect(url_for('community.artist', artist_id=track.user_id))
    if target == 'favorites':
        return redirect(url_for('music.favorites'))
    return redirect(url_for('music.catalog'))
