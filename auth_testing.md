# BYTE BOX auth testing

Use the seeded admin account from `/app/memory/test_credentials.md`. Login with `POST /api/auth/login`, retain the `access_token` cookie, then call `GET /api/auth/me`. Verify an unauthenticated request to `/api/staff/orders` returns 401 and the admin can access `/api/admin/summary`.