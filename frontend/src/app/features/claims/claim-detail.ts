import { DatePipe } from '@angular/common';
import { HttpEventType } from '@angular/common/http';
import { Component, computed, effect, inject, signal, DestroyRef } from '@angular/core';
import { takeUntilDestroyed, toSignal } from '@angular/core/rxjs-interop';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { MatButtonModule } from '@angular/material/button';
import { MatDialog } from '@angular/material/dialog';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatSelectModule } from '@angular/material/select';
import { MatProgressBarModule } from '@angular/material/progress-bar';
import { firstValueFrom } from 'rxjs';
import { Api, errorMessage } from '../../core/api';
import { AuthStore } from '../../core/auth.store';
import { NotificationsStore } from '../../core/notifications.store';
import { Claim } from '../../core/models';
import { MoneyPipe, toPaise } from '../../core/money';
import { Icon } from '../../shared/icon';
import { StatusBadge } from '../../shared/status-badge';
import { ActionDialog, ActionDialogData } from '../../shared/action-dialog';

@Component({
  selector: 'app-claim-detail',
  imports: [
    RouterLink,
    DatePipe,
    MoneyPipe,
    Icon,
    StatusBadge,
    MatButtonModule,
    MatFormFieldModule,
    MatSelectModule,
    MatProgressBarModule,
  ],
  templateUrl: './claim-detail.html',
})
export class ClaimDetail {
  private readonly api = inject(Api);
  private readonly router = inject(Router);
  private readonly dialog = inject(MatDialog);
  private readonly destroyRef = inject(DestroyRef);
  readonly auth = inject(AuthStore);
  private readonly notifications = inject(NotificationsStore);
  private readonly params = toSignal(inject(ActivatedRoute).paramMap);
  readonly claim = signal<Claim | null>(null);
  readonly loading = signal(true);
  readonly busy = signal(false);
  readonly error = signal('');
  readonly feedback = signal('');
  readonly reload = signal(0);
  readonly expenseId = signal(0);
  readonly file = signal<File | null>(null);
  readonly uploading = signal(false);
  readonly progress = signal(0);
  readonly receiptMessage = signal('');
  readonly receiptError = signal('');
  readonly editable = computed(
    () =>
      this.auth.role() === 'EMPLOYEE' &&
      this.auth.user()?.user_id === this.claim()?.employee_id &&
      ['DRAFT', 'RETURNED'].includes(this.claim()?.status ?? ''),
  );
  readonly reviewable = computed(() =>
    this.auth.role() === 'MANAGER'
      ? this.claim()?.status === 'SUBMITTED'
      : this.auth.role() === 'FINANCE' && this.claim()?.status === 'MANAGER_APPROVED',
  );
  readonly needsFinance = computed(
    () => (toPaise(this.claim()?.total_amount ?? '0') ?? 0) > 2500000,
  );
  constructor() {
    effect((onCleanup) => {
      const id = Number(this.params()?.get('id'));
      this.notifications.revision();
      this.reload();
      if (!id) return;
      this.loading.set(true);
      this.error.set('');
      const sub = this.api.claim(id).subscribe({
        next: (claim) => {
          this.claim.set(claim);
          this.expenseId.set(claim.expenses[0]?.expense_id ?? 0);
          this.loading.set(false);
        },
        error: (error) => {
          this.claim.set(null);
          this.error.set(errorMessage(error));
          this.loading.set(false);
        },
      });
      onCleanup(() => sub.unsubscribe());
    });
  }
  async act(action: 'submit' | 'approve' | 'return' | 'reject' | 'pay' | 'delete') {
    const claim = this.claim();
    if (!claim || this.busy() || this.uploading()) return;
    const options: Record<string, ActionDialogData> = {
      submit: {
        title: 'Submit this claim?',
        message:
          'Your department’s managers will review your expenses. You can edit again if the claim is returned.',
        confirm: 'Submit claim',
      },
      approve: {
        title: 'Approve this claim?',
        message:
          'Confirm that you have reviewed the expenses. Final approval reserves the department budget.',
        confirm: 'Approve claim',
      },
      return: {
        title: 'Request changes',
        message: 'Tell the employee what needs correcting before they submit again.',
        confirm: 'Return claim',
        reason: true,
      },
      reject: {
        title: 'Reject this claim?',
        message: 'Rejection is final. The employee cannot edit or resubmit this claim.',
        confirm: 'Reject claim',
        reason: true,
      },
      pay: {
        title: 'Record this payment?',
        message:
          'Confirm the reimbursement has been arranged. ClaimDesk records the full amount as paid; it does not transfer money.',
        confirm: 'Record payment',
      },
      delete: {
        title: 'Delete this draft?',
        message: 'This removes the draft and its attached receipt records.',
        confirm: 'Delete draft',
      },
    };
    const answer = await firstValueFrom(
      this.dialog
        .open(ActionDialog, {
          data: options[action],
          width: '480px',
          maxWidth: 'calc(100vw - 32px)',
        })
        .afterClosed(),
    );
    if (!answer) return;
    this.busy.set(true);
    this.error.set('');
    this.feedback.set('');
    try {
      if (action === 'delete') {
        await firstValueFrom(this.api.delete(claim.claim_id));
        await this.router.navigate(['/claims']);
      } else {
        this.claim.set(
          await firstValueFrom(
            this.api.action(
              claim.claim_id,
              action,
              typeof answer === 'string' ? answer : undefined,
            ),
          ),
        );
        this.feedback.set('Claim updated successfully.');
      }
    } catch (error) {
      this.error.set(errorMessage(error));
    } finally {
      this.busy.set(false);
    }
  }
  chooseFile(event: Event) {
    const file = (event.target as HTMLInputElement).files?.[0] ?? null;
    this.file.set(file);
    this.receiptError.set('');
    this.receiptMessage.set('');
    this.progress.set(0);
    if (file && (!file.size || file.size > 10 * 1024 * 1024)) {
      this.receiptError.set('Choose a non-empty file no larger than 10 MiB.');
      this.file.set(null);
    }
  }
  upload() {
    const claim = this.claim();
    const file = this.file();
    if (!claim || !file || this.uploading() || this.busy()) return;
    this.uploading.set(true);
    this.receiptError.set('');
    this.receiptMessage.set('');
    this.api
      .receipt(claim.claim_id, this.expenseId(), file)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: (event) => {
          if (event.type === HttpEventType.UploadProgress)
            this.progress.set(event.total ? Math.round((event.loaded * 100) / event.total) : 0);
          if (event.type === HttpEventType.Response) {
            this.progress.set(100);
            this.uploading.set(false);
            this.receiptMessage.set(`${file.name} uploaded successfully.`);
            this.file.set(null);
          }
        },
        error: (error) => {
          this.receiptError.set(errorMessage(error));
          this.uploading.set(false);
        },
      });
  }
}
