import bcrypt from 'bcryptjs';
import jwt from 'jsonwebtoken';
import crypto from 'crypto';
import axios from 'axios';
import { PrismaClient } from '@prisma/client';
import { AppError } from '../../../shared/middleware/errorHandler';
import { createLogger } from '../../../shared/logger/logger';
import { purgeUser } from './accountPurge';
import { revokeToken, isRevoked } from '../lib/tokenRevocation';

import { prisma } from '../lib/prisma';
const logger = createLogger('auth-service');
const BCRYPT_ROUNDS = parseInt(process.env.BCRYPT_ROUNDS || '12');
const NOTIFICATION_URL = process.env.NOTIFICATION_SERVICE_URL || 'http://localhost:3004';
const SERVICE_KEY = process.env.INTERNAL_SERVICE_KEY || '';

function generateTokens(payload: { userId: string; email: string; role: string }) {
  const accessToken = jwt.sign(payload, process.env.JWT_SECRET as string, {
    expiresIn: '15m',
    issuer: 'intelligent-job-portal',
    audience: 'job-portal-client',
    jwtid: crypto.randomUUID(),
  });
  const refreshToken = jwt.sign(
    { userId: payload.userId },
    process.env.JWT_REFRESH_SECRET as string,
    { expiresIn: '7d', issuer: 'intelligent-job-portal', jwtid: crypto.randomUUID() }
  );
  return { accessToken, refreshToken };
}

function generateCode(length = 6): string {
  // crypto.randomInt: unpredictable, unlike Math.random
  return crypto.randomInt(0, Math.pow(10, length))
    .toString()
    .padStart(length, '0');
}

async function notifyEmail(endpoint: string, data: object) {
  try {
    await axios.post(`${NOTIFICATION_URL}${endpoint}`, data, {
      headers: { 'x-service-key': SERVICE_KEY },
      timeout: 10000,
    });
  } catch (e) {
    logger.error(`Email notification failed: ${endpoint}`, { error: String(e) });
  }
}

export const authService = {

  /** Issue an access + refresh token pair (used by the admin sign-in too). */
  issueTokens: generateTokens,

  // ── Registration ──────────────────────────────────────────────

  async registerSeeker(data: {
    email: string; password: string; fullName: string;
    phone?: string; location?: string;
  }) {
    const email = data.email.toLowerCase().trim();
    const existing = await prisma.user.findUnique({ where: { email } });
    if (existing) throw new AppError('Email already registered.', 409, 'EMAIL_TAKEN');

    const passwordHash = await bcrypt.hash(data.password, BCRYPT_ROUNDS);
    const code = generateCode(6);
    const codeExpiry = new Date(Date.now() + 10 * 60 * 1000); // 10 minutes

    const user = await prisma.user.create({
      data: {
        email,
        passwordHash,
        role: 'SEEKER',
        isEmailVerified: false,
        verificationCode: code,
        verificationExpiresAt: codeExpiry,
        seeker: {
          create: {
            fullName: data.fullName,
            phone: data.phone,
            location: data.location,
          },
        },
      },
      include: { seeker: true },
    });

    await notifyEmail('/send/verification', {
      to: email, name: data.fullName, code,
    });

    logger.security('Seeker registered', { userId: user.id });
    return { message: 'Registration successful. Check your email for the verification code.', userId: user.id };
  },

  async registerCompany(data: {
    email: string; password: string; companyName: string;
    industry?: string; website?: string; phone?: string; location?: string;
  }) {
    const email = data.email.toLowerCase().trim();
    const existing = await prisma.user.findUnique({ where: { email } });
    if (existing) throw new AppError('Email already registered.', 409, 'EMAIL_TAKEN');

    const passwordHash = await bcrypt.hash(data.password, BCRYPT_ROUNDS);
    const code = generateCode(6);
    const codeExpiry = new Date(Date.now() + 10 * 60 * 1000);

    const user = await prisma.user.create({
      data: {
        email,
        passwordHash,
        role: 'COMPANY',
        isEmailVerified: false,
        verificationCode: code,
        verificationExpiresAt: codeExpiry,
        company: {
          create: {
            companyName: data.companyName,
            industry: data.industry,
            website: data.website,
            phone: data.phone,
            location: data.location,
          },
        },
      },
      include: { company: true },
    });

    await notifyEmail('/send/verification', {
      to: email, name: data.companyName, code,
    });

    logger.security('Company registered', { userId: user.id });
    return { message: 'Registration successful. Check your email for the verification code.', userId: user.id };
  },

  // ── Email Verification ────────────────────────────────────────

  async verifyEmail(email: string, code: string) {
    const user = await prisma.user.findUnique({
      where: { email: email.toLowerCase().trim() },
    });

    if (!user) throw new AppError('Invalid verification attempt.', 400, 'INVALID');

    if (user.isEmailVerified) {
      throw new AppError('Email already verified.', 400, 'ALREADY_VERIFIED');
    }

    if (
      !user.verificationCode ||
      !user.verificationExpiresAt ||
      user.verificationCode !== code ||
      new Date() > user.verificationExpiresAt
    ) {
      throw new AppError('Invalid or expired verification code.', 400, 'INVALID_CODE');
    }

    await prisma.user.update({
      where: { id: user.id },
      data: {
        isEmailVerified: true,
        verificationCode: null,
        verificationExpiresAt: null,
      },
    });

    logger.security('Email verified', { userId: user.id });

    const profile = user.role === 'SEEKER'
      ? await prisma.jobSeeker.findUnique({ where: { userId: user.id } })
      : await prisma.company.findUnique({ where: { userId: user.id } });

    const tokens = generateTokens({
      userId: user.id, email: user.email, role: user.role,
    });

    return {
      ...tokens,
      user: { id: user.id, email: user.email, role: user.role, profile },
    };
  },

  async resendVerificationCode(email: string) {
    const user = await prisma.user.findUnique({
      where: { email: email.toLowerCase().trim() },
      include: { seeker: true, company: true },
    });

    // Same answer whether or not the account exists / is already verified, so this
    // endpoint cannot be used to find out which e-mail addresses are registered.
    if (!user || user.isEmailVerified) {
      return { message: 'If this account needs verification, a new code has been sent.' };
    }

    const code = generateCode(6);
    await prisma.user.update({
      where: { id: user.id },
      data: {
        verificationCode: code,
        verificationExpiresAt: new Date(Date.now() + 10 * 60 * 1000),
      },
    });

    const name = user.seeker?.fullName || user.company?.companyName || 'User';
    await notifyEmail('/send/verification', { to: email, name, code });

    return { message: 'Verification code resent.' };
  },

  // ── Login ─────────────────────────────────────────────────────

  async login(email: string, password: string) {
    const user = await prisma.user.findUnique({
      where: { email: email.toLowerCase().trim() },
      include: { seeker: true, company: true },
    });

    const dummy = '$2a$12$LCKShjkKqpDHzIJANhlyXuPzRm3VPz4c5Jib5tMjFiMjNAhXxTqnO';
    // Administrators sign in only through /admin/auth/login; here they look like any unknown account.
    const usable = user && user.role !== 'ADMIN' ? user : null;
    const hash = usable?.passwordHash || dummy;
    const match = await bcrypt.compare(password, hash);

    if (!user || !usable || !match) {
      logger.security('Failed login', { email });
      throw new AppError('Invalid email or password.', 401, 'INVALID_CREDENTIALS');
    }

    if (user.status === 'DISABLED') {
      throw new AppError(
        `Your account has been disabled by an administrator.${user.statusReason ? ` Reason: ${user.statusReason}` : ''}`,
        403, 'ACCOUNT_DISABLED',
      );
    }

    if (!user.isEmailVerified) {
      throw new AppError('Please verify your email before logging in.', 403, 'EMAIL_NOT_VERIFIED');
    }

    await prisma.user.update({ where: { id: user.id }, data: { lastLoginAt: new Date() } });
    logger.security('Login success', { userId: user.id });

    const tokens = generateTokens({
      userId: user.id, email: user.email, role: user.role,
    });

    const profile = user.role === 'SEEKER' ? user.seeker : user.company;
    return { ...tokens, user: { id: user.id, email: user.email, role: user.role, profile } };
  },

  // ── Session renewal ───────────────────────────────────────────
  // Gives a fresh 15-minute access token to a user whose current token is still valid.
  async refreshSession(userId: string) {
    const user = await prisma.user.findUnique({ where: { id: userId } });
    if (!user) throw new AppError('Account not found.', 401, 'UNAUTHORIZED');
    if (user.status === 'DISABLED') throw new AppError('Your account has been disabled.', 403, 'ACCOUNT_DISABLED');
    const { accessToken } = generateTokens({
      userId: user.id, email: user.email, role: user.role,
    });
    return { accessToken };
  },

  // ── Google OAuth ──────────────────────────────────────────────

  async googleAuth(idToken: string, role: 'SEEKER' | 'COMPANY') {
    if (!idToken) throw new AppError('Google sign-in token is missing.', 400, 'NO_TOKEN');
    if (role !== 'SEEKER' && role !== 'COMPANY') role = 'SEEKER';

    // The browser signs in through Firebase, so what arrives here is a Firebase ID token.
    // It must be verified with the Firebase Admin SDK (not Google's userinfo endpoint).
    let decoded: { uid: string; email?: string; name?: string; picture?: string; email_verified?: boolean };
    try {
      const { admin } = await import('../config/firebase');
      decoded = await admin.auth().verifyIdToken(idToken);
    } catch (err: any) {
      logger.security('Google token verification failed', { reason: err?.code || err?.message });
      throw new AppError('Google sign-in could not be verified. Please try again.', 401, 'INVALID_GOOGLE_TOKEN');
    }

    const googleId = decoded.uid;
    const { email, name, picture } = decoded;
    if (decoded.email_verified === false) {
      throw new AppError('Your Google email address is not verified.', 400, 'EMAIL_NOT_VERIFIED');
    }
    if (!email) throw new AppError('Google account has no email.', 400, 'NO_EMAIL');

    const normalizedEmail = email.toLowerCase().trim();
    let user = await prisma.user.findFirst({
      where: { OR: [{ googleId }, { email: normalizedEmail }] },
      include: { seeker: true, company: true },
    });

    if (!user) {
      // First time — create account
      user = await prisma.user.create({
        data: {
          email: normalizedEmail,
          googleId,
          authProvider: 'GOOGLE',
          isEmailVerified: true, // Google accounts are pre-verified
          role,
          ...(role === 'SEEKER'
            ? { seeker: { create: { fullName: name || email.split('@')[0], profileImageUrl: picture ?? null } } }
            : { company: { create: { companyName: name || email.split('@')[0], logoUrl: picture ?? null } } }
          ),
        },
        include: { seeker: true, company: true },
      });
      logger.security('Google OAuth new user', { userId: user.id, role });
    } else {
      if (user.role === 'ADMIN') throw new AppError('Google sign-in is not available for this account.', 403, 'FORBIDDEN');
      if (user.status === 'DISABLED') {
        throw new AppError(
          `Your account has been disabled by an administrator.${user.statusReason ? ` Reason: ${user.statusReason}` : ''}`,
          403, 'ACCOUNT_DISABLED',
        );
      }
      // Update Google ID if they sign in with Google for first time on existing account
      if (!user.googleId) {
        await prisma.user.update({
          where: { id: user.id },
          data: { googleId, isEmailVerified: true },
        });
      }
      logger.security('Google OAuth login', { userId: user.id });
    }

    const tokens = generateTokens({
      userId: user.id, email: user.email, role: user.role,
    });

    const profile = user.role === 'SEEKER' ? user.seeker : user.company;
    return { ...tokens, user: { id: user.id, email: user.email, role: user.role, profile } };
  },

  // ── Password Reset ─────────────────────────────────────────────

  async forgotPassword(email: string) {
    const user = await prisma.user.findUnique({
      where: { email: email.toLowerCase().trim() },
      include: { seeker: true, company: true },
    });

    // Always return success — don't reveal if email exists
    if (!user || user.authProvider !== 'LOCAL' || user.role === 'ADMIN') {
      return { message: 'If this email is registered, a reset link has been sent.' };
    }

    const token = crypto.randomBytes(32).toString('hex');
    const expiry = new Date(Date.now() + 60 * 60 * 1000); // 1 hour

    await prisma.user.update({
      where: { id: user.id },
      data: { resetToken: token, resetTokenExpiresAt: expiry },
    });

    const resetLink = `${process.env.FRONTEND_URL}/reset-password?token=${token}`;
    const name = user.seeker?.fullName || user.company?.companyName || 'User';

    await notifyEmail('/send/password-reset', { to: email, name, resetLink });
    logger.security('Password reset requested', { userId: user.id });

    return { message: 'If this email is registered, a reset link has been sent.' };
  },

  async resetPassword(token: string, newPassword: string) {
    const user = await prisma.user.findFirst({
      where: {
        resetToken: token,
        resetTokenExpiresAt: { gt: new Date() },
      },
    });

    if (!user) throw new AppError('Invalid or expired reset link.', 400, 'INVALID_TOKEN');

    const passwordHash = await bcrypt.hash(newPassword, BCRYPT_ROUNDS);

    await prisma.user.update({
      where: { id: user.id },
      data: { passwordHash, resetToken: null, resetTokenExpiresAt: null },
    });

    logger.security('Password reset completed', { userId: user.id });
    return { message: 'Password updated successfully. You can now log in.' };
  },

  // ── Logout and refresh-token rotation ─────────────────────────
  /** Revoke the access token (and the refresh token, if sent) so neither can be used again. */
  logout(accessPayload: { jti?: string; exp?: number }, refreshToken?: string) {
    revokeToken(accessPayload.jti, accessPayload.exp);
    if (refreshToken) {
      try {
        const r = jwt.verify(refreshToken, process.env.JWT_REFRESH_SECRET as string, { issuer: 'intelligent-job-portal' }) as { jti?: string; exp?: number };
        revokeToken(r.jti, r.exp);
      } catch { /* an invalid refresh token needs no revoking */ }
    }
    return { message: 'Logged out.' };
  },

  /** Exchange a valid refresh token for a new access + refresh pair. The old refresh token stops working. */
  async refreshWithToken(refreshToken: string) {
    let payload: { userId: string; jti?: string; exp?: number; iat?: number };
    try {
      payload = jwt.verify(refreshToken, process.env.JWT_REFRESH_SECRET as string, { issuer: 'intelligent-job-portal' }) as typeof payload;
    } catch {
      throw new AppError('Session expired. Please log in again.', 401, 'INVALID_REFRESH_TOKEN');
    }
    if (isRevoked(payload.jti)) throw new AppError('Session expired. Please log in again.', 401, 'INVALID_REFRESH_TOKEN');
    const user = await prisma.user.findUnique({ where: { id: payload.userId } });
    if (!user) throw new AppError('Session expired. Please log in again.', 401, 'INVALID_REFRESH_TOKEN');
    if (user.status === 'DISABLED') throw new AppError('Your account has been disabled.', 403, 'ACCOUNT_DISABLED');
    if (user.passwordChangedAt && (payload.iat ?? 0) < Math.floor(user.passwordChangedAt.getTime() / 1000)) {
      throw new AppError('Password was changed. Please log in again.', 401, 'INVALID_REFRESH_TOKEN');
    }
    revokeToken(payload.jti, payload.exp); // rotation: one use only
    return generateTokens({ userId: user.id, email: user.email, role: user.role });
  },

  // ── Change password (logged-in seeker or company) ─────────────
  async changePassword(userId: string, currentPassword: string, newPassword: string) {
    const user = await prisma.user.findUnique({ where: { id: userId } });
    if (!user) throw new AppError('User not found.', 404, 'NOT_FOUND');
    if (!user.passwordHash) {
      throw new AppError('This account signs in with Google and has no password to change.', 400, 'NO_PASSWORD');
    }
    if (!(await bcrypt.compare(currentPassword, user.passwordHash))) {
      logger.security('Password change refused: wrong current password', { userId });
      throw new AppError('Current password is incorrect.', 400, 'INVALID_PASSWORD');
    }
    if (await bcrypt.compare(newPassword, user.passwordHash)) {
      throw new AppError('New password must be different from the current one.', 400, 'SAME_PASSWORD');
    }
    await prisma.user.update({
      where: { id: userId },
      data: { passwordHash: await bcrypt.hash(newPassword, BCRYPT_ROUNDS), passwordChangedAt: new Date(), mustChangePassword: false },
    });
    logger.security('Password changed', { userId });
    // Tokens issued before this moment stop working (checked in authenticate); this session gets a fresh pair.
    return generateTokens({ userId: user.id, email: user.email, role: user.role });
  },

  verifyAccessToken(token: string) {
    return jwt.verify(token, process.env.JWT_SECRET as string, {
      issuer: 'intelligent-job-portal',
      audience: 'job-portal-client',
    }) as { userId: string; email: string; role: string; jti?: string; iat?: number; exp?: number };
  },

  // ── Account Deletion ─────────────────────────────────────────────

async deleteAccount(userId: string, password?: string) {
  const user = await prisma.user.findUnique({ where: { id: userId } });

  if (!user) throw new AppError('User not found.', 404, 'NOT_FOUND');

  if (user.passwordHash) {
    if (!password) {
      throw new AppError('Password is required to delete your account.', 400, 'PASSWORD_REQUIRED');
    }
    const match = await bcrypt.compare(password, user.passwordHash);
    if (!match) {
      logger.security('Failed account deletion attempt — wrong password', { userId });
      throw new AppError('Incorrect password.', 401, 'INVALID_PASSWORD');
    }
  }

  if (user.role === 'ADMIN') throw new AppError('Administrator accounts cannot be deleted here.', 403, 'FORBIDDEN');

  await purgeUser(prisma, userId);

  logger.security('Account deleted', { userId });
  return { message: 'Account deleted successfully.' };
},
};