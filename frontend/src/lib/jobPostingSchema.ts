/**
 * schema.org JobPosting structured data (Google for Jobs).
 * Spec: https://schema.org/JobPosting and Google's JobPosting guidelines.
 * Required by Google: title, description, datePosted, hiringOrganization, jobLocation
 * (or jobLocationType TELECOMMUTE + applicantLocationRequirements). Recommended: validThrough,
 * employmentType, baseSalary, directApply.
 */

export interface JobForSchema {
  id: string;
  title: string;
  description: string;
  requirements?: string;
  requirementsList?: string[];
  responsibilities?: string[];
  skills?: string[];
  location: string;
  locationType?: string;
  jobType?: string;
  experienceLevel?: string;
  salaryMin?: number;
  salaryMax?: number;
  deadline: string;
  createdAt: string;
  company?: { companyName: string; logoUrl?: string };
}

// Platform is Sri Lankan and salaries are entered in LKR per month.
const COUNTRY = 'LK';
const CURRENCY = 'LKR';

const EMPLOYMENT_TYPE: Record<string, string> = {
  FULL_TIME: 'FULL_TIME',
  PART_TIME: 'PART_TIME',
  CONTRACT: 'CONTRACTOR',
  INTERNSHIP: 'INTERN',
};

const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

function descriptionHtml(job: JobForSchema): string {
  const parts = [`<p>${esc(job.description)}</p>`];
  if (job.responsibilities?.length) parts.push(`<p>Responsibilities</p><ul>${job.responsibilities.map(r => `<li>${esc(r)}</li>`).join('')}</ul>`);
  const reqs = job.requirementsList?.length ? job.requirementsList : job.requirements ? [job.requirements] : [];
  if (reqs.length) parts.push(`<p>Requirements</p><ul>${reqs.map(r => `<li>${esc(r)}</li>`).join('')}</ul>`);
  return parts.join('');
}

export function buildJobPostingJsonLd(job: JobForSchema, origin: string): Record<string, unknown> {
  const remote = job.locationType === 'REMOTE';
  const ld: Record<string, unknown> = {
    '@context': 'https://schema.org',
    '@type': 'JobPosting',
    title: job.title,
    description: descriptionHtml(job),
    identifier: { '@type': 'PropertyValue', name: job.company?.companyName ?? 'SkillSync', value: job.id },
    datePosted: new Date(job.createdAt).toISOString(),
    validThrough: new Date(job.deadline).toISOString(),
    directApply: true,
    url: `${origin}/jobs/${job.id}`,
    hiringOrganization: {
      '@type': 'Organization',
      name: job.company?.companyName ?? 'Confidential employer',
      ...(job.company?.logoUrl ? { logo: job.company.logoUrl } : {}),
    },
  };
  const et = job.jobType ? EMPLOYMENT_TYPE[job.jobType] : undefined;
  if (et) ld.employmentType = et;
  if (job.skills?.length) ld.skills = job.skills.join(', ');
  if (job.experienceLevel) ld.experienceRequirements = job.experienceLevel;

  if (remote) {
    ld.jobLocationType = 'TELECOMMUTE';
    ld.applicantLocationRequirements = { '@type': 'Country', name: COUNTRY };
  } else {
    ld.jobLocation = {
      '@type': 'Place',
      address: { '@type': 'PostalAddress', addressLocality: job.location, addressCountry: COUNTRY },
    };
  }

  if (job.salaryMin || job.salaryMax) {
    const value: Record<string, unknown> = { '@type': 'QuantitativeValue', unitText: 'MONTH' };
    if (job.salaryMin) value.minValue = job.salaryMin;
    if (job.salaryMax) value.maxValue = job.salaryMax;
    ld.baseSalary = { '@type': 'MonetaryAmount', currency: CURRENCY, value };
  }
  return ld;
}

/** JSON for a <script type="application/ld+json"> tag. `<` is escaped so job text cannot close the tag (XSS). */
const LS = new RegExp(String.fromCharCode(0x2028), 'g');
const PS = new RegExp(String.fromCharCode(0x2029), 'g');
export function jsonLdScript(ld: Record<string, unknown>): string {
  return JSON.stringify(ld)
    .replace(/</g, '\\u003c')
    .replace(LS, '\\u2028')
    .replace(PS, '\\u2029');
}
