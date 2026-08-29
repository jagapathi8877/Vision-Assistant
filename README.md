# Vision Assistant (AITAM 2.0)

AITAM (AI Assistive Technology for Accessibility and Mobility) is an AI-powered assistive technology platform designed to help visually impaired individuals understand and interact with their surroundings in real-time. 

AITAM 2.0 abandons traditional rigid object detectors (like YOLO) and instead uses **Multimodal Vision-Language Models (Gemini 3.6 Flash)** to provide open-vocabulary, highly contextual, and human-like understanding of the world through a voice-first, high-contrast accessible interface.

---

## 🌟 Features

* **Real-time Spatial Awareness:** Continuously monitors the camera feed to alert the user of obstacles or people nearby.
* **Intelligent Orchestration ("The Brain"):**
  * *Observation Memory:* Tracks the scene over time to only announce new or changing elements, avoiding notification spam.
  * *Cost-Routed Speech Synthesis:* Uses the browser's free, instant Text-to-Speech (TTS) for fast ambient alerts and emergency notifications.
* **Currency Recognition:** Instantly identifies Indian Rupee denominations (₹10–₹500) and their orientation.
* **Document AI (OCR):** Reads text from books, medicine bottles, signs, or screens aloud.
* **Interactive Voice Q&A:** Built-in microphone support allowing users to ask natural questions like *"What am I holding in my hand?"* or *"Describe my surroundings."*
* **Multi-Model Failover:** Gracefully degrades to lighter models (e.g., `gemini-3.5-flash-lite`) if rate limits are hit, ensuring zero downtime.
* **Offline-Capable Emergency Mode:** A high-priority emergency button that instantly triggers a loud siren, vibrates the device, and speaks an alert locally—**100% independent of network status**.

---

## 🏗️ System Architecture

The project is split into a Python FastAPI backend and a vanilla HTML/JS/CSS frontend.

### Backend (`/backend`)
* **Framework:** FastAPI, Uvicorn (Deployed on Render)
* **Vision Intelligence:** Google Gemini Multimodal API (`gemini-3.6-flash`).
* **Core Modules:** `VLMService`, `ObservationMemory`, `EventFilter`, `CommandRouter`, and `SpeechCooldown`.

### Frontend (`/frontend`)
* **Framework:** Pure HTML5, CSS3, and JavaScript (No React/Vue required). Deployed on Vercel.
* **Design:** "Red Noir" design system. High-contrast, dark mode, large touch targets, assistive Bento Grid layout.
* **Modules:** Camera capture, Web Speech API (Mic/TTS), Awareness Loop (background), Interaction Loop (foreground).
* **Observability:** A built-in developer Debug Panel (toggle with `Ctrl+D`).

---

## 🚀 Setup and Installation (Local Development)

### Prerequisites
* Python 3.11+
* A webcam (or a smartphone running an app like DroidCam)
* A Google Gemini API Key ([Get one free here](https://ai.google.dev/))

### 1. Clone & Configure
Clone the repository and set up your environment variables:
```bash
git clone https://github.com/jagapathi8877/Vision-Assistant.git
cd Vision-Assistant
```

Create a `.env` file in the `backend/` directory:
```env
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-3.6-flash
```

### 2. Install Backend Dependencies
Open a terminal in the project root and run:
```bash
python -m venv venv
# Windows:
.\venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

pip install -r backend/requirements.txt
```

### 3. Run the Backend Server
```bash
.\venv\Scripts\python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```
The backend will now be running at `http://localhost:8000`.

### 4. Run the Frontend
Open a new terminal in the `frontend` directory:
```bash
cd frontend
python -m http.server 5500
```
Open your browser and navigate to **`http://localhost:5500`**.

---

## 🌍 Deployed Environments (Production)

The application is fully configured for cloud deployment:
- **Backend:** Deployed as a Web Service on [Render](https://render.com/). Ensure `GEMINI_API_KEY` and `CORS_ORIGINS` are set in the Render environment variables.
- **Frontend:** Deployed as a static site on [Vercel](https://vercel.com/).
- **Connecting them:** The frontend `api.js` automatically detects if it is running on `localhost` or in production, and routes requests to the Render backend accordingly.

---

## 🎤 Using the Application

1. **Grant Permissions:** When you first load the page, grant the browser permission to access your camera and microphone.
2. **Enable Camera:** Click the **"Camera"** button to start the video feed and the background awareness loop.
3. **Voice Commands:** Click the **"Talk"** button (or press `Spacebar`) and try saying:
    * *"Describe surroundings"*
    * *"Read this"*
    * *"What currency is this?"*
    * *"What am I holding?"*
4. **Debug Mode:** Press `Ctrl+D` to open the developer debug panel to monitor API routing and events.
5. **Using a Phone Camera:** For presentations, it is recommended to install **DroidCam** on your smartphone and PC. Connect via USB/WiFi, and select "DroidCam Source" when the browser asks for a camera. This allows you to walk around and point your phone at objects while viewing the processing on your laptop screen.
