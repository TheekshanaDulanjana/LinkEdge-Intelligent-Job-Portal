import { applySchema, rejectSchema, statusSchema, scheduleInterviewSchema, paging, isUuid } from '../../src/lib/validation';

const id = '91664192-4166-4398-b5fb-54bf18be10a1';
describe('application schemas', () => {
  test('UT-APP-001 apply accepts a job id and the AI notice flag', () => expect(applySchema.safeParse({ jobId: id, aiNoticeAccepted: true }).success).toBe(true));
  test('UT-APP-002 the AI notice flag may arrive as the text "true" from a form', () => {
    const r: any = applySchema.safeParse({ jobId: id, aiNoticeAccepted: 'true' }); expect(r.data.aiNoticeAccepted).toBe(true);
  });
  test('UT-APP-003 apply refuses a job id that is not a UUID', () => expect(applySchema.safeParse({ jobId: '1 OR 1=1' }).success).toBe(false));
  test('UT-APP-004 a cover letter over 3000 characters is refused', () => expect(applySchema.safeParse({ jobId: id, coverLetter: 'x'.repeat(3001) }).success).toBe(false));
  test('UT-APP-005 status must be one of the five known values', () => {
    expect(statusSchema.safeParse({ status: 'SHORTLISTED' }).success).toBe(true); expect(statusSchema.safeParse({ status: 'HIRED' }).success).toBe(false);
  });
  test('UT-APP-006 a rejection reason needs at least 3 characters', () => {
    expect(rejectSchema.safeParse({ reasonTitle: 'ab' }).success).toBe(false); expect(rejectSchema.safeParse({ reasonTitle: 'Missing required skills' }).success).toBe(true);
  });
  test('UT-APP-007 an interview in the past is refused', () =>
    expect(scheduleInterviewSchema.safeParse({ interviewDate: '2020-01-01', interviewTime: '10:00' }).success).toBe(false));
  test('UT-APP-008 an interview next week is accepted', () => {
    const d = new Date(Date.now() + 7 * 86400000).toISOString().slice(0, 10);
    expect(scheduleInterviewSchema.safeParse({ interviewDate: d, interviewTime: '10:00' }).success).toBe(true);
  });
  test('UT-APP-009 paging clamps to the maximum', () => expect(paging({ limit: '5000' }).limit).toBe(100));
  test('UT-APP-010 isUuid refuses text', () => expect(isUuid('abc')).toBe(false));
});
