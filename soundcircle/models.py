from datetime import datetime, timezone
from flask_login import UserMixin
from .extensions import db


def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(UserMixin, db.Model):
    __tablename__ = 'user'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(30), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    status = db.Column(db.String(20), default='pending', nullable=False)
    role = db.Column(db.String(20), default='user', nullable=False)
    bio = db.Column(db.Text, default='', nullable=False)
    genre = db.Column(db.String(80), default='', nullable=False)
    avatar = db.Column(db.String(255), default='', nullable=False)
    submissions = db.relationship('MusicSubmission', backref='author', lazy=True, foreign_keys='MusicSubmission.user_id')


class MusicSubmission(db.Model):
    __tablename__ = 'music_submission'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    status = db.Column(db.String(20), default='pending', nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=now, nullable=False)
    title = db.Column(db.String(120), default='', nullable=False)
    genre = db.Column(db.String(80), default='', nullable=False)
    description = db.Column(db.Text, default='', nullable=False)
    review_note = db.Column(db.Text, default='', nullable=False)
    reviewed_at = db.Column(db.DateTime)
    reviewer_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    likes = db.relationship('Like', lazy=True, cascade='all, delete-orphan')

    @property
    def name(self):
        return self.title or self.original_filename.rsplit('.', 1)[0]


class Follow(db.Model):
    follower_id = db.Column(db.Integer, db.ForeignKey('user.id'), primary_key=True)
    artist_id = db.Column(db.Integer, db.ForeignKey('user.id'), primary_key=True)
    created_at = db.Column(db.DateTime, default=now, nullable=False)


class Like(db.Model):
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), primary_key=True)
    track_id = db.Column(db.Integer, db.ForeignKey('music_submission.id'), primary_key=True)


class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    recipient_id = db.Column(db.Integer, db.ForeignKey('user.id'), index=True)
    body = db.Column(db.String(1000), nullable=False)
    created_at = db.Column(db.DateTime, default=now, nullable=False)
    sender = db.relationship('User', foreign_keys=[sender_id])
