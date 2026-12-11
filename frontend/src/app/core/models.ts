export type Role = 'EMPLOYEE' | 'MANAGER' | 'FINANCE';
export type ClaimStatus =
  | 'DRAFT'
  | 'SUBMITTED'
  | 'MANAGER_APPROVED'
  | 'MANAGER_REJECTED'
  | 'FINANCE_APPROVED'
  | 'FINANCE_REJECTED'
  | 'RETURNED'
  | 'APPROVED'
  | 'PAID';
export interface User {
  user_id: number;
  name: string;
  email: string;
  role: Role;
  department: string;
}
export interface ExpenseInput {
  category: string;
  description: string;
  amount: string;
}
export interface Expense extends ExpenseInput {
  expense_id: number;
}
export interface Claim {
  claim_id: number;
  employee_id: number;
  total_amount: string;
  status: ClaimStatus;
  expenses: Expense[];
  created_at: string;
  review_reason: string | null;
}
export interface Budget {
  budget_id: number;
  department: string;
  period_start: string;
  limit_amount: string;
  reserved_amount: string;
  spent_amount: string;
}
export interface Notification {
  notification_id: number;
  claim_id: number;
  message: string;
  created_at: string;
  is_read: boolean;
  recipient?: string;
}
export interface Registration {
  name: string;
  email: string;
  password: string;
  role: Role;
  department: string;
  invitation_code?: string;
}
export const STATUS_LABELS: Record<ClaimStatus, string> = {
  DRAFT: 'Draft',
  SUBMITTED: 'Manager review',
  MANAGER_APPROVED: 'Finance review',
  MANAGER_REJECTED: 'Rejected by manager',
  FINANCE_REJECTED: 'Rejected by finance',
  FINANCE_APPROVED: 'Finance approved',
  RETURNED: 'Changes requested',
  APPROVED: 'Ready for payment',
  PAID: 'Paid',
};
export const CATEGORIES: Record<string, number> = {
  Travel: 1500000,
  Food: 300000,
  Accommodation: 1000000,
  'Office Supplies': 500000,
};
