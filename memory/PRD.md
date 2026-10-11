# BYTE BOX — Product Requirements Document

## Original problem statement
Build a complete, functional BYTE BOX Smart Canteen Token Management System for the GNIOT campus project (AID 151), with persistent data, secure JWT staff/admin authentication, customer ordering, Cash at Counter checkout, token tracking, a Preparing/Ready for Pickup staff board, admin menu/order management, responsive premium food-ordering design, sample food photography, documentation, and GitHub-ready source.

## Architecture decisions
- Existing Emergent-compatible React frontend, FastAPI backend, and MongoDB persistence.
- JWT access token in an httpOnly cookie; server-side role checks for staff/admin routes.
- MongoDB documents use string UUID identifiers and exclude `_id` from API responses.
- Polling every five seconds is used for order-board and customer tracking updates.
- Cash at Counter is the implemented payment method; UPI is shown as a future option.

## Personas
- Student/customer: quickly orders campus food, receives a token, and tracks pickup status.
- Counter staff: monitors active tokens and advances orders from Preparing to Ready for Pickup to Completed.
- Administrator: reviews daily metrics and controls menu availability and items.

## Core requirements (static)
Customer menu, search and category/food-type filters, persistent cart, server-side total calculation, unique token creation, order tracking, secure staff login, live board, valid status transitions, admin metrics, menu CRUD/availability, mobile responsiveness, accessible feedback states, and documented setup.

## Implemented — 2026-10-11
- Seeded 12 realistic menu products with Indian canteen categories, INR pricing, Veg/Non-Veg labels, availability and food imagery.
- Built responsive customer menu, search/filter controls, localStorage cart, checkout validation, Cash at Counter order creation and token confirmation.
- Built order status tracking with five-second polling and Preparing/Ready for Pickup/Completed workflow.
- Built JWT login, seeded admin provisioning, httpOnly cookie sessions, role guards, login lockout after five failures, and password resync on environment change.
- Built dark staff board with live counts, refresh, active order cards and status action buttons.
- Built admin dashboard metrics, menu availability controls, and add-menu flow.
- Added README, auth testing notes, credentials handoff, and mobile/desktop styling.
- Updated customer experience to dark charcoal theme, removed Non-Veg products from the database/API/order validation, forced admin-created items to Veg, and added prominent Veg-only labels and product badges.
- Added project demo credentials directly to the staff login screen for the faculty demonstration.

## Prioritized backlog
### P0
- Production secret rotation and HTTPS cookie configuration before public deployment.
- Add customer reference verification before exposing order details in a public tracking route.

### P1
- Add staff user provisioning screen/CLI for non-admin staff accounts.
- Add admin edit/delete forms and searchable order management table.
- Add automated browser regression coverage to the repository.

### P2
- Add genuine UPI provider integration.
- Add kitchen print view and optional pickup notification sound.
- Add popularity charts and date-range analytics.

## Next tasks
1. Replace development JWT secret and admin password in the hosting environment.
2. Configure a managed MongoDB database and restrict CORS to the deployed frontend origin.
3. Add secure order-reference verification for public tracking.
4. Complete admin edit/delete and order search enhancements.