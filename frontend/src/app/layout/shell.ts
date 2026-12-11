import { DatePipe, TitleCasePipe } from '@angular/common';
import { Component, inject, signal } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { MatButtonModule } from '@angular/material/button';
import { AuthStore } from '../core/auth.store';
import { NotificationsStore } from '../core/notifications.store';
import { Icon } from '../shared/icon';
@Component({
  selector: 'app-shell',
  imports: [
    RouterLink,
    RouterLinkActive,
    RouterOutlet,
    MatButtonModule,
    Icon,
    TitleCasePipe,
    DatePipe,
  ],
  templateUrl: './shell.html',
})
export class Shell {
  readonly auth = inject(AuthStore);
  readonly notifications = inject(NotificationsStore);
  readonly menuOpen = signal(false);
  readonly notificationsOpen = signal(false);
}
