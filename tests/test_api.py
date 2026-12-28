from fastapi.testclient import TestClient
from backend.app import create_app


def test_prediction_history_and_privacy(model_path, tmp_path):
    with TestClient(create_app(model_path, tmp_path / 'history.sqlite3')) as client:
        assert client.get('/api/health').json()['model_ready']
        response = client.post('/api/predict', json={'text': 'win cash prize'})
        assert response.status_code == 200
        assert response.json()['prediction'] == 'SPAM'
        assert client.get('/api/history').json() == []
        client.post('/api/predict', json={'text': 'private content team meeting agenda', 'save_history': True})
        history = client.get('/api/history').json()
        assert len(history) == 1 and 'text' not in history[0]
        assert 'private content' not in str(history)
        assert client.get('/api/stats').json()['total'] == 1
        assert client.delete('/api/history').status_code == 200
        assert client.get('/api/stats').json()['total'] == 0


def test_validation(model_path, tmp_path):
    with TestClient(create_app(model_path, tmp_path / 'history.sqlite3')) as client:
        for text in ['', '   ', '!!!', 'a' * 50001]:
            assert client.post('/api/predict', json={'text': text}).status_code == 422
        assert client.post('/api/predict', json={}).status_code == 422
        assert client.get('/api/history?limit=101').status_code == 422


def test_missing_model_returns_actionable_error(tmp_path):
    with TestClient(create_app(tmp_path / 'missing.joblib', tmp_path / 'history.sqlite3')) as client:
        assert client.get('/api/health').json()['model_ready'] is False
        assert client.post('/api/predict', json={'text': 'hello team'}).status_code == 503
        assert client.get('/api/model').status_code == 503


def test_history_survives_restart(model_path, tmp_path):
    db = tmp_path / 'persistent.sqlite3'
    with TestClient(create_app(model_path, db)) as client:
        client.post('/api/predict', json={'text': 'team meeting', 'save_history': True})
    with TestClient(create_app(model_path, db)) as client:
        assert len(client.get('/api/history').json()) == 1
