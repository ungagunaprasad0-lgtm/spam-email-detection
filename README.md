# MailGuard — Spam Email Detection

A complete Python and React project that classifies email text as **SPAM** or **LEGITIMATE**. It includes dataset collection, NLP preprocessing, TF-IDF features, model comparison, held-out evaluation, a prediction API, and a responsive dashboard with optional SQLite history.

![MailGuard email analyzer](docs/screenshot.png)

## Start on Windows

Prerequisites: Python **3.13**, Node.js **22.22.2+**, Git, and an internet connection for the initial dependency and corpus downloads. Node 22 is the tested release line.

Open PowerShell in this project folder:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\setup.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\start.ps1
```

The setup script creates an isolated environment, installs dependencies, downloads the corpus, trains and evaluates the model, and builds React. Training can take several minutes. The execution policy option applies only to that process.

Open **http://127.0.0.1:8000**. Interactive API documentation is at **http://127.0.0.1:8000/docs**. Stop the server with `Ctrl+C`. Once setup is complete, only the start command is needed.

On the machine where this project was first prepared, the environment, dataset, trained model, and frontend build may already exist. In that case, run the start command directly. These generated files are deliberately not committed.

## Start on macOS / Linux

```sh
sh scripts/setup.sh
.venv/bin/python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
```

## Seven modules

| Module | Implementation | Output |
| --- | --- | --- |
| Dataset collection | `src/data_collection.py` | Clean CSV and provenance manifest |
| NLP preprocessing | `src/preprocessing.py` | HTML removal, normalization, tokenization, stop-word removal, Porter stemming |
| TF-IDF features | `src/feature_extraction.py` | Unigram/bigram vocabulary, up to 30,000 features |
| Model training | `src/train_model.py` | Naive Bayes / Logistic Regression comparison and saved pipeline |
| Evaluation | `src/evaluate_model.py` | Accuracy, spam precision/recall/F1, confusion matrix |
| Prediction | `src/predict.py` | Reusable predictor and command-line inference |
| Web interface | `backend/`, `frontend/` | FastAPI, React, SQLite history, model dashboard |

## Training and evaluation

Run commands from the repository root using the virtual environment's Python (`.venv\Scripts\python.exe` on Windows or `.venv/bin/python` on Unix):

```sh
python -m src.data_collection
python -m src.train_model
python -m src.predict "Congratulations! Claim your cash prize now."
python -m src.predict --file path/to/email.txt
```

The data importer uses the [Apache SpamAssassin public corpus](https://spamassassin.apache.org/old/publiccorpus/). To use your own data, substitute `python -m src.data_collection --csv path/to/source.csv`; see [dataset instructions](data/README.md).

The split is stratified, deterministic (`random_state=42`), and 80/20. Seven model configurations are compared by spam F1 using three-fold cross-validation **only on the training split**. Deterministic text cleanup is computed once per training email; it learns no data-dependent state. Each fold fits its own TF-IDF vocabulary inside a scikit-learn pipeline. The same cleanup function is restored on the selected pipeline before raw-text test evaluation and saving. The selected model is fitted on the training split and evaluated once on the held-out test split. The saved artifact remains the evaluated model; it is not silently refitted on the test data.

Measured results are in [reports/metrics.json](reports/metrics.json), and the [confusion matrix](reports/confusion_matrix.png) records rows as actual classes and columns as predicted classes, in `ham, spam` order. Results are specific to this corpus and split. Normalized exact duplicates are removed, but related threads can still cross partitions. For stronger deployment estimates, use independent recent data and temporal or thread-grouped splits.

## Frontend development

Start the backend from the root:

```sh
python -m uvicorn backend.app:app --reload --host 127.0.0.1 --port 8000
```

In another terminal:

```sh
cd frontend
npm ci
npm run dev
```

Vite serves the development UI on `http://127.0.0.1:5173` and proxies `/api` to the backend. For a single-server application, run `npm run build` and restart FastAPI. Python dependencies have tested version constraints in `constraints.txt`; frontend dependencies are locked in `frontend/package-lock.json`.

## API

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Server liveness and model readiness |
| GET | `/api/model` | Training metadata and measured test metrics |
| POST | `/api/predict` | Classify up to 50,000 characters |
| GET | `/api/history?limit=20` | Recent saved results; limit 1–100 |
| DELETE | `/api/history` | Clear local history |
| GET | `/api/stats` | Counts for retained saved results |

Example JSON request:

```json
{"text": "Please review tomorrow's meeting agenda.", "save_history": false}
```

Responses contain `prediction`, `spam_probability`, `model`, and `warning`. The threshold is 0.5. The probability is an **uncalibrated model estimate**, not a guarantee that an email or link is safe. Unrecognized vocabulary produces an explicit warning. Missing models return HTTP 503 with setup guidance; blank or oversized input returns HTTP 422.

`MODEL_PATH` and `DATABASE_PATH` optionally override artifact and SQLite locations. Defaults are `models/pipeline.joblib` and `runtime/history.sqlite3`.

## Privacy and scope

Email text is processed locally and never stored by the API. History is opt-in, retains at most 1,000 results, and contains only time, classification, probability, and model name. The UI can clear it. The app does not connect to an inbox, deliver mail, open links, inspect attachments, or run continuous background monitoring. “Real-time” means prediction when the user submits text.

This is a local, single-user educational application. Keep it bound to `127.0.0.1`. Public or shared hosting requires authentication, per-user data isolation, request-body limits at the reverse proxy, rate limits, TLS, and operational monitoring. It is not a malware scanner or a production mail gateway. Only load trusted model artifacts. Fonts use a Google Fonts stylesheet with local fallback fonts; email content is never sent to that service.

## Checks

```sh
python -m pytest -q
cd frontend
npm test
npm run build
```

Tests cover preprocessing, MIME attachment/header exclusion, duplicate/conflict removal, prediction consistency, validation, privacy, history persistence, missing-model behavior, frontend requests, results, and error states. GitHub Actions runs backend tests, frontend tests, and the production build on pushes and pull requests. Test fixtures are small synthetic examples; they are not used to report model quality.

Optional browser check: start the built application with a trained model and an isolated test history database (`DATABASE_PATH`), then run `npx playwright install chromium` and `npm run test:e2e` from `frontend`. The browser test creates and clears history, so do not point it at history you want to keep. On Windows with Microsoft Edge installed, set `$env:PLAYWRIGHT_CHANNEL = 'msedge'` instead of downloading Chromium. Screenshots are saved under the ignored `frontend/test-results/` directory.

## Push to GitHub

Create an empty GitHub repository without an initial README, then run from this folder:

```sh
git init -b main
git add .
git status
git commit -m "Build spam email detection application"
git remote add origin https://github.com/YOUR_USERNAME/spam-email-detection.git
git push -u origin main
```

If Git is already initialized, skip `git init`. Replace `YOUR_USERNAME` with your account. Git may ask you to configure your name and email or sign in. `.gitignore` excludes virtual environments, downloaded emails, model binaries, SQLite history, build output, secrets, and dependency directories. Commit source, lockfiles, tests, documentation, and measured reports. A fresh clone reproduces the artifacts with the setup script.

## Layout

```text
backend/       FastAPI routes and SQLite storage
data/          Dataset instructions; ignored local corpus and processed CSV
docs/          Architecture and project explanation
frontend/      React dashboard, component tests, Vite configuration
models/        Model instructions; ignored trained bundle
notebooks/     Exploratory data analysis notebook
reports/       Measured metrics and confusion matrix
scripts/       Setup and launch scripts
src/           Seven-module ML implementation
tests/         Python automated tests
```

See [architecture and project explanation](docs/ARCHITECTURE.md) for the workflow and design decisions.

Project source is available under the [MIT license](LICENSE). External datasets retain their original terms and are not covered by that license.
