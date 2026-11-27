# Device API

Install dependencies and start the development server from this directory:

```bash
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

For local development, open `http://127.0.0.1:8000/docs`. If the app is
accessed through an HTTPS proxy or port forward, use that same HTTPS origin
and append `/docs`; do not open an `http://` address from an HTTPS page.