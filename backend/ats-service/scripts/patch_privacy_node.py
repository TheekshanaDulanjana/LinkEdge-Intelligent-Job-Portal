import io, re, os
B = r"D:\02. KDU\Final Year Project\LinkEdge\backend"

def rw(path, fn):
    s = io.open(path, encoding="utf-8", newline="").read()
    crlf = "\r\n" in s
    s2 = fn(s.replace("\r\n", "\n"))
    assert s2 != s.replace("\r\n", "\n"), "no change: " + path
    if crlf:
        s2 = s2.replace("\n", "\r\n")
    io.open(path, "w", encoding="utf-8", newline="").write(s2)

def need(s, old):
    assert old in s, "anchor missing: " + old[:60]
    return s

# ---- 1. Prisma schema (auth-service = migration owner, application-service mirror)
APP_FIELDS = '''  screenedAt        DateTime?
  screeningOutcome   String?
  needsHumanReview   Boolean           @default(false)
  decisionAuditHash  String?
  aiNoticeAcceptedAt DateTime?
  reviewRequestedAt  DateTime?
'''
AUDIT_MODEL = '''
// --- Decision audit (EU AI Act Art.12 record-keeping, GDPR Art.22 / PDPA s.18 review) ---
model DecisionAudit {
  id            String   @id @default(uuid())
  applicationId String
  candidateId   String
  jobId         String
  decision      String
  reasonCode    String?
  recordHash    String?
  record        Json
  createdAt     DateTime @default(now())

  @@index([applicationId])
  @@index([candidateId])
}
'''
for svc in ("auth-service", "application-service"):
    def f(s):
        need(s, "  screenedAt        DateTime?\n")
        s = s.replace("  screenedAt        DateTime?\n", APP_FIELDS, 1)
        return s + AUDIT_MODEL
    rw(B + "\\" + svc + r"\prisma\schema.prisma", f)

# ---- 2. migration
mdir = B + r"\auth-service\prisma\migrations\20261205090000_privacy_audit"
os.makedirs(mdir, exist_ok=True)
io.open(mdir + r"\migration.sql", "w", encoding="utf-8", newline="").write('''-- Human review, AI notice and decision audit (idempotent)
ALTER TABLE "Application"
  ADD COLUMN IF NOT EXISTS "screeningOutcome" TEXT,
  ADD COLUMN IF NOT EXISTS "needsHumanReview" BOOLEAN NOT NULL DEFAULT false,
  ADD COLUMN IF NOT EXISTS "decisionAuditHash" TEXT,
  ADD COLUMN IF NOT EXISTS "aiNoticeAcceptedAt" TIMESTAMP(3),
  ADD COLUMN IF NOT EXISTS "reviewRequestedAt" TIMESTAMP(3);

CREATE TABLE IF NOT EXISTS "DecisionAudit" (
  "id" TEXT NOT NULL,
  "applicationId" TEXT NOT NULL,
  "candidateId" TEXT NOT NULL,
  "jobId" TEXT NOT NULL,
  "decision" TEXT NOT NULL,
  "reasonCode" TEXT,
  "recordHash" TEXT,
  "record" JSONB NOT NULL,
  "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT "DecisionAudit_pkey" PRIMARY KEY ("id")
);
CREATE INDEX IF NOT EXISTS "DecisionAudit_applicationId_idx" ON "DecisionAudit"("applicationId");
CREATE INDEX IF NOT EXISTS "DecisionAudit_candidateId_idx" ON "DecisionAudit"("candidateId");
''')

A = B + r"\application-service\src"

# ---- 3. audit service (new)
io.open(A + r"\services\audit.service.ts", "w", encoding="utf-8", newline="").write('''import { PrismaClient } from '@prisma/client';

const prisma = new PrismaClient();

/** Append one decision to the audit table. Never throws: auditing must not break the request. */
export async function recordDecision(d: {
  applicationId: string;
  candidateId: string;
  jobId: string;
  decision: string;
  reasonCode?: string | null;
  recordHash?: string | null;
  record: any;
}) {
  try {
    await (prisma as any).decisionAudit.create({ data: { ...d, reasonCode: d.reasonCode ?? null, recordHash: d.recordHash ?? null } });
  } catch (e: any) {
    console.warn('[audit] could not store decision record:', e.message);
  }
}
''')

# ---- 4. screening: flag for human review instead of auto-reject
def f_screen(s):
    a = s.index("  const score = screeningScore(outcome.aiScore, outcome.atsScore);")
    b = s.index("/** Fields to set when a company moves")
    new = '''  // Decision basis = eligibility against the job's own stated requirements (ATS service).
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

'''
    s = s[:a] + new + s[b:]
    s = s.replace("import { notificationHelper } from './notification.helper';\n", "")
    # remove unused buildMessage + list helper
    i = s.index("function list(items")
    j = s.index("/**\n * Scores a freshly submitted")
    s = s[:i] + s[j:]
    return s
rw(A + r"\services\screening.service.ts", f_screen)

# ---- 5. reject: evidence gate + deterministic message
def f_reject(s):
    a = s.index("    const contact = await getSeekerContact(application.seekerId);\n\n    let aiMessage")
    b = s.index("    const updated = await prisma.application.update({\n      where: { id },\n      data: { status: 'REJECTED'")
    new = '''    const contact = await getSeekerContact(application.seekerId);

    // Evidence gate: the reason must be supported by this candidate's own ATS data.
    let check: any;
    try {
      const r = await axios.post(
        `${ATS_URL}/api/v1/ats/rejection-explanation`,
        {
          candidate_id:     application.seekerId,
          job_id:           application.job.id,
          job_title:        application.job.title,
          job_description:  application.job.description,
          job_requirements: application.job.requirements,
          reason_title:     reasonTitle,
        },
        { timeout: 20000 },
      );
      check = r.data;
    } catch (e: any) {
      console.warn('[reject] ATS verification failed:', e.message);
      res.status(503).json({ success: false, message: 'Could not verify the reason against the candidate data right now. Please try again.' });
      return;
    }
    if (check?.has_resume && !check.reason_supported) {
      res.status(422).json({
        success: false,
        code: 'REASON_NOT_SUPPORTED',
        message: check.reason_note || 'This reason is not supported by the candidate data.',
        supportedReasons: check.data_reasons ?? [],
      });
      return;
    }
    // Deterministic text built from the same data; no generated (LLM) wording.
    const aiMessage: string = check?.explanation ?? 'Thank you for applying. After reviewing your application, we have decided not to proceed at this time.';

'''
    s = s[:a] + new + s[b:]
    s = s.replace("data: { status: 'REJECTED', rejectionReason: reasonTitle, rejectionMessage: aiMessage, autoRejected: false },",
                  "data: { status: 'REJECTED', rejectionReason: reasonTitle, rejectionMessage: aiMessage, autoRejected: false, needsHumanReview: false, decisionAuditHash: check?.audit_hash ?? null } as any,")
    s = s.replace("    if (contact) {\n      notifClient.post('/send/rejection'",
                  "    await recordDecision({\n      applicationId: id, candidateId: application.seekerId, jobId: application.job.id,\n      decision: 'rejected', reasonCode: check?.reason_code ?? null, recordHash: check?.audit_hash ?? null,\n      record: { reasonTitle, reasonSupported: check?.reason_supported ?? null, evidence: check?.data_reasons ?? [], score: check?.overall_score ?? null, decidedBy: req.user.userId },\n    });\n\n    if (contact) {\n      notifClient.post('/send/rejection'", 1)
    s = s.replace("import { ATS_URL } from '../config';", "import { ATS_URL } from '../config';\nimport { recordDecision } from '../services/audit.service';", 1)
    # shortlist audit
    old = "    const updated = await prisma.application.update({\n      where: { id }, data: { status: 'SHORTLISTED', ...overridePatch(application) },\n    });\n"
    need(s, old)
    s = s.replace(old, old + "    await recordDecision({\n      applicationId: id, candidateId: application.seekerId, jobId: application.job.id, decision: 'shortlisted',\n      record: { screeningOutcome: (application as any).screeningOutcome ?? null, overrideOfNotEligible: (application as any).screeningOutcome === 'NOT_ELIGIBLE', decidedBy: req.user.userId },\n    });\n", 1)
    return s
rw(A + r"\controllers\jobApplicants.controller.ts", f_reject)

# ---- 6. application controller: block status bypass, merit-only reasons, AI notice
def f_app(s):
    s = s.replace("      const status = parsed.data.status;\n",
                  "      const status = parsed.data.status;\n      if (status === 'REJECTED') {\n        res.status(400).json({ success: false, message: 'Use the reject action with a data-supported reason.' });\n        return;\n      }\n", 1)
    a = s.index("const REJECTION_REASONS = [")
    b = s.index("];", a) + 3
    s = s[:a] + "// Only reasons that can be verified against the candidate's ATS data (see ats-service decision_audit.py).\nconst REJECTION_REASONS = [\n  'Insufficient experience',\n  'Missing required technical skills',\n  'Qualification mismatch',\n];\n" + s[b:]
    s = s.replace("const { jobId, coverLetter } = req.body;", "const { jobId, coverLetter, aiNoticeAccepted } = req.body;", 1)
    s = s.replace("          cvTextSnapshot,\n        },\n        select:", "          cvTextSnapshot,\n          aiNoticeAcceptedAt: aiNoticeAccepted ? new Date() : null,\n        } as any,\n        select:", 1)
    return s
rw(A + r"\controllers\application.controller.ts", f_app)

def f_val(s):
    return s.replace("  coverLetter: optionalText(3000, 'Cover letter'),\n});",
                     "  coverLetter: optionalText(3000, 'Cover letter'),\n  aiNoticeAccepted: z.union([z.boolean(), z.enum(['true', 'false']).transform(v => v === 'true')]).optional(),\n});", 1)
rw(A + r"\lib\validation.ts", f_val)

# ---- 7. privacy controller + routes
io.open(A + r"\controllers\privacy.controller.ts", "w", encoding="utf-8", newline="").write('''import { Response } from 'express';
import { PrismaClient } from '@prisma/client';
import { recordDecision } from '../services/audit.service';

const prisma = new PrismaClient();

/** POST /applications/:id/request-review - candidate asks for a human to review the decision (GDPR Art.22(3), PDPA s.18). */
export async function requestHumanReview(req: any, res: Response) {
  try {
    const app: any = await prisma.application.findUnique({ where: { id: req.params.id }, include: { job: true } });
    if (!app || app.seekerId !== req.user.userId) { res.status(404).json({ success: false, message: 'Application not found' }); return; }
    await prisma.application.update({ where: { id: app.id }, data: { reviewRequestedAt: new Date(), needsHumanReview: true } as any });
    await recordDecision({ applicationId: app.id, candidateId: app.seekerId, jobId: app.jobId, decision: 'review_requested', record: { by: 'candidate', status: app.status } });
    const company = await prisma.company.findFirst({ where: { id: app.job.companyId } });
    if (company) {
      await prisma.notification.create({ data: {
        receiverId: company.userId, senderId: app.seekerId, type: 'SYSTEM',
        title: 'Human review requested',
        message: `A candidate asked for a person to review the decision on their application for ${app.job.title}.`,
        metadata: { applicationId: app.id },
      } }).catch(() => undefined);
    }
    res.json({ success: true, message: 'A person at the company has been asked to review your application.' });
  } catch (e) {
    console.error('[request-review]', e);
    res.status(500).json({ success: false, message: 'Server error' });
  }
}

/** GET /applications/me/data-export - everything this service holds about the candidate (GDPR Art.15/20, PDPA access right). */
export async function exportMyData(req: any, res: Response) {
  try {
    const apps: any[] = await prisma.application.findMany({ where: { seekerId: req.user.userId }, include: { job: { select: { title: true } } } });
    const audits = await (prisma as any).decisionAudit.findMany({ where: { candidateId: req.user.userId }, orderBy: { createdAt: 'asc' } });
    res.setHeader('Content-Disposition', 'attachment; filename="my-application-data.json"');
    res.json({
      exportedAt: new Date().toISOString(),
      applications: apps.map(a => ({
        id: a.id, job: a.job?.title, status: a.status, appliedAt: a.createdAt,
        rejectionReason: a.rejectionReason, rejectionMessage: a.rejectionMessage,
        screeningOutcome: a.screeningOutcome, aiNoticeAcceptedAt: a.aiNoticeAcceptedAt,
        reviewRequestedAt: a.reviewRequestedAt, atsBreakdown: a.atsBreakdown,
      })),
      decisions: audits,
    });
  } catch (e) {
    console.error('[data-export]', e);
    res.status(500).json({ success: false, message: 'Server error' });
  }
}
''')

def f_routes(s):
    s = s.replace("import notificationRoutes from './notification.routes';",
                  "import notificationRoutes from './notification.routes';\nimport { requestHumanReview, exportMyData } from '../controllers/privacy.controller';", 1)
    s = s.replace("router.get('/my-applications', authenticate, requireSeeker, applicationController.getMyApplications);",
                  "router.get('/my-applications', authenticate, requireSeeker, applicationController.getMyApplications);\nrouter.get('/me/data-export', authenticate, requireSeeker, exportMyData);\nrouter.post('/:id/request-review', authenticate, requireSeeker, validateParams('id'), requestHumanReview);", 1)
    s = s.replace("fields: 5 }", "fields: 6 }", 1)
    return s
rw(A + r"\routes\application.routes.ts", f_routes)
print("ok")
