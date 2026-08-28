# AITAM — AI Assistive Tech for the Visually Impaired

AITAM is an AI-powered assistive technology platform designed to help visually impaired individuals understand and interact with their surroundings in real-time. It combines local object detection (YOLOv8) with cloud-based generative AI (Sarvam AI) to provide a voice-first, highly accessible experience.

## Features

*   **Real-time Spatial Awareness:** Uses YOLOv8 to continuously monitor the camera feed for objects, obstacles, and people.
*   **Intelligent Orchestration ("The Brain"):**
    *   *Observation Memory:* Tracks the scene over time to only announce new or changing elements.
    *   *Event Filter & Priority Engine:* Determines what is safe, important, or urgent (e.g., a person close by is announced before a chair in the distance).
    *   *Speech Cooldown:* Prevents notification spam by ensuring the same object isn't repeatedly announced.
*   **Scene Description:** Uses Sarvam's `sarvam-105b` LLM to narrate complex scenes into natural, helpful English.
*   **Document AI (OCR):** Uses Sarvam Document AI to read text from books, signs, or screens aloud.
*   **Voice Interaction:** Built-in microphone support allowing users to ask questions like "Describe surroundings" or "Read this."
*   **Cost-Routed Speech Synthesis:** Uses the browser's free, instant Text-to-Speech (TTS) for ambient alerts and emergency notifications, while reserving Sarvam's high-quality TTS (`bulbul:v3`) for detailed on-demand responses.
*   **Offline-Capable Emergency Mode:** A high-priority emergency button that instantly triggers a loud siren, vibrates the device, and speaks an alert locally, regardless of network status.
*   **API Key Rotation Pool:** Automatically rotates through a pool of Sarvam API keys to handle rate limits and credit exhaustion smoothly.

## System Architecture

The project is split into a Python FastAPI backend and a vanilla HTML/JS/CSS frontend.

### Backend (`/backend`)
*   **Framework:** FastAPI, Uvicorn
*   **Vision:** Ultralytics YOLOv8 (nano) running locally for zero-latency detection.
*   **AI Services:** `SpeechService`, `ReasoningService`, `OCRService` integrated with Sarvam AI APIs.
*   **Core:** `ObservationMemory`, `EventFilter`, `PriorityEngine`, `CommandRouter`, and `SpeechCooldown`.

### Frontend (`/frontend`)
*   **Framework:** Pure HTML5, CSS3, and JavaScript (No React/Vue required).
*   **Design:** High-contrast, dark mode, large touch targets, accessible ARIA labels.
*   **Modules:** Camera capture, Web Speech API (Mic/TTS), Awareness Loop (background), Interaction Loop (foreground).
*   **Observability:** A built-in developer Debug Panel (toggle with `Ctrl+D`).

## Setup and Installation

### Prerequisites
*   Python 3.10+
*   A webcam (or a smartphone running an app like DroidCam to act as a virtual webcam)
*   Sarvam API Keys

### 1. Clone & Configure
Ensure your project structure looks like this:
```
AITAM_Hackathon_V1/
├── backend/
├── frontend/
├── Sarvam_API_keys   <-- You must create this file
└── README.md
```

Create a file named `Sarvam_API_keys` in the root directory. Paste your Sarvam API keys into this file, one key per line, with no commas or quotes.

### 2. Install Backend Dependencies
Open a terminal in the project root and run:
```bash
python -m venv venv
# Windows:
.\venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

cd backend
pip install -r requirements.txt
```
*(Note: The first time you run the app, the YOLOv8n model weights will be downloaded automatically).*

### 3. Run the Backend Server
From the project root:
```bash
.\venv\Scripts\python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```
The backend will now be running at `http://localhost:8000`.

### 4. Run the Frontend
You can run the frontend using Python's built-in HTTP server. Open a new terminal in the `frontend` directory:
```bash
cd frontend
python -m http.server 5500
```
Open your browser and navigate to **`http://localhost:5500`**.

## Using the Application

1.  **Grant Permissions:** When you first load the page, grant the browser permission to access your camera and microphone.
2.  **Enable Camera:** Click the "Camera" button to start the video feed and the background awareness loop.
3.  **Voice Commands:** Click the "Talk" button and try saying:
    *   *"Describe surroundings"*
    *   *"Read this"*
    *   *"Stop"*
4.  **Debug Mode:** Press `Ctrl+D` to open the developer debug panel. Here you can monitor your API key pool status, recent events, their priority scores, and YOLOv8's live detections.
5.  **Using a Phone Camera:** For presentations, it is recommended to install **DroidCam** on your smartphone and PC. Connect via USB, and select "DroidCam Source" when the browser asks for a camera. This allows you to walk around and point your phone at objects while viewing the processing on your laptop screen.
