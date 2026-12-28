import joblib
import pytest
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from src.feature_extraction import create_vectorizer


@pytest.fixture
def model_path(tmp_path):
    pipeline = Pipeline([('tfidf', create_vectorizer()), ('classifier', MultinomialNB())])
    pipeline.fit(['meeting agenda project discussion', 'team report schedule tomorrow',
                  'win free cash prize claim money', 'cheap offer reward winner cash'],
                 ['ham', 'ham', 'spam', 'spam'])
    path = tmp_path / 'pipeline.joblib'
    joblib.dump({'pipeline': pipeline, 'metadata': {'model': 'MultinomialNB'}}, path)
    return path
