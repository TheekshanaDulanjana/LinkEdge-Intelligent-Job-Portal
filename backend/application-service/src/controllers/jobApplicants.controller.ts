import { Response } from 'express';
import axios from 'axios';
import { scoreApplications, usableCvText } from '../services/scoring.service';
import { overridePatch } from '../services/screening.service';
import { APPLICATION_LIST_SELECT } from '../lib/select';

import { ATS_URL } from '../config';
import { cvLink } from '../storage';
import { recordDecision } from '../services/audit.service';

import { prisma } from '../lib/prisma';
const AI_URL    = process.env.AI_SERVICE_URL || 'http://localhost:8001';
const NOTIF_URL = process.env.NOTIFICATION_SERVICE_URL || 'http://localhost:3004';
const AUTH_URL  = process.env.AUTH_SERVICE_URL || 'http://localhost:3001';
const SERVICE_KEY = process.env.INTERNAL_SERVICE_KEY as string;

// Shared axios instance for notification-service calls — always sends the internal key
const notifClient = axios.create({
  baseURL: NOTIF_URL,
  timeout: 15000,
  headers: { 'x-service-key': SERVICE_KEY },
});

// Shared axios instance for auth-service internal calls — always sends the internal key
const authClient = axios.create({
  baseURL: AUTH_URL,
  timeout: 8000,
  headers: { 'x-service-key': SERVICE_KEY },
});

async function verifyJobOwnership(req: any, jobId: string) {
  const company = await prisma.company.findFirst({ where: { userId: req.user.userId } });
  if (!company) return null;
  const job = await prisma.jobPosting.findUnique({ where: { id: jobId } });
  if (!job || job.companyId !== company.id) return null;
  return job;
}

async function getSeekerContact(seekerId: string): Promise<{ email: string; name: string } | null> {
  try {
    const res = await authClient.get(`/api/v1/auth/candidate/${seekerId}/contact`);
    return res.data?.data ?? null;
  } catch (e) {
    console.warn('[getSeekerContact] failed:', (e as any).message);
    return null;
  }
}

function formatDateForEmail(d: Date): string {
  return d.toLocaleDateString('en-GB', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' });
}

// ── GET /api/v1/applications/jobs/:jobId/applicants ───────────────────────────
export async function getJobApplicants(req: any, res: Response) {
  try {
    const { jobId } = req.params;
    const job = await verifyJobOwnership(req, jobId);
    if (!job) { res.status(403).json({ success: false, message: 'Not authorized for this job' }); return; }

    const applications = await prisma.application.findMany({
      where: { jobId },
      select: APPLICATION_LIST_SELECT,
      orderBy: [{ aiScore: 'desc' }, { createdAt: 'asc' }],
      take: 1000,
    });

    res.json({
      success: true,
      data: {
        job: { id: job.id, title: job.title, description: job.description, requirements: job.requirements },
        applicants: await Promise.all(applications.map(async (a) => ({ ...a, cvUrl: (await cvLink(a.cvUrl)) ?? '' }))),
      },
    });
  } catch (e) {
    console.error('[get-applicants]', e);
    res.status(500).json({ success: false, message: 'Failed to load applicants' });
  }
}

// ── POST /api/v1/applications/jobs/:jobId/smart-rank ──────────────────────────
// Re-scores every applicant for this job: ATS score (CV vs requirements) and
// AI match (role fit, transferable skills, proven experience). Deterministic.
export async function smartRankApplicants(req: any, res: Response) {
  try {
    const { jobId } = req.params;
    const job = await verifyJobOwnership(req, jobId);
    if (!job) { res.status(403).json({ success: false, message: 'Not authorized for this job' }); return; }

    const applications = await prisma.application.findMany({ where: { jobId }, take: 1000 });
    if (applications.length === 0) {
      res.json({ success: true, data: { ranked: 0, applicants: [] } });
      return;
    }

    const scored = await scoreApplications(
      applications.map(a => ({
        id: a.id,
        seekerId: a.seekerId,
        cvText: usableCvText(a),
        job: { id: job.id, title: job.title, description: job.description, requirements: job.requirements },
      }))
    );

    const updated = await prisma.application.findMany({
      where: { jobId },
      select: APPLICATION_LIST_SELECT,
      orderBy: [{ aiScore: 'desc' }, { createdAt: 'asc' }],
      take: 1000,
    });

    const applicants = await Promise.all(updated.map(async (a) => ({ ...a, cvUrl: (await cvLink(a.cvUrl)) ?? '' })));
    res.json({ success: true, data: { ranked: scored, applicants } });
  } catch (e: any) {
    if (e.response?.data) {
      console.error('[smart-rank] ATS service error:', JSON.stringify(e.response.data));
    } else {
      console.error('[smart-rank]', e.message);
    }
    res.status(500).json({ success: false, message: 'Smart ranking failed. Please try again.' });
  }
}

// ── PATCH /api/v1/applications/:id/shortlist ──────────────────────────────────
export async function shortlistCandidate(req: any, res: Response) {
  try {
    const { id } = req.params;
    const application = await prisma.application.findUnique({ where: { id }, include: { job: true } });
    if (!application) { res.status(404).json({ success: false, message: 'Application not found' }); return; }

    const company = await prisma.company.findFirst({ where: { userId: req.user.userId } });
    if (!company || application.job.companyId !== company.id) {
      res.status(403).json({ success: false, message: 'Not authorized' }); return;
    }

    const updated = await prisma.application.update({
      where: { id }, data: { status: 'SHORTLISTED', ...overridePatch(application) },
    });
    await recordDecision({
      applicationId: id, candidateId: application.seekerId, jobId: application.job.id, decision: 'shortlisted',
      record: { screeningOutcome: (application as any).screeningOutcome ?? null, overrideOfNotEligible: (application as any).screeningOutcome === 'NOT_ELIGIBLE', decidedBy: req.user.userId },
    });

    const contact = await getSeekerContact(application.seekerId);
    if (contact) {
      notifClient.post('/send/shortlisted', {
        to: contact.email,
        seekerName: contact.name,
        jobTitle: application.job.title,
        companyName: company.companyName,
      }).catch(e => console.warn('shortlist email failed:', e.message));
    }

    res.json({ success: true, data: updated });
  } catch (e) {
    console.error('[shortlist]', e);
    res.status(500).json({ success: false, message: 'Failed to shortlist candidate' });
  }
}

// ── PATCH /api/v1/applications/:id/schedule-interview ─────────────────────────
export async function scheduleInterview(req: any, res: Response) {
  try {
    const { id } = req.params;
    const { interviewDate, interviewTime, interviewVenue } = req.body; // validated by scheduleInterviewSchema

    const application = await prisma.application.findUnique({ where: { id }, include: { job: true } });
    if (!application) { res.status(404).json({ success: false, message: 'Application not found' }); return; }

    const company = await prisma.company.findFirst({ where: { userId: req.user.userId } });
    if (!company || application.job.companyId !== company.id) {
      res.status(403).json({ success: false, message: 'Not authorized' }); return;
    }

    const interviewDateTime = new Date(`${interviewDate}T${interviewTime}:00`);
    const practiceExpiresAt = new Date(interviewDateTime.getTime() - 60 * 60 * 1000);

    const updated = await prisma.application.update({
      where: { id },
      data: {
        status: 'INTERVIEW',
        interviewDate: interviewDateTime,
        interviewTime,
        interviewVenue: interviewVenue || null,
        practiceExpiresAt,
        ...overridePatch(application),
      },
    });

    const contact = await getSeekerContact(application.seekerId);
    if (contact) {
      notifClient.post('/send/interview-invite', {
        to:          contact.email,
        seekerName:  contact.name,
        jobTitle:    application.job.title,
        companyName: company.companyName,
        date:        formatDateForEmail(interviewDateTime),
        time:        interviewTime,
        venue:       interviewVenue || 'To be confirmed',
      }).catch(e => console.warn('interview email failed:', e.message));
    }

    res.json({ success: true, data: updated });
  } catch (e) {
    console.error('[schedule-interview]', e);
    res.status(500).json({ success: false, message: 'Failed to schedule interview' });
  }
}

// ── PATCH /api/v1/applications/:id/reject ──────────────────────────────────────
export async function rejectCandidate(req: any, res: Response) {
  try {
    const { id } = req.params;
    const { reasonTitle } = req.body; // validated by rejectSchema

    const application = await prisma.application.findUnique({ where: { id }, include: { job: true } });
    if (!application) { res.status(404).json({ success: false, message: 'Application not found' }); return; }

    const company = await prisma.company.findFirst({ where: { userId: req.user.userId } });
    if (!company || application.job.companyId !== company.id) {
      res.status(403).json({ success: false, message: 'Not authorized' }); return;
    }

    const contact = await getSeekerContact(application.seekerId);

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
          cv_text:          (application as any).cvTextSnapshot || undefined,
        },
        { timeout: 20000 },
      );
      check = r.data;
    } catch (e: any) {
      console.warn('[reject] ATS verification failed:', e.message);
      res.status(503).json({ success: false, message: 'Could not verify the reason against the candidate data right now. Please try again.' });
      return;
    }
    // No readable CV means no data to support any reason: refuse rather than reject on an unverifiable ground.
    if (!check?.has_resume) {
      res.status(422).json({
        success: false,
        code: 'NO_READABLE_CV',
        message: 'There is no readable CV data to support a rejection reason. Review this application manually.',
        supportedReasons: [],
      });
      return;
    }
    if (!check.reason_supported) {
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

    const updated = await prisma.application.update({
      where: { id },
      data: { status: 'REJECTED', rejectionReason: reasonTitle, rejectionMessage: aiMessage, autoRejected: false, needsHumanReview: false, decisionAuditHash: check?.audit_hash ?? null } as any,
    });

    await recordDecision({
      applicationId: id, candidateId: application.seekerId, jobId: application.job.id,
      decision: 'rejected', reasonCode: check?.reason_code ?? null, recordHash: check?.audit_hash ?? null,
      record: { reasonTitle, reasonSupported: check?.reason_supported ?? null, evidence: check?.data_reasons ?? [], score: check?.overall_score ?? null, decidedBy: req.user.userId },
    });

    if (contact) {
      notifClient.post('/send/rejection', {
        to:          contact.email,
        seekerName:  contact.name,
        jobTitle:    application.job.title,
        companyName: company.companyName,
        reason:      reasonTitle,
        aiMessage,
      }).catch(e => console.warn('rejection email failed:', e.message));
    }

    res.json({ success: true, data: updated });
  } catch (e) {
    console.error('[reject]', e);
    res.status(500).json({ success: false, message: 'Failed to reject candidate' });
  }
}