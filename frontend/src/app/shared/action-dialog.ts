import { Component, inject } from '@angular/core';
import { FormControl, ReactiveFormsModule, Validators } from '@angular/forms';
import { MAT_DIALOG_DATA, MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatButtonModule } from '@angular/material/button';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';

export interface ActionDialogData {
  title: string;
  message: string;
  confirm: string;
  reason?: boolean;
}
@Component({
  selector: 'app-action-dialog',
  imports: [
    MatDialogModule,
    MatButtonModule,
    MatFormFieldModule,
    MatInputModule,
    ReactiveFormsModule,
  ],
  template: ` <h2 mat-dialog-title>{{ data.title }}</h2>
    <mat-dialog-content
      ><p>{{ data.message }}</p>
      @if (data.reason) {
        <mat-form-field appearance="outline" class="full-width"
          ><mat-label>Reason</mat-label
          ><textarea matInput [formControl]="reason" rows="4" maxlength="500"></textarea
          ><mat-hint>{{ reason.value.length }} / 500 characters</mat-hint
          ><mat-error>A reason is required.</mat-error></mat-form-field
        >
      }
    </mat-dialog-content>
    <mat-dialog-actions align="end"
      ><button mat-button mat-dialog-close>Cancel</button
      ><button mat-flat-button (click)="confirm()">{{ data.confirm }}</button></mat-dialog-actions
    >`,
})
export class ActionDialog {
  readonly data = inject<ActionDialogData>(MAT_DIALOG_DATA);
  private readonly ref = inject(MatDialogRef<ActionDialog>);
  readonly reason = new FormControl('', {
    nonNullable: true,
    validators: [
      Validators.maxLength(500),
      (control) => (control.value.trim() ? null : { required: true }),
    ],
  });
  confirm() {
    this.reason.markAsTouched();
    if (this.data.reason && this.reason.invalid) return;
    this.ref.close(this.data.reason ? this.reason.value.trim() : true);
  }
}
