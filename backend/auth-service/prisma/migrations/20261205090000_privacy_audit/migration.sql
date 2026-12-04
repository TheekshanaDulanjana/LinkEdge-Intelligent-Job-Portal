-- Human review, AI notice and decision audit (idempotent)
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
