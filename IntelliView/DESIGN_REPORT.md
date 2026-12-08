# IntelliView — Concise Design Report

## 1. Goal and intended users
IntelliView is a prototype practice interviewer for candidates preparing for junior Python and Machine Learning roles, educators supervising mock interviews, and researchers studying personalized conversational assessment. It conducts a 3–5-question CV-grounded interview, accepts spoken or typed answers, asks one adaptive follow-up, and returns a transparent feedback report.

## 2. Functional requirements
1. Accept a PDF or TXT CV and extract its text.
2. Build a structured profile of skills, tools, projects and evidence.
3. Generate 3–5 role- and CV-specific technical questions.
4. Capture microphone audio or typed answers.
5. Transcribe audio locally with Whisper and allow transcript correction.
6. Maintain interview state and select an adaptive follow-up from the first answer.
7. Score answer content against a visible rubric and show transcript evidence.
8. Export a structured JSON feedback report.
9. Disclose data processing and provide typed-answer accessibility alternative.

## 3. Architecture and design rationale
The prototype uses Streamlit for a single Python application. PyMuPDF extracts selectable PDF text; scanned-PDF OCR is excluded to keep the prototype small and predictable. A locally hosted Ollama LLM (Qwen 2.5 7B by default) converts CV text into a constrained JSON profile and generates structured questions. An optional OpenAI-compatible cloud provider can be configured, but is not required. The session state holds the CV profile, question plan, current index, answers and follow-up flag. Streamlit records audio; faster-whisper transcribes locally, avoiding audio upload to the LLM provider. Candidates can correct the transcript before it is assessed. The LLM assesses transcript content against rubric points and supplies evidence, missing concepts and technical errors. A final aggregation step computes weighted dimension scores.

## 4. Meaningful assessment
Technical correctness, relevance and completeness can be assessed from the transcript against question-specific rubric points. Clarity and organization can be assessed cautiously from the transcript, but should not be conflated with accent, dialect, grammar variety or speaking style. Audio is needed for speech recognition and can help investigate transcription uncertainty, but vocal pitch, emotion, accent, confidence and personality are not valid employability measures and are excluded.

### Scoring rubric
Each dimension is rated 0–5 and averaged across answers.

| Dimension | Weight | Evidence sought |
|---|---:|---|
| Technical correctness | 35% | Accurate concepts, methods and terminology |
| Relevance | 20% | Direct response to the question |
| Completeness | 20% | Coverage of expected rubric points |
| Clarity | 15% | Understandable explanation |
| Organization | 10% | Coherent sequence of ideas |

Overall score = sum of (dimension average / 5 × dimension weight). Scores are practice feedback only and require human review.

## 5. Adaptive question mechanism
The system assesses the first answer and identifies a gap, ambiguity or claim that merits deeper exploration. It then generates one follow-up that is related to the prior question and answer, does not simply repeat the question, and can be answered briefly. The follow-up reason and rubric points are retained in the report. One follow-up is capped per session to meet the assignment scope and control latency.

## 6. Evaluation methodology
Use at least three synthetic or consented CVs and five mock interview sessions. Two independent human reviewers should annotate CV facts and rate question relevance, follow-up appropriateness and answer quality.

| Component | Metric | Reference judgment |
|---|---|---|
| CV extraction | Precision, recall, F1 | Manually annotated CV fields |
| Question relevance | Mean 1–5 rating | Two reviewers rate role and CV fit |
| Speech-to-text | Word Error Rate | Human-corrected transcript |
| Follow-up | Mean 1–5 rating | Context fit, usefulness, non-repetition |
| Scoring reliability | MAE, Spearman correlation, weighted kappa | AI scores vs reviewer consensus |
| Latency | Median and p95 seconds | Stage-level timestamps |

Baselines: (a) generic role questions without CV context, and (b) fixed questions without adaptive follow-up. Report sample size, model/version, date, prompt settings, reviewer instructions and disagreement. No experimental results are fabricated in this deliverable; the included CSV is a blank collection template.

## 7. Risks and mitigations
- **CV parsing errors:** show extracted text; scanned PDFs require future OCR support.
- **LLM hallucinations:** constrain output to CV evidence, use JSON schemas/prompts, and require human inspection.
- **Transcription errors:** local Whisper, candidate transcript review, WER testing across accents/noise/speech rates.
- **Scoring subjectivity:** explicit rubric, transcript evidence, dual human ratings, reliability analysis.
- **Latency:** compare Whisper model sizes and report median/p95 stage latency.
- **Privacy:** informed consent, no default audio retention, disclose LLM processing; default Ollama mode keeps prompts on the local machine, save JSON only on explicit request.
- **Fairness/accessibility:** typed-answer alternative, no accent/emotion/personality scoring, test across accents and accessibility needs.
- **Misuse:** never use the prototype as the sole basis for hiring or rejection.

## 8. Prototype limitations
The prototype supports selectable-text PDF/TXT, one technical domain, one adaptive follow-up and a small fixed rubric. It is not validated for hiring, does not support scanned-CV OCR, and does not provide robust multilingual speech recognition or production-grade user authentication and data governance.
