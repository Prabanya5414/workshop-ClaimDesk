import { Component, input } from '@angular/core';
import { ClaimStatus, STATUS_LABELS } from '../core/models';
@Component({
  selector: 'app-status',
  template:
    '<span class="status" [attr.data-status]="status()"><span class="status-dot"></span>{{labels[status()]}}</span>',
})
export class StatusBadge {
  readonly status = input.required<ClaimStatus>();
  readonly labels = STATUS_LABELS;
}
