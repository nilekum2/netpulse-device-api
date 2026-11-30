# Project Architecture & Coding Standards

## Stack
- Backend: Python FastAPI located in `app/` (runs on `http://localhost:8000`).
- Frontend: React + Vite located in `frontend/` (runs on `http://localhost:5173`).

## Frontend Conventions
- Keep all API calls centralized in `frontend/src/api/` and use `import.meta.env.VITE_API_BASE_URL` for the API base URL.
- Match request and response payloads strictly to the Pydantic schemas in `app/models.py` and the API routes in `app/routes/`.
- Use functional components, React hooks, and explicit loading and error states for every API call.
- Never hardcode `http://localhost:8000` inside UI components.
- Never commit `.env` files; always update the appropriate `.env.example` when adding environment variables.