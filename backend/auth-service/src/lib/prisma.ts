import { PrismaClient } from '@prisma/client';

// Shared client / connection pool for the service (one pool instead of one per file).
const globalForPrisma = globalThis as unknown as { __prisma?: PrismaClient };
export const prisma: PrismaClient = globalForPrisma.__prisma ?? new PrismaClient();
globalForPrisma.__prisma = prisma;
