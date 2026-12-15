# PTH Tutor – AI Surgical Tutor for Total Hip Replacement Training

PTH Tutor is an AI module that guides surgery students step by step through a **total hip replacement (THR, "PTH" in French)** operation inside a virtual reality training simulation. The student talks to the tutor, picks instruments and performs each step; the tutor checks every choice, explains mistakes and scores the session.

The project combines three kinds of AI in a single system:

- **Speech**: offline speech recognition so the student can give voice commands.
- **Language**: a LangGraph agent that understands the student's intent and drives the operation.
- **Vision**: YOLO models that recognise the current surgical step and detect surgical instruments in images.

> Final-year engineering project, Engineering Degree in Data Science and Artificial Intelligence, Polytechnique Sousse (Tunisia), carried out at TADREEX, February–June 2026.

---

## Features

- **22-step surgical workflow** modelled as a directed graph (incision, femoral head removal, acetabular reaming, prosthesis placement, closure, and so on), with the required tools, expected action and common errors for each step.
- **Conversational tutor agent** built with **LangGraph**: it analyses each message, checks the instrument chosen, validates the action, moves to the next step or explains the error.
- **Intent detection**: recognises tool requests, completed actions, questions about a step and off-topic messages.
- **Two LLM back-ends**: **Groq** (Llama 3.1 8B Instant) in the cloud, or a fully **local** model with **Ollama** (Qwen 2.5 1.5B Instruct).
- **Offline speech recognition** with **OpenAI Whisper** (small model), with post-processing to correct common surgical vocabulary errors.
- **Computer vision** with **Ultralytics YOLO**:
  - surgical step classification (22 classes);
  - surgical instrument detection (retractors, reamer, femoral stem, osteotome, and more).
- **Scoring**: each session gets a score out of 100 and a grade, based on progress through the 22 steps (40 points), precision, meaning the number of errors (40 points), and total duration (20 points).
- **REST API** with **FastAPI** and a **web interface** (HTML, CSS, JavaScript) for text, voice and image interaction.

---

## Architecture

```mermaid
flowchart LR
    U[Student] -->|text / voice / image| UI[Web interface]
    UI --> API[FastAPI]
    API -->|audio| ASR[Whisper ASR]
    API -->|image| VIS[YOLO step classifier<br/>+ tool detector]
    ASR --> AG[PTH Tutor agent]
    VIS --> AG
    API -->|text| AG
    AG --> G[LangGraph state machine]
    G --> LLM[LLM: Groq or Ollama]
    G --> DAG[Surgical workflow graph<br/>22 steps, NetworkX]
    G --> SC[Scoring]
    G --> API
```

For each message, the LangGraph agent runs the following flow:

```mermaid
flowchart TD
    S((message)) --> B[analyser_input]
    B --> C[verifier_outil]
    C -->|correct tool or step completed| D[executer_action]
    C -->|wrong tool| E[signaler_erreur]
    C -->|question or tool request| END1((reply))
    D -->|step finished| F[passer_etape_suivante]
    D -->|step in progress| END2((reply))
    E --> END3((reply))
    F --> END4((reply))
```

---

## Results

### Surgical step classification (YOLOv8n-cls)
| Metric | Value |
|---|---|
| Top-1 accuracy | **94.2%** |
| Top-5 accuracy | ~99% |
| Validation loss | 0.471 |
| Classes | 22 surgical steps |
| Dataset | 4,225 images (80% train / 20% validation) |
| Training | 50 epochs, 224×224, batch 32, SGD, ImageNet pretrained |
| Model size / inference | ~3 MB / ~10 ms per image |

### Surgical instrument detection (YOLOv8n-det)
| Metric | Value |
|---|---|
| mAP@50 | **75.3%** |
| mAP@50-95 | ~45% |
| Precision / Recall | ~78% / ~71% |
| Classes | 20 instruments |
| Dataset | 206 train / 52 validation images |
| Training | 100 epochs, 640×640 |
| Model size | ~6.2 MB |

*Limitation: trained on catalog-style photos, not on VR scenes. In the VR integration, the instrument name can also come directly from the engine.*

### Speech recognition (Whisper)
Tested on 15 representative surgical phrases:
| Model | Accuracy | Latency |
|---|---|---|
| tiny | 60% (9/15) | ~0.5 s |
| base | 80% (12/15) | ~1.2 s |
| **small (selected)** | **87% (13/15)** | ~2.5 s |

A medical prompt and a phonetic correction dictionary (e.g. "fera a boeufs" → "farabeuf") improve recognition of surgical terms.

### Language model comparison
Tested on 10 intent-detection cases:
| Model | Accuracy | Avg. latency |
|---|---|---|
| Qwen2.5-1.5B (local) | 80% | 5.02 s |
| Meditron-7B (local) | 80% | 44.18 s |
| **Groq Llama-3.1-8B (selected)** | **100%** | **~0.5 s** |

### Dataset
- 6 simulated PTH videos → 1,581 frames extracted → **1,091** after quality filtering
- 926 manual annotations on 22 steps (CVAT), 20 annotated instruments
- Augmentation: 845 → **4,225** step images

---

## Project structure

```
PTH_operation/
├── agents/          # PTH_Tutor class: session, state and responses
├── api/             # FastAPI application (REST endpoints)
├── config/          # Agent and LLM configuration (agent_config.json)
├── core/
│   ├── graph.py     # LangGraph agent: nodes, routing, LLM calls
│   ├── tools.py     # Surgical workflow graph (NetworkX) and helpers
│   ├── state.py     # Shared operation state
│   ├── asr.py       # Speech recognition with Whisper
│   ├── vision.py    # YOLO step classification and tool detection
│   └── scoring.py   # Session scoring
├── interface/       # Web interface (HTML, CSS, JavaScript)
├── scripts/         # Dataset preparation, augmentation, tests and graph visualisation
├── data/            # Workflow data: steps.json, tools.json, messages.json (not included)
├── models/          # Trained YOLO weights (not included)
└── assets/          # Instrument and step images (not included)
```

---

## Getting started

### 1. Install

```bash
git clone https://github.com/nerminefkih/PTH_operation.git
cd PTH_operation
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure the LLM

In `config/agent_config.json`, set `"llm_provider"` to `"groq"` or `"ollama"`.

- **Groq**: create a free API key at [console.groq.com](https://console.groq.com) and set it as an environment variable (never put it in the code):

  ```bash
  # Windows (PowerShell)
  $env:GROQ_API_KEY="your_key"
  # macOS/Linux
  export GROQ_API_KEY="your_key"
  ```

- **Ollama (fully local)**: install [Ollama](https://ollama.com), then run `ollama pull qwen2.5:1.5b-instruct`.

### 3. Add the data and models

- Put `steps.json`, `tools.json` and `messages.json` in `data/`.
- Put the trained YOLO weights in `models/` as `best_etapes_cls.pt` (step classifier) and `best_tools_det.pt` (tool detector). The tutor still works by text and voice without them.

### 4. Run

```bash
uvicorn api.main:app --reload
```

Then open `http://localhost:8000/interface/` in your browser. The interactive API documentation is at `http://localhost:8000/docs`.

---

## Main API endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| POST | `/demarrer` | Start a new operation session |
| POST | `/interagir` | Send a text message to the tutor |
| POST | `/interagir_voix` | Send a voice command (speech recognition) |
| POST | `/interagir_image` | Send an image (step and tool detection) |
| POST | `/sync_yolo` | Sync the current step from the vision model |
| GET | `/etat/{session_id}` | Get the current state of a session |
| GET | `/etapes` | List the 22 surgical steps |
| POST | `/reset` | Restart a session |

---

## Tech stack

Python · LangGraph · Groq · Ollama · OpenAI Whisper · Ultralytics YOLO · OpenCV · NetworkX · FastAPI · HTML/CSS/JavaScript

---

## Data and confidentiality

The training images, the surgical videos and the trained model weights are not included in this repository, because of their size and their confidential nature.

---

## Author

**Nermine Fekih**, AI and Data Science Engineer
[LinkedIn](https://www.linkedin.com/in/nermine-fkih-87a9441bb/) · [GitHub](https://github.com/nerminefkih)
