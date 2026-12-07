import { PrismaClient } from '@prisma/client';

// One shared client (and one connection pool) for the whole service. Creating a PrismaClient per
// file multiplied the pool ~10x and exhausted PostgreSQL's max_connections when several services ran.
const globalForPrisma = globalThis as unknown as { __prisma?: PrismaClient };
export const prisma: PrismaClient = globalForPrisma.__prisma ?? new PrismaClient();
globalForPrisma.__prisma = prisma;
