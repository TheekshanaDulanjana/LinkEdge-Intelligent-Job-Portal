import * as V from '../../src/validation/fields';
import { AppError } from '../../../shared/middleware/errorHandler';
import { requireServiceKey } from '../../../shared/middleware/serviceAuth';

const mkRes = () => { const r: any = {}; r.status = jest.fn().mockReturnValue(r); r.json = jest.fn().mockReturnValue(r); return r; };

describe('password rule', () => {
  test.each([['short1', false], ['alllettersonly', false], ['12345678', false], ['Passw0rdOK', true], ['a'.repeat(73) + '1', false]])(
    'UT-AUTH-070 %s -> valid=%s', (pw, ok) => expect(V.newPassword.safeParse(pw).success).toBe(ok));
});
describe('e-mail rule', () => {
  test('UT-AUTH-071 e-mail is lower-cased and trimmed', () => expect(V.email.parse('  Test@Example.COM ')).toBe('test@example.com'));
  test('UT-AUTH-072 an e-mail without @ is refused', () => expect(V.email.safeParse('nope').success).toBe(false));
});
describe('shared: AppError', () => {
  test('UT-SHR-001 carries status code and code', () => {
    const e = new AppError('Nope', 403, 'FORBIDDEN'); expect(e).toBeInstanceOf(Error); expect([e.statusCode, e.code, e.message]).toEqual([403, 'FORBIDDEN', 'Nope']);
  });
});
describe('shared: service key check', () => {
  const call = (key?: string) => { const res = mkRes(); const next = jest.fn(); requireServiceKey({ headers: key ? { 'x-service-key': key } : {} } as any, res, next); return { res, next }; };
  test('UT-SHR-002 missing key gives 401', () => expect(call().res.status).toHaveBeenCalledWith(401));
  test('UT-SHR-003 wrong key gives 403', () => expect(call('x'.repeat(process.env.INTERNAL_SERVICE_KEY!.length)).res.status).toHaveBeenCalledWith(403));
  test('UT-SHR-005 a key of the wrong length gives 403, not a crash', () => expect(call('short').res.status).toHaveBeenCalledWith(403));
  test('UT-SHR-004 correct key continues', () => expect(call(process.env.INTERNAL_SERVICE_KEY).next).toHaveBeenCalled());
});
