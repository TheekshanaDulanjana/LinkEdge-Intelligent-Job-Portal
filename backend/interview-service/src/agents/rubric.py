"""
Structured-interview rubric for the interview service.

Design basis (references):
  - Campion, Palmer & Campion (1997), "A review of structure in the selection interview",
    Personnel Psychology 50(3): same questions across candidates, questions tied to job content,
    anchored rating scales, rating each answer separately.
  - Behaviourally Anchored Rating Scales (BARS): each rating level is defined by observable
    behaviour (Kell et al., ETS Research Report, 2017).
  - STAR (Situation, Task, Action, Result) for behavioural answers.
  - Structured interviews have higher predictive validity than unstructured ones
    (Sackett et al., 2022, J. Applied Psychology).

How it is used:
  * BLUEPRINT fixes the competency measured by each of the 7 question slots (same structure for every candidate).
  * CORE_BEHAVIOURAL holds fixed, job-independent behavioural questions. Candidates applying
    to the same job and attempt number receive the same core questions (slots 5-6).
  * ANCHORS give the BARS 1-5 definitions; the evaluator rates each answer 1-5 against them and the
    numeric score is derived from the rating, not free-form.
"""
import hashlib

# Slot (1-based) -> competency
BLUEPRINT = {
    1: "technical_knowledge", 2: "technical_knowledge",
    3: "problem_solving", 4: "problem_solving",
    5: "behavioural_star", 6: "behavioural_star",
    7: "motivation_fit",
}

COMPETENCY_LABEL = {
    "technical_knowledge": "Technical knowledge",
    "problem_solving": "Problem solving",
    "behavioural_star": "Behavioural (STAR)",
    "motivation_fit": "Motivation and role fit",
}

# BARS: rating -> observable behaviour (identical wording is given to the evaluator for every candidate)
ANCHORS = {
    "technical_knowledge": {
        5: "Accurate and precise; names correct concepts/tools and explains why; covers trade-offs and edge cases; gives a concrete example from experience.",
        4: "Accurate with correct terminology and a relevant example; minor gaps in depth or trade-offs.",
        3: "Mostly correct but generic; limited depth or no concrete example.",
        2: "Partially correct; notable misconceptions or vague wording; cannot explain how or why.",
        1: "Incorrect, off-topic or no relevant knowledge shown.",
    },
    "problem_solving": {
        5: "Clarifies the problem, states assumptions, breaks it into steps, evaluates alternatives, and defines how to verify the result.",
        4: "Clear step-by-step approach with a sensible choice; limited consideration of alternatives or verification.",
        3: "Reasonable approach but unstructured or missing verification.",
        2: "Jumps to a solution without analysis; approach has clear gaps.",
        1: "No workable approach or does not address the problem.",
    },
    "behavioural_star": {
        5: "Specific real situation; clear task; the candidate's own actions in detail; measurable result and a lesson learned (complete STAR).",
        4: "Specific example with clear action and result; one STAR element thin (usually the result or lesson).",
        3: "Relevant example but vague on the candidate's own role or the outcome.",
        2: "Generic or hypothetical answer; 'we' with no personal contribution; no result.",
        1: "No example given or answer unrelated to the question.",
    },
    "motivation_fit": {
        5: "Specific reasons tied to this role and its requirements; realistic about challenges; clear growth plan.",
        4: "Clear and relevant motivation; some specifics about the role.",
        3: "Generic but sincere motivation; limited link to the role.",
        2: "Vague or purely extrinsic reasons; little understanding of the role.",
        1: "No clear motivation or answer unrelated to the question.",
    },
}

# rating -> score. Midpoints of the platform's existing bands:
# 90+ exceptional, 75-89 strong, 60-74 adequate, 40-59 partial, <40 poor.
RATING_TO_SCORE = {5: 95.0, 4: 82.0, 3: 67.0, 2: 50.0, 1: 25.0}

# Fixed core behavioural questions, job-independent, standard behavioural-interview topics.
CORE_BEHAVIOURAL = {
    "junior": [
        "Tell me about a time you had to learn something new quickly to finish a task. What did you do and what was the result?",
        "Describe a time you made a mistake in your work. How did you find it and what did you do about it?",
        "Tell me about a time you worked in a team and had a disagreement. How did you handle it?",
        "Describe a time you had several deadlines at once. How did you decide what to do first?",
    ],
    "mid": [
        "Tell me about a task or feature you owned from start to finish. What went wrong and how did you handle it?",
        "Describe a disagreement with a colleague or stakeholder about how to do something. How did it end?",
        "Tell me about a time you had to deliver under a tight deadline with incomplete information. What did you do?",
        "Describe a time you improved a process or the quality of your team's work without being asked.",
    ],
    "senior": [
        "Tell me about a significant decision you made with incomplete information. What was the outcome and what would you change?",
        "Describe a time you had to influence stakeholders or a team who disagreed with you. What did you do and what happened?",
        "Tell me about a time you mentored or developed a less experienced colleague. How did you measure the result?",
        "Describe a project that failed or missed its goals. What was your role and what did you learn?",
    ],
}


def core_questions(job_key: str, level: str, attempt: int, n: int = 2) -> list[str]:
    """
    Deterministic core questions: same job + level + attempt number -> same questions for every candidate.
    Different attempts for the same job rotate through the bank so a candidate does not repeat.
    """
    bank = CORE_BEHAVIOURAL.get(level) or CORE_BEHAVIOURAL["junior"]
    start = int(hashlib.sha256(f"{job_key}|{level}".encode()).hexdigest(), 16) % len(bank)
    offset = start + attempt * n
    return [bank[(offset + i) % len(bank)] for i in range(n)]


def rubric_prompt_block() -> str:
    """Text inserted in the evaluator prompt: competency per question + BARS anchors."""
    lines = ["RATING METHOD (Behaviourally Anchored Rating Scale). For each question rate the answer 1-5 "
             "against the anchors of that question's competency. Judge only what the answer shows."]
    for comp, anchors in ANCHORS.items():
        lines.append(f"\n{COMPETENCY_LABEL[comp]} ({comp}):")
        for r in (5, 4, 3, 2, 1):
            lines.append(f"  {r} = {anchors[r]}")
    lines.append("\nQuestion order and competency: " + ", ".join(
        f"Q{i}={BLUEPRINT[i]}" for i in sorted(BLUEPRINT)))
    lines.append("No answer = rating 1. Return the integer rating and the competency for each question.")
    return "\n".join(lines)


def score_from_rating(rating, fallback: float) -> float:
    """Numeric score derived from the BARS rating; falls back to the model's score if rating is invalid."""
    try:
        r = int(round(float(rating)))
    except (TypeError, ValueError):
        return fallback
    return RATING_TO_SCORE.get(r, fallback)
