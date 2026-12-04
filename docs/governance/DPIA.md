# Data protection impact assessment (DPIA) - SkillSync / LinkEdge

Date: 2026-12-05. Basis: Sri Lanka Personal Data Protection Act No. 9 of 2022 (as amended), GDPR Art. 35 as the reference practice, ICO guidance on automated decision-making. This is a student project assessment, not legal advice.

## 1. Processing
| Item | Description |
|---|---|
| Purpose | Let candidates apply for jobs and practise interviews; let recruiters screen applications |
| Data subjects | Job seekers, recruiters |
| Data | Account (email, name), CV file and extracted text, skills/experience/education, application status and decisions, interview answers and scores, decision audit records |
| Recipients | The company the candidate applies to; the LLM provider (Google Gemini) for ranking aid, parsing and interview features; email service |
| Automated decision-making | Eligibility check against the job's stated requirements. **No solely automated rejection**: a person decides and can be asked to review |
| Retention | Not yet defined (see risks) |

## 2. Necessity and proportionality
- Data is limited to job-relevant fields; name, gender, age, photo, address and ethnicity are not used in scoring and this is recorded in each audit entry.
- Candidate sees a notice at application time and can ask for human review of a rejection.
- Access: `GET /applications/me/data-export`. Erasure: account deletion in auth-service.

## 3. Risks to individuals
| Risk | Measure | Residual |
|---|---|---|
| Unfair rejection | Eligibility on stated requirements; evidence-gated reasons; human decision; review request; audit log | Skill-name mismatches; no real-data bias study |
| Opaque decision | Each criterion shown with evidence; audit record with hash | Recruiter-side display is basic |
| Over-retention | Account deletion | Retention periods and automatic deletion not implemented |
| Disclosure to LLM provider | Length caps; untrusted-content isolation | Provider terms and a no-training setting not confirmed; contact details may appear in CV text sent to the model |
| Audit records outlive deletion | Records hold pseudonymous IDs and criteria, no CV text | Define the legal-defence retention period; decide whether to purge on account deletion |

## 4. Actions before real deployment
1. Define retention periods (for example rejected applications deleted after 6-12 months) and implement scheduled deletion.
2. Confirm the LLM provider's data-processing and no-training terms; strip contact details from CV text before sending.
3. Publish a privacy notice (controller identity, purposes, recipients, rights, contact).
4. Review wording of the application notice with a legal adviser.
5. Run an adverse-impact review on real application data.
6. Appoint a data protection contact and sign off this DPIA.

Sign-off: ______________________  Date: ____________ (not signed)
