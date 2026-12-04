import { PrismaClient } from '@prisma/client';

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
