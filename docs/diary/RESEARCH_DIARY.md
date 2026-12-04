# Research Diary (skeleton built from git history)

Dates and milestones below come from `git log` (42 commits, 2026-04-01 to 2026-12-05). The entries marked TODO are for you to write in your own words: what you tried, what went wrong, what you decided and why, what you learned. Supervisor meetings, readings and decisions that are not in git must come from your own notes.

| Date | Milestone (from git) | Commit | TODO: your reflection (problem, decision, learning) |
|---|---|---|---|
| 2026-04-01 | Repository started; full project added | df254d6, 9693d1e | |
| 2026-04-02 | Authentication; AI, application and job services; three agents | 4a10b9f, 14d293f, f549a19 | |
| 2026-04-03 | Interview service; camera preview | 75c6029, f5e7115 | |
| 2026-04-04 | Security hardening across services | 5557574 | |
| 2026-04-05 | Google/Firebase OAuth and profiles; Docker env files | 491b2af, 00b937d | |
| 2026-04-07 | Interview session fix | 86af2da | |
| 2026-04-09 | Profile view and delete | cc72481 | |
| 2026-04-14 to 04-21 | Landing page, login/register and job UI redesign | 16be0ec, ec9f5642, a4d5259, c50e78c | |
| 2026-07-29 | New ATS function | 16d2eb1 | |
| 2026-08-04 to 08-06 | Backend complete; candidate dashboard; "final before PR2" | 3161b36, 84f23dd, 985e0ce | |
| 2026-10-23 | ATS backend and UI change (PR #3) | be65b60 | |
| 2026-10-28 | Job filter; job-post matching (PR #4); whole-site audit and fixes | 7340a06, 6633d79 | |
| 2026-10-29 | Automated QA and README | 7293f07 | |
| 2026-10-30 | Admin console | af378aa | |
| 2026-11-22 | Production hardening, admin redesign, Docker deploy; content refresh and security review | b85790e, 3d5e05a | |
| 2026-11-23 | Profile change and email notification | c038c78 | |
| 2026-12-04/05 | Standards-based taxonomy dataset; eligibility policy, evidence-gated rejection, audit, privacy, security, benchmarks, governance docs, QA plan, experiments (this phase) | 5af7852 (check `git log` for later commits) | |

## Gaps to explain in the diary (the examiner will notice)

- 2026-04-21 to 2026-07-29: no commits for about 3 months. Write what happened (research, supervision, other work).
- 2026-08-06 to 2026-10-23: no commits for about 2.5 months.
- Several commit messages are vague ("resolve", "before finalize"). Use the diary to explain decisions that the messages do not.

## Key decisions to record in your own words

1. Why ATS scoring is deterministic and only interview/ranking text uses an LLM.
2. Why auto-rejection was removed (law, fairness, trust) and what you changed.
3. Why you moved the skill taxonomy to ESCO/O*NET.
4. Why you chose synthetic data for evaluation and what that costs.
5. What the experiment taught you about your own system (skill hierarchy, inferred requirements).
6. What you would do differently.

## Weekly template (copy for each week from now to the viva)

- Week of: 
- Goals: 
- What I did (evidence/links): 
- Problems and how I solved them: 
- Decisions and reasons: 
- Supervisor feedback: 
- Next week: 
