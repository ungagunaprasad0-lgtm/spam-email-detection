from sklearn.feature_extraction.text import TfidfVectorizer
from src.preprocessing import preprocess


def create_vectorizer():
    return TfidfVectorizer(preprocessor=preprocess, lowercase=False,
                           ngram_range=(1, 2), max_features=30000, sublinear_tf=True)
