# Model card: practice-interview question generator and answer evaluator

Format follows Mitchell et al. 2019. Date: 2026-12-05.

## Model details
- **Type:** large language model (Google Gemini via `google-generativeai`; model set by `GEMINI_MODEL`, default `gemini-2.0-flash`) inside a fixed structure.
- **Question generation:** 7 questions per session in a fixed blueprint (2 technical, 2 problem-solving, 2 behavioural, 1 motivation/fit). Questions 5-6 are fixed behavioural questions chosen deterministically from a bank. Content questions are grounded in O*NET core tasks and ESCO skill descriptions; each question stores its `source_ref` (unverifiable model-chosen sources are marked `UNVERIFIED`; template questions are marked `FALLBACK`).
- **Evaluation:** the model gives a 1-5 rating against Behaviourally Anchored Rating Scales (BARS); the score is derived from the rating (5->95, 4->82, 3->67, 2->50, 1->25), and an empty answer is capped at 10.

## Intended use
Self-practice for candidates, with feedback and a model answer. It is **not** used to select or reject candidates.
**Out of scope:** hiring decisions, personality or character assessment, proctoring.

## Evidence
| Item | Status |
|---|---|
| Structured-interview design (job-related, same blueprint, anchored rating) | Implemented. Rationale: structured interviews are more valid than unstructured ones (Sackett et al. 2022; Campion, Palmer & Campion 1997) - **verify these citations before the viva** |
| Question provenance (`source_ref`) | Implemented and tested (`tests/test_references.py`) |
| BARS rubric and score mapping | Implemented and tested (`tests/test_rubric.py`) |
| Prompt-injection handling in answers/CV (`tests/test_injection.py`) | Isolation + detection + flag; 6 tests pass |
| Reliability against human raters (ICC / Cohen's kappa) | **Not done** - needs 3-5 human raters scoring the same answers |
| Test-retest consistency of LLM scores | **Not done** |
| Run against the live Gemini API in this session | **Not done** (tests mock the model) |

## Known limitations
- The BARS anchors were written by the author, not validated by an I/O psychologist.
- Occupation matching is token-based and can pick a neighbouring O*NET occupation (for example "Project Manager" matched Web Administrators); the matched occupation is recorded so it is visible.
- Language models can score fluent but shallow answers too high, or be sensitive to wording; scores are advisory.
- Speech-to-text errors (if voice is used) can lower the apparent quality of an answer.

## Risks and controls
See `AI_RISK_REGISTER.md`.
