import { DatePipe } from '@angular/common';
import { Component, computed, inject, signal } from '@angular/core';
import { AbstractControl, FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatProgressBarModule } from '@angular/material/progress-bar';
import { firstValueFrom } from 'rxjs';
import { Api, errorMessage } from '../../core/api';
import { Budget } from '../../core/models';
import { MoneyPipe, toPaise, decimalAmount } from '../../core/money';
import { Icon } from '../../shared/icon';

@Component({
  selector: 'app-budgets-page',
  imports: [
    DatePipe,
    ReactiveFormsModule,
    MatButtonModule,
    MatFormFieldModule,
    MatInputModule,
    MatProgressBarModule,
    MoneyPipe,
    Icon,
  ],
  templateUrl: './budgets-page.html',
})
export class BudgetsPage {
  private readonly api = inject(Api);
  private readonly fb = inject(FormBuilder);
  readonly budgets = signal<Budget[]>([]);
  readonly loading = signal(true);
  readonly busy = signal(false);
  readonly error = signal('');
  readonly success = signal('');
  readonly form = this.fb.nonNullable.group({
    department: ['', [Validators.required, Validators.maxLength(100)]],
    limit: [
      '',
      [
        Validators.required,
        (control: AbstractControl) => (toPaise(control.value) === null ? { money: true } : null),
      ],
    ],
  });
  readonly available = computed(() =>
    this.budgets().reduce((sum, budget) => sum + this.remaining(budget), 0),
  );
  readonly reserved = computed(() =>
    this.budgets().reduce((sum, budget) => sum + (toPaise(budget.reserved_amount) ?? 0), 0),
  );
  readonly spent = computed(() =>
    this.budgets().reduce((sum, budget) => sum + (toPaise(budget.spent_amount) ?? 0), 0),
  );
  constructor() {
    void this.load();
  }
  remaining(budget: Budget) {
    return (
      (toPaise(budget.limit_amount) ?? 0) -
      (toPaise(budget.reserved_amount) ?? 0) -
      (toPaise(budget.spent_amount) ?? 0)
    );
  }
  usedPercent(budget: Budget) {
    const limit = toPaise(budget.limit_amount) ?? 0;
    return limit ? Math.round(((limit - this.remaining(budget)) * 100) / limit) : 0;
  }
  async load() {
    this.loading.set(true);
    this.error.set('');
    try {
      this.budgets.set(await firstValueFrom(this.api.budgets()));
    } catch (error) {
      this.error.set(errorMessage(error));
    } finally {
      this.loading.set(false);
    }
  }
  edit(budget: Budget) {
    this.form.setValue({ department: budget.department, limit: budget.limit_amount });
    this.success.set('');
    document.getElementById('budget-department')?.focus();
  }
  async save() {
    this.form.markAllAsTouched();
    if (this.form.invalid || this.busy()) return;
    const value = this.form.getRawValue();
    if (!value.department.trim()) return;
    this.busy.set(true);
    this.error.set('');
    this.success.set('');
    try {
      await firstValueFrom(
        this.api.setBudget(value.department.trim(), decimalAmount(toPaise(value.limit)!)),
      );
      await this.load();
      this.success.set(`Monthly budget saved for ${value.department.trim()}.`);
    } catch (error) {
      this.error.set(errorMessage(error));
    } finally {
      this.busy.set(false);
    }
  }
}
