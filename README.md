# Food Ordering Monolithic Application

A monolithic Flask web application for a DevOps deployment and auto-deploy activity using GitHub and Render.

## Run Locally
```bash
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

## Render Deployment
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `gunicorn app:app`
