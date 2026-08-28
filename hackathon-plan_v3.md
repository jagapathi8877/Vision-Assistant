# AI Assistive Tech for Visually Impaired Users — 24-Hour Execution Plan
*(v2 — updated after architecture/cost/resilience review)*

## 0. Guiding Principle
> The system continuously perceives the environment but does not continuously speak. It converts perception into events, prioritizes by relevance/urgency, and speaks only what is new, useful, requested, or safety-critical.

Optimize for: **existing model > custom model**, **reliable feature > impressive unfinished feature**, **complete loop > many disconnected demos**.

### 0.1 Decision Status (locked vs. still open)

| Decision | Status |
|---|---|
| **Object detection model** | **LOCKED: YOLOv8** (nano/small variant). Build the rest of the pipeline around this as a fixed constraint — do not swap in YOLO-World or any other detector mid-build without a deliberate re-plan. |
| Reasoning / scene description, STT, TTS, OCR, translation provider | Sarvam, as covered in §2.4 — treat as default unless the team decides otherwise |
| Backend language/framework | Open — pick in Sprint 0 based on team strength (Python leans natural given YOLOv8) |
| Currency detection module | Open — see §2.7, deferred to Phase 4 |
| Second/fallback LLM provider | Open, optional, not required — see §2.4 |

Locking object detection to YOLOv8 now means Sprint 0 doesn't need to spend time benchmarking alternatives (like YOLO-World) — that evaluation is explicitly out of scope for this hackathon. If broader object vocabulary becomes a priority later, that's a deliberate Phase 4 decision, not a Sprint 0 distraction.

---

## 1. Roles & Contexts (who owns what)

| Role | Owns | Key deliverable |
|---|---|---|
| **Ingest/Input Lead** | Camera capture, mic capture, input router | Unified input event stream (text/voice/image tagged by type) |
| **Vision/Inference Lead** | Object detection (YOLOv8), OCR trigger, frame sampling | Object list + bounding boxes + confidence per frame |
| **Speech Lead (STT/TTS)** | Sarvam STT/TTS, browser fallback chain | Voice-in → text, text → voice-out, with fallback |
| **Assistant/Orchestration Lead** | Event filter, priority engine, command router, recent-observation memory | The "brain" — decides *whether* and *what* to say |
| **Integration/Backend Lead** | API keys, **key pool / rotation manager**, backend proxy, service wiring, env config | One backend service gluing all pieces, with fallbacks and multi-key resilience |
| **Frontend/Accessibility Lead** | Voice-first UI, big controls, repeat/stop, demo polish | Usable, low-vision-friendly interface |

One person can double up on 2 roles for a small team; Orchestration and Integration should not be the same person if avoidable (integration needs to be unblocked early while orchestration logic is iterated).

---

## 2. Architecture

### 2.1 High-level modular pipeline
```
CAMERA/MIC/TEXT → INPUT ROUTER → [STT if voice] → COMMAND/EVENT UNDERSTANDING
      → CONTINUOUS VISION (YOLOv8 objects + OCR trigger)
      → RECENT-OBSERVATION MEMORY (diff against last N frames)
      → EVENT FILTER (new? relevant? safety?)
      → PRIORITY ENGINE (Emergency > Danger > New info > User request > Ambient)
      → RESPONSE GENERATION (rule-based for fixed commands; Sarvam LLM call for open-ended reasoning)
      → TTS (Sarvam primary → browser TTS fallback)
      → USER
```

### 2.2 Two operating loops (must both exist, run independently)
- **Awareness loop (background, continuous):** camera → YOLOv8 → event filter → priority → speak *only if event clears threshold*.
- **Interaction loop (on-demand):** voice command → STT → command router → specific capability (OCR / scene description / currency / emergency) → TTS.

### 2.3 Component list (build these yourselves — no AI needed)
- Recent-observation memory / diffing
- Event priority scorer
- Speech cooldown manager
- Command router (rule-based keyword matching for fixed commands: "repeat," "stop," "emergency," "read this")
- **Key pool / rotation manager** (see §2.6) — also pure application logic, no AI

### 2.4 Where models/APIs plug in (swappable, never hard-coded as "the" architecture)

**Only two AI systems are actually required:**

| Capability | Primary | Fallback |
|---|---|---|
| Object/obstacle detection | **YOLOv8** (local/hosted inference — the one thing Sarvam doesn't cover) | Any pretrained cloud vision API |
| Scene reasoning ("describe surroundings") | **Sarvam LLM** (sarvam-30b for speed, sarvam-105b for quality) | Optional second LLM (e.g., Gemini free tier) — last resort only, not required |
| OCR ("read this sign") | **Sarvam Document/Vision AI** | Device-native OCR |
| STT | **Sarvam** | Browser/device STT |
| TTS | **Sarvam** | Browser/device TTS |
| Translation | **Sarvam-Translate / Mayura** | Skip — process in detected language if supported |

**Key simplification from earlier drafts:** Gemini (or any second LLM) is *not* part of the required stack. Sarvam alone covers reasoning, STT, TTS, OCR, and translation. A second LLM provider is only worth wiring in during Sprint 4/5, as a last-resort fallback for the scene-description step specifically — never a Day-1 dependency. This means one fewer API key, one fewer billing dashboard, one fewer rate-limit surface to manage.

Design every one of these as an interface (`SpeechService`, `VisionService`, `ReasoningService`) with the provider swapped behind it — never call a provider SDK directly from orchestration logic.

### 2.5 Data flow contract (keep this fixed all day so teams can work in parallel)
```json
// Input event
{ "type": "voice|text|frame", "payload": "...", "timestamp": "...", "lang": "en|te|..." }

// Vision output
{ "objects": [{"label":"person","conf":0.9,"bbox":[...]}], "text_regions": [...] }

// Assistant event (internal)
{ "event_type": "object|obstacle|ocr|command|emergency",
  "priority": 0-5, "message": "string", "should_speak": true|false }
```
Agree on these three JSON shapes in the first hour — it's the seam that lets 4-5 people build in parallel without blocking each other.

### 2.6 Key pool / rotation pattern (concept, not code)

Every Sarvam-calling service sits behind the `SpeechService`/`ReasoningService` interface, and that interface talks to a small **Key Manager** instead of a single hardcoded key:

- All available keys (legitimately held — e.g., one per teammate's own account, not manufactured accounts) go into the env config as a list, not a single value.
- The Key Manager tracks, per key: whether it's currently rate-limited (cooldown timer) or exhausted (out of credits).
- Every outgoing call asks the Key Manager for "the current usable key." If a call comes back rate-limited (429) or credit-exhausted, that key is marked down and the *same request* is retried on the next key in the pool.
- If **every** key in the pool is down, the call falls through to the browser STT/TTS fallback — the pool delays hitting that fallback, it doesn't replace it.
- Nothing else in the codebase ever imports a raw API key directly — everything goes `your code → Key Manager → Sarvam`, which is what makes rotation invisible to the rest of the system.

This is a **Sprint 1** task (built once by the Integration Lead alongside the fallback chain), not a Sprint 4 add-on — it's the same abstraction layer either way.

### 2.7 Currency Detection Module (Phase 4 extension — not core MVP)

Currency recognition is a **separate, dedicated module**, not an extra class bolted onto YOLOv8's general object detection. Currency notes are visually distinct enough (color, print pattern, size, watermark) that a purpose-built small classifier outperforms trying to teach the general detector one more class among everything else it's watching for.

**Placement in the architecture:**
```
USER: "What currency is this?" (explicit trigger — never runs continuously)
        ↓
COMMAND ROUTER → Currency Module
        ↓
Crop/isolate note region from frame
        ↓
Currency Classifier (dedicated model, separate from YOLOv8)
        ↓
"This is a 500-rupee note"
        ↓
TTS
```

**Why a separate model, and which one:** this isn't a from-scratch research problem — several existing projects have already solved it for Indian currency specifically, aimed at exactly this accessibility use case:
- Lightweight YOLOv5-based models trained specifically on Indian denominations have reported ~92%+ accuracy, validated on constrained hardware (Raspberry Pi, smartphones) — proving this doesn't need serious compute.
- Lightweight CNN + MobileNet combinations compressed to TensorFlow Lite exist publicly for the same purpose, built for fast offline mobile use.
- Public datasets and trained-weight repositories already exist for ₹10/₹20/₹50/₹100/₹500 note classification — reuse one of these rather than training from scratch.

**Recommended approach for this hackathon:** adopt an existing pretrained currency-classification model/weights and wire it into the command router as a triggered mode, following the same "existing model > custom model" principle as the rest of the stack. Do not train a currency classifier from scratch during the hackathon — that's hours of data/training work for a module that isn't core to the MVP.

**Scope placement:** this belongs in **Phase 4 (extensions)**, attempted only after the Sprint 4 checkpoint (full MVP loop working end-to-end) passes. It is explicitly not part of the MVP success criteria in §4.

---

## 3. Tech Stack & Constraints

- **Backend:** Python (FastAPI) or Node (Express) — pick whichever the Vision Lead is fastest in, since YOLOv8 is Python-native (ultralytics package) and that often decides it.
- **Frontend:** Simple web app (React or plain HTML/JS) — voice-first, large touch targets, works on mobile browser (camera + mic permissions).
- **Vision (object detection — locked):** `ultralytics` YOLOv8 (nano/small variant for speed) via local inference or a hosted endpoint if hardware is thin. This choice is fixed for the hackathon (§0.1) — build the rest of the pipeline around it rather than re-evaluating detectors mid-build.
- **Speech, reasoning, OCR, translation:** Sarvam APIs, called through the Key Manager (§2.6). No second AI provider required for MVP.
- **Currency detection (Phase 4, optional):** an existing pretrained Indian-currency classifier (YOLOv5-based or lightweight CNN/MobileNet — see §2.7), kept as a separate model from the core YOLOv8 detector.
- **Deployment:** single backend process + static frontend; ngrok/similar tunnel for live demo if no cloud deploy time; otherwise one free-tier cloud VM/container.
- **Auth/security basics:**
  - All third-party API keys (including every key in the rotation pool) live server-side only (`.env`, never in frontend bundle, `.gitignore`d).
  - Backend proxies every external call — frontend never talks to Sarvam directly.
  - Exponential backoff on 429/503 built in from Sprint 1, not added later.
  - No PII persisted beyond session memory (recent-observation buffer is in-memory, not written to disk).
- **Cost/quota constraints to verify in Sprint 0:**
  - Your actual dashboard credit balance and per-minute/concurrency rate limits (don't trust marketing-page numbers — verify live).
  - Confirm cost split: TTS is the dominant cost driver (~₹0.24 per typical spoken response) vs. LLM reasoning calls (~₹0.01 per scene description) — this should inform which announcements get routed to Sarvam TTS vs. free browser TTS (see §4 cost-routing note).

---

## 4. MVP Definition

**One complete accessibility loop, not a feature list.**

**Scenario:** A user walks with the camera active.
1. System says "Assistant ready."
2. Camera detects a new object (e.g., a person or obstacle) → system speaks a brief, non-repetitive alert **via browser TTS** (ambient announcements default to free/local TTS, not Sarvam — see cost note below).
3. Same object persists → system stays silent.
4. User says "What's in front of me?" → system does on-demand scene description via Sarvam LLM + vision → speaks the answer via **Sarvam TTS** (on-demand, demo-facing responses use the higher-quality paid path).
5. User says "Read this" pointed at a sign → Sarvam OCR → Sarvam TTS reads it back.
6. User says "Emergency" → emergency workflow triggers (simulated contact/location) without depending on the AI/vision pipeline at all.

**Cost-routing note:** this isn't just a reliability choice — TTS is roughly 20x more expensive per call than the LLM reasoning step, so routing frequent ambient chatter to free browser TTS and reserving Sarvam TTS for on-demand/demo moments is both the safer *and* the cheaper default.

**Success criteria:**
- [ ] Awareness loop doesn't repeat the same announcement for an unchanged scene (event filter works)
- [ ] At least one on-demand command (scene description or OCR) works end-to-end via voice
- [ ] TTS output is audible and STT correctly transcribes a spoken command in a live demo
- [ ] Emergency path fires independent of AI/network state
- [ ] No pipeline stage crashes on missing/slow/rate-limited API response — always degrades gracefully (key rotation → browser fallback)

---

## 5. 24-Hour Sprint Plan

### Sprint 0 — Setup & Capability Testing (Hours 0–3)
**Goal:** Prove each raw capability works before building UX on top of it.
- Verify Sarvam STT/TTS/LLM/OCR actually work for target language; check **actual dashboard rate limits and credit balance** (don't assume marketing numbers); run YOLOv8 nano on a sample frame; test browser mic/camera permissions.
- Agree and freeze the 3 JSON data contracts (§2.5).
- Collect all legitimately-held Sarvam keys from teammates for the rotation pool (§2.6) — don't create new accounts purely to pad the pool.
- **Checkpoint:** Every team member has made one successful raw API/model call end-to-end (screenshot/log, not a UI).

### Sprint 1 — Skeleton Pipeline + Key Manager (Hours 3–7)
**Goal:** Wire the dumbest possible end-to-end path: camera frame → YOLOv8 → console log; voice → STT → console log; text → TTS → audio out.
- Build the Key Manager (§2.6) now, alongside the fallback chain — this is the same abstraction layer, not a separate system to bolt on later.
- No event filtering/priority yet — just prove data flows through all layers and survives a simulated rate-limit/key failure.
- **Checkpoint:** A frame produces an object list in logs; a spoken word produces correct text; typed text produces audible speech; killing the active key manually triggers rotation to the next key without breaking the call.

### Sprint 2 — Orchestration Core (Hours 7–12)
**Goal:** Build the actual "brain": recent-observation memory, event filter, priority scorer, speech cooldown, command router.
- Implement rule-based routing for fixed commands (repeat/stop/emergency/read this) — no LLM call for these.
- Apply cost-routing: ambient announcements → browser TTS by default; on-demand responses → Sarvam TTS.
- **Checkpoint:** Walking a test video/camera past a static object triggers exactly one announcement, not repeated spam.

### Sprint 3 — On-Demand Features + Emergency (Hours 12–16)
**Goal:** Implement "Describe surroundings" (Sarvam LLM + vision), "Read this" (Sarvam OCR + TTS), and Emergency mode (independent, no AI dependency).
- **Checkpoint:** All three MVP success-criteria commands work individually via voice, even if UI is rough.

### Sprint 4 — Integration Pass (Hours 16–19)
**Goal:** Merge awareness loop + interaction loop into one running app; verify fallback chain end-to-end (Sarvam key 1 fails → key 2 → browser fallback).
- Optional, time-permitting: wire in a second LLM provider as a last-resort fallback for the reasoning step only (not required for MVP).
- **Checkpoint:** Full MVP scenario (§4) runs start to finish without a crash, on the actual target device/browser.

### Sprint 5 — Accessibility Polish & Hardening (Hours 19–22)
**Goal:** Voice-first UI pass, large/high-contrast controls, error messages spoken not just shown, latency tuning, logging cleanup.
- **Checkpoint:** Someone unfamiliar with the code can operate it by voice alone.

### Sprint 6 — Demo Rehearsal & Buffer (Hours 22–24)
**Goal:** Run the MVP scenario 2–3 times end-to-end exactly as it'll be demoed; fix only demo-breaking bugs; prepare the one-slide architecture explanation using the diagrams in this doc.
- **Checkpoint:** Two consecutive successful dry runs of the full demo script.

*(Insert a short team sync/review at the end of every sprint — 5 minutes, "what's blocked, what's done, what's next" — not a full retro.)*

---

## 6. Quality / Non-Functional Targets

| Dimension | Target | Notes |
|---|---|---|
| **Latency** | Announcement within ~1–2s of a genuinely new event; on-demand command response within ~3–5s | Test with real network conditions, not localhost |
| **Reliability** | No pipeline stage failure should crash the app | Every external call wrapped in try/catch, routed through the Key Manager, with browser fallback as the final layer |
| **Repeat-suppression** | Same unchanged object never announced twice within its cooldown window | This is the single most important UX quality bar |
| **Logging** | Every event (detected, filtered, spoken, command received) logged with timestamp + priority + which key/provider served it | Makes debugging live demo issues fast |
| **Observability** | Simple in-app debug panel showing last N events + their priority/suppressed status + current active key | Huge time-saver during Sprint 4–5 debugging |
| **Testing** | Manual test script covering: static scene (no repeat), new-object trigger, one on-demand command, emergency trigger, one fallback (simulated key failure/API down) | Run this script at the end of every sprint from Sprint 2 onward |
| **Documentation** | One README with: architecture diagram, data contracts, how to run, known limitations | Written incrementally, not at hour 23 |

---

## 7. Risk Assessment & Contingencies

| Risk | Impact | Contingency |
|---|---|---|
| Sarvam per-minute rate limit hit during simultaneous team testing | Calls fail with 429 | Key rotation pool (§2.6) spreads load; agree on a shared testing window in Sprint 0 |
| Sarvam key credits exhausted mid-demo | Voice/reasoning path breaks live | Key rotation to next pooled key; browser STT/TTS as final fallback — built in from Sprint 1, not added later |
| YOLOv8 too slow on demo hardware | Awareness loop laggy or drops frames | Use nano model, reduce frame sampling rate (e.g., 1 frame/sec, not every frame) |
| Event filter over- or under-suppresses | Demo looks either noisy or unresponsive | Tune cooldown/priority thresholds explicitly during Sprint 5 with real test video |
| Camera/mic permissions fail on demo device/browser | Whole demo blocked | Test on the exact demo device early (Sprint 0/1), have a pre-recorded video as ultimate fallback |
| Team blocked waiting on one integration point | Lost hours | Freeze JSON data contracts in Sprint 0 so components can be stubbed and developed in parallel |
| Scope creep (building all 6+ features fully, or adding unnecessary second AI provider) | MVP not reliable by deadline | Hold the line at §4 MVP definition and the two-model stack (YOLOv8 + Sarvam); extensions only after Sprint 4 checkpoint passes |
| API keys exposed in frontend | Security/judging deduction | Backend proxy for every external call, enforced from Sprint 1 |

---

## 8. What NOT to Build Today
Custom speech/OCR/vision/translation models, a **custom currency classifier from scratch** (reuse an existing one instead — §2.7), a full navigation/GPS system, exhaustive object taxonomies, a polished native app, a swap away from the locked YOLOv8 decision (§0.1), or a second/third AI provider "just in case." The judged innovation is the **orchestration layer** (perceive → remember → filter → prioritize → decide-to-speak → respond) plus the **resilience layer** (key rotation → graceful fallback) — not the raw AI capabilities themselves, and not the number of providers or models wired in.
