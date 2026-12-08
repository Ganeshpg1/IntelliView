import io
import re
import pymupdf
from .llm import ask_json

def extract_cv_text(file_bytes: bytes, suffix: str) -> str:
    if suffix.lower() == ".pdf":
        doc = pymupdf.open(stream=file_bytes, filetype="pdf")
        text = "\n".join(page.get_text("text") for page in doc)
        if not text.strip():
            raise ValueError("No selectable text found. This prototype does not OCR scanned PDFs.")
        return text[:20000]
    return file_bytes.decode("utf-8", errors="replace")[:20000]

def analyze_cv(cv_text: str) -> dict:
    system = """You are a careful technical CV parser. Extract only claims explicitly present in the CV.
Do not infer protected traits, age, gender, personality, or employability. Return JSON with keys:
candidate_summary (string), skills (array of strings), programming_languages (array),
frameworks_tools (array), projects (array of objects with name, description, technologies, evidence_quote),
experience_level (beginner/intermediate/advanced/unknown), interview_topics (array of strings),
uncertainties (array of strings). Preserve uncertainty and do not fabricate."""
    return ask_json(system, f"Parse this CV for a Python and Machine Learning technical interview:\n\n{cv_text}")
