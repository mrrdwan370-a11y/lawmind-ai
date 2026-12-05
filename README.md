# LawMind AI

Arabic-first legal research assistant for Egyptian law. Flutter app + Django REST backend.

## Live backend (free tier)
- API base: https://lawmindai.pythonanywhere.com
- Health: https://lawmindai.pythonanywhere.com/api/v1/health/
- Django admin: https://lawmindai.pythonanywhere.com/admin/ (Arabic RTL)
- Host: PythonAnywhere free account `lawmindai`, Python 3.13 + virtualenv, SQLite, WhiteNoise static.
- The release APK is built with this URL baked in (`vars.API_URL` in `.github/workflows/apk.yml`); the login screen can still override it.

## Layout
- `backend/` Django 5.2, DRF, SimpleJWT. Apps: accounts, legal_library, rag_engine, ai_assistant, case_management, document_processing, legal_reports, notifications, subscriptions, audit_logs.
- `app/` Flutter client (AR/EN, RTL, dark + gold).

## Run the backend
```
cd backend
pip install -r requirements.txt
cp .env.example .env   # set SECRET_KEY, optional LLM_PROVIDER and key (env vars only)
python manage.py migrate
python manage.py seed_categories
python manage.py createsuperuser
python manage.py runserver
python manage.py test tests
```
Web admin: `/panel/`. Docker: `docker-compose up`.

## Honest limits
- The legal library is empty until an admin uploads real, verified sources. `seed_demo` adds one clearly labelled invented DEMO document.
- The assistant is retrieval-only unless `LLM_PROVIDER` and a key are set server-side and the user gave AI consent. It answers only from retrieved sources with citations, and says so when no source matches.
- Search is hybrid BM25 + hashing embedder (swappable). No pgvector, Celery or OCR by default; processing is synchronous.
- Accuracy is not 100%. Output is research support, not legal advice.

## Build the app
```
cd app
flutter build apk --release --dart-define=API_URL=https://your-server
```
The server URL can also be changed on the login screen.
