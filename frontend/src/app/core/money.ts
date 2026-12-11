import { Pipe, PipeTransform } from '@angular/core';

/** Parse decimal strings as integer paise; never sum binary floating-point money. */
export function toPaise(value: string | number): number | null {
  const text = String(value).trim();
  if (!/^\d{1,10}(\.\d{1,2})?$/.test(text)) return null;
  const [whole, fraction = ''] = text.split('.');
  const result = Number(whole) * 100 + Number(fraction.padEnd(2, '0'));
  return Number.isSafeInteger(result) ? result : null;
}
export function decimalAmount(paise: number): string {
  return `${Math.trunc(paise / 100)}.${String(paise % 100).padStart(2, '0')}`;
}
export function formatPaise(paise: number): string {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    minimumFractionDigits: 2,
  }).format(paise / 100);
}
@Pipe({ name: 'money' })
export class MoneyPipe implements PipeTransform {
  transform(value: string | number | null | undefined, isPaise = false): string {
    const paise = isPaise ? Number(value ?? 0) : toPaise(value ?? '0');
    return paise === null ? '—' : formatPaise(paise);
  }
}
