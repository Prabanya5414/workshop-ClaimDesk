import { describe, expect, it } from 'vitest';
import { decimalAmount, toPaise } from './money';

describe('exact money calculations', () => {
  it('adds fractional rupees without rounding errors', () => {
    expect(decimalAmount(toPaise('0.10')! + toPaise('0.20')!)).toBe('0.30');
  });
  it.each(['1.001', '-1', '1e3', 'NaN', 'Infinity', '', '10000000000.00'])(
    'rejects invalid monetary input %s',
    (value) => {
      expect(toPaise(value)).toBeNull();
    },
  );
  it('preserves the Finance approval boundary', () => {
    expect(toPaise('25000.00')).toBe(2500000);
    expect(toPaise('25000.01')).toBe(2500001);
  });
});
