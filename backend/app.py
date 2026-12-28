"""Local REST API and optional built React frontend."""
import os
import sqlite3
from contextlib import asynccontextmanager, contextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from src.data_collection import ROOT
from src.predict import Predictor


class EmailRequest(BaseModel):
    text: str = Field(min_length=1, max_length=50000)
    save_history: bool = False

    @field_validator('text')
    @classmethod
    def nonblank(cls, value):
        if not value.strip():
            raise ValueError('Email text cannot be blank.')
        return value.strip()


def create_app(model_path=None, db_path=None):
    model_path = Path(model_path or os.getenv('MODEL_PATH', ROOT / 'models/pipeline.joblib'))
    db_path = Path(db_path or os.getenv('DATABASE_PATH', ROOT / 'runtime/history.sqlite3'))

    @contextmanager
    def connect():
        connection = sqlite3.connect(db_path, timeout=10)
        connection.row_factory = sqlite3.Row
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    @asynccontextmanager
    async def lifespan(app):
        db_path.parent.mkdir(parents=True, exist_ok=True)
        with connect() as connection:
            connection.execute('''CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY, created_at TEXT NOT NULL,
                prediction TEXT NOT NULL, spam_probability REAL NOT NULL, model TEXT NOT NULL)''')
        app.state.predictor = Predictor(model_path) if model_path.exists() else None
        yield

    app = FastAPI(title='MailGuard API', version='1.0.0', lifespan=lifespan)

    def predictor():
        if app.state.predictor is None:
            raise HTTPException(503, 'Model unavailable. Run python -m src.train_model and restart the server.')
        return app.state.predictor

    @app.get('/api/health')
    def health():
        return {'status': 'ok', 'model_ready': app.state.predictor is not None}

    @app.get('/api/model')
    def model_info():
        return predictor().metadata

    @app.post('/api/predict')
    def predict(request: EmailRequest):
        try:
            result = predictor().predict(request.text)
        except ValueError as error:
            raise HTTPException(422, str(error)) from error
        if request.save_history:
            with connect() as connection:
                connection.execute('INSERT INTO predictions (created_at,prediction,spam_probability,model) VALUES (?,?,?,?)',
                                   (datetime.now(timezone.utc).isoformat(), result['prediction'],
                                    result['spam_probability'], result['model']))
                connection.execute('DELETE FROM predictions WHERE id NOT IN (SELECT id FROM predictions ORDER BY id DESC LIMIT 1000)')
        return result

    @app.get('/api/history')
    def history(limit: int = Query(20, ge=1, le=100)):
        with connect() as connection:
            return [dict(row) for row in connection.execute('SELECT * FROM predictions ORDER BY id DESC LIMIT ?', (limit,))]

    @app.delete('/api/history')
    def clear_history():
        with connect() as connection:
            connection.execute('DELETE FROM predictions')
        return {'deleted': True}

    @app.get('/api/stats')
    def stats():
        with connect() as connection:
            row = connection.execute("SELECT COUNT(*) total, COALESCE(SUM(prediction='SPAM'),0) spam FROM predictions").fetchone()
        return {'total': row['total'], 'spam': row['spam'], 'legitimate': row['total'] - row['spam']}

    dist = ROOT / 'frontend/dist'
    if dist.exists():
        app.mount('/', StaticFiles(directory=dist, html=True), name='frontend')
    return app


app = create_app()
