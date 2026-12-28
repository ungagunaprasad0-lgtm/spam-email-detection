# Architecture and project explanation

```mermaid
flowchart LR
    A[Public corpus or CSV] --> B[MIME parsing and data cleaning]
    B --> C[Stratified train/test split]
    C --> D[Training-only cross-validation]
    D --> E[NLP + TF-IDF + classifier pipeline]
    E --> F[Held-out metrics and plot]
    E --> G[Trusted joblib bundle]
    G --> H[FastAPI predictor]
    I[React email form] -->|POST /api/predict| H
    H -->|JSON classification| I
    H -->|Optional result metadata| J[SQLite]
```

## How to explain the project

MailGuard turns email subject and body into a spam prediction. It first normalizes the text, removes HTML and stop words, and stems words. TF-IDF represents the frequency and relative informativeness of individual words and word pairs. The training process compares Multinomial Naive Bayes with Logistic Regression. The web application uses the saved pipeline, so training and live predictions apply the same transformations.

## Key decisions

- **TF-IDF:** sparse, efficient, and appropriate for a reproducible text-classification baseline. It cannot infer meaning like a human and may miss new or obfuscated scams.
- **Naive Bayes:** a fast baseline using class-conditional feature likelihoods; `alpha` controls smoothing.
- **Logistic Regression:** a linear classifier; `C` controls inverse regularization strength. Balanced class weights are compared with ordinary weights.
- **Spam F1 for model selection:** balances precision and recall. Precision measures how often flagged mail is spam; recall measures how much spam is detected. A production system may prioritize precision to reduce false positives.
- **Pipeline:** fits TF-IDF within each training fold, preventing validation/test vocabulary leakage. Fixed, stateless text cleanup is computed once before cross-validation for speed, and the identical function is restored to the saved vectorizer for raw-text inference. See [scikit-learn's guidance](https://scikit-learn.org/stable/common_pitfalls.html).
- **One persisted bundle:** keeps the fitted vectorizer, classifier, and metadata together. The API loads it once on startup. Retraining requires restarting the server.
- **SQLite:** no external database required. Each request uses its own connection, SQL values are parameterized, and history is capped at 1,000 rows.
- **Same-origin interface:** Vite proxies development requests; FastAPI serves the production bundle. No permissive cross-origin policy is required.

## Evaluation boundaries

The model does not inspect sender reputation, DNS, linked sites, attachments, or images. The corpus is old and English-oriented. Random splitting and deduplication do not guarantee independence across email threads or campaigns. Metrics must be described as held-out performance on this dataset, not universal accuracy. The reported classifier probability is not calibrated.

## Useful future work

Evaluate on a recent, independently labeled email set; split by thread/campaign or time; calibrate probabilities using training-only validation; tune thresholds for false-positive costs; add explicit user feedback; introduce authentication and per-user storage before shared deployment. Inbox integration would be a separate feature with explicit user authorization and provider credentials.
