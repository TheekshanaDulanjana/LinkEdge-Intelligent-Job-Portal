import { revokeToken, isRevoked, _clearRevokedForTests } from '../../src/lib/tokenRevocation';

beforeEach(() => _clearRevokedForTests());

describe('token revocation list', () => {
  test('UT-AUTH-001 a revoked token id is reported as revoked', () => {
    revokeToken('abc', Math.floor(Date.now() / 1000) + 60);
    expect(isRevoked('abc')).toBe(true);
  });
  test('UT-AUTH-002 an unknown token id is not revoked', () => {
    expect(isRevoked('never-seen')).toBe(false);
  });
  test('UT-AUTH-003 a missing token id is never revoked and never throws', () => {
    revokeToken(undefined, 123);
    expect(isRevoked(undefined)).toBe(false);
  });
  test('UT-AUTH-004 an entry whose token already expired is forgotten', () => {
    revokeToken('old', Math.floor(Date.now() / 1000) - 10);
    expect(isRevoked('old')).toBe(false);
  });
});
