"""Select parameters using training-only CV, then evaluate once on the test set."""
import argparse
import hashlib
import json
import platform
from datetime import datetime, timezone
from pathlib import Path

import joblib
import pandas as pd
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, make_scorer
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline

from src.data_collection import ROOT, clean_dataset
from src.evaluate_model import evaluate
from src.feature_extraction import create_vectorizer
from src.preprocessing import preprocess


def train(csv_path, model_dir, report_dir):
    data = clean_dataset(pd.read_csv(csv_path))
    train_x, test_x, train_y, test_y = train_test_split(
        data.text, data.label, test_size=0.2, stratify=data.label, random_state=42)
    # Cleanup has no learned state. Compute it once, rather than once per candidate.
    # Vocabulary and IDF still fit independently inside each training fold.
    normalized_train = train_x.map(preprocess)
    pipeline = Pipeline([('tfidf', create_vectorizer().set_params(preprocessor=None)),
                         ('classifier', MultinomialNB())])
    search = GridSearchCV(pipeline, [
        {'classifier': [MultinomialNB()], 'classifier__alpha': [0.1, 0.5, 1.0]},
        {'classifier': [LogisticRegression(max_iter=1500, random_state=42)],
         'classifier__C': [1.0, 4.0], 'classifier__class_weight': [None, 'balanced']},
    ], cv=StratifiedKFold(3, shuffle=True, random_state=42),
       scoring=make_scorer(f1_score, pos_label='spam'), n_jobs=1)
    print('Training seven candidates with three-fold cross-validation...', flush=True)
    search.fit(normalized_train, train_y)
    model = search.best_estimator_
    # Restore the identical normalizer for raw-text evaluation and live inference.
    model.set_params(tfidf__preprocessor=preprocess)
    report_dir.mkdir(parents=True, exist_ok=True)
    model_dir.mkdir(parents=True, exist_ok=True)
    metrics = evaluate(model, test_x, test_y, report_dir)
    metadata = {
        'trained_at': datetime.now(timezone.utc).isoformat(),
        'model': type(model.named_steps['classifier']).__name__,
        'dataset_sha256': hashlib.sha256(Path(csv_path).read_bytes()).hexdigest(),
        'train_rows': len(train_x), 'test_rows': len(test_x),
        'class_counts': data.label.value_counts().to_dict(),
        'cv_f1': float(search.best_score_), 'test_metrics': metrics,
        'python_version': platform.python_version(), 'sklearn_version': sklearn.__version__,
        'candidates': [{'parameters': {k: str(v) for k, v in params.items()},
                        'mean_cv_f1': float(score)}
                       for params, score in zip(search.cv_results_['params'],
                                                search.cv_results_['mean_test_score'])],
        'limitations': 'Historical English email corpus; random split; near-duplicate threads may remain. Scores do not establish modern inbox performance. Probabilities are uncalibrated.'}
    # One bundle prevents model/vectorizer mismatch during inference.
    temporary = model_dir / 'pipeline.tmp'
    joblib.dump({'pipeline': model, 'metadata': metadata}, temporary)
    temporary.replace(model_dir / 'pipeline.joblib')
    (report_dir / 'metrics.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')
    print(json.dumps({k: metadata[k] for k in ['model', 'cv_f1', 'test_metrics']}, indent=2))
    return metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--csv', type=Path, default=ROOT / 'data/processed/emails.csv')
    parser.add_argument('--model-dir', type=Path, default=ROOT / 'models')
    parser.add_argument('--report-dir', type=Path, default=ROOT / 'reports')
    args = parser.parse_args()
    train(args.csv, args.model_dir, args.report_dir)


if __name__ == '__main__':
    main()
