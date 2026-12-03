// Generates passwords in the browser with the Web Crypto CSPRNG.

export interface GenOptions {
  length: number;
  upper: boolean;
  lower: boolean;
  digits: boolean;
  symbols: boolean;
}

const UPPER = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';
const LOWER = 'abcdefghijklmnopqrstuvwxyz';
const DIGITS = '0123456789';
const SYMBOLS = '!@#$%^&*()-_=+[]{};:,.?';

// Uniform random integer in [0, max) using rejection sampling (avoids modulo bias).
function randomInt(max: number): number {
  const limit = Math.floor(0x100000000 / max) * max;
  const buf = new Uint32Array(1);
  let value: number;
  do {
    crypto.getRandomValues(buf);
    value = buf[0];
  } while (value >= limit);
  return value % max;
}

function pick(pool: string): string {
  return pool[randomInt(pool.length)];
}

export function generatePassword(opts: GenOptions): string {
  const pools: string[] = [];
  if (opts.upper) pools.push(UPPER);
  if (opts.lower) pools.push(LOWER);
  if (opts.digits) pools.push(DIGITS);
  if (opts.symbols) pools.push(SYMBOLS);
  if (pools.length === 0) throw new Error('Select at least one character set.');
  if (opts.length < pools.length) throw new Error('Length is too short for the selected sets.');

  const alphabet = pools.join('');
  const chars = pools.map(pick);
  while (chars.length < opts.length) chars.push(pick(alphabet));

  // Fisher-Yates shuffle so the guaranteed characters are not always at the start.
  for (let i = chars.length - 1; i > 0; i--) {
    const j = randomInt(i + 1);
    [chars[i], chars[j]] = [chars[j], chars[i]];
  }
  return chars.join('');
}
