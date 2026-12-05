# SkillSync Usability Test Plan

Status: PLAN ONLY. No sessions have been run yet. Do not report any result until real participants have been tested.

## 1. Goal
Find out whether job seekers and company users can complete the core SkillSync tasks without help, and whether they understand the AI-assisted screening (flag only, a person decides).

## 2. Method
- Moderated, task-based test, one participant at a time, 25-30 minutes each (in person or screen share).
- Think-aloud: participant says what they are thinking while working.
- Moderator does not help or hint. Note only what happens.
- Measures: task completion, time on task, errors, Single Ease Question (SEQ, 1-7) after each task, System Usability Scale (SUS) at the end.
- Reference: Nielsen, "Why you only need to test with 5 users" (about 5 users per user group finds most problems). Brooke, SUS (1996).

## 3. Participants (target 5 per group, 10 total)
| Group | Who | Count | Screening |
|---|---|---|---|
| Job seeker | Final-year or recent graduates, IT or non-IT | 5 | Has applied for a job online before |
| Company user | HR, recruiter, or hiring manager (any size company) | 5 | Has reviewed CVs before |
Record only: participant ID (P01..), group, age band, prior job-portal experience. No names in the data files.

## 4. Consent script (read aloud)
"We are testing the system, not you. You can stop at any time. We record the screen and your voice only for this study; nothing is shared outside the project team. Your data is anonymised as P01, P02. Do you agree to take part?" Record yes/no per participant.

## 5. Tasks
### Job seeker
| ID | Task | Success = |
|---|---|---|
| S1 | Create an account and sign in | Dashboard visible |
| S2 | Upload your CV and find the AI notice | Says where the AI notice is and what it says in own words |
| S3 | Find a job and apply | Application shows in "my applications" |
| S4 | You think the decision was unfair. Ask for a human review | Review request submitted |
| S5 | Download a copy of your data | File downloaded |
### Company user
| ID | Task | Success = |
|---|---|---|
| C1 | Create a company account and post a job with required skills | Job listed |
| C2 | Open the applicants for your job and find the eligibility flag for one applicant | Correctly states what the flag means |
| C3 | Reject an applicant who does not meet the requirements | Rejection sent with allowed reason |
| C4 | Try to reject an applicant who does meet the requirements | Participant understands why the system refuses |
| C5 | Find the audit record for a rejection | Audit hash or verify result found |

## 6. Success targets (set before testing)
- Task completion >= 80% per task.
- SEQ mean >= 5.5 per task.
- SUS mean >= 68 (commonly used average benchmark, Sauro and Lewis).
- Median time on task: record, no fixed target for first round.
- Understanding check: >= 80% of participants state that a person makes the final decision.

## 7. Severity scale for findings
0 not a problem, 1 cosmetic, 2 minor, 3 major (slows or confuses most users), 4 blocker (task cannot be completed).

## 8. Session checklist
1. Fresh test accounts and seeded demo data ready (see qa/e2e/seed.js).
2. Screen recording on, consent recorded.
3. Read the task card, do not explain the UI.
4. After each task ask SEQ: "Overall, how easy or difficult was this task? 1 very difficult - 7 very easy".
5. After all tasks give the SUS form (SUS_FORM.md).
6. Ask: what was confusing, what would you change, did the system decide for you or did a person?
7. Enter results into qa/usability/tasks.csv and qa/usability/sus.csv, then run `python qa/usability/analyze.py`.

## 9. Limits to state honestly
Small sample, convenience sampling, test data not real CVs, lab setting. Results show problems found, not statistical proof.