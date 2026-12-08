# IntelliView — CV-Based Interactive Technical Interview Assistant

A runnable research prototype for a **Python & Machine Learning** technical interview.

<img width="1536" height="1024" alt="IntelliView AI Interview Architecture" src="https://github.com/user-attachments/assets/42f983b2-8973-4166-87b9-8add3dee8bad" />

## Features
- PDF/TXT CV upload and text extraction (PyMuPDF)
- LLM-based CV profile extraction and personalized 3–5 question plan
- Spoken answers recorded in Streamlit and transcribed locally with faster-whisper
- Candidate can review/correct the transcript before assessment
- LLM-based answer scoring with evidence and missing concepts
- One adaptive follow-up per session, selected from the previous answer
- Structured report and downloadable JSON
- Synthetic sample CV and evaluation protocol

<img width="1907" height="901" alt="image" src="https://github.com/user-attachments/assets/2715e235-995b-40a1-b684-9af682f45009" />

## 1. Requirements
- Python 3.10–3.12 recommended
- Ollama installed and running (recommended local mode); internet is only needed to download the model initially
- 16 GB system RAM is a practical starting point for the recommended 7B quantized model; GPU VRAM affects speed and GPU offload
- Microphone for spoken interviews (typing is also supported)
- Local disk and RAM for Whisper model download/inference

## 2. Setup (Windows PowerShell)
```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```
The default configuration uses **Ollama locally** and does not need an OpenAI API key.

**Windows speech-transcription compatibility:** the requirements pin PyAV below 19 because the current PyPI `faster-whisper` release calls an argument removed in PyAV 19. If you installed an earlier version of this project, run `python -m pip install "av>=11,<19"` inside the activated virtual environment, then restart Streamlit.

Download the recommended model in a separate PowerShell window:
```powershell
ollama pull qwen2.5:7b
ollama list
```

Copy `.env.example` to `.env` (the app defaults to `LLM_PROVIDER=ollama`). If Ollama is installed as a Windows service/app, keep it running. The default endpoint is `http://localhost:11434/v1`.

Optional: create a tuned model using the included `Modelfile`:
```powershell
ollama create intelliview-model -f Modelfile
```
Then set `OLLAMA_MODEL=intelliview-model` in `.env`. The standard `qwen2.5:7b` model works without this optional step.

Optional cloud mode: set `LLM_PROVIDER=openai`, add `OPENAI_API_KEY`, and set `OPENAI_MODEL`. Never commit `.env` or share an API key.

## 3. Verify Ollama and run
Check that Ollama responds:
```powershell
Invoke-RestMethod http://localhost:11434/api/tags
```

Then run the app:
```powershell
streamlit run app.py
```
Use **Load synthetic sample CV** to test immediately. Press **Analyze CV and prepare interview**.
For each question, record an answer, click **Transcribe recording**, review/correct the transcript,
then click **Submit answer**. You may type instead. Complete the session and open Feedback report.

## 4. Architecture
```text
CV PDF/TXT
  └─ PyMuPDF/text extraction
       └─ LLM CV profile (skills, projects, evidence, uncertainties)
            └─ LLM interview planner (3–5 CV-grounded core questions)
                 └─ Interview state (question index, answers, one follow-up flag)
                      ├─ typed response
                      └─ microphone audio → local faster-whisper → editable transcript
                           └─ LLM rubric assessment (five dimensions + transcript evidence)
                                ├─ next core question
                                └─ adaptive follow-up (one maximum)
                                     └─ aggregate report + JSON export
```

## 5. Assessment rubric
Each dimension is scored 0–5. Scores are based on the transcript, not voice style.

| Dimension | Weight | What a high score means |
|---|---:|---|
| Technical correctness | 35% | Statements are technically accurate |
| Relevance | 20% | Directly addresses the question |
| Completeness | 20% | Covers key rubric points |
| Clarity | 15% | Meaning is understandable |
| Organization | 10% | Explanation follows a logical sequence |

Weighted score:
`overall = Σ((dimension_mean / 5) × weight)` where weights sum to 100.
The report includes supporting evidence, missing points and technical errors. This is a prototype
rubric; validate it with human reviewers before any consequential use.

## 6. Evaluation plan and preliminary results template
Do not claim measured results until you run the protocol. Use at least:
- 3 synthetic/consented CVs with varied skill profiles
- 5 mock interviews (15–25 answers total)
- Two independent human reviewers for relevance, follow-up quality and answer scoring

| Component | Metric | Reference / procedure |
|---|---|---|
| CV parsing | Precision, recall, F1 by field | Human-annotated skills, projects, tools |
| Question relevance | Mean 1–5 rating | Two reviewers judge CV grounding and role relevance |
| STT | Word Error Rate (WER) | Human-corrected reference transcript |
| Follow-up | Mean 1–5 rating | Reviewers judge context fit, usefulness and non-repetition |
| Score reliability | MAE, Spearman correlation, weighted kappa | AI vs reviewer consensus; report per dimension |
| Latency | Median and p95 seconds | Measure CV analysis, question generation, STT and scoring separately |

WER = (substitutions + deletions + insertions) / reference word count.
Use a generic-question baseline: same role, but no CV profile; compare relevance ratings.
Use a fixed-question baseline: no adaptive follow-up; compare follow-up usefulness and coverage.
For preliminary reporting, publish sample size, model name/version, date, prompts, settings,
reviewer instructions, means, dispersion and disagreements. A small demo is not statistically
representative.

### Results table (fill after running)
| Metric | IntelliView | Baseline | N |
|---|---:|---:|---:|
| Question relevance (1–5) | TBD | TBD | TBD |
| Follow-up appropriateness (1–5) | TBD | N/A | TBD |
| WER | TBD | TBD | TBD |
| Score MAE vs reviewers | TBD | TBD | TBD |
| Median end-to-end latency (s) | TBD | TBD | TBD |

## 7. Technical design choices and challenges
- **CV parsing:** PyMuPDF extracts selectable PDF text. Scanned PDFs need OCR and are explicitly
  unsupported in this first version. CVs can have inconsistent headings and multi-column layouts.
- **Question generation:** LLM returns structured JSON. Prompts restrict it to explicit CV evidence
  and a fixed count. Validate outputs and manually inspect hallucination risk.
- **Context management:** Streamlit session state stores the profile, planned questions, answers,
  question index and follow-up count. Exactly one adaptive follow-up is allowed.
- **Audio:** Streamlit captures a recording. faster-whisper runs locally; the app deletes its temporary
  audio file after transcription. Local inference avoids sending audio to the LLM provider.
- **STT:** Accuracy varies with accent, noise, microphone and speech rate. Candidate transcript
  correction is mandatory before assessment; evaluate with WER.
- **Assessment:** LLM scores transcript content against explicit rubric points and must provide
  evidence. It is not a validated psychometric or hiring assessment.
- **Latency:** Whisper model download and first inference may be slow. `tiny`/`base` are quicker;
  larger models may improve transcription at higher compute cost.

## 8. Privacy, fairness, accessibility and limitations
- Obtain explicit informed consent for CV and voice processing.
- Explain that CV text and transcripts are sent to the configured LLM API for processing; check the
  provider's current data controls, retention terms and organizational policy before real use.
- Do not store raw audio by default. Temporary audio is deleted after transcription.
- Session JSON is saved only when the user explicitly clicks Save.
- Do not infer personality, emotion, confidence, honesty, health, protected traits or employability
  from voice. Do not score accent or dialect.
- Offer typed responses and transcript correction as accessibility accommodations.
- Test across accents, languages, speaking rates, microphones and noise levels. Treat uncertain
  transcription as uncertainty, not candidate error.
- Scores require human review; do not use them as the sole basis for selection or rejection.
- Synthetic CV included here contains fictional data.

## 9. Troubleshooting
- Ollama connection refused: start Ollama and check `http://localhost:11434/api/tags`.
- Model not found: run `ollama pull qwen2.5:7b` and verify with `ollama list`; ensure `OLLAMA_MODEL` matches exactly.
- Ollama response errors: update Ollama to a recent version; this prototype uses its OpenAI-compatible `/v1` endpoint and JSON response mode.
- If using cloud mode: check `OPENAI_API_KEY` and `OPENAI_MODEL`.
- Whisper install error on Windows: use Python 3.10–3.12 and install current Visual C++ runtime.
- Slow transcription: choose `tiny` or `base`; first run downloads model weights.
- No PDF text: the PDF may be scanned; OCR is not implemented in this prototype.
- Microphone widget unavailable: update Streamlit and use a supported browser over localhost.

## 10. Responsible-use statement
IntelliView is an educational prototype. It provides structured practice feedback, not an employment
recommendation. Human reviewers must verify factual claims, transcription and scores.
