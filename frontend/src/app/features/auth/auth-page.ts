import { Component, inject, signal } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { MatButtonModule } from '@angular/material/button';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { AuthStore } from '../../core/auth.store';
import { errorMessage } from '../../core/api';
import { Role } from '../../core/models';
import { Icon } from '../../shared/icon';
@Component({
  selector: 'app-auth-page',
  imports: [
    ReactiveFormsModule,
    RouterLink,
    MatButtonModule,
    MatFormFieldModule,
    MatInputModule,
    MatSelectModule,
    Icon,
  ],
  templateUrl: './auth-page.html',
})
export class AuthPage {
  private readonly auth = inject(AuthStore);
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);
  private readonly fb = inject(FormBuilder);
  readonly registering = this.route.snapshot.data['register'] === true;
  readonly expired = this.route.snapshot.queryParamMap.has('expired');
  readonly busy = signal(false);
  readonly error = signal('');
  readonly hidePassword = signal(true);
  readonly form = this.fb.nonNullable.group({
    name: [
      '',
      this.registering
        ? [Validators.required, Validators.minLength(2), Validators.maxLength(50)]
        : [],
    ],
    email: ['', [Validators.required, Validators.email]],
    password: ['', [Validators.required, Validators.minLength(8)]],
    department: ['General', [Validators.required, Validators.maxLength(100)]],
    role: ['EMPLOYEE' as Role],
    invitation_code: [''],
  });
  async submit() {
    if (this.busy()) return;
    this.form.markAllAsTouched();
    const value = this.form.getRawValue();
    if (this.form.invalid) return;
    if (this.registering && value.role !== 'EMPLOYEE' && value.invitation_code.trim().length < 20) {
      this.error.set('Enter the invitation code supplied for your role and department.');
      return;
    }
    this.busy.set(true);
    this.error.set('');
    try {
      if (this.registering)
        await this.auth.register({
          ...value,
          invitation_code: value.role === 'EMPLOYEE' ? undefined : value.invitation_code.trim(),
        });
      await this.auth.login(value.email, value.password);
      await this.router.navigate(['/claims']);
    } catch (error) {
      this.error.set(errorMessage(error));
    } finally {
      this.busy.set(false);
    }
  }
}
