# Vision Assistant — Project Documentation

> **Problem Statement:** #4 — AI Assistive Technology for Persons with Visual Impairments
> **Live Application:** [vision-assistant-lyart.vercel.app](https://vision-assistant-lyart.vercel.app/)
> **Repository:** [github.com/jagapathi8877/Vision-Assistant](https://github.com/jagapathi8877/Vision-Assistant)

---

## 1. Executive Summary
Vision Assistant is a real-time, voice-first assistive platform empowering visually impaired individuals to navigate their environment. Replacing rigid object detectors with a **Multimodal Vision-Language Model (Gemini 3.6 Flash)**, it delivers open-vocabulary scene understanding, currency identification, OCR, and voice Q&A. The system is deployed via a **FastAPI backend on Render** and a **static frontend on Vercel**.

## 2. Problem & Solution
Traditional assistive tools use detectors like YOLO (limited to 80 fixed categories), misclassifying daily objects and missing context. Vision Assistant solves this using a unified **Multimodal VLM pipeline** that provides contextual, actionable spoken information:
- **Spatial Awareness & Scene Description**
- **Currency & Document Recognition** (OCR)
- **Interactive Voice Q&A** ("What am I holding?")
- **Offline Emergency SOS** (Siren + Spoken Alert)

## 3. System Architecture
The system relies on **two decoupled loops**:
- **Awareness Loop (Background):** Runs every ~3s, analyzing frames via Gemini in `awareness` mode. Uses free browser TTS and speech cooldowns to prevent spam.
- **Interaction Loop (Foreground):** Triggered by voice/buttons. Routes commands (scene, currency, ocr, identify) and provides detailed spoken responses.

## 4. AI Models & Resilience
- **Primary Intelligence:** `gemini-3.6-flash` (via `google-genai` SDK).
- **Multi-Model Failover:** Handles rate limits (HTTP 429) gracefully: `gemini-3.6-flash` → `gemini-3.5-flash-lite` → `gemini-2.5-flash`.
- **Speech De-Duplication:** Uses Observation Memory (IoU-based tracking) and Per-label Speech Cooldowns (15s) to prevent notification spam.

## 5. Technology Stack
- **Backend:** Python, FastAPI, Uvicorn, httpx, Pydantic v2 (Hosted on Render).
- **Frontend:** HTML5, CSS3, JS, Tailwind, Iconify, Web Speech/Audio API (Hosted on Vercel).
- **AI / Pipeline:** Google Gemini Vision, GitHub Actions (CI/CD), Pytest.

## 6. Design & Accessibility
The **Red Noir** design system features a high-contrast dark theme (#080202 & crimson red), oversized touch targets, ARIA live regions, keyboard shortcuts (Space=Talk, C=Camera, S=SOS), and respects `prefers-reduced-motion`.

## 7. Setup & Deployment

**Local Development:**
```bash
git clone https://github.com/jagapathi8877/Vision-Assistant.git
cd Vision-Assistant
python -m venv venv && .\venv\Scripts\activate
pip install -r backend/requirements.txt

# Create backend/.env with GEMINI_API_KEY=... & GEMINI_MODEL=gemini-3.6-flash
.\venv\Scripts\python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
# In a new terminal: cd frontend && python -m http.server 5500
```

**Cloud Deployment:**
- **Render (Backend):** Python 3 runtime, start command `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`. Requires `GEMINI_API_KEY` and `CORS_ORIGINS`.
- **Vercel (Frontend):** Deployed as a static site. `api.js` auto-routes calls to dev/prod environments.

## 8. Usage & Commands
1. Grant camera/microphone permissions and enable the camera.
2. Use feature buttons or voice commands:
   - *"Describe surroundings"* (Scene description)
   - *"Read this"* (OCR)
   - *"What currency?"* (Currency ID)
   - *"What is this?"* (Object ID)
   - *"Emergency"* (Offline SOS)

## 9. Future Roadmap
- Multilingual voice output (Hindi, Telugu, Tamil).
- GPS navigation with obstacle awareness.
- Hybrid local/cloud object detection for low-latency offline support.
- Progressive Web App (PWA) / Native Mobile App.

---
*Vision Assistant — Built for independence, designed for accessibility.*
