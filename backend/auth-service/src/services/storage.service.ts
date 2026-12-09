import 'dotenv/config';
import crypto from 'crypto';
import fs from 'fs/promises';
import path from 'path';

/**
 * Image storage for profile photos, company logos and cover images.
 *
 * What goes in the database is always a full, permanent URL. Files get a random,
 * never-reused name, so a URL never changes meaning and can be cached for a year.
 *
 * Drivers (STORAGE_DRIVER):
 *   local  (default, development) files in ./uploads, served by this service at PUBLIC_BASE_URL/uploads
 *   r2     Cloudflare R2 (production). Any S3-compatible bucket also works (set STORAGE_DRIVER=s3).
 *
 * r2 needs:  R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY,
 *            R2_BUCKET_PUBLIC  public bucket for images (served from R2_PUBLIC_URL, e.g. https://cdn.example.com)
 *            R2_BUCKET_PRIVATE private bucket for CVs (never public; read only through this service)
 * s3 needs:  S3_BUCKET, S3_REGION, S3_ACCESS_KEY_ID, S3_SECRET_ACCESS_KEY, S3_PUBLIC_URL, S3_ENDPOINT
 *
 * Images go to the public bucket and the database keeps the full URL.
 * CVs go to the private bucket and the database keeps an `r2:<key>` reference.
 */

const RAW_DRIVER = (process.env.STORAGE_DRIVER || 'local').toLowerCase();
const DRIVER = RAW_DRIVER === 'r2' ? 's3' : RAW_DRIVER;
const R2 = RAW_DRIVER === 'r2';

const cfg = {
  endpoint: R2 ? `https://${process.env.R2_ACCOUNT_ID}.r2.cloudflarestorage.com` : process.env.S3_ENDPOINT,
  region: R2 ? 'auto' : process.env.S3_REGION || 'auto',
  accessKeyId: (R2 ? process.env.R2_ACCESS_KEY_ID : process.env.S3_ACCESS_KEY_ID) as string,
  secretAccessKey: (R2 ? process.env.R2_SECRET_ACCESS_KEY : process.env.S3_SECRET_ACCESS_KEY) as string,
  publicBucket: (R2 ? process.env.R2_BUCKET_PUBLIC : process.env.S3_BUCKET) as string,
  privateBucket: (R2 ? process.env.R2_BUCKET_PRIVATE : process.env.S3_BUCKET_PRIVATE || process.env.S3_BUCKET) as string,
  publicUrl: ((R2 ? process.env.R2_PUBLIC_URL : process.env.S3_PUBLIC_URL) || '').replace(/\/+$/, ''),
};

/** Fail fast at start-up in production when object storage is half-configured. */
export function assertStorageConfig(): void {
  if (DRIVER === 'local') {
    if (process.env.NODE_ENV === 'production') console.warn('[storage] STORAGE_DRIVER=local in production: files are lost when the container is replaced. Use r2.');
    return;
  }
  const missing = (['accessKeyId', 'secretAccessKey', 'publicBucket', 'privateBucket', 'publicUrl'] as const).filter((k) => !cfg[k]);
  if (R2 && !process.env.R2_ACCOUNT_ID) missing.push('endpoint' as any);
  if (missing.length) throw new Error(`Object storage is not configured (${missing.join(', ')}). See .env.example.`);
}
const UPLOAD_ROOT = path.join(process.cwd(), 'uploads');

export const PUBLIC_BASE_URL = (
  process.env.PUBLIC_BASE_URL || `http://localhost:${process.env.PORT || 3001}`
).replace(/\/+$/, '');

export const MAX_IMAGE_BYTES = 5 * 1024 * 1024;

export type ImageFolder = 'profiles' | 'logos' | 'covers' | 'site';

/** Identify the real image type from the first bytes, ignoring the file name and client MIME. */
export function sniffImage(buf: Buffer): { ext: 'jpg' | 'png' | 'webp'; mime: string } | null {
  if (buf.length > 12) {
    if (buf[0] === 0xff && buf[1] === 0xd8 && buf[2] === 0xff) return { ext: 'jpg', mime: 'image/jpeg' };
    if (buf.slice(0, 8).equals(Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]))) return { ext: 'png', mime: 'image/png' };
    if (buf.slice(0, 4).toString('ascii') === 'RIFF' && buf.slice(8, 12).toString('ascii') === 'WEBP') return { ext: 'webp', mime: 'image/webp' };
  }
  return null;
}

let s3Client: any = null;
async function s3() {
  if (s3Client) return s3Client;
  const moduleName = '@aws-sdk/client-s3';
  let mod: any;
  try {
    mod = await import(moduleName);
  } catch {
    throw new Error('STORAGE_DRIVER=s3 needs the package: npm i @aws-sdk/client-s3');
  }
  s3Client = {
    mod,
    client: new mod.S3Client({
      region: cfg.region,
      endpoint: cfg.endpoint || undefined,
      forcePathStyle: !!cfg.endpoint,
      credentials: { accessKeyId: cfg.accessKeyId, secretAccessKey: cfg.secretAccessKey },
    }),
  };
  return s3Client;
}

/** Validate and store an uploaded image. Returns the permanent public URL. */
export async function saveImage(buffer: Buffer, folder: ImageFolder): Promise<string> {
  const kind = sniffImage(buffer);
  if (!kind) throw Object.assign(new Error('Only real JPG, PNG or WEBP images are accepted.'), { status: 400 });
  if (buffer.length > MAX_IMAGE_BYTES) throw Object.assign(new Error('Image must be under 5 MB.'), { status: 400 });

  const key = `${folder}/${crypto.randomUUID()}.${kind.ext}`;

  if (DRIVER === 's3') {
    const { client, mod } = await s3();
    await client.send(new mod.PutObjectCommand({
      Bucket: cfg.publicBucket,
      Key: key,
      Body: buffer,
      ContentType: kind.mime,
      CacheControl: 'public, max-age=31536000, immutable',
    }));
    return `${cfg.publicUrl}/${key}`;
  }

  const full = path.join(UPLOAD_ROOT, key);
  await fs.mkdir(path.dirname(full), { recursive: true });
  await fs.writeFile(full, buffer);
  return `${PUBLIC_BASE_URL}/uploads/${key}`;
}

/** Remove a previously stored image. Never throws: a missing file is not an error. */
export async function deleteImage(url?: string | null): Promise<void> {
  if (!url) return;
  try {
    if (DRIVER === 's3') {
      const base = cfg.publicUrl;
      if (!base || !url.startsWith(base + '/')) return;
      const { client, mod } = await s3();
      await client.send(new mod.DeleteObjectCommand({ Bucket: cfg.publicBucket, Key: url.slice(base.length + 1) }));
      return;
    }
    const marker = '/uploads/';
    const i = url.indexOf(marker);
    if (i === -1) return;
    const rel = url.slice(i + marker.length).split('?')[0];
    const full = path.normalize(path.join(UPLOAD_ROOT, rel));
    if (!full.startsWith(UPLOAD_ROOT + path.sep)) return; // never leave the uploads folder
    await fs.unlink(full);
  } catch {
    /* already gone */
  }
}

/** One-time repair: turn old relative paths (/uploads/...) into full URLs. Safe to run on every start. */
export async function absolutizeStoredUrls(prisma: any): Promise<void> {
  if (DRIVER !== 'local') return;
  const fix = (v?: string | null) => (v && v.startsWith('/uploads/') ? `${PUBLIC_BASE_URL}${v}` : null);
  try {
    const seekers = await prisma.jobSeeker.findMany({ where: { profileImageUrl: { startsWith: '/uploads/' } }, select: { id: true, profileImageUrl: true } });
    for (const s of seekers) await prisma.jobSeeker.update({ where: { id: s.id }, data: { profileImageUrl: fix(s.profileImageUrl) } });
    const companies = await prisma.company.findMany({
      where: { OR: [{ logoUrl: { startsWith: '/uploads/' } }, { coverImageUrl: { startsWith: '/uploads/' } }] },
      select: { id: true, logoUrl: true, coverImageUrl: true },
    });
    for (const c of companies) {
      await prisma.company.update({
        where: { id: c.id },
        data: { logoUrl: fix(c.logoUrl) ?? c.logoUrl, coverImageUrl: fix(c.coverImageUrl) ?? c.coverImageUrl },
      });
    }
    if (seekers.length || companies.length) console.log(`[storage] converted ${seekers.length + companies.length} image link(s) to full URLs`);
  } catch (e: any) {
    console.warn('[storage] url repair skipped:', e.message);
  }
}


// ── Private documents (CVs) ────────────────────────────────────────────────────────
// Stored reference: an absolute file path (local driver) or `r2:<key>` (object storage).

const REMOTE_PREFIX = 'r2:';
export const isRemoteRef = (ref?: string | null): boolean => !!ref && ref.startsWith(REMOTE_PREFIX);

export async function saveDocument(buffer: Buffer, ext: string, mime: string): Promise<string> {
  const name = `resume-${crypto.randomUUID()}${ext}`;
  if (DRIVER === 's3') {
    const { client, mod } = await s3();
    const key = `resumes/${name}`;
    await client.send(new mod.PutObjectCommand({ Bucket: cfg.privateBucket, Key: key, Body: buffer, ContentType: mime }));
    return REMOTE_PREFIX + key;
  }
  const full = path.join(UPLOAD_ROOT, 'resumes', name);
  await fs.mkdir(path.dirname(full), { recursive: true });
  await fs.writeFile(full, buffer);
  return full;
}

export async function readDocument(ref: string): Promise<Buffer> {
  if (isRemoteRef(ref)) {
    const { client, mod } = await s3();
    const out = await client.send(new mod.GetObjectCommand({ Bucket: cfg.privateBucket, Key: ref.slice(REMOTE_PREFIX.length) }));
    const chunks: Buffer[] = [];
    for await (const c of out.Body as AsyncIterable<Buffer>) chunks.push(Buffer.from(c));
    return Buffer.concat(chunks);
  }
  try {
    return await fs.readFile(path.resolve(ref));
  } catch (err) {
    // The stored absolute path may be stale (project moved, or saved on another OS such as Windows vs WSL).
    // Look for the same file name inside this service's own uploads/resumes folder.
    const base = ref.split(/[\\/]/).pop() || '';
    if (!base) throw err;
    return fs.readFile(path.join(UPLOAD_ROOT, 'resumes', base));
  }
}

export async function deleteDocument(ref?: string | null): Promise<void> {
  if (!ref) return;
  try {
    if (isRemoteRef(ref)) {
      const { client, mod } = await s3();
      await client.send(new mod.DeleteObjectCommand({ Bucket: cfg.privateBucket, Key: ref.slice(REMOTE_PREFIX.length) }));
    } else {
      await fs.unlink(path.resolve(ref));
    }
  } catch {
    /* already gone */
  }
}
