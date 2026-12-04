# Viva Questions and Model Answers (update for Stage 4)

Short answers you can say in 20-40 seconds. Numbers come from files in `qa/results/` and `docs/`. If you cannot open the evidence, do not quote the number.

## A. Design and standards

1. Why is rejection not automatic? Because a solely automated adverse decision about a person is restricted by GDPR Art. 22, the Sri Lanka PDPA (s. 18, amended 2025) and treated as high-risk in the EU AI Act (human oversight, Art. 14). The score ranks and flags; a recruiter decides.
2. How do you know a rejection reason is true? The reason is checked against the candidate's scored breakdown for that job. Unsupported reasons return 422 and nothing is sent; the message is a deterministic template, not LLM text. Tested by 14 unit and 3 API tests.
3. What is "eligibility" and how is it different from the score? Eligibility is pass/fail against the job's own stated requirements (skills, years, degree). The weighted score (0.40/0.25/0.15/0.10/0.10) only orders candidates. The weights are not validated against job performance - say this before you are asked.
4. Which standards does the skill taxonomy use? ESCO v1.2.1 first, then O*NET 31.0 for named software; exact-name matches only; unmapped skills are listed as custom (`taxonomy_coverage_report.md`). It does not replace the standards.
5. How are interview questions grounded? Each question carries a source tag (O*NET/ESCO item, framework, fallback bank or UNVERIFIED). Invented IDs are marked UNVERIFIED. The mechanism is tested; coverage with the live model is not measured (DEF-037).
6. Why structured interviews and a rubric? Structure improves reliability and validity of interviews [2], [3]; but [1] shows older validity figures were overstated, so we claim reliability and transparency, not prediction of job performance.

## B. Testing and evidence

7. How did you test? Unit tests, API integration tests through HTTP, a labelled experiment against keyword matching, parsing and fairness benchmarks, a load test, security scans and an accessibility audit. 44 automated tests, 44 pass; plan and traceability matrix in `docs/qa/QA_TEST_PLAN.md`.
8. Is the ATS better than keyword matching? On 300 labelled synthetic CVs: precision 1.00 vs 0.55 (keyword baseline accepted 124 unqualified CVs). Caveat: I created the data and the rules, so it shows correct handling of known traps, not real-world accuracy.
9. What did the experiment reveal about your own system? Skill hierarchy is not inferred (PostgreSQL does not count as SQL) and the job parser can add extra "required" skills from the description (DEF-035, DEF-036). Both cause false negatives, which human review catches.
10. Is it fair? Identical CVs with names from different groups scored identically (difference 0.00) and impact ratios were 0.98-1.00 against 0.80 [13]. That shows names are not used; it does not prove fairness on real people, other proxies (university, address, gaps) are untested.
11. Performance? p95 244 ms at 25 concurrent clients, 0% errors, about 100 requests/s on one process; rare 2 s outliers are open (DEF-034).
12. Security? Prompt-injection isolation (OWASP LLM01 [14]), bandit, npm/pip audit, secrets scan, CI workflow (not yet run on GitHub). Open: Firebase advisories, token in localStorage (DEF-013, DEF-022).
13. What failed or was wrong? Auto-reject and LLM rejection text (fixed), generic status route bypass (fixed), my own first benchmark labels (fixed), and `npm audit fix --omit=dev` damaged dev dependencies (restored). Full list in `DEFECT_LOG.md`.
14. What did you not do? User study, real labelled CVs, rater validation of weights and interview scores, live-LLM evaluation, DPIA sign-off. All are in the recommendations with priorities.
15. If you had 3 more months? Usability study, 100 real consented CVs, rater validation, skill hierarchy, retention policy and an independent bias audit.

## C. AI tool usage explanation (state this clearly)

- Runtime AI: Google Gemini is used inside the interview and ranking features; the ATS scoring and the rejection decision rules are deterministic code, not an LLM.
- Development AI: an AI coding assistant (Claude) was used during development to draft and refactor code, write tests, run scans and draft documentation. I specified the requirements, reviewed and ran the changes, decided the policies, and I am responsible for the final system and every claim in the report. (Confirm what the KDU project guidelines require you to declare and add the exact wording the department asks for.)
- Verification: AI-drafted claims were checked against tests, scripts and sources; references were checked against publisher pages (see `REFERENCES_IEEE.md`).
- Limits: AI assistance does not replace human labelling, user testing or legal advice.

## D. Questions that should not catch you out

- "Does this comply with GDPR/PDPA?" It implements controls aligned with them (notice, human review, data export, audit, minimisation); compliance needs a DPIA sign-off and legal review, not claimed.
- "Is 58/59 meaningful?" Only for what is tested; coverage of the browser UI is still manual or pending.
- "Why synthetic data?" Real CVs need consent and ethics approval; synthetic data tests logic, not real-world accuracy.
