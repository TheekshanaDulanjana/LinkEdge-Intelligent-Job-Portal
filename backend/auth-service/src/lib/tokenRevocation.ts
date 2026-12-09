/**
 * Server-side token revocation (logout, refresh-token rotation).
 * Revoked token ids (jti) are kept until the token would have expired anyway.
 * In-memory: correct for one instance; with several instances move this to Redis (already in docker-compose).
 */
const revoked = new Map<string, number>(); // jti -> expiry (ms since epoch)

function sweep(now = Date.now()) {
  for (const [jti, exp] of revoked) if (exp <= now) revoked.delete(jti);
}

export function revokeToken(jti: string | undefined, expSeconds: number | undefined) {
  if (!jti) return;
  const exp = (expSeconds ?? Math.floor(Date.now() / 1000) + 7 * 24 * 3600) * 1000;
  revoked.set(jti, exp);
  if (revoked.size % 100 === 0) sweep();
}

export function isRevoked(jti: string | undefined): boolean {
  if (!jti) return false;
  const exp = revoked.get(jti);
  if (exp === undefined) return false;
  if (exp <= Date.now()) { revoked.delete(jti); return false; }
  return true;
}

export function _clearRevokedForTests() { revoked.clear(); }
