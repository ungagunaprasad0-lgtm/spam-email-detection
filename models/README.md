# Model artifacts

`python -m src.train_model` creates `pipeline.joblib`. It contains the fitted preprocessing/TF-IDF/classifier pipeline and evaluation metadata in one bundle. The fitted vectorizer is accessible as `bundle['pipeline'].named_steps['tfidf']`; the estimator is `named_steps['classifier']`.

Artifacts are excluded from Git. Retrain after cloning or changing preprocessing/dependency versions. Restart the API after training. Joblib loading can execute code: load only trusted, locally trained artifacts. The API never accepts model uploads.
