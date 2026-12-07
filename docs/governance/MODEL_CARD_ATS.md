# Model card: ATS matching and eligibility engine

Format follows Mitchell et al., "Model Cards for Model Reporting" (FAT* 2019). Date: 2026-12-05. Owner: project author.

## Model details
- **Type:** deterministic, rule-based pipeline (no machine learning in the decision path).
  CV text -> regex/section extractor -> skill normaliser (project taxonomy mapped to ESCO v1.2.1, O*NET 31.0) -> comparison with the job's stated requirements.
- **Outputs:** (1) `eligibility`: pass/fail for each stated requirement (required skills, required experience, required education) with evidence; outcome `ELIGIBLE` or `NOT_ELIGIBLE`. (2) A weighted score 0-100 (technical 0.40, experience 0.25, education 0.15, certification 0.10, keyword 0.10) **for ranking only**.
- **Related, not part of this model:** the application service also asks an LLM (ai-service, Gemini) for an "AI match" score and blends it 60/40 with the ATS score for the ranking shown to recruiters. This blend is ranking-only and has no effect on eligibility, shortlisting or rejection. CV text sent to the LLM is isolated as untrusted content.
- **Version:** scoring `ats-1.0`, policy `eligibility-1.0`.

## Intended use
Help a recruiter see, per applicant, which stated requirements are evidenced in the CV and in what order to read applications. A person makes every shortlist and rejection decision.
**Out of scope:** solely automated rejection; judging personality, culture fit or potential; use on CVs in languages other than English; use outside the job posting's stated requirements.

## Factors
Inputs used: skills, years of experience, education level and field, certifications, keywords in the CV.
Inputs **excluded** and declared in every audit record: name, gender, age, photo, address, ethnicity.
Relevant factors that may still behave unevenly (not tested on real data): CV format and layout, non-English text, career gaps, education from institutions the matcher does not recognise, skills named differently from the taxonomy.

## Metrics and evidence (all reproducible from `backend/ats-service`)
| Evidence | Result | Limit |
|---|---|---|
| CV parsing, 200 synthetic CVs (`scripts/parsing_benchmark.py`) | skill recall 1.00, skill F1 0.93, certification F1 0.96, experience error 0.52 years (88% within 1 year), education level 100%, job title 100% | Synthetic CVs are cleaner than real ones; treat as an upper bound. No real labelled CVs yet |
| Name counterfactual, 200 CVs x 6 name groups (`scripts/bias_check.py`) | max score difference 0.00; impact ratios 0.98-1.00 (four-fifths rule not triggered) | Synthetic; names are only a proxy for group |
| Reason integrity (`tests/test_truthful_decisions.py`) | 14 tests: unsupported rejection reasons refused, eligibility and reasons never disagree, audit hash detects tampering | Tests logic, not real-world fairness |
| Taxonomy coverage (`data/taxonomy_coverage_report.md`) | 195 of 415 skills (47.0%) mapped to ESCO/O*NET; 220 are project-custom and labelled as such | Lightcast Open Skills access pending |

## Not validated (stated openly)
- The ranking weights are hand-set; they have **not** been validated against human recruiter rankings. That is why the score is not used for decisions.
- Skill matching is exact on normalised names, so a CV that writes a skill differently can show it as missing. Human confirmation exists for this reason.
- No real-world adverse-impact data.

## Ethical considerations and risks
See `AI_RISK_REGISTER.md`. Key controls: no solely automated rejection, evidence-gated reasons, candidate notice, human-review request, audit log, no protected attributes in inputs.

## Caveats
Re-run the benchmark and bias check whenever the taxonomy, extractor or weights change.
