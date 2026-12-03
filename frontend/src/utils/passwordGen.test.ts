import { describe, expect, it } from 'vitest';
import { generatePassword } from './passwordGen';
import { scorePassword } from './strength';

describe('generatePassword', () => {
  it('returns the requested length with every selected class present', () => {
    const pwd = generatePassword({ length: 24, upper: true, lower: true, digits: true, symbols: true });
    expect(pwd).toHaveLength(24);
    expect(/[A-Z]/.test(pwd)).toBe(true);
    expect(/[a-z]/.test(pwd)).toBe(true);
    expect(/[0-9]/.test(pwd)).toBe(true);
    expect(/[^A-Za-z0-9]/.test(pwd)).toBe(true);
  });

  it('only uses the enabled character sets', () => {
    const pwd = generatePassword({ length: 30, upper: false, lower: false, digits: true, symbols: false });
    expect(pwd).toMatch(/^[0-9]{30}$/);
  });

  it('produces different passwords on each call', () => {
    const opts = { length: 20, upper: true, lower: true, digits: true, symbols: true };
    expect(generatePassword(opts)).not.toBe(generatePassword(opts));
  });

  it('rejects an empty character set and too-short lengths', () => {
    expect(() => generatePassword({ length: 12, upper: false, lower: false, digits: false, symbols: false })).toThrow();
    expect(() => generatePassword({ length: 2, upper: true, lower: true, digits: true, symbols: true })).toThrow();
  });
});

describe('scorePassword', () => {
  it('scores common passwords low and random passphrases high', () => {
    expect(scorePassword('password').score).toBeLessThanOrEqual(1);
    expect(scorePassword(generatePassword({ length: 24, upper: true, lower: true, digits: true, symbols: true })).score).toBeGreaterThanOrEqual(3);
  });

  it('returns score 0 for an empty password', () => {
    expect(scorePassword('')).toEqual({ score: 0, feedback: '' });
  });
});
