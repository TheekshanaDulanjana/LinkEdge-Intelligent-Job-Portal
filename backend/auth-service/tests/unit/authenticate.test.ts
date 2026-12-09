import jwt from 'jsonwebtoken';
jest.mock('../../src/lib/prisma', () => ({ prisma: { user: { findUnique: jest.fn() } } }));
import { prisma } from '../../src/lib/prisma';
import { authenticate, requireCompany, requireSeeker } from '../../src/middleware/authenticate';
import { authService } from '../../src/services/auth.service';
import { revokeToken, _clearRevokedForTests } from '../../src/lib/tokenRevocation';

const db = prisma as any;
const mkRes = () => { const r: any = {}; r.status = jest.fn().mockReturnValue(r); r.json = jest.fn().mockReturnValue(r); return r; };
const run = async (authorization?: string) => {
  const req: any = { headers: authorization ? { authorization } : {} }; const res = mkRes(); const next = jest.fn();
  await authenticate(req, res, next); return { req, res, next };
};
const token = () => authService.issueTokens({ userId: 'u1', email: 'a@example.test', role: 'SEEKER' }).accessToken;

beforeEach(() => { jest.clearAllMocks(); _clearRevokedForTests(); db.user.findUnique.mockResolvedValue({ status: 'ACTIVE', statusReason: null, role: 'SEEKER', passwordChangedAt: null }); });

describe('authenticate middleware', () => {
  test('UT-AUTH-050 no Authorization header gives 401', async () => {
    const { res, next } = await run(); expect(res.status).toHaveBeenCalledWith(401); expect(next).not.toHaveBeenCalled();
  });
  test('UT-AUTH-051 a malformed token gives 401', async () => {
    const { res } = await run('Bearer not.a.token'); expect(res.status).toHaveBeenCalledWith(401);
  });
  test('UT-AUTH-052 a valid token continues and sets req.user', async () => {
    const { req, next } = await run('Bearer ' + token()); expect(next).toHaveBeenCalled(); expect(req.user.userId).toBe('u1');
  });
  test('UT-AUTH-053 a logged-out (revoked) token gives 401', async () => {
    const t = token(); revokeToken((jwt.decode(t) as any).jti, (jwt.decode(t) as any).exp);
    const { res, next } = await run('Bearer ' + t); expect(res.status).toHaveBeenCalledWith(401); expect(next).not.toHaveBeenCalled();
  });
  test('UT-AUTH-054 a token issued before a password change gives 401', async () => {
    const old = jwt.sign({ userId: 'u1', email: 'a@example.test', role: 'SEEKER', iat: Math.floor(Date.now() / 1000) - 3600 }, process.env.JWT_SECRET as string,
      { issuer: 'intelligent-job-portal', audience: 'job-portal-client', expiresIn: '15m', jwtid: 'old1' });
    db.user.findUnique.mockResolvedValue({ status: 'ACTIVE', role: 'SEEKER', passwordChangedAt: new Date() });
    const { res } = await run('Bearer ' + old); expect(res.status).toHaveBeenCalledWith(401);
  });
  test('UT-AUTH-055 a disabled account gives 403 with the reason', async () => {
    db.user.findUnique.mockResolvedValue({ status: 'DISABLED', statusReason: 'Spam', role: 'SEEKER', passwordChangedAt: null });
    const { res } = await run('Bearer ' + token()); expect(res.status).toHaveBeenCalledWith(403);
    expect(res.json.mock.calls[0][0].message).toContain('Spam');
  });
  test('UT-AUTH-056 a deleted account gives 401', async () => {
    db.user.findUnique.mockResolvedValue(null);
    const { res } = await run('Bearer ' + token()); expect(res.status).toHaveBeenCalledWith(401);
  });
  test('UT-AUTH-057 the role comes from the database, not from the token', async () => {
    db.user.findUnique.mockResolvedValue({ status: 'ACTIVE', role: 'COMPANY', passwordChangedAt: null });
    const { req } = await run('Bearer ' + token()); expect(req.user.role).toBe('COMPANY');
  });
});

describe('role guards', () => {
  test('UT-AUTH-060 requireCompany refuses a seeker', () => {
    const res = mkRes(); const next = jest.fn(); requireCompany({ user: { role: 'SEEKER' } } as any, res, next);
    expect(res.status).toHaveBeenCalledWith(403); expect(next).not.toHaveBeenCalled();
  });
  test('UT-AUTH-061 requireSeeker lets a seeker through', () => {
    const next = jest.fn(); requireSeeker({ user: { role: 'SEEKER' } } as any, mkRes(), next); expect(next).toHaveBeenCalled();
  });
});
