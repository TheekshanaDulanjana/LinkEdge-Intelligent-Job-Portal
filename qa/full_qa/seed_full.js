// Seeds the isolated QA database: 2 companies, 2 seekers, 1 admin, 2 jobs. Prints ids as JSON. Run from backend/auth-service.
const { PrismaClient } = require('@prisma/client');
const bcrypt = require('bcryptjs');
const PASSWORD = 'QaTest#2026-pass';
const prisma = new PrismaClient();
async function user(email, role, extra = {}) {
  return prisma.user.upsert({ where: { email }, update: { passwordHash: await bcrypt.hash(PASSWORD, 10), status: 'ACTIVE', failedLoginCount: 0, lockedUntil: null },
    create: { email, role, isEmailVerified: true, passwordHash: await bcrypt.hash(PASSWORD, 10), ...extra } });
}
async function company(u, name) {
  return (await prisma.company.findUnique({ where: { userId: u.id } })) || prisma.company.create({ data: { userId: u.id, companyName: name } });
}
async function seeker(u, name) {
  return (await prisma.jobSeeker.findUnique({ where: { userId: u.id } })) || prisma.jobSeeker.create({ data: { userId: u.id, fullName: name } });
}
async function job(c, title, skills, reqs) {
  return (await prisma.jobPosting.findFirst({ where: { companyId: c.id, title } })) || prisma.jobPosting.create({ data: {
    companyId: c.id, title, description: 'Join our engineering team and help us build and maintain our platform.',
    requirements: reqs, skills, location: 'Colombo', deadline: new Date(Date.now() + 30 * 864e5) } });
}
(async () => {
  const cu = await user('qa.company@example.test', 'COMPANY');
  const cu2 = await user('qa.company2@example.test', 'COMPANY');
  const sa = await user('qa.strong@example.test', 'SEEKER');
  const sb = await user('qa.weak@example.test', 'SEEKER');
  const ad = await user('qa.admin@example.test', 'ADMIN', { adminLevel: 'OWNER' });
  const c1 = await company(cu, 'QA Software Ltd'); const c2 = await company(cu2, 'QA Other Ltd');
  await seeker(sa, 'Nimal Strong'); await seeker(sb, 'Kasun Weak');
  const j1 = await job(c1, 'Backend Developer (QA)', ['Python', 'SQL', 'Docker', 'Git'],
    "Required skills: Python, SQL, Docker, Git. 3+ years of backend development experience. Bachelor's degree in IT or a related field.");
  const j2 = await job(c2, 'Other Company Job (QA)', ['Java'], 'Required skills: Java. 2+ years experience.');
  console.log(JSON.stringify({ password: PASSWORD, companyEmail: cu.email, company2Email: cu2.email, strongEmail: sa.email, weakEmail: sb.email,
    adminEmail: ad.email, jobId: j1.id, job2Id: j2.id, companyId: c1.id, company2Id: c2.id }));
  await prisma.$disconnect();
})().catch((e) => { console.error(e); process.exit(1); });
