import { Component, input } from '@angular/core';
const PATHS: Record<string, string> = {
  grid: 'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
  receipt: 'M5 3h14v18l-3-2-4 2-4-2-3 2z M9 7h6 M9 11h6 M9 15h3',
  check: 'm5 12 4 4L19 6',
  review: 'M9 5H5v16h14V5h-4 M9 3h6v4H9z m-1 11 3 3 5-6',
  wallet: 'M3 7h17v14H3z M3 7V4h14v3 M15 12h6v5h-6z M17 14.5h.1',
  payment: 'M3 6h18v13H3z M3 10h18 M7 15h3',
  plus: 'M12 5v14 M5 12h14',
  bell: 'M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9 M10 21h4',
  arrow: 'M5 12h14 m-5-5 5 5-5 5',
  back: 'M19 12H5 m5-5-5 5 5 5',
  logout: 'M10 4H4v16h6 M10 12h11 m-4-4 4 4-4 4',
  upload: 'M12 16V3 m-5 5 5-5 5 5 M4 15v6h16v-6',
  close: 'm6 6 12 12 M6 18 18 6',
  menu: 'M4 6h16 M4 12h16 M4 18h16',
  refresh: 'M20 7V3l-4 4 M20 7a8 8 0 1 0 1 8',
  search: 'M10 3a7 7 0 1 0 0 14 7 7 0 0 0 0-14 m5 12 6 6',
  clock: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18 M12 7v5l3 2',
  trash: 'M3 6h18 M9 6V3h6v3 M6 6l1 15h10l1-15 M10 10v7 M14 10v7',
};
@Component({
  selector: 'app-icon',
  template:
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path [attr.d]="paths[name()] || paths[\'receipt\']" /></svg>',
  styles:
    ':host{display:inline-flex;width:20px;height:20px;flex-shrink:0;vertical-align:middle}svg{width:100%;height:100%}',
})
export class Icon {
  readonly name = input('receipt');
  readonly paths = PATHS;
}
