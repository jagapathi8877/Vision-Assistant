# AITAM 2.0 — Multimodal Vision Assistant for the Visually Impaired
## Hackathon Solution Architecture & Project Proposal

> **Target Problem Statement:** #4 — AI Assistive Technology for Persons with Visual Impairments  
> **Focus Domain:** Complete Real-World Visual Accessibility (Voice-First Multimodal AI)

---

## 1. Executive Summary

Traditional computer vision assistive tools rely on bounding-box object detectors (e.g., standard YOLO) trained on fixed datasets like COCO-80. In practice, this fails visually impaired users because **knowing that an object is a "suitcase" or "bottle" does not provide meaningful independence**.

A visually impaired person needs **contextual comprehension**:
* *"Is this a ₹500 or ₹100 note?"*
* *"What medicine is in this bottle, and what is its dosage?"*
* *"Is there an open doorway or a step in front of me?"*
* *"What is this container in my hand?"*

**AITAM 2.0** replaces rigid bounding-box detectors with a unified **Multimodal Vision-Language Model (VLM)** pipeline paired with **high-quality Indian Voice AI (Sarvam AI)** to deliver a voice-first, highly accessible assistive platform.

---

## 2. Why Traditional YOLO Fails vs. Why Multimodal VLM Wins

```
+-----------------------------+-------------------------------------------------------+-------------------------------------------------------------+
| Feature                     | Traditional YOLO (COCO 80)                            | AITAM 2.0 (Multimodal Vision-Language Model)                |
+-----------------------------+-------------------------------------------------------+-------------------------------------------------------------+
| Vocabulary                  | Rigid 80 classes only (no lunchbox, medicine, keys)   | Infinite / Open-Vocabulary (recognizes any item in context) |
| Currency Recognition        | Cannot detect denominations (₹10, ₹50, ₹100, ₹500)    | Instant denomination & orientation identification           |
| Text & Signboards           | Cannot read text, street signs, or medicine labels    | Reads signs, packaging, expiry dates, and documents aloud   |
| Spatial Navigation          | Only provides box coordinates                         | Natural spatial instructions ("Step down 3 feet ahead")    |
| Interactive Voice Q&A       | Not possible (one-way detector)                       | Interactive dialogue ("What am I holding in my right hand?")|
+-----------------------------+-------------------------------------------------------+-------------------------------------------------------------+
```

---

## 3. Core Feature Architecture

```mermaid
flowchart TD
    subgraph InputLayer["1. Input & Accessibility Layer"]
        Camera["Camera Stream / Snapshot\n(Webcam or Phone)"]
        Mic["Voice Input\n(Web Speech / Sarvam STT)"]
        Buttons["Accessible High-Contrast UI\n(Large Touch Targets + Haptics)"]
    end

    subgraph IntelligenceLayer["2. Multimodal Intelligence Engine"]
        VLM["Gemini 2.0 Flash Vision Engine\n(Multimodal Scene, Text, Currency, Spatial)"]
        Router["Assistive Mode Router"]
        PromptEngine["Assistive Prompt Templates\n(Spatial / Currency / Document / Safety)"]
    end

    subgraph OutputLayer["3. Audio & Safety Output Layer"]
        SarvamTTS["Sarvam Voice AI (bulbul:v3)\nNatural Indian English / Hindi Narration"]
        BrowserTTS["Local Speech Synthesis\n(Instant Zero-Latency Ambient Alerts)"]
        OfflineSafety["Offline Emergency Engine\n(Web Audio Siren + Device Vibration)"]
    end

    Camera --> Router
    Mic --> Router
    Buttons --> Router
    Router --> PromptEngine --> VLM
    VLM --> SarvamTTS
    Router -->|Ambient Alert| BrowserTTS
    Router -->|Emergency Trigger| OfflineSafety
```

---

## 4. Problem Statement Feature Breakdown

### 1. Real-Time Spatial Awareness & Obstacle Detection
* **Capability:** Scans the camera view and explains spatial depth and direction in natural language.
* **Example Speech:** *"A chair is about 3 feet directly in front of you. Walkway is clear to your left."*

### 2. Currency & Coin Recognition
* **Capability:** Identifies Indian Rupee currency notes (**₹10, ₹20, ₹50, ₹100, ₹200, ₹500**) and coins, confirming authentic features and orientation.
* **Example Speech:** *"500 Rupee note, front side facing up."*

### 3. Document, Packaging & Signboard OCR
* **Capability:** Reads street signs, room doors, medicine strips, restaurant menus, and food packaging.
* **Example Speech:** *"Paracetamol 500mg tablets. Expiry date: December 2026. Take one tablet after meals."*

### 4. Interactive Conversational Assistant ("What is this?")
* **Capability:** The user presses **Talk** and asks questions naturally. The system captures the camera snapshot and answers precisely.
* **Example Interaction:**
  * **User:** *"What container am I holding?"*
  * **Assistant:** *"You are holding a blue rectangular plastic lunch box with a sealed lid."*

### 5. Offline Emergency SOS & Safety
* **Capability:** 100% offline fallback. If the user is in danger or loses connectivity, a single tap triggers a loud local siren using Web Audio API oscillators, device vibration, and broadcast alerts.

---

## 5. Technology Stack

| Layer | Component | Technology | Rationale |
| :--- | :--- | :--- | :--- |
| **Vision Intelligence** | Multimodal Vision-Language Model | **Gemini 2.0 Flash Vision API** | ~400ms latency, open-vocabulary recognition, currency & document reading |
| **Voice Synthesis** | Indian Accent TTS | **Sarvam AI (`bulbul:v3`)** | High-fidelity natural Indian English & multilingual voices |
| **Voice Recognition** | Speech-to-Text | **Web Speech API + Sarvam STT** | Instant zero-cost browser STT with cloud fallback |
| **Backend** | API Gateway & Orchestration | **Python FastAPI + Uvicorn** | Async, high-throughput, seamless key rotation |
| **Frontend** | Voice-First Accessible Web App | **HTML5 + Vanilla CSS3 + JavaScript** | High-contrast WCAG dark mode, ARIA live regions, zero bloat |
| **Resilience** | Offline Fallback | **Web Audio API + Local TTS** | Emergency siren and critical local alerts work with zero network |

---

## 6. Implementation Roadmap

```
  Phase 1: Vision Backbone Upgrade
  ├── Add Gemini 2.0 Flash Vision integration in backend/services/vlm_service.py
  └── Configure task-specific prompt templates (Currency, OCR, Spatial, Object Q&A)

  Phase 2: Frontend Dedicated Assistive Modes
  ├── Mode 1: 🔍 Surroundings & Obstacles (Spatial narration)
  ├── Mode 2: 💵 Currency Reader (Instant Indian Rupee detection)
  ├── Mode 3: 📖 Signboards & Documents (Text reader)
  └── Mode 4: 🎤 "What is this?" (Interactive voice Q&A)

  Phase 3: Cost-Optimized Routing & Edge Fallbacks
  ├── Free browser TTS for ambient alerts & emergency
  └── Sarvam AI TTS for on-demand detailed descriptions
```

---

## 7. Hackathon Value & Impact Alignment

1. **True Independence:** Replaces vague object tags with actionable real-world information (currency amounts, medicine names, clear pathways).
2. **Built for Indian Context:** Tailored for Indian currency notes, Indian accents, multilingual capabilities, and local emergency handling.
3. **Inclusive Design:** 100% accessible via voice and high-contrast touch targets, adhering to WCAG accessibility standards.
