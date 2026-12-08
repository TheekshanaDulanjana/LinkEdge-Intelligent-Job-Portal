jest.mock('../../src/lib/prisma', () => ({ prisma: {} }));
import { screeningScore, overridePatch, AUTO_REJECT_REASON } from '../../src/services/screening.service';
import { usableCvText } from '../../src/services/scoring.service';

describe('screening score', () => {
  test('UT-APP-020 mixes AI 60% and ATS 40%', () => expect(screeningScore(80, 50)).toBe(68));
  test('UT-APP-021 rounds to one decimal place', () => expect(screeningScore(33.33, 66.67)).toBe(46.7));
  test('UT-APP-022 zero and perfect inputs', () => { expect(screeningScore(0, 0)).toBe(0); expect(screeningScore(100, 100)).toBe(100); });
  test('UT-APP-023 the system reject reason is a fixed, non-discriminatory text', () => expect(AUTO_REJECT_REASON).toMatch(/minimum match/i));
});
describe('company override of a system rejection', () => {
  test('UT-APP-030 moving a rejected candidate forward clears the rejection', () =>
    expect(overridePatch({ status: 'REJECTED', autoRejected: true })).toMatchObject({ autoRejected: false, companyOverride: true, rejectionReason: null }));
  test('UT-APP-031 a normal application is left unchanged', () => expect(overridePatch({ status: 'PENDING', autoRejected: false })).toEqual({}));
});
describe('CV text used for scoring', () => {
  test('UT-APP-040 a short snapshot is not trusted', () => expect(usableCvText({ cvTextSnapshot: 'x'.repeat(100) })).toBeUndefined());
  test('UT-APP-041 a complete screened snapshot is used', () => expect(usableCvText({ cvTextSnapshot: 'x'.repeat(250), screenedAt: new Date() })).toBeDefined());
  test('UT-APP-042 a snapshot cut at the 5000 cap and never screened is not trusted', () => expect(usableCvText({ cvTextSnapshot: 'x'.repeat(5000) })).toBeUndefined());
  test('UT-APP-043 missing text gives undefined', () => expect(usableCvText({})).toBeUndefined());
});
