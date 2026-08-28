# AITAM 2.0 — Work Progress, Architecture & Development Log
## AI Assistive Technology for Persons with Visual Impairment

> **Target:** Hackathon Problem Statement #4 (AI Assistive Tech for Visually Impaired)  
> **Last Updated:** August 29, 2026  
> **Status:** Production-Ready / Fully Tested & Operational  

---

## 1. Executive Summary & Problem Alignment

| Key Aspect | Details |
| :--- | :--- |
| **Problem Statement** | Problem Statement #4: AI Assistive Technology for Visual Impairment |
| **Solution Name** | **AITAM 2.0** (Multimodal Vision & Voice Assistant) |
| **Primary Vision Engine** | **Gemini 3.6 Flash Vision** (with multi-model failover to `gemini-3.5-flash-lite`) |
| **Voice Synthesis** | **Sarvam AI (`bulbul:v3`)** with seamless Browser Speech fallback |
| **Architecture** | Client-Server (FastAPI Backend + Accessible HTML5/JS/CSS Frontend) |
| **Server Ports** | Backend: `http://localhost:8000` | Frontend: `http://localhost:5500` |

---

## 2. Chronological Development & Audit Log

```
+------------+-----------------------------------+--------------------------------------------------------------+
| Phase      | Milestone / Activity              | Key Changes & Resolutions                                    |
+------------+-----------------------------------+--------------------------------------------------------------+
| Phase 1    | Codebase Audit & Setup            | • Audited repository structure, FastAPI backend, and frontend |
|            |                                   | • Created backend/.env and installed core dependencies       |
|            |                                   | • Started Uvicorn server and Python HTTP web server          |
+------------+-----------------------------------+--------------------------------------------------------------+
| Phase 2    | YOLOv8 Analysis & Limitations     | • Diagnosed root causes of misdetections (e.g., lunchbox     |
|            |                                   |   identified as 'suitcase' due to COCO-80 vocabulary limit)  |
|            |                                   | • Diagnosed indoor traffic light false positives             |
|            |                                   | • Tested open-vocabulary YOLO-World                          |
+------------+-----------------------------------+--------------------------------------------------------------+
| Phase 3    | Multimodal VLM Architecture Pivot | • Replaced rigid bounding-box YOLO with Multimodal VLM       |
|            |                                   | • Designed specialized prompt templates (Currency, Scene,    |
|            |                                   |   OCR, Object Identification, Ambient Awareness)             |
|            |                                   | • Authored PROJECT_PROPOSAL_VISION_AI.md                      |
+------------+-----------------------------------+--------------------------------------------------------------+
| Phase 4    | Gemini Vision Engine Build        | • Implemented backend/services/vlm_service.py                |
|            |                                   | • Added POST /api/vlm/analyze endpoint                       |
|            |                                   | • Upgraded model to gemini-3.6-flash & gemini-3.5-flash-lite |
|            |                                   | • Added automatic multi-model failover on rate limits        |
+------------+-----------------------------------+--------------------------------------------------------------+
| Phase 5    | Frontend UI & Rate-Limit Shield   | • Added dedicated 💵 Currency mode button                    |
|            |                                   | • Connected direct VLM handlers for Describe, Read Text, SOS |
|            |                                   | • Optimized awareness loop with motion/change gating         |
|            |                                   | • Added resilient audio fallback (Sarvam -> Browser TTS)     |
+------------+-----------------------------------+--------------------------------------------------------------+
| Phase 6    | Red Noir UI & Bento Architecture  | • Transformed entire UI to high-contrast Red Noir aesthetic  |
|            |                                   | • Added starfield parallax background, glowing crimson HUD   |
|            |                                   | • Built Assistive Bento Grid & Conic-gradient CTA button     |
|            |                                   | • Integrated live audio wave visualizer & keyboard shortcuts |
+------------+-----------------------------------+--------------------------------------------------------------+
```

---

## 3. Technical Evolution: Why the Upgrade Succeeded

### The YOLO COCO-80 Failure Mode:
Standard YOLO models are trained on the fixed MS-COCO dataset, which contains only 80 categories. When a user presented a rectangular blue plastic lunch box, YOLO was forced to classify it as a `suitcase` or `backpack`. It was also incapable of reading Indian Rupee notes, reading medicine expiration dates, or providing contextual spatial instructions.

### The AITAM 2.0 Solution:
By adopting **Gemini 3.6 Flash Vision**, the system possesses open-vocabulary comprehension and human-level multimodal reasoning:
* Recognizes any item (*"blue Tupperware lunchbox"*, *"laptop charger"*, *"prescription bottle"*).
* Reads denominations of Indian currency (*"₹500 note, front side up"*).
* Reads printed and digital text with OCR (*"Paracetamol 500mg, expiry Dec 2026"*).
* Gives natural navigation guidance (*"Chair 3 feet directly ahead; clear path to your left"*).

---

## 4. Feature Matrix & Operational Status

| Feature | Endpoint / Trigger | Intelligence Engine | Status |
| :--- | :--- | :--- | :---: |
| **🔍 Surroundings & Obstacles** | `POST /api/vlm/analyze` (`mode: scene`) | Gemini 3.6 Flash | **Active / Operational** |
| **💵 Indian Currency Reader** | `POST /api/vlm/analyze` (`mode: currency`) | Gemini 3.6 Flash | **Active / Operational** |
| **📖 Signboard & Document OCR** | `POST /api/vlm/analyze` (`mode: ocr`) | Gemini 3.6 Flash | **Active / Operational** |
| **🎤 Voice Q&A ("What is this?")** | `POST /api/process-command` | Gemini 3.6 Flash + STT | **Active / Operational** |
| **🔄 Repeat Last Speech** | Frontend memory replay | Local Web Speech | **Active / Operational** |
| **🆘 Offline Emergency SOS** | Local Web Audio oscillator | Offline Siren + Vibration | **Active / Operational** |
| **🗣️ Indian Accent Voice** | `POST /api/tts` | Sarvam AI (`bulbul:v3`) | **Active / Fallback-Safe** |

---

## 5. Rate-Limit & Reliability Architecture

```
                       [User Trigger / Action]
                                  │
                                  ▼
                     ┌─────────────────────────┐
                     │  Is Frame Changed?      │
                     │  (Client Motion Gating) │
                     └────────────┬────────────┘
                                  │ (Yes)
                                  ▼
                   ┌─────────────────────────────┐
                   │ Primary: gemini-3.6-flash   │
                   └──────────────┬──────────────┘
                                  │
                     (On Rate Limit / 429 Error)
                                  │
                                  ▼
                   ┌─────────────────────────────┐
                   │ Fallback: gemini-3.5-flash-lite│
                   └──────────────┬──────────────┘
                                  │
                                  ▼
                   ┌─────────────────────────────┐
                   │ Output to Voice Synthesizer │
                   │ (Sarvam AI / Web Speech)    │
                   └─────────────────────────────┘
```

* **Free Quota Capacity:** 15 Requests Per Minute (RPM) & **1,500 Requests Per Day (RPD)**.
* **On-Demand Preservation:** Background auto-spamming is decoupled so user clicks never run out of quota.
* **Instant Failover:** Zero-downtime transition between models in the event of burst traffic.

---

## 6. How to Run & Verify

1. **Start Backend Server:**
   ```powershell
   cd c:\Users\prana\Projects\Vision-Assistant
   .\venv\Scripts\python.exe -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
   ```

2. **Start Frontend Server:**
   ```powershell
   cd c:\Users\prana\Projects\Vision-Assistant\frontend
   ..\venv\Scripts\python.exe -m http.server 5500
   ```

3. **Verify Health:**
   * Open `http://localhost:8000/health` → returns `{"status":"ok","version":"2.0.0","vision_mode":"gemini-vlm"}`.
   * Open `http://localhost:5500` in browser, turn on **📷 Camera**, and test features.
