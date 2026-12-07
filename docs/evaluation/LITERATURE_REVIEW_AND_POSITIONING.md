# Literature review and positioning

Reference numbers match `REFERENCES_IEEE.md`. Every reference marked "Verified" there was checked against a publisher, proceedings, standards or official government page on 2026-12-07.

## 1. Fairness and bias in algorithmic hiring

- **Raghavan et al. [20]** examined 18 vendors of pre-employment algorithms and found that vendors disclose little about how their tools are built, validated and checked for bias; "bias" is defined differently from vendor to vendor, and de-biasing methods interact awkwardly with anti-discrimination law.
- **Bogen and Rieke [22]** concluded that, without active mitigation, predictive hiring tools tend to become biased by default, even when they ignore race, gender and age. Tools often automate rejections, and scoring and ranking can overstate small differences between similarly qualified people.
- **Koechling and Wehner [21]** reviewed 36 articles (2014 to 2020) on algorithmic decision-making in recruitment and development and listed the main risks: unfair treatment of groups, implicit discrimination and low perceived fairness.
- **Fabris et al. [23]** give a multidisciplinary survey covering fairness measures, mitigation methods, datasets and the legal context.

**How SkillSync responds.** Eligibility is pass/fail on the job's own stated requirements, not on a learned or fitted model; the numeric score only ranks. There is no solely automated rejection: a rejection needs recorded evidence (HTTP 422 otherwise) and a human decision, which follows GDPR Art. 22 [9], the EU AI Act Art. 14 on human oversight [11] and the Sri Lankan PDPA s. 18 on review of automated decisions [10]. All decisions are logged with a SHA-256 audit hash.
**What is still missing.** No empirical fairness audit on real candidate data has been run (for example the four-fifths adverse-impact check in [13]). That is stated as a limitation.

## 2. Skill extraction and resume parsing: state of the art

- **Neural extraction from text.** SkillSpan [24] provides expert-annotated hard and soft skill spans and shows that domain-adapted BERT models beat their general counterparts. The survey by Senger et al. [27] covers 26 neural skill-extraction publications and their datasets.
- **Linking to an ontology (extreme multi-label classification).** Bhola et al. [25] use a BERT-based model to predict the many skills attached to a job description, including skills the text never states. Decorte et al. [26] generate synthetic training data with large language models and learn to link job-ad sentences to the ESCO skill ontology, reporting 15 to 25 point gains in R-Precision@5 on three benchmarks.
- **Survey of earlier approaches.** Khaouja et al. [28] review skill identification from job ads (counting, topic models, embeddings).

**Where SkillSync sits.** SkillSync uses a deterministic, auditable matcher: n-gram matching against a curated taxonomy (415 skills) plus a 23,528-entry extension layer built from ESCO, O*NET, GitHub Linguist and Stack Overflow tags, with explicit precision rules. The LLM (Gemini) is used for text tasks only, never for the pass/fail decision. This trades recall for traceability: every matched skill carries a standard identifier and version where one exists, which neural linkers cannot always show. The cost is that it **misses implicit and paraphrased skills** that models like [25] and [26] can recover. Embedding or fine-tuned extraction is therefore the main technical future-work item, and the deterministic layer is a reasonable baseline and a safety net.

## 3. Skill ontologies

- **ESCO** (European Commission) [4] and **O*NET** (US Department of Labor) [5] are the public, openly licensed standards used here. ESCO is multilingual and covers all fields; O*NET lists software and technology examples in detail.
- Skill extraction research increasingly links to ESCO as its target label set [26], which supports using it as the reference vocabulary.
- **Not yet included:** Lightcast Open Skills (needs a free account; the loader exists). **Community sources added** with their licences: GitHub Linguist (MIT) and Stack Overflow tags (CC BY-SA 4.0).

## 4. Weighting and selection validity

See `WEIGHTS_JUSTIFICATION.md`. In short: Dawes [17] and Wainer [18] support simple weights; Sackett et al. [1] show that selection-method validity is lower than once thought and that structured interviews lead, which motivates the structured interview module ([2], [3]); Mazurek and Strzalka [19] support Monte Carlo weight testing.

## 5. Comparison with related work

| Aspect | Typical commercial tools [20], [22] | Neural skill extraction [24], [25], [26] | SkillSync |
|---|---|---|---|
| Decision basis | Learned or undisclosed scoring | Not a hiring decision; extraction only | Pass/fail on the job's own requirements; score ranks only |
| Skill recall (implicit skills) | Varies, undisclosed | High | Lower (lexical) |
| Traceability of each skill | Often none | Limited | Standard ID, version and source for each match |
| Human oversight | Vendor-dependent | Not applicable | Required; evidence-gated rejection; audit log |
| Bias evidence | Vendor claims, little published | Not studied | Design safeguards only; empirical audit not yet done |
| Evaluation data | Undisclosed | Real annotated corpora | Synthetic benchmark; real-data study still to do |

## 6. Statement of contribution (for the thesis)

SkillSync does not claim a new matching algorithm. Its contribution is a **responsible design and integration**: a hybrid architecture in which deterministic, standards-referenced code makes and explains the decision and a language model only handles text; compliance safeguards (no solely automated rejection, evidence-gated outcomes, audit trail) built into the workflow; and a test and traceability suite (requirements traceability, defect log, experiments) that makes the claims checkable.

## 7. Gaps stated openly

1. Evaluation uses synthetic data; a real-CV, recruiter-labelled study is still needed.
2. Lexical matching misses implicit skills; embeddings or fine-tuned extraction are future work.
3. No empirical fairness audit yet.
4. Score weights are a judgement, tested for stability but not fitted to outcomes.
5. Usability study not yet run.
