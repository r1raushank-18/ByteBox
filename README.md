# BYTE BOX — Canteen Token System

BYTE BOX is a full-stack GNIOT campus canteen demonstration built with React, FastAPI and MongoDB.

## Run locally
1. Start MongoDB and keep the existing `backend/.env` database values.
2. In `backend`, run `pip install -r requirements.txt` and `uvicorn server:app --reload --host 0.0.0.0 --port 8001`.
3. In `frontend`, run `yarn install` and `yarn start`.
4. The backend seeds 12 menu items and an admin account on startup. Credentials are in `/app/memory/test_credentials.md`.

## Main flows
- `/` customer menu, search, filters and persistent cart
- `/checkout` server-validated Cash at Counter checkout
- `/order/:id` token tracking with polling
- `/staff/login` and `/staff` protected live token board
- `/admin` metrics and menu availability
- `/admin/menu` add menu items

## Data model
MongoDB collections `users`, `menu_items`, `orders`, and `counters` store authentication, menu data, order snapshots, and token sequencing. Order items preserve name and price snapshots. JWT cookies protect staff/admin endpoints.

For production, set a long random `JWT_SECRET`, replace the seeded administrator password, restrict `FRONTEND_URL`, and use HTTPS. A separate frontend host, FastAPI host, and managed MongoDB instance are needed for deployment; GitHub stores the source but does not host the backend.
# Here are your Instructions
