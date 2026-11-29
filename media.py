from pathlib import Path
from uuid import uuid4
from flask import current_app, abort, send_from_directory
from mutagen import File as AudioFile
from PIL import Image, ImageOps

AUDIO_EXT = {'mp3', 'wav', 'ogg', 'm4a', 'flac'}
AUDIO_LIMIT = 30 * 1024 * 1024


def root():
    return Path(current_app.config['UPLOAD_FOLDER'])


def store_audio(file):
    original = (file.filename or '').replace('\\', '/').rsplit('/', 1)[-1].strip()
    ext = original.rsplit('.', 1)[-1].lower() if '.' in original else ''
    if ext not in AUDIO_EXT or len(original) > 255:
        raise ValueError('Выберите MP3, WAV, OGG, M4A или FLAC с корректным именем.')
    folder = root() / 'audio'
    folder.mkdir(exist_ok=True)
    name = f'{uuid4().hex}.{ext}'
    path = folder / name
    try:
        file.save(path)
        if not 0 < path.stat().st_size <= AUDIO_LIMIT:
            raise ValueError('Размер аудиофайла должен быть от 1 байта до 30 МБ.')
        audio = AudioFile(path)
        if audio is None or not getattr(audio.info, 'length', 0) > 0:
            raise ValueError('Файл не распознан как аудио.')
        from mutagen.mp3 import MP3
        from mutagen.wave import WAVE
        from mutagen.flac import FLAC
        from mutagen.mp4 import MP4
        from mutagen.oggvorbis import OggVorbis
        from mutagen.oggopus import OggOpus
        types = {'mp3': (MP3,), 'wav': (WAVE,), 'flac': (FLAC,), 'm4a': (MP4,), 'ogg': (OggVorbis, OggOpus)}
        if not isinstance(audio, types[ext]):
            raise ValueError('Содержимое файла не соответствует его расширению.')
    except Exception as exc:
        path.unlink(missing_ok=True)
        if isinstance(exc, ValueError):
            raise
        raise ValueError('Не удалось прочитать аудиофайл.') from exc
    return name, original, path


def audio_response(track):
    filename = track.filename
    if not filename or Path(filename).name != filename or '\\' in filename:
        abort(404)
    for folder in (root() / 'audio', root(), root() / 'approved', root() / 'pending', root() / 'rejected'):
        if (folder / filename).is_file():
            return send_from_directory(folder, filename, conditional=True)
    abort(404)


def store_avatar(file):
    folder = root() / 'avatars'
    folder.mkdir(exist_ok=True)
    name = f'{uuid4().hex}.jpg'
    path = folder / name
    try:
        file.stream.seek(0, 2)
        if file.stream.tell() > 5 * 1024 * 1024:
            raise ValueError('Аватар должен быть не больше 5 МБ.')
        file.stream.seek(0)
        with Image.open(file.stream) as img:
            if img.format not in {'JPEG', 'PNG', 'WEBP'} or img.width * img.height > 16_000_000:
                raise ValueError('Допустимы JPG, PNG и WEBP до 16 мегапикселей.')
            img = ImageOps.exif_transpose(img).convert('RGB')
            ImageOps.fit(img, (400, 400)).save(path, 'JPEG', quality=88)
    except Exception as exc:
        path.unlink(missing_ok=True)
        if isinstance(exc, ValueError):
            raise
        raise ValueError('Не удалось прочитать изображение.') from exc
    return name, path
