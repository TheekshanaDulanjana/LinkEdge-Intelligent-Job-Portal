// Seeds the isolated QA database (jobportal_qa): 1 company, 2 seekers, 1 active job. Prints ids as JSON.
// Run from backend/auth-service with DATABASE_URL pointing at jobportal_qa (stack.ps1 does this).
const { PrismaClient } = require('@prisma/client');
const bcrypt = require('bcryptjs');

const PASSWORD = 'QaTest#2026-pass';
const prisma = new PrismaClient();

async function user(email, role) {
  return prisma.user.upsert({
    where: { email },
    update: {},
    create: { email, role, isEmailVerified: true, passwordHash: await bcrypt.hash(PASSWORD, 10) },
  });
}

(async () => {
  const cu = await user('qa.company@example.test', 'COMPANY');
  const sa = await user('qa.strong@example.test', 'SEEKER');
  const sb = await user('qa.weak@example.test', 'SEEKER');
  const company = (await prisma.company.findUnique({ where: { userId: cu.id } })) ||
    (await prisma.company.create({ data: { userId: cu.id, companyName: 'QA Software Ltd' } }));
  for (const [u, name] of [[sa, 'Nimal Strong'], [sb, 'Kasun Weak']]) {
    if (!(await prisma.jobSeeker.findUnique({ where: { userId: u.id } }))) {
      await prisma.jobSeeker.create({ data: { userId: u.id, fullName: name } });
    }
  }
  let job = await prisma.jobPosting.findFirst({ where: { companyId: company.id, title: 'Backend Developer (QA)' } });
  if (!job) {
    job = await prisma.jobPosting.create({
      data: {
        companyId: company.id, title: 'Backend Developer (QA)',
        description: 'Join our engineering team and help us build and maintain our platform.',
        requirements: "Required skills: Python, SQL, Docker, Git. 3+ years of backend development experience. Bachelor's degree in IT or a related field.",
        skills: ['Python', 'SQL', 'Docker', 'Git'], location: 'Colombo',
        deadline: new Date(Date.now() + 30 * 864e5),
      },
    });
  }
  console.log(JSON.stringify({ password: PASSWORD, companyEmail: cu.email, strongEmail: sa.email, weakEmail: sb.email, jobId: job.id }));
  await prisma.$disconnect();
})().catch((e) => { console.error(e); process.exit(1); });
