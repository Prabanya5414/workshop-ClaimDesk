import { expect, test, Page } from '@playwright/test';

const password = 'BrowserTest#2026';
async function signIn(page: Page, email: string) {
  await page.goto('/login');
  await page.getByLabel('Email address').fill(email);
  await page.getByLabel('Password', { exact: true }).fill(password);
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  await expect(page).toHaveURL(/\/claims$/);
}
async function signOut(page: Page) {
  await page.getByRole('button', { name: 'Sign out' }).click();
  await expect(page).toHaveURL(/\/login/);
}
async function confirm(page: Page, name: string) {
  await page.getByRole('dialog').getByRole('button', { name, exact: true }).click();
}

test('a claim moves from draft through both approvals to paid with live notifications', async ({
  page,
}, testInfo) => {
  const email = `employee-${Date.now()}@e2e.example.com`;
  await page.goto('/register');
  await page.screenshot({ path: testInfo.outputPath('registration.png'), fullPage: true });
  await page.getByLabel('Full name').fill('Workshop Employee');
  await page.getByLabel('Email address').fill(email);
  await page.getByLabel('Password', { exact: true }).fill(password);
  await page.getByRole('button', { name: 'Create account', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'My claims', exact: true })).toBeVisible();
  await expect(page.getByRole('link', { name: 'Budgets', exact: true })).toHaveCount(0);
  await page.screenshot({ path: testInfo.outputPath('employee-dashboard.png'), fullPage: true });
  await page.getByRole('link', { name: 'New claim', exact: true }).last().click();
  await page.getByLabel('Amount (₹)', { exact: true }).fill('15000');
  await page.getByLabel('Description', { exact: true }).fill('Flight for workshop');
  await page.getByRole('button', { name: 'Add expense', exact: true }).click();
  await page.getByLabel('Category', { exact: true }).nth(1).click();
  await page.getByRole('option', { name: 'Accommodation', exact: true }).click();
  await page.getByLabel('Amount (₹)', { exact: true }).nth(1).fill('10000');
  await page.getByLabel('Description', { exact: true }).nth(1).fill('Workshop hotel');
  await page.getByRole('button', { name: 'Add expense', exact: true }).click();
  await page.getByLabel('Category', { exact: true }).nth(2).click();
  await page.getByRole('option', { name: 'Food', exact: true }).click();
  await page.getByLabel('Amount (₹)', { exact: true }).nth(2).fill('1');
  await page.getByLabel('Description', { exact: true }).nth(2).fill('Workshop meal');
  await expect(page.getByTestId('live-total')).toContainText('25,001.00');
  await page.getByRole('button', { name: 'Save draft', exact: true }).click();
  await expect(page).toHaveURL(/\/claims\/\d+$/);
  const claimPath = new URL(page.url()).pathname;
  await page.getByLabel('Receipt file', { exact: true }).setInputFiles({
    name: 'receipt.txt',
    mimeType: 'text/plain',
    buffer: Buffer.from(`receipt-${email}`),
  });
  await page.getByRole('button', { name: 'Upload receipt', exact: true }).click();
  await expect(
    page.getByRole('status').filter({ hasText: 'receipt.txt uploaded successfully.' }),
  ).toBeVisible();
  await page.getByRole('button', { name: 'Submit claim', exact: true }).click();
  await confirm(page, 'Submit claim');
  await expect(page.locator('app-status')).toContainText('Manager review');
  await signOut(page);
  await signIn(page, 'manager@e2e.example.com');
  await page.getByRole('link', { name: 'Approval queue', exact: true }).click();
  await expect(page.getByText('Flight for workshop', { exact: false })).toBeVisible();
  await page.goto(claimPath);
  await page.getByRole('button', { name: 'Approve claim', exact: true }).click();
  await confirm(page, 'Approve claim');
  await expect(page.locator('app-status')).toContainText('Finance review');
  await signOut(page);
  await signIn(page, 'finance@e2e.example.com');
  await page.getByRole('link', { name: 'Budgets', exact: true }).click();
  await page.getByRole('button', { name: 'Edit General budget', exact: true }).click();
  await page.getByLabel('Monthly limit (₹)', { exact: true }).fill('1000000.00');
  await page.getByRole('button', { name: 'Save budget', exact: true }).click();
  await expect(page.getByRole('status').filter({ hasText: 'Monthly budget saved' })).toBeVisible();
  await page.goto(claimPath);
  await page.getByRole('button', { name: 'Approve claim', exact: true }).click();
  await confirm(page, 'Approve claim');
  await expect(page.locator('app-status')).toContainText('Ready for payment');
  // Keep the employee's stream open in another tab while Finance records payment.
  const employeePage = await page.context().newPage();
  await signIn(employeePage, email);
  await employeePage.getByRole('button', { name: 'Notifications', exact: true }).click();
  await expect(employeePage.getByText('Live updates connected', { exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Record payment', exact: true }).click();
  await confirm(page, 'Record payment');
  await expect(page.locator('app-status')).toContainText('Paid');
  await expect(employeePage.getByText(/has been paid successfully/)).toBeVisible();
  await employeePage.getByText(/has been paid successfully/).click();
  await expect(employeePage.locator('app-status')).toContainText('Paid');
  await employeePage.close();
});

test('mobile navigation, protected routes and invalid credentials', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/budgets');
  await expect(page).toHaveURL(/\/login/);
  await page.getByLabel('Email address').fill('missing@example.com');
  await page.getByLabel('Password', { exact: true }).fill('Incorrect#2026');
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  await expect(page.getByRole('alert')).toContainText('Invalid email or password');
  await signIn(page, 'manager@e2e.example.com');
  await page.getByRole('button', { name: 'Open navigation' }).click();
  await expect(page.getByRole('link', { name: 'Approval queue', exact: true })).toBeVisible();
  await page.getByRole('link', { name: 'Approval queue', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Approval queue', exact: true })).toBeVisible();
  await page.goto('/budgets');
  await expect(page).toHaveURL(/\/claims$/);
  await expect(page.getByRole('heading', { name: 'All claims', exact: true })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});

test('returned claims can be corrected and final rejection prevents further editing', async ({
  page,
  request,
}) => {
  const email = `corrections-${Date.now()}@e2e.example.com`;
  const registered = await request.post('/api/auth/register', {
    data: { name: 'Correction Employee', email, password },
  });
  expect(registered.status()).toBe(201);
  const token = (
    await (await request.post('/api/auth/login', { data: { email, password } })).json()
  ).access_token;
  const headers = { Authorization: `Bearer ${token}` };
  const created = await request.post('/api/claims', {
    headers,
    data: { expenses: [{ category: 'Travel', description: 'Taxi fare', amount: '500.00' }] },
  });
  expect(created.status()).toBe(201);
  const id = (await created.json()).claim_id;
  expect((await request.post(`/api/claims/${id}/submit`, { headers })).status()).toBe(200);
  await signIn(page, 'manager@e2e.example.com');
  await page.goto(`/claims/${id}`);
  await page.getByRole('button', { name: 'Request changes', exact: true }).click();
  await confirm(page, 'Return claim');
  await expect(page.getByText('A reason is required.', { exact: true })).toBeVisible();
  await page.getByLabel('Reason', { exact: true }).fill('Include the client name.');
  await confirm(page, 'Return claim');
  await expect(page.locator('app-status')).toContainText('Changes requested');
  await signOut(page);
  await signIn(page, email);
  await page.goto(`/claims/${id}`);
  await expect(page.getByText('Include the client name.', { exact: true })).toBeVisible();
  await page.getByRole('link', { name: 'Edit expenses', exact: true }).click();
  await page.getByLabel('Description', { exact: true }).fill('Taxi fare for client Acme');
  await page.getByRole('button', { name: 'Save changes', exact: true }).click();
  await page.getByRole('button', { name: 'Submit claim', exact: true }).click();
  await confirm(page, 'Submit claim');
  await expect(page.locator('app-status')).toContainText('Manager review');
  await signOut(page);
  await signIn(page, 'manager@e2e.example.com');
  await page.goto(`/claims/${id}`);
  await page.getByRole('button', { name: 'Reject claim', exact: true }).click();
  await page.getByLabel('Reason', { exact: true }).fill('This expense is not reimbursable.');
  await confirm(page, 'Reject claim');
  await expect(page.locator('app-status')).toContainText('Rejected by manager');
  await signOut(page);
  await signIn(page, email);
  await page.goto(`/claims/${id}`);
  await expect(page.getByRole('link', { name: 'Edit expenses', exact: true })).toHaveCount(0);
  await page.goto(`/claims/${id}/edit`);
  await expect(page.getByRole('alert')).toContainText(
    'Only draft or returned claims can be edited.',
  );
});
