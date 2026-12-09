import * as nodemailer from 'nodemailer';
import { emailTemplates } from './emailTemplates';

/**
 * Email delivery through Brevo (https://brevo.com). Two ways, the first one that is configured wins:
 *   1. API   BREVO_API_KEY=xkeysib-...   (Brevo > SMTP & API > API keys tab)
 *   2. SMTP  SMTP_HOST=smtp-relay.brevo.com, SMTP_PORT=587, SMTP_USER, SMTP_PASS=xsmtpsib-...
 *            (Brevo > SMTP & API > SMTP tab; this is a different key from the API key)
 *   EMAIL_FROM  "LinkEdge <no-reply@yourdomain.com>" - the sender must be verified in Brevo.
 * With neither configured (development only) emails are printed to the console instead of sent.
 */
const BREVO_URL = 'https://api.brevo.com/v3/smtp/email';

const apiKey = () => {
  const k = (process.env.BREVO_API_KEY || '').trim();
  return k.startsWith('xkeysib-') ? k : '';
};
const smtpConfigured = () => !!(process.env.SMTP_HOST && process.env.SMTP_USER && process.env.SMTP_PASS);

export function parseSender(raw: string | undefined): { name?: string; email: string } | null {
  if (!raw) return null;
  const m = raw.match(/^\s*"?([^"<]*?)"?\s*<([^>]+)>\s*$/);
  if (m) return { name: m[1].trim() || undefined, email: m[2].trim() };
  return { email: raw.trim() };
}

export function assertEmailConfig(): void {
  const k = (process.env.BREVO_API_KEY || '').trim();
  if (k && !k.startsWith('xkeysib-')) {
    console.warn('[email] BREVO_API_KEY does not look like a Brevo API key (it must start with "xkeysib-"). An SMTP key (xsmtpsib-...) belongs in SMTP_PASS.');
  }
  if (process.env.NODE_ENV !== 'production') return;
  if ((!apiKey() && !smtpConfigured()) || !parseSender(process.env.EMAIL_FROM)) {
    throw new Error('Email is not configured: set BREVO_API_KEY (xkeysib-...) or SMTP_HOST/SMTP_USER/SMTP_PASS, and EMAIL_FROM. See .env.example.');
  }
}

let smtp: nodemailer.Transporter | null = null;
function smtpTransport() {
  if (!smtp) {
    smtp = nodemailer.createTransport({
      host: process.env.SMTP_HOST,
      port: parseInt(process.env.SMTP_PORT || '587'),
      secure: process.env.SMTP_SECURE === 'true',
      auth: { user: process.env.SMTP_USER, pass: process.env.SMTP_PASS },
    });
  }
  return smtp;
}

const ENTITIES: Record<string, string> = { '&amp;': '&', '&lt;': '<', '&gt;': '>', '&quot;': '"', '&#39;': "'" };

async function sendEmail(to: string, rawSubject: string, html: string, replyTo?: string) {
  // Values arrive HTML-escaped for the body; the subject is plain text, so decode and strip line breaks.
  const subject = rawSubject.replace(/&amp;|&lt;|&gt;|&quot;|&#39;/g, (m) => ENTITIES[m]).replace(/[\r\n]+/g, ' ');
  const sender = parseSender(process.env.EMAIL_FROM);
  const key = apiKey();

  if (!sender || (!key && !smtpConfigured())) {
    console.log(`[email:dev] to=${to} subject="${subject}" (email is not configured, so it was not sent)`);
    return;
  }

  if (key) {
    const res = await fetch(BREVO_URL, {
      method: 'POST',
      headers: { 'api-key': key, 'content-type': 'application/json', accept: 'application/json' },
      body: JSON.stringify({ sender, to: [{ email: to }], subject, htmlContent: html, ...(replyTo ? { replyTo: { email: replyTo } } : {}) }),
      signal: AbortSignal.timeout(15_000),
    });
    if (!res.ok) {
      const detail = (await res.text().catch(() => '')).slice(0, 300);
      console.error(`Email failed to ${to}: Brevo API ${res.status} ${detail}`);
      throw new Error(`Email provider error (${res.status})`);
    }
  } else {
    try {
      await smtpTransport().sendMail({ from: sender.name ? `"${sender.name}" <${sender.email}>` : sender.email, to, subject, html, ...(replyTo ? { replyTo } : {}) });
    } catch (err: any) {
      console.error(`Email failed to ${to}: SMTP ${err?.responseCode ?? ''} ${err?.message ?? err}`);
      throw err;
    }
  }
  console.log(`Email sent to ${to}: ${subject}`);
}

export const emailService = {
  async sendAdminNotice(to: string, p: { name: string; heading: string; message: string; reason: string; code?: string; ctaLabel?: string; ctaUrl?: string; footer?: string; discuss?: { email: string; subject: string } }) {
    const { subject, html } = emailTemplates.adminNotice(p);
    await sendEmail(to, subject, html, p.discuss?.email);
  },

  async sendVerificationCode(to: string, name: string, code: string) {
    const { subject, html } = emailTemplates.verificationCode(name, code);
    await sendEmail(to, subject, html);
  },

  async sendPasswordReset(to: string, name: string, resetLink: string) {
    const { subject, html } = emailTemplates.passwordReset(name, resetLink);
    await sendEmail(to, subject, html);
  },

  async sendInterviewInvite(
    to: string,
    seekerName: string,
    jobTitle: string,
    companyName: string,
    date: string,
    time: string,
    venue: string
  ) {
    const { subject, html } = emailTemplates.interviewInvite(
      seekerName, jobTitle, companyName, date, time, venue
    );
    await sendEmail(to, subject, html);
  },

  async sendJobMatch(
    to: string,
    p: { seekerName: string; jobTitle: string; companyName: string; location: string; score: number; matchedSkills: string[]; jobUrl: string; settingsUrl: string }
  ) {
    const { subject, html } = emailTemplates.jobMatch(p);
    await sendEmail(to, subject, html);
  },

  async sendShortlisted(
    to: string,
    seekerName: string,
    jobTitle: string,
    companyName: string
  ) {
    const { subject, html } = emailTemplates.shortlisted(
      seekerName, jobTitle, companyName
    );
    await sendEmail(to, subject, html);
  },

  async sendRejectionNotice(
    to: string,
    seekerName: string,
    jobTitle: string,
    companyName: string,
    reason: string,
    aiMessage: string
  ) {
    const { subject, html } = emailTemplates.rejectionNotice(
      seekerName, jobTitle, companyName, reason, aiMessage
    );
    await sendEmail(to, subject, html);
  },

  async sendApplicationReceived(
    to: string,
    companyName: string,
    seekerName: string,
    jobTitle: string
  ) {
    const { subject, html } = emailTemplates.applicationReceived(
      companyName, seekerName, jobTitle
    );
    await sendEmail(to, subject, html);
  },
};