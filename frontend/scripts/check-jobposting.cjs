// Sanity check for schema.org JobPosting output.
// Run: npx tsc src/lib/jobPostingSchema.ts --outDir .tmp-jp --module commonjs --target es2019 && node scripts/check-jobposting.cjs
const { buildJobPostingJsonLd, jsonLdScript } = require('../.tmp-jp/jobPostingSchema.js');
const assert = require('assert');

const job = {
  id: 'abc', title: 'QA Engineer', description: 'Test </script><script>alert(1)</script> things',
  requirementsList: ['3 years QA'], skills: ['Selenium', 'Jira'], location: 'Colombo', locationType: 'ON_SITE',
  jobType: 'INTERNSHIP', salaryMin: 100000, salaryMax: 150000,
  deadline: '2027-01-31T00:00:00.000Z', createdAt: '2026-12-01T00:00:00.000Z',
  company: { companyName: 'Acme' },
};
const ld = buildJobPostingJsonLd(job, 'https://example.com');
for (const k of ['title', 'description', 'datePosted', 'hiringOrganization', 'jobLocation', 'validThrough', 'baseSalary'])
  assert(ld[k], 'missing ' + k);
assert.strictEqual(ld.employmentType, 'INTERN');
assert.strictEqual(ld.baseSalary.value.unitText, 'MONTH');
const out = jsonLdScript(ld);
assert(!out.includes('</script'), 'script tag can be closed by job text');
assert(!out.includes('<'), 'raw < present');
const remote = buildJobPostingJsonLd({ ...job, locationType: 'REMOTE' }, 'https://example.com');
assert.strictEqual(remote.jobLocationType, 'TELECOMMUTE');
assert(!remote.jobLocation && remote.applicantLocationRequirements);
console.log('JobPosting JSON-LD checks passed');
