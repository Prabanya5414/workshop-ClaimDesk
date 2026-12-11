import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Budget, Claim, ExpenseInput, Notification } from './models';

@Injectable({ providedIn: 'root' })
export class Api {
  private readonly http = inject(HttpClient);
  claims(after?: number, statuses: string[] = []) {
    return this.http.get<Claim[]>('/api/claims', {
      params: {
        limit: 100,
        ...(after ? { after_id: after } : {}),
        ...(statuses.length ? { status: statuses } : {}),
      },
      observe: 'response',
    });
  }
  claim(id: number) {
    return this.http.get<Claim>(`/api/claims/${id}`);
  }
  create(expenses: ExpenseInput[]) {
    return this.http.post<Claim>('/api/claims', { expenses });
  }
  update(id: number, expenses: ExpenseInput[]) {
    return this.http.put<Claim>(`/api/claims/${id}`, { expenses });
  }
  delete(id: number) {
    return this.http.delete<void>(`/api/claims/${id}`);
  }
  action(id: number, action: string, reason?: string) {
    return this.http.post<Claim>(`/api/claims/${id}/${action}`, reason ? { reason } : {});
  }
  receipt(id: number, expenseId: number, file: File) {
    const data = new FormData();
    data.append('file', file);
    data.append('expense_id', String(expenseId));
    return this.http.post(`/api/claims/${id}/receipts`, data, {
      observe: 'events',
      reportProgress: true,
    });
  }
  budgets() {
    return this.http.get<Budget[]>('/api/claims/budgets');
  }
  setBudget(department: string, limit: string) {
    return this.http.put<Budget>(`/api/claims/budgets/${encodeURIComponent(department)}`, {
      limit_amount: limit,
    });
  }
  notifications() {
    return this.http.get<Notification[]>('/api/notifications');
  }
  readNotification(id: number) {
    return this.http.patch<Notification>(`/api/notifications/${id}/read`, {});
  }
}

export function errorMessage(error: unknown): string {
  if (error instanceof HttpErrorResponse) {
    if (error.status === 0)
      return 'Unable to reach ClaimDesk. Check your connection and try again.';
    if (error.status >= 500) return 'The server could not complete this request. Please try again.';
    const detail = error.error?.detail;
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail)) return detail.map((item) => item.msg).join(' ');
  }
  return 'Something went wrong. Please try again.';
}
