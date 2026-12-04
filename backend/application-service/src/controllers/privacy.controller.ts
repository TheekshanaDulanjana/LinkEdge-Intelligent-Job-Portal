import { Response } from 'express';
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
