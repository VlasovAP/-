"""Точка входа: python app.py или flask --app app run."""
from soundcircle import create_app

app = create_app()

if __name__ == '__main__':
    app.run()
