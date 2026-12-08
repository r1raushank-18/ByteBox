# BYTE BOX - Smart Canteen Token System

Innovation and Design Thinking Lab project, GNIOT.

BYTE BOX lets students order food from the campus canteen, get a token number, and collect the order when it is ready, so there are no long queues.

## Team
- Raushan Kumar B1-44
- Atulya Singh B1-19
- Man Mohan B1-67
- Anuj Vishwakarma B1-63
- Ayush Mishra B1-19
- Ayush Singh B1-65

## Features
- Menu with search, categories and a 100% vegetarian listing
- Cart, checkout and a unique token for every order (for example B-101)
- Live order tracking page for customers
- Staff board with Preparing and Ready for Pickup columns
- Owner dashboard: sales history by date, menu management, CSV export, payment settings
- Payment: Cash at counter, or online with UPI (QR code or UPI app link plus payment screenshot confirmed by staff)
- Staff and owner sign-in with ID reset option
- Installable web app (PWA) and Android app (APK)

## Technology
- Prototype and app: HTML, CSS, JavaScript, localStorage, Capacitor (Android), Android Studio
- Full project: React, Tailwind CSS, Python (FastAPI), MongoDB, JWT and bcrypt

## Repository structure
- `report/` - project report
- `presentation/` - PPT
- `prototype/` - working prototype source (`standalone/` single file, `web/` PWA files, `app-build/` Android build files)
- `apk/` - installable Android app (`app-debug.apk`)
- `docs/` - study guide and payment module notes
- `backend/`, `frontend/` - original full-stack project source code

## How to run the prototype
1. Open `prototype/standalone/bytebox-prototype.html` in any browser.
2. To install the Android app, copy `apk/app-debug.apk` to an Android phone, allow installs from unknown sources, and open it.
3. To build the APK again, follow the steps in `prototype/ANDROID_STEPS.md`.

## Notes
- The prototype stores data in the browser or phone only. The full-stack project uses MongoDB.
- Online payment is confirmed manually by staff. Automatic confirmation needs a payment gateway and a server.
