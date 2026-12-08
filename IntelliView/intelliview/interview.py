import json
from .llm import ask_json

DIMENSIONS = {
    "technical_correctness": 35,
    "relevance": 20,
    "completeness": 20,
    "clarity": 15,
    "organization": 10,
}

def create_interview_plan(profile: dict, role: str, difficulty: str, count: int) -> dict:
    system = """You design fair, job-relevant technical interviews. Return JSON:
{"questions":[{"question":str,"focus":str,"type":"core","rubric_points":[str,...]}]}.
Create exactly the requested number of concise open-ended questions. At least 2 must be grounded
in specific CV skills/projects, and cover Python and ML fundamentals. Avoid trivia, personal questions,
protected characteristics, and claims not supported by the CV. Include answer rubric points.
Do not include follow-up questions here; follow-ups are generated from actual answers."""
    user = f"Role: {role}\nDifficulty: {difficulty}\nNumber of core questions: {count}\nCV profile:\n{json.dumps(profile, ensure_ascii=False)}"
    result = ask_json(system, user)
    qs = result.get("questions", [])
    if len(qs) != count:
        raise ValueError(f"LLM returned {len(qs)} questions; expected {count}. Retry interview setup.")
    return {"questions": qs}

def assess_answer(question: dict, answer: str, profile: dict) -> dict:
    system = """You are a strict but constructive technical answer evaluator. Evaluate only the answer
transcript against the question and rubric. Do not infer personality, emotion, confidence, accent quality,
honesty, or employability. A short answer can score well if accurate and complete. Penalize factual errors,
not grammar varieties or dialect. Return JSON:
{"dimension_scores":{"technical_correctness":0-5,"relevance":0-5,"completeness":0-5,
"clarity":0-5,"organization":0-5},"evidence":str,"missing_points":[str,...],
"technical_errors":[str,...],"followup_recommended":bool,"followup_gap":str,
"uncertainty":str}. Scores must be integers 0..5 and evidence must quote or point to actual transcript content.
If answer is empty or transcript may be unreliable, state uncertainty and avoid overconfident scoring."""
    user = f"Question: {question['question']}\nExpected rubric points: {json.dumps(question.get('rubric_points', []))}\nCV context: {json.dumps(profile, ensure_ascii=False)}\nCandidate answer transcript:\n{answer}"
    result = ask_json(system, user)
    scores = result.get("dimension_scores", {})
    for key in DIMENSIONS:
        try:
            scores[key] = max(0, min(5, int(scores.get(key, 0))))
        except Exception:
            scores[key] = 0
    result["dimension_scores"] = scores
    return result

def choose_followup(question: dict, answer: str, assessment: dict, profile: dict) -> dict:
    system = """Generate exactly one adaptive technical follow-up based on a specific gap, ambiguity,
or promising claim in the candidate's previous answer. It must be answerable in 1–2 minutes, not repeat
the original question, and remain grounded in the CV/answer. If no useful follow-up exists return
{"question":"","reason":"","rubric_points":[]}. Return JSON only."""
    user = f"Original question: {question['question']}\nAnswer: {answer}\nAssessment: {json.dumps(assessment)}\nCV: {json.dumps(profile, ensure_ascii=False)}"
    return ask_json(system, user)

def build_final_report(entries: list, profile: dict) -> dict:
    totals = {k: 0 for k in DIMENSIONS}
    for item in entries:
        for k in DIMENSIONS:
            totals[k] += item["assessment"]["dimension_scores"].get(k, 0)
    n = max(1, len(entries))
    averages = {k: round(v / n, 2) for k, v in totals.items()}
    overall = round(sum(averages[k] / 5 * weight for k, weight in DIMENSIONS.items()), 1)
    system = """Create concise evidence-based feedback from interview answers and per-answer assessments.
Do not invent evidence, infer personality/emotion/employability, or recommend hiring decisions. Return JSON:
{"summary":str,"strengths":[str],"improvements":[str],"evidence":[str],"practice_topics":[str]}."""
    user = json.dumps({"profile": profile, "interview": entries}, ensure_ascii=False)
    narrative = ask_json(system, user)
    return {"dimension_scores": averages, "overall_score": overall, **narrative}
