import 'dotenv/config';
import crypto from 'crypto';
import fs from 'fs/promises';
import path from 'path';
import { UPLOAD_DIR } from './config';

/**
 * CV storage.
 *   local (default, development): files in ./uploads, reference is `/uploads/<name>`
 *   r2    (production): private Cloudflare R2 bucket, reference is `r2:<key>`.
 *         CVs are never public; companies get a short-lived signed link.
 * Needs: R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, R2_BUCKET_PRIVATE
 */
const RAW = (process.env.STORAGE_DRIVER || 'local').toLowerCase();
const REMOTE = RAW === 'r2' || RAW === 's3';
const PREFIX = 'r2:';
const SIGNED_URL_SECONDS = 15 * 60;

export const isRemoteStorage = REMOTE;
export const isRemoteRef = (ref?: string | null): boolean => !!ref && ref.startsWith(PREFIX);

export function assertStorageConfig(): void {
  if (!REMOTE) return;
  const need = RAW === 'r2'
    ? ['R2_ACCOUNT_ID', 'R2_ACCESS_KEY_ID', 'R2_SECRET_ACCESS_KEY', 'R2_BUCKET_PRIVATE']
    : ['S3_ACCESS_KEY_ID', 'S3_SECRET_ACCESS_KEY', 'S3_BUCKET'];
  const missing = need.filter((k) => !process.env[k]);
  if (missing.length) throw new Error(`Object storage is not configured (${missing.join(', ')}). See .env.example.`);
}

let cached: any;
async function s3() {
  if (cached) return cached;
  const mod: any = await import('@aws-sdk/client-s3');
  const presigner: any = await import('@aws-sdk/s3-request-presigner');
  const r2 = RAW === 'r2';
  cached = {
    mod,
    presigner,
    bucket: (r2 ? process.env.R2_BUCKET_PRIVATE : process.env.S3_BUCKET_PRIVATE || process.env.S3_BUCKET) as string,
    client: new mod.S3Client({
      region: r2 ? 'auto' : process.env.S3_REGION || 'auto',
      endpoint: r2 ? `https://${process.env.R2_ACCOUNT_ID}.r2.cloudflarestorage.com` : process.env.S3_ENDPOINT || undefined,
      forcePathStyle: !r2 && !!process.env.S3_ENDPOINT,
      credentials: {
        accessKeyId: (r2 ? process.env.R2_ACCESS_KEY_ID : process.env.S3_ACCESS_KEY_ID) as string,
        secretAccessKey: (r2 ? process.env.R2_SECRET_ACCESS_KEY : process.env.S3_SECRET_ACCESS_KEY) as string,
      },
    }),
  };
  return cached;
}

/** Store an uploaded CV buffer and return the reference to keep in the database. */
export async function saveCv(buffer: Buffer, ext: string, mime: string): Promise<string> {
  const name = `${crypto.randomUUID()}${ext}`;
  if (REMOTE) {
    const { client, mod, bucket } = await s3();
    const key = `cvs/${name}`;
    await client.send(new mod.PutObjectCommand({ Bucket: bucket, Key: key, Body: buffer, ContentType: mime }));
    return PREFIX + key;
  }
  await fs.writeFile(path.join(UPLOAD_DIR, name), buffer);
  return `/uploads/${name}`;
}

/** What the browser should open: a short-lived signed link for R2, the plain path for local files. */
export async function cvLink(ref?: string | null): Promise<string | null> {
  if (!ref) return null;
  if (!isRemoteRef(ref)) return ref;
  const { client, mod, bucket, presigner } = await s3();
  return presigner.getSignedUrl(client, new mod.GetObjectCommand({ Bucket: bucket, Key: ref.slice(PREFIX.length) }), { expiresIn: SIGNED_URL_SECONDS });
}

export async function deleteCv(ref?: string | null): Promise<void> {
  if (!ref) return;
  try {
    if (isRemoteRef(ref)) {
      const { client, mod, bucket } = await s3();
      await client.send(new mod.DeleteObjectCommand({ Bucket: bucket, Key: ref.slice(PREFIX.length) }));
    } else {
      await fs.unlink(path.join(UPLOAD_DIR, path.basename(ref)));
    }
  } catch { /* already gone */ }
}
