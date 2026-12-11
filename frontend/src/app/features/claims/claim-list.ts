import { DatePipe } from '@angular/common';
import { Component, computed, effect, inject, signal, untracked } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { MatButtonModule } from '@angular/material/button';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatSelectModule } from '@angular/material/select';
import { MatProgressBarModule } from '@angular/material/progress-bar';
import { AuthStore } from '../../core/auth.store';
import { ClaimsStore } from '../../core/claims.store';
import { NotificationsStore } from '../../core/notifications.store';
import { STATUS_LABELS } from '../../core/models';
import { MoneyPipe, toPaise } from '../../core/money';
import { Icon } from '../../shared/icon';
import { StatusBadge } from '../../shared/status-badge';

@Component({
  selector: 'app-claim-list',
  providers: [ClaimsStore],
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
  templateUrl: './claim-list.html',
})
export class ClaimList {
  readonly auth = inject(AuthStore);
  readonly store = inject(ClaimsStore);
  readonly notifications = inject(NotificationsStore);
  readonly mode: string = inject(ActivatedRoute).snapshot.data['mode'] ?? 'claims';
  readonly search = signal('');
  readonly selectedStatus = signal('');
  readonly labels = Object.entries(STATUS_LABELS).filter(([key]) => key !== 'FINANCE_APPROVED');
  readonly title =
    this.mode === 'reviews'
      ? 'Approval queue'
      : this.mode === 'payments'
        ? 'Payments'
        : this.auth.role() === 'EMPLOYEE'
          ? 'My claims'
          : 'All claims';
  readonly subtitle =
    this.mode === 'reviews'
      ? 'A little attention here keeps everyone moving.'
      : this.mode === 'payments'
        ? 'Manage reimbursements, from approved to paid.'
        : 'Every expense. Every update. All in one place.';
  readonly visible = computed(() => {
    const query = this.search().toLowerCase().trim();
    return this.store
      .items()
      .filter(
        (claim) =>
          !query ||
          `${claim.claim_id} ${claim.expenses.map((e) => `${e.category} ${e.description}`).join(' ')}`
            .toLowerCase()
            .includes(query),
      );
  });
  readonly total = computed(() =>
    this.store.items().reduce((total, claim) => total + (toPaise(claim.total_amount) ?? 0), 0),
  );
  readonly pending = computed(
    () =>
      this.store
        .items()
        .filter((claim) => ['SUBMITTED', 'MANAGER_APPROVED', 'APPROVED'].includes(claim.status))
        .length,
  );
  constructor() {
    void this.load();
    effect(() => {
      if (this.notifications.revision()) untracked(() => void this.load());
    });
  }
  statuses(): string[] {
    if (this.mode === 'reviews')
      return [this.auth.role() === 'MANAGER' ? 'SUBMITTED' : 'MANAGER_APPROVED'];
    if (this.selectedStatus()) return [this.selectedStatus()];
    return this.mode === 'payments' ? ['APPROVED', 'PAID'] : [];
  }
  load(append = false) {
    return this.store.load(append, this.statuses());
  }
  filter(status: string) {
    this.selectedStatus.set(status);
    void this.load();
  }
  claimNumber(id: number) {
    return `CLM-${String(id).padStart(5, '0')}`;
  }
}
