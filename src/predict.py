import argparse
import json
from pathlib import Path
import joblib
from src.data_collection import ROOT
from src.preprocessing import preprocess


class Predictor:
    def __init__(self, path: Path):
        # Load only locally trained, trusted joblib artifacts.
        bundle = joblib.load(path)
        self.pipeline = bundle['pipeline']
        self.metadata = bundle['metadata']

    def predict(self, text: str):
        if not preprocess(text):
            raise ValueError('Enter email text containing meaningful English words.')
        probabilities = self.pipeline.predict_proba([text])[0]
        spam_index = list(self.pipeline.classes_).index('spam')
        score = float(probabilities[spam_index])
        features = self.pipeline.named_steps['tfidf'].transform([text])
        return {'prediction': 'SPAM' if score >= 0.5 else 'LEGITIMATE',
                'spam_probability': score, 'model': self.metadata['model'],
                'warning': ('No known vocabulary found; prediction is unreliable.' if features.nnz == 0
                            else 'Model estimate, not a guarantee of email safety.')}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('text', nargs='?')
    parser.add_argument('--file', type=Path)
    parser.add_argument('--model', type=Path, default=ROOT / 'models/pipeline.joblib')
    args = parser.parse_args()
    text = args.file.read_text(encoding='utf-8') if args.file else args.text
    if not text:
        parser.error('Provide email text or --file.')
    print(json.dumps(Predictor(args.model).predict(text), indent=2))


if __name__ == '__main__':
    main()
