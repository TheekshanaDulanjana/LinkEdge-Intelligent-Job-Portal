import { emailTemplates as T } from '../../src/emailTemplates';

describe('e-mail templates', () => {
  test('UT-NOT-001 verification mail shows the code and the name', () => {
    const m = T.verificationCode('Nimal', '123456'); expect(m.html).toContain('123456'); expect(m.html).toContain('Nimal'); expect(m.subject).toBeTruthy();
  });
  test('UT-NOT-002 verification mail says the code expires', () => expect(T.verificationCode('A', '1').html).toMatch(/10 minutes/));
  test('UT-NOT-003 reset mail contains the reset link', () => expect(T.passwordReset('A', 'https://x.test/reset?t=abc').html).toContain('https://x.test/reset?t=abc'));
  test('UT-NOT-004 admin notice shows heading, reason and the call-to-action only when given', () => {
    const a = T.adminNotice({ name: 'N', heading: 'Job removed', message: 'm', reason: 'Spam' });
    expect(a.subject).toContain('Job removed'); expect(a.html).toContain('Spam'); expect(a.html).not.toContain('Reply to the admin team');
    const b = T.adminNotice({ name: 'N', heading: 'H', message: 'm', reason: '', discuss: { email: 'a@x.test', subject: 'S' } });
    expect(b.html).toContain('Reply to the admin team'); expect(b.html).toContain('mailto:a@x.test');
  });
  test('UT-NOT-005 admin notice with no reason shows no reason box', () => expect(T.adminNotice({ name: 'N', heading: 'H', message: 'm', reason: '' }).html).not.toContain('>Reason<'));
});
