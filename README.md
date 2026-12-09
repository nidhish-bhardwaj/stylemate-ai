# StyleMate AI

> **"Your Wardrobe. Your Style. Your AI Stylist."**

StyleMate AI is a full-stack personal AI fashion stylist built with **React + Vite + Tailwind CSS**, **FastAPI**, **Google Gemini API (`google-genai`)**, **Open-Meteo Weather**, and **Firebase (Auth, Firestore, Storage)**.

---

## Implemented Capabilities (Phases 1–11)

- **Authentication & Personalization**: Firebase Email/Password & Google Sign-In, backend JWT verification (`firebase-admin`), and Firestore user style preferences (`users/{uid}`).
- **Digital Wardrobe + Private Storage**: Validated image upload (`JPEG`/`PNG`/`WEBP`, max 7 MB), client-side resizing, private Firebase Storage (`wardrobe/{uid}/...`) accessed via 2-hour V4 signed URLs, and full CRUD + filtering.
- **Gemini Vision Clothing Recognition**: `POST /api/v1/wardrobe/analyze` uses `google-genai` (`gemini-3.5-flash-lite`) with Pydantic structured output to auto-extract category, clothing type, main/secondary colors, pattern, style, occasions, seasons, and fabric weight.
- **AI Smart Outfit Recommendation**: Generates outfits strictly from real wardrobe item IDs, persisted to Firestore (`users/{uid}/outfits`) with favorite toggling and garment hydration.
- **Independent Outfit Verification Engine**: Deterministic validation checking inventory existence, slot/category consistency, required components, occasion appropriateness, weather constraints, and user `avoid_colors`—with automatic repair, single corrective AI retry, and rejection of invalid candidates before display.
- **Live Weather Intelligence**: Open-Meteo geocoding + forecast (`GET /api/v1/weather`) integrated into Dashboard, Outfit Stylist, and Verification Engine.
- **AI Fashion Advisor**: Wardrobe-grounded conversational stylist (`POST /api/v1/advisor/chat`) with persisted chat history and inline hydrated garment cards.
- **Virtual Try-On (Capability-Gated GCP Module)**: Isolated Vertex AI (`virtual-try-on-001`) adapter (`GET /api/v1/tryon/status`, `POST /api/v1/tryon/preview`). Reports exact setup requirements when `ENABLE_VIRTUAL_TRYON=false` or `GOOGLE_CLOUD_PROJECT` is unset rather than faking results.
- **Sustainability & Smart Shopping**: Wear-count logging (`POST /api/v1/wardrobe/{id}/wear`, `POST /api/v1/outfits/{id}/wear`), wardrobe utilization %, cost-per-wear, reuse suggestions (`GET /api/v1/analytics/sustainability`), and optional gap-based shopping picks (`POST /api/v1/shopping/recommendations`).
- **UI & Theme**: 11 responsive pages with Light/Dark theme persistence.

---

## Project Structure

```text
StyleMate AI/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # health, users, wardrobe, recommendations, weather, advisor, tryon, analytics, shopping
│   │   ├── core/            # firebase.py, logging.py, exceptions.py
│   │   ├── models/          # domain.py enums
│   │   ├── schemas/         # Pydantic request/response & Gemini structured schemas
│   │   ├── services/        # Gemini, Wardrobe, Recommendation, VerificationEngine, Weather, Advisor, TryOn, Analytics, Shopping
│   │   ├── utils/           # image_validation.py
│   │   ├── config.py
│   │   └── main.py
│   ├── tests/               # pytest suite (29 tests)
│   ├── Dockerfile
│   ├── .dockerignore
│   ├── requirements.txt
│   └── .env.example
├── firebase/
│   ├── firestore.rules
│   └── storage.rules
└── frontend/
    ├── src/
    │   ├── components/
    │   ├── constants/
    │   ├── context/
    │   ├── pages/
    │   ├── services/
    │   └── utils/
    ├── Dockerfile
    ├── nginx.conf
    ├── .dockerignore
    └── .env.example
```

---

## Local Development Setup

### 1. Prerequisites
- Python `3.11+` (tested on `3.13.6`)
- Node.js `20+` & npm
- Firebase project with **Authentication** (Email/Password + Google), **Cloud Firestore**, and **Firebase Storage** enabled
- Google Gemini API key (`GEMINI_API_KEY`)

### 2. Backend Setup & Run

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Place Firebase service account JSON in backend/credentials/firebase-service-account.json
# Fill GEMINI_API_KEY, FIREBASE_CREDENTIALS_PATH, and FIREBASE_STORAGE_BUCKET in backend/.env
uvicorn app.main:app --reload --port 8000
```

Run backend test suite:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

### 3. Frontend Setup & Run

```powershell
cd frontend
npm install
Copy-Item .env.example .env
# Fill VITE_FIREBASE_* keys in frontend/.env
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api/*` requests to `http://127.0.0.1:8000`.

---

## Security & Firebase Rules

Deploy the strict user-scoped rules in `firebase/firestore.rules` and `firebase/storage.rules` via Firebase Console or Firebase CLI so users can only access their own records and private images (`<= 7 MB`, `image/jpeg|png|webp`).

---

## Free-Tier Deployment (Render + Vercel, No Google Cloud Billing Required)

You can deploy **StyleMate AI** completely free without enabling Google Cloud Billing:

### 1. Deploy FastAPI Backend on Render (Free Docker Tier)

1. Push this project to a GitHub repository (`.gitignore` already excludes `.env`, `backend/credentials/`, and `.local_storage/`).
2. In [Render](https://render.com), choose **New → Blueprint** (uses `render.yaml`) or **New → Web Service** pointing to `backend/Dockerfile`:
   - Set these **Environment Variables** in Render:
     - `GEMINI_API_KEY`: your Gemini API key
     - `FIREBASE_CREDENTIALS_JSON`: full JSON contents of `backend/credentials/firebase-service-account.json`
     - `FIREBASE_STORAGE_BUCKET`: `instant-service-booking-system.firebasestorage.app`
     - `CORS_ORIGINS`: your deployed frontend URL (e.g. `https://stylemate-ai.vercel.app`)
     - `HF_TOKEN` *(optional)*: Hugging Face token for IDM-VTON quota stability
3. Copy your live backend URL (e.g., `https://stylemate-ai-api.onrender.com`).

### 2. Deploy React Frontend on Vercel (Works Directly via CLI Without Git)

```powershell
cd frontend
npx vercel login
npx vercel --prod
```

In Vercel Project Settings → **Environment Variables**, add `VITE_API_BASE_URL` (your Render backend URL) and the 6 `VITE_FIREBASE_*` keys from `frontend/.env`, then redeploy (`npx vercel --prod`).
Also add your Vercel domain under Firebase Console → **Authentication → Settings → Authorized domains** so Google Sign-In works on your live URL.

---

## Alternative: Deploy Frontend on Firebase Hosting (Spark Plan)

```powershell
cd frontend
$env:VITE_API_BASE_URL="https://YOUR_BACKEND_URL"
npm run build
cd ..
npx firebase-tools login
npx firebase-tools deploy --only hosting,firestore:rules
```

---

## Google Cloud Run Deployment (Requires Active GCP Billing)

### 1. Store Secrets in Google Secret Manager

```bash
gcloud secrets create stylemate-gemini-key --data-file=- <<< "YOUR_GEMINI_API_KEY"
gcloud secrets create stylemate-firebase-sa --data-file="backend/credentials/firebase-service-account.json"
```

### 2. Deploy Backend Service (`backend/Dockerfile`)

```bash
gcloud run deploy stylemate-api \
  --source ./backend \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars "APP_ENV=production,DEBUG=false,FIREBASE_STORAGE_BUCKET=YOUR_BUCKET,FIREBASE_CREDENTIALS_PATH=/secrets/firebase-sa.json,CORS_ORIGINS=https://YOUR_FRONTEND_URL" \
  --set-secrets "GEMINI_API_KEY=stylemate-gemini-key:latest,/secrets/firebase-sa.json=stylemate-firebase-sa:latest"
```

### 3. Deploy Frontend Service (`frontend/Dockerfile`)

Build and deploy the Vite SPA with your Cloud Run backend URL and public Firebase Web config:

```bash
docker build -t gcr.io/YOUR_PROJECT/stylemate-web ./frontend \
  --build-arg VITE_API_BASE_URL="https://YOUR_BACKEND_URL" \
  --build-arg VITE_FIREBASE_API_KEY="YOUR_WEB_API_KEY" \
  --build-arg VITE_FIREBASE_AUTH_DOMAIN="YOUR_AUTH_DOMAIN" \
  --build-arg VITE_FIREBASE_PROJECT_ID="YOUR_PROJECT_ID" \
  --build-arg VITE_FIREBASE_STORAGE_BUCKET="YOUR_BUCKET" \
  --build-arg VITE_FIREBASE_MESSAGING_SENDER_ID="YOUR_SENDER_ID" \
  --build-arg VITE_FIREBASE_APP_ID="YOUR_APP_ID"

docker push gcr.io/YOUR_PROJECT/stylemate-web
gcloud run deploy stylemate-web \
  --image gcr.io/YOUR_PROJECT/stylemate-web \
  --region us-central1 \
  --allow-unauthenticated
```
