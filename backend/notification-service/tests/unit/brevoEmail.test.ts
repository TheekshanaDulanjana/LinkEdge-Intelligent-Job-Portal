import { parseSender, assertEmailConfig } from '../../src/emailService';

describe('Brevo e-mail configuration', () => {
  const saved = { ...process.env };
  afterEach(() => { process.env = { ...saved }; });

  test('UT-NOT-006 parses "Name <address>" sender', () => expect(parseSender('LinkEdge <no-reply@x.test>')).toEqual({ name: 'LinkEdge', email: 'no-reply@x.test' }));
  test('UT-NOT-007 parses a bare address and quoted names', () => {
    expect(parseSender('a@x.test')).toEqual({ email: 'a@x.test' });
    expect(parseSender('"Link Edge" <a@x.test>')).toEqual({ name: 'Link Edge', email: 'a@x.test' });
  });
  test('UT-NOT-008 empty sender is rejected', () => expect(parseSender(undefined)).toBeNull());
  test('UT-NOT-009 production refuses to start without any Brevo credentials', () => {
    process.env.NODE_ENV = 'production'; delete process.env.BREVO_API_KEY; delete process.env.SMTP_HOST; process.env.EMAIL_FROM = 'A <a@x.test>';
    expect(() => assertEmailConfig()).toThrow(/BREVO_API_KEY/);
  });
  test('UT-NOT-010 development does not need a key', () => { process.env.NODE_ENV = 'development'; delete process.env.BREVO_API_KEY; expect(() => assertEmailConfig()).not.toThrow(); });
  test('UT-NOT-011 production starts with the Brevo SMTP relay configured', () => {
    process.env.NODE_ENV = 'production'; delete process.env.BREVO_API_KEY; process.env.SMTP_HOST = 'smtp-relay.brevo.com'; process.env.SMTP_USER = 'u'; process.env.SMTP_PASS = 'p'; process.env.EMAIL_FROM = 'A <a@x.test>';
    expect(() => assertEmailConfig()).not.toThrow();
  });
});
