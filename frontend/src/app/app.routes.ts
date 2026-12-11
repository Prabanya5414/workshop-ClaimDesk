import { Routes } from '@angular/router';
import { authGuard, roleGuard } from './core/auth.guard';

export const routes: Routes = [
  {
    path: 'login',
    title: 'Sign in · ClaimDesk',
    loadComponent: () => import('./features/auth/auth-page').then((m) => m.AuthPage),
  },
  {
    path: 'register',
    title: 'Create account · ClaimDesk',
    data: { register: true },
    loadComponent: () => import('./features/auth/auth-page').then((m) => m.AuthPage),
  },
  {
    path: '',
    canActivate: [authGuard],
    canActivateChild: [authGuard],
    loadComponent: () => import('./layout/shell').then((m) => m.Shell),
    children: [
      { path: '', pathMatch: 'full', redirectTo: 'claims' },
      {
        path: 'claims',
        title: 'Claims · ClaimDesk',
        loadComponent: () => import('./features/claims/claim-list').then((m) => m.ClaimList),
      },
      {
        path: 'claims/new',
        title: 'New claim · ClaimDesk',
        canActivate: [roleGuard('EMPLOYEE')],
        loadComponent: () => import('./features/claims/claim-form').then((m) => m.ClaimForm),
      },
      {
        path: 'claims/:id/edit',
        title: 'Edit claim · ClaimDesk',
        canActivate: [roleGuard('EMPLOYEE')],
        loadComponent: () => import('./features/claims/claim-form').then((m) => m.ClaimForm),
      },
      {
        path: 'claims/:id',
        title: 'Claim details · ClaimDesk',
        loadComponent: () => import('./features/claims/claim-detail').then((m) => m.ClaimDetail),
      },
      {
        path: 'reviews',
        title: 'Approval queue · ClaimDesk',
        data: { mode: 'reviews' },
        canActivate: [roleGuard('MANAGER', 'FINANCE')],
        loadComponent: () => import('./features/claims/claim-list').then((m) => m.ClaimList),
      },
      {
        path: 'payments',
        title: 'Payments · ClaimDesk',
        data: { mode: 'payments' },
        canActivate: [roleGuard('FINANCE')],
        loadComponent: () => import('./features/claims/claim-list').then((m) => m.ClaimList),
      },
      {
        path: 'budgets',
        title: 'Budgets · ClaimDesk',
        canActivate: [roleGuard('FINANCE')],
        loadComponent: () => import('./features/budgets/budgets-page').then((m) => m.BudgetsPage),
      },
    ],
  },
  { path: '**', redirectTo: 'claims' },
];
