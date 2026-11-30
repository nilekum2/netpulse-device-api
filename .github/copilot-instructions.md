# Project Architecture & Coding Standards

## Stack

- Backend: FastAPI under `/app`, served at `http://localhost:8000`.
- Frontend: React + TypeScript + Vite under `/frontend`, served at `http://localhost:5173`.
- Backend request and response contracts are defined in `app/models.py`; endpoints are registered in `app/routes/devices.py`.

## Frontend Conventions

- Keep HTTP calls in `frontend/src/api/` and read the API origin from `import.meta.env.VITE_API_BASE_URL`.
- Match request and response fields to the Pydantic models in `app/models.py` and the routes in `app/routes/devices.py`.
- Use functional components and explicit loading, empty, and error states for API-backed views.
- Never hardcode the API origin in UI components.
- Never commit `.env` files; update `frontend/.env.example` when adding frontend variables.
- Keep frontend package scripts and dependency changes scoped to `frontend/package.json`.