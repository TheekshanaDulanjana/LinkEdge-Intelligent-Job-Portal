import { PrismaClient } from '@prisma/client';
import { scoreApplicationsDetailed } from './scoring.service';

const prisma = new PrismaClient();

/** Weight of the AI match in the screening decision; the rest is the ATS keyword score. */
const AI_WEIGHT = 0.6;

export const AUTO_REJECT_REASON = 'Did not meet the minimum match requirements';

export function screeningScore(ai: number, ats: number): number {
  return Math.round((AI_WEIGHT * ai + (1 - AI_WEIGHT) * ats) * 10) / 10;
}

/**
 * Scores a freshly submitted application and, when the job has auto-screening on and the match is
 * below the job's minimum, rejects it as "system" with an explanation.
 *
 * Safe by design:
 *   - an unreadable CV or an ATS outage never rejects anyone; the application stays PENDING for manual review
 *   - nothing is changed if the company already acted on the application
 *   - the company can still shortlist or interview a system-rejected candidate (override)
 */
export async function screenApplication(applicationId: string): Promise<{ decision: 'rejected' | 'passed' | 'manual' | 'skipped'; score?: number }> {
  const app = await prisma.application.findUnique({ where: { id: applicationId }, include: { job: true } });
  if (!app || app.status !== 'PENDING' || app.companyOverride) return { decision: 'skipped' };

  const [outcome] = await scoreApplicationsDetailed([{
    id: app.id,
    seekerId: app.seekerId,
    cvText: app.cvTextSnapshot,
    job: { id: app.job.id, title: app.job.title, description: app.job.description, requirements: app.job.requirements },
  }]);

  await prisma.application.updateMany({ where: { id: app.id }, data: { screenedAt: new Date() } });

  // Could not read the CV: a human decides.
  if (!outcome?.scored || outcome.aiScore == null || outcome.atsScore == null) return { decision: 'manual' };

  // Decision basis = eligibility against the job's own stated requirements (ATS service).
  // The blended score is a ranking aid only and is never a reason to reject.
  const score = screeningScore(outcome.aiScore, outcome.atsScore);
  const elig = (outcome.breakdown as any)?.ats?.eligibility ?? null;
  const flagged = elig?.outcome === 'NOT_ELIGIBLE';
  const screening = {
    score, rankingOnly: true, policy: elig?.policy_version ?? null,
    outcome: elig?.outcome ?? null, failedCriteria: elig?.failed_criteria ?? [], at: new Date().toISOString(),
  };
  await prisma.application.update({
    where: { id: app.id },
    data: {
      atsBreakdown: { ...(outcome.breakdown ?? {}), screening },
      screeningOutcome: elig?.outcome ?? null,
      needsHumanReview: flagged,
    } as any,
  });

  // No solely-automated rejection (GDPR Art.22, PDPA s.18, EU AI Act Art.14): a person decides.
  return { decision: flagged ? 'manual' : 'passed', score };
}

/** Fields to set when a company moves a system-rejected candidate forward. */
export function overridePatch(current: { status: string; autoRejected: boolean }) {
  if (current.status === 'REJECTED' || current.autoRejected) {
    return { autoRejected: false, companyOverride: true, rejectionReason: null, rejectionMessage: null };
  }
  return {};
}
