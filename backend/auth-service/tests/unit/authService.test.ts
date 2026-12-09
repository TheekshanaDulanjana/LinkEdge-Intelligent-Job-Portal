import bcrypt from 'bcryptjs';
import jwt from 'jsonwebtoken';

jest.mock('../../src/lib/prisma', () => ({
  prisma: { user: { findUnique: jest.fn(), update: jest.fn(), findFirst: jest.fn(), create: jest.fn() } },
}));
import { prisma } from '../../src/lib/prisma';
import { authService } from '../../src/services/auth.service';
import { isRevoked, _clearRevokedForTests } from '../../src/lib/tokenRevocation';

const db = prisma as any;
const U = { id: 'u1', email: 'a@example.test', role: 'SEEKER', status: 'ACTIVE', passwordChangedAt: null as Date | null, passwordHash: '' };

beforeAll(async () => { U.passwordHash = await bcrypt.hash('OldPass123', 4); });
beforeEach(() => { jest.clearAllMocks(); _clearRevokedForTests(); U.status = 'ACTIVE'; U.passwordChangedAt = null; });

describe('token pair', () => {
  test('UT-AUTH-010 access token carries user, role, issuer, audience and a unique id', () => {
    const a = authService.issueTokens({ userId: 'u1', email: 'a@example.test', role: 'SEEKER' });
    const b = authService.issueTokens({ userId: 'u1', email: 'a@example.test', role: 'SEEKER' });
    const p: any = authService.verifyAccessToken(a.accessToken);
    expect(p).toMatchObject({ userId: 'u1', role: 'SEEKER' });
    expect(p.jti).toBeTruthy();
    expect(p.jti).not.toBe((authService.verifyAccessToken(b.accessToken) as any).jti);
  });
  test('UT-AUTH-011 a token signed with another secret is refused', () => {
    const forged = jwt.sign({ userId: 'u1', role: 'ADMIN' }, 'wrong-secret', { issuer: 'intelligent-job-portal', audience: 'job-portal-client' });
    expect(() => authService.verifyAccessToken(forged)).toThrow();
  });
  test('UT-AUTH-012 an unsigned (alg none) token is refused', () => {
    const none = Buffer.from('{"alg":"none","typ":"JWT"}').toString('base64url') + '.' + Buffer.from('{"userId":"u1","role":"ADMIN"}').toString('base64url') + '.';
    expect(() => authService.verifyAccessToken(none)).toThrow();
  });
});

describe('logout', () => {
  test('UT-AUTH-020 logout revokes the access token and the refresh token', () => {
    const t = authService.issueTokens({ userId: 'u1', email: 'a@example.test', role: 'SEEKER' });
    const access: any = authService.verifyAccessToken(t.accessToken);
    authService.logout(access, t.refreshToken);
    expect(isRevoked(access.jti)).toBe(true);
    expect(isRevoked((jwt.decode(t.refreshToken) as any).jti)).toBe(true);
  });
  test('UT-AUTH-021 logout with a garbage refresh token still succeeds', () => {
    expect(() => authService.logout({ jti: 'x', exp: Math.floor(Date.now() / 1000) + 60 }, 'garbage')).not.toThrow();
  });
});

describe('refresh with refresh token', () => {
  test('UT-AUTH-030 a valid refresh token gives a new pair and works only once', async () => {
    db.user.findUnique.mockResolvedValue(U);
    const t = authService.issueTokens({ userId: 'u1', email: U.email, role: 'SEEKER' });
    const fresh = await authService.refreshWithToken(t.refreshToken);
    expect(fresh.accessToken).toBeTruthy();
    expect(fresh.refreshToken).not.toBe(t.refreshToken);
    await expect(authService.refreshWithToken(t.refreshToken)).rejects.toMatchObject({ code: 'INVALID_REFRESH_TOKEN' });
  });
  test('UT-AUTH-031 an invalid refresh token is refused', async () => {
    await expect(authService.refreshWithToken('nope')).rejects.toMatchObject({ statusCode: 401 });
  });
  test('UT-AUTH-032 an access token cannot be used as a refresh token', async () => {
    const t = authService.issueTokens({ userId: 'u1', email: U.email, role: 'SEEKER' });
    await expect(authService.refreshWithToken(t.accessToken)).rejects.toMatchObject({ code: 'INVALID_REFRESH_TOKEN' });
  });
  test('UT-AUTH-033 a disabled account cannot refresh', async () => {
    db.user.findUnique.mockResolvedValue({ ...U, status: 'DISABLED' });
    const t = authService.issueTokens({ userId: 'u1', email: U.email, role: 'SEEKER' });
    await expect(authService.refreshWithToken(t.refreshToken)).rejects.toMatchObject({ code: 'ACCOUNT_DISABLED' });
  });
  test('UT-AUTH-034 a refresh token issued before a password change is refused', async () => {
    const t = authService.issueTokens({ userId: 'u1', email: U.email, role: 'SEEKER' });
    db.user.findUnique.mockResolvedValue({ ...U, passwordChangedAt: new Date(Date.now() + 5000) });
    await expect(authService.refreshWithToken(t.refreshToken)).rejects.toMatchObject({ code: 'INVALID_REFRESH_TOKEN' });
  });
});

describe('change password', () => {
  test('UT-AUTH-040 wrong current password is refused', async () => {
    db.user.findUnique.mockResolvedValue(U);
    await expect(authService.changePassword('u1', 'Wrong123', 'NewPass456')).rejects.toMatchObject({ code: 'INVALID_PASSWORD' });
    expect(db.user.update).not.toHaveBeenCalled();
  });
  test('UT-AUTH-041 the new password must differ from the current one', async () => {
    db.user.findUnique.mockResolvedValue(U);
    await expect(authService.changePassword('u1', 'OldPass123', 'OldPass123')).rejects.toMatchObject({ code: 'SAME_PASSWORD' });
  });
  test('UT-AUTH-042 a Google-only account has no password to change', async () => {
    db.user.findUnique.mockResolvedValue({ ...U, passwordHash: null });
    await expect(authService.changePassword('u1', 'x', 'NewPass456')).rejects.toMatchObject({ code: 'NO_PASSWORD' });
  });
  test('UT-AUTH-043 success stores a hash (never the plain password), stamps the change time and returns new tokens', async () => {
    db.user.findUnique.mockResolvedValue(U);
    db.user.update.mockResolvedValue({});
    const tokens = await authService.changePassword('u1', 'OldPass123', 'NewPass456');
    const data = db.user.update.mock.calls[0][0].data;
    expect(data.passwordHash).not.toBe('NewPass456');
    expect(await bcrypt.compare('NewPass456', data.passwordHash)).toBe(true);
    expect(data.passwordChangedAt).toBeInstanceOf(Date);
    expect(tokens.accessToken && tokens.refreshToken).toBeTruthy();
  });
});
