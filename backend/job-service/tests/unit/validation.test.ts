import { jobSchema, statusSchema, screeningSchema, paging, searchTerm, isUuid, clean, validateBody, validateParams } from '../../src/lib/validation';

const future = () => new Date(Date.now() + 30 * 86400000).toISOString().slice(0, 10);
const valid = () => ({
  title: 'Backend Developer', description: 'Build and maintain REST APIs for our platform.', requirementsList: ['Node.js', 'SQL'],
  location: 'Colombo', jobType: 'FULL_TIME', deadline: future(),
});
const mkRes = () => { const r: any = {}; r.status = jest.fn().mockReturnValue(r); r.json = jest.fn().mockReturnValue(r); return r; };

describe('job posting schema', () => {
  test('UT-JOB-001 a complete job is accepted', () => expect(jobSchema.safeParse(valid()).success).toBe(true));
  test('UT-JOB-002 a title with symbols like < > is refused', () => expect(jobSchema.safeParse({ ...valid(), title: '<script>alert(1)</script>' }).success).toBe(false));
  test('UT-JOB-003 Sinhala and Tamil titles are accepted', () => expect(jobSchema.safeParse({ ...valid(), title: 'මෘදුකාංග ඉංජිනේරු' }).success).toBe(true));
  test('UT-JOB-004 a title with only digits is refused (needs letters)', () => expect(jobSchema.safeParse({ ...valid(), title: '12345' }).success).toBe(false));
  test('UT-JOB-005 a past deadline is refused', () => expect(jobSchema.safeParse({ ...valid(), deadline: '2020-01-01' }).success).toBe(false));
  test('UT-JOB-006 a deadline more than two years ahead is refused', () => expect(jobSchema.safeParse({ ...valid(), deadline: '2099-01-01' }).success).toBe(false));
  test('UT-JOB-007 salary max below salary min is refused', () => expect(jobSchema.safeParse({ ...valid(), salaryMin: 200000, salaryMax: 100000 }).success).toBe(false));
  test('UT-JOB-008 a job with no requirements is refused (candidates could not be matched)', () => {
    const { requirementsList, ...rest } = valid(); expect(jobSchema.safeParse(rest).success).toBe(false);
  });
  test('UT-JOB-009 minimum match above 90 is refused', () => expect(jobSchema.safeParse({ ...valid(), minMatchScore: 95 }).success).toBe(false));
  test('UT-JOB-010 an unknown job type is refused', () => expect(jobSchema.safeParse({ ...valid(), jobType: 'SLAVE' }).success).toBe(false));
  test('UT-JOB-011 a skill with a script tag is refused', () => expect(jobSchema.safeParse({ ...valid(), skills: ['<b>x</b>'] }).success).toBe(false));
  test('UT-JOB-012 extra fields such as companyId are dropped (mass assignment)', () => {
    const r: any = jobSchema.safeParse({ ...valid(), companyId: 'other', id: 'x' }); expect(r.success).toBe(true); expect(r.data.companyId).toBeUndefined();
  });
  test('UT-JOB-013 control characters are removed from text', () => expect(clean('Dev\u0000eloper \u0007')).toBe('Developer'));
});
describe('status and screening schemas', () => {
  test('UT-JOB-020 only ACTIVE, INACTIVE, CLOSED are valid job statuses', () => {
    expect(statusSchema.safeParse({ status: 'CLOSED' }).success).toBe(true); expect(statusSchema.safeParse({ status: 'DELETED' }).success).toBe(false);
  });
  test('UT-JOB-021 screening needs a whole-number minimum between 0 and 90', () => {
    expect(screeningSchema.safeParse({ autoScreen: true, minMatchScore: 60 }).success).toBe(true);
    expect(screeningSchema.safeParse({ autoScreen: true, minMatchScore: 60.5 }).success).toBe(false);
    expect(screeningSchema.safeParse({ autoScreen: true, minMatchScore: -1 }).success).toBe(false);
  });
});
describe('helpers', () => {
  test('UT-JOB-030 paging clamps page and limit', () => {
    expect(paging({ page: '0', limit: '9999' })).toEqual({ page: 1, limit: 50, skip: 0 });
    expect(paging({ page: '3', limit: '10' })).toEqual({ page: 3, limit: 10, skip: 20 });
  });
  test('UT-JOB-031 paging copes with junk input', () => expect(paging({ page: 'abc', limit: '-5' }).page).toBe(1));
  test('UT-JOB-032 search term is trimmed and cut to 100 characters', () => expect(searchTerm('  ' + 'a'.repeat(300)).length).toBe(100));
  test('UT-JOB-033 isUuid accepts a UUID and refuses other text', () => {
    expect(isUuid('91664192-4166-4398-b5fb-54bf18be10a1')).toBe(true); expect(isUuid("1' OR '1'='1")).toBe(false);
  });
  test('UT-JOB-034 validateBody answers 400 with field errors', () => {
    const res = mkRes(); const next = jest.fn(); validateBody(statusSchema)({ body: { status: 'X' } } as any, res, next);
    expect(res.status).toHaveBeenCalledWith(400); expect(next).not.toHaveBeenCalled();
  });
  test('UT-JOB-035 validateParams refuses a non-UUID id', () => {
    const res = mkRes(); validateParams('id')({ params: { id: '../../etc/passwd' } } as any, res, jest.fn()); expect(res.status).toHaveBeenCalledWith(400);
  });
});
