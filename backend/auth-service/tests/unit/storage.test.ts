import { sniffImage, isRemoteRef, assertStorageConfig, saveDocument, readDocument, deleteDocument } from '../../src/services/storage.service';
import fs from 'fs';
import path from 'path';

describe('storage service', () => {
  test('UT-STO-001 recognises real JPEG, PNG and WEBP bytes', () => {
    expect(sniffImage(Buffer.from([0xff, 0xd8, 0xff, 0xe0, 0, 0, 0, 0, 0, 0, 0, 0, 0]))?.ext).toBe('jpg');
    expect(sniffImage(Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 0, 0, 0, 0, 0]))?.ext).toBe('png');
    expect(sniffImage(Buffer.concat([Buffer.from('RIFF'), Buffer.alloc(4), Buffer.from('WEBP'), Buffer.alloc(2)]))?.ext).toBe('webp');
  });
  test('UT-STO-002 rejects a script renamed to .jpg', () => expect(sniffImage(Buffer.from('<script>alert(1)</script>'))).toBeNull());
  test('UT-STO-003 remote references are recognised', () => { expect(isRemoteRef('r2:resumes/a.pdf')).toBe(true); expect(isRemoteRef('C:\\x\\a.pdf')).toBe(false); expect(isRemoteRef(null)).toBe(false); });
  test('UT-STO-004 local driver needs no object-storage settings', () => expect(() => assertStorageConfig()).not.toThrow());
  test('UT-STO-005 local document round trip: save, read, delete', async () => {
    const ref = await saveDocument(Buffer.from('%PDF-1.4 test'), '.pdf', 'application/pdf');
    expect(isRemoteRef(ref)).toBe(false);
    expect((await readDocument(ref)).toString()).toContain('%PDF-1.4');
    await deleteDocument(ref);
    expect(fs.existsSync(path.resolve(ref))).toBe(false);
    await expect(deleteDocument(ref)).resolves.toBeUndefined(); // deleting twice is not an error
  });
});
