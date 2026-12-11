import { Component, computed, inject, signal } from '@angular/core';
import {
  AbstractControl,
  FormBuilder,
  ReactiveFormsModule,
  ValidationErrors,
  Validators,
} from '@angular/forms';
import { toSignal } from '@angular/core/rxjs-interop';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { MatButtonModule } from '@angular/material/button';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { MatProgressBarModule } from '@angular/material/progress-bar';
import { firstValueFrom } from 'rxjs';
import { Api, errorMessage } from '../../core/api';
import { CATEGORIES, ExpenseInput } from '../../core/models';
import { MoneyPipe, toPaise, decimalAmount } from '../../core/money';
import { Icon } from '../../shared/icon';

export function expenseValidator(control: AbstractControl): ValidationErrors | null {
  const { amount, category } = control.value;
  const paise = toPaise(amount ?? '');
  if (paise === null || paise <= 0)
    return { amount: 'Enter a positive amount with no more than two decimal places.' };
  if (!(category in CATEGORIES)) return { amount: 'Choose a valid expense category.' };
  return paise > CATEGORIES[category]
    ? { amount: 'This amount exceeds the category limit.' }
    : null;
}
@Component({
  selector: 'app-claim-form',
  imports: [
    ReactiveFormsModule,
    RouterLink,
    MatButtonModule,
    MatFormFieldModule,
    MatInputModule,
    MatSelectModule,
    MatProgressBarModule,
    MoneyPipe,
    Icon,
  ],
  templateUrl: './claim-form.html',
})
export class ClaimForm {
  private readonly fb = inject(FormBuilder);
  private readonly api = inject(Api);
  private readonly router = inject(Router);
  readonly id = Number(inject(ActivatedRoute).snapshot.paramMap.get('id')) || undefined;
  readonly categories = Object.entries(CATEGORIES);
  readonly limits = CATEGORIES;
  readonly busy = signal(false);
  readonly loading = signal(!!this.id);
  readonly editable = signal(!this.id);
  readonly error = signal('');
  readonly expenses = this.fb.array([this.line()]);
  readonly form = this.fb.group({ expenses: this.expenses });
  private readonly changes = toSignal(this.form.valueChanges, { initialValue: this.form.value });
  readonly total = computed(() =>
    (this.changes().expenses ?? []).reduce(
      (sum, expense) => sum + (toPaise(expense.amount ?? '') ?? 0),
      0,
    ),
  );
  constructor() {
    if (this.id) void this.load();
  }
  line(value?: ExpenseInput) {
    return this.fb.nonNullable.group(
      {
        category: [value?.category ?? 'Travel', Validators.required],
        description: [
          value?.description ?? '',
          [Validators.required, Validators.minLength(2), Validators.maxLength(500)],
        ],
        amount: [value?.amount ?? '', Validators.required],
      },
      { validators: expenseValidator },
    );
  }
  add() {
    this.expenses.push(this.line());
  }
  remove(index: number) {
    if (this.expenses.length > 1) this.expenses.removeAt(index);
  }
  async load() {
    try {
      const claim = await firstValueFrom(this.api.claim(this.id!));
      if (!['DRAFT', 'RETURNED'].includes(claim.status)) throw new Error('not-editable');
      this.expenses.clear();
      claim.expenses.forEach((expense) => this.expenses.push(this.line(expense)));
      this.editable.set(true);
    } catch (error) {
      this.error.set(
        error instanceof Error && error.message === 'not-editable'
          ? 'Only draft or returned claims can be edited.'
          : errorMessage(error),
      );
    } finally {
      this.loading.set(false);
    }
  }
  async save() {
    this.form.markAllAsTouched();
    if (this.form.invalid || this.busy() || !this.editable()) return;
    this.error.set('');
    this.busy.set(true);
    const expenses = this.expenses
      .getRawValue()
      .map((expense) => ({ ...expense, amount: decimalAmount(toPaise(expense.amount)!) }));
    try {
      const claim = await firstValueFrom(
        this.id ? this.api.update(this.id, expenses) : this.api.create(expenses),
      );
      await this.router.navigate(['/claims', claim.claim_id]);
    } catch (error) {
      this.error.set(errorMessage(error));
    } finally {
      this.busy.set(false);
    }
  }
}
