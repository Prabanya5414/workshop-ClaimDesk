import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ActivatedRoute, convertToParamMap, provideRouter, Router } from '@angular/router';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { ClaimForm } from './claim-form';

describe('new claim form', () => {
  beforeEach(() =>
    TestBed.configureTestingModule({
      imports: [ClaimForm],
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        provideRouter([]),
        { provide: ActivatedRoute, useValue: { snapshot: { paramMap: convertToParamMap({}) } } },
      ],
    }),
  );
  afterEach(() => TestBed.inject(HttpTestingController).verify());
  it('updates the visible total as expense lines change', async () => {
    const fixture = TestBed.createComponent(ClaimForm);
    fixture.componentInstance.expenses
      .at(0)
      .setValue({ category: 'Food', description: 'First meal', amount: '0.10' });
    fixture.componentInstance.add();
    fixture.componentInstance.expenses
      .at(1)
      .setValue({ category: 'Food', description: 'Second meal', amount: '0.20' });
    await fixture.whenStable();
    expect(fixture.nativeElement.querySelector('[data-testid="live-total"]').textContent).toContain(
      '0.30',
    );
    fixture.componentInstance.remove(1);
    await fixture.whenStable();
    expect(fixture.nativeElement.querySelector('[data-testid="live-total"]').textContent).toContain(
      '0.10',
    );
  });
  it('blocks category-limit violations and fractional cents', async () => {
    const fixture = TestBed.createComponent(ClaimForm);
    const line = fixture.componentInstance.expenses.at(0);
    line.setValue({ category: 'Food', description: 'Meal', amount: '3000.01' });
    await fixture.componentInstance.save();
    expect(line.invalid).toBe(true);
    line.controls.amount.setValue('1.001');
    expect(line.invalid).toBe(true);
    TestBed.inject(HttpTestingController).expectNone('/api/claims');
  });
  it('saves decimal strings and opens the new draft', async () => {
    const fixture = TestBed.createComponent(ClaimForm);
    vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
    fixture.componentInstance.expenses
      .at(0)
      .setValue({ category: 'Travel', description: 'Client visit', amount: '125.5' });
    const saving = fixture.componentInstance.save();
    const request = TestBed.inject(HttpTestingController).expectOne('/api/claims');
    expect(request.request.body.expenses[0].amount).toBe('125.50');
    request.flush({ claim_id: 7 });
    await saving;
    expect(TestBed.inject(Router).navigate).toHaveBeenCalledWith(['/claims', 7]);
  });
});
