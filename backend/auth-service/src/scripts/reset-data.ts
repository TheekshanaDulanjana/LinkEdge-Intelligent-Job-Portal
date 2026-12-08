/**
 * Remove ALL job-seeker and company accounts (and everything they own: profiles, CVs, jobs,
 * applications, notifications, images) so the system can start with real data.
 * Admin accounts are kept.
 *
 *   npm run data:reset              (dry run: only counts)
 *   npm run data:reset -- --yes     (really deletes)
 *   npm run data:reset -- --email=a@x.com,b@y.com --yes   (only those accounts)
 *
 * Take a database backup first (pg_dump). This cannot be undone.
 */
import dotenv from 'dotenv';
dotenv.config();
import { PrismaClient } from '@prisma/client';
import { purgeUser } from '../services/accountPurge';

async function main() {
  const prisma = new PrismaClient();
  const confirm = process.argv.includes('--yes');
  // Optional: --email=a@x.com,b@y.com removes only those accounts (SEEKER/COMPANY only).
  const emailArg = process.argv.find((a) => a.startsWith('--email='));
  const emails = emailArg ? emailArg.slice(8).split(',').map((e) => e.trim().toLowerCase()).filter(Boolean) : null;
  const users = await prisma.user.findMany({
    where: { role: { in: ['SEEKER', 'COMPANY'] }, ...(emails ? { email: { in: emails, mode: 'insensitive' } } : {}) },
    select: { id: true, role: true, email: true },
  });
  if (emails) console.log('Matched:', users.map((u) => `${u.email} (${u.role})`).join(', ') || 'none');
  const seekers = users.filter((u) => u.role === 'SEEKER').length;
  const companies = users.length - seekers;
  const admins = await prisma.user.count({ where: { role: 'ADMIN' } });
  console.log(`Found ${seekers} seekers, ${companies} companies. ${admins} admin account(s) will be kept.`);
  if (!confirm) {
    console.log('Dry run only. Re-run with --yes to delete.');
    return;
  }
  let done = 0;
  for (const u of users) {
    await purgeUser(prisma, u.id);
    if (++done % 25 === 0) console.log(`  removed ${done}/${users.length}`);
  }
  const left = await prisma.user.count({ where: { role: { in: ['SEEKER', 'COMPANY'] } } });
  console.log(`Done. Removed ${done} accounts. Remaining seekers/companies: ${left}.`);
  await prisma.$disconnect();
}

main().catch((e) => { console.error(e); process.exit(1); });
