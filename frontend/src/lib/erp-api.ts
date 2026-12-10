/**
 * Typed client for the D Company ERP backend.
 *
 * Imported only by screens that need real backend data. Demo-mode
 * screens go through @/lib/demo-data instead.
 *
 * All methods raise a normalized Error with .code (see /lib/api.ts).
 */
import { api, readAccessToken } from './api';
import type { PaidBillSummary } from './paid-bill-contract';
import { checkoutClientInstance } from './checkout-client-instance';
import {
  buildRemoteAssistanceCommand,
  type RemoteAssistanceCommandRequest,
  type RemoteAssistanceCommandType,
  type RemoteAssistanceModule,
  type SafeRemoteAssistanceCommand,
} from './remote-assistance-policy';

// =============================================================================
// CSV / file export — shared by reports.gstr1Csv / gstr3bCsv / analytics.exportCsv
// =============================================================================
/**
 * GET a CSV endpoint as a Blob and trigger a browser download.
 *
 * The backend always sets Content-Disposition with a filename; we prefer
 * that (it's the source of truth for exactly what was generated) and fall
 * back to `fallbackFilename` if the header isn't readable in this runtime
 * (e.g. a cross-origin mobile-shell deployment where the header isn't
 * exposed via CORS).
 */
async function downloadCsv(
  url: string,
  params: Record<string, string | number>,
  fallbackFilename: string,
): Promise<void> {
  const r = await api.get<Blob>(url, { params, responseType: 'blob' });
  const disposition = r.headers?.['content-disposition'] as string | undefined;
  const match = disposition?.match(/filename="?([^"; ]+)"?/i);
  const filename = match?.[1] ?? fallbackFilename;
  const blobUrl = URL.createObjectURL(r.data);
  const a = document.createElement('a');
  a.href = blobUrl;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(blobUrl);
}

export interface MeResponse {
  user_id: string;
  email: string;
  name: string;
  roles: string[];
  protected_access: boolean;
  audit_access: boolean;
  /** Dedicated server-authoritative grant for Android release controls. */
  release_control_access: boolean;
  company_id: string;
  branch_id: string | null;
  accessible_modules: string[];
  /** Exact post-override permissions returned by current backends. */
  effective_permissions?: string[];
}

export interface TokenPair {
  access_token: string;
  refresh_token: string;
  expires_in: number;
}

export interface OtpChallengeDTO {
  challenge_id: string;
  expires_in: number;
  destination: string;
}

export interface AccountActionDTO {
  message: string;
}

export interface MenuItemDTO {
  id: string;
  category_id: string;
  sku: string;
  name: string;
  type: string;
  base_price_minor: number;
  tax_rate: number;
  hsn_code: string | null;
  price_includes_tax: boolean;
  is_available: boolean;
  description?: string | null;
  variants?: MenuVariantDTO[];
  modifier_groups?: MenuModifierGroupDTO[];
}

export interface MenuVariantDTO {
  id: string;
  name: string;
  price_delta_minor: number;
  sort_order: number;
  is_active: boolean;
}

export interface MenuModifierOptionDTO {
  id: string;
  modifier_group_id: string;
  name: string;
  price_delta_minor: number;
  max_quantity: number;
  sort_order: number;
  is_active: boolean;
}

export interface MenuModifierGroupDTO {
  id: string;
  name: string;
  min_select: number;
  max_select: number;
  sort_order: number;
  is_active: boolean;
  options: MenuModifierOptionDTO[];
}

export interface MenuCategoryDTO {
  id: string;
  name: string;
  sort_order: number;
  /** Missing only while a new client is talking to a pre-0070 server. */
  is_gaming_centre_catalog?: boolean;
}

export interface OrderLineDTO {
  id?: string;
  menu_item_id: string;
  variant_id: string | null;
  modifiers: Array<Record<string, unknown>> | null;
  name: string;
  sku: string;
  hsn_or_sac: string;
  qty: number;
  unit_price_minor: number;
  line_total_minor: number;
  taxable_value_minor: number;
  tax_rate: number;
  cgst_minor: number;
  sgst_minor: number;
  igst_minor: number;
  note: string | null;
}

export interface RetainedMistakeReviewDTO {
  order_id: string;
  original_receipt_id: string;
  gaming_session_id: string;
  expected_checkout_version: number;
  review_hash: string;
  total_minor: number;
  item_count: number;
}

export interface RetainedMistakeCorrectionRequest {
  original_receipt_id: string;
  expected_checkout_version: number;
  review_hash: string;
  all_items_mistaken_not_supplied: true;
  reason: string;
}

export interface RetainedMistakeCorrectionDTO {
  correction_id: string;
  order_id: string;
  original_receipt_id: string;
  gaming_session_id: string;
  order_status: 'void';
}

export interface OrderDTO {
  id: string;
  invoice_no: string | null;
  fiscal_year: string | null;
  status: string;
  type: string;
  table_id: string | null;
  source_label: string | null;
  subtotal_minor: number;
  discount_minor: number;
  manual_discount_minor: number;
  points_redeemed_minor: number;
  points_redeemed: number;
  cgst_minor: number;
  sgst_minor: number;
  igst_minor: number;
  cess_minor: number;
  tax_minor: number;
  round_off_minor: number;
  tip_minor: number;
  total_minor: number;
  paid_minor: number;
  due_minor: number;
  free_gaming_minutes_applied: number;
  free_hookah_count_applied: number;
  delivery_via: string | null;
  place_of_supply_state_code: string | null;
  customer_name: string | null;
  customer_phone: string | null;
  customer_gstin: string | null;
  customer_state_code: string | null;
  opened_at: string;
  closed_at: string | null;
  invoice_issued_at: string | null;
  held_at: string | null;
  checkout_version: number;
  lines: OrderLineDTO[];
  gaming_void_provenance?: {
    original_receipt_id: string;
    gaming_session_id: string;
    financial_evidence_locked: boolean;
    mistake_correction_available: boolean;
  } | null;
}

export interface CheckoutClaimDTO {
  claim_id: string;
  order_id: string;
  claim_token: string;
  expires_at: string;
  order_total_minor: number;
  paid_minor: number;
  due_minor: number;
  order_version: number;
  claimant_user_id: string;
  terminal_id: string;
  reused: boolean;
}

export interface PosPaymentDTO {
  id: string;
  order_id: string;
  shift_id: string;
  method: PosPaymentMethodDTO;
  /** Total actually collected/banked, including tip. */
  amount_minor: number;
  /** Bill settlement amount before the separately recorded tip. */
  bill_amount_minor: number;
  tip_minor: number;
  tendered_minor: number | null;
  change_minor: number | null;
  ref_external: string | null;
  paid_at: string;
  order_status: string;
  invoice_no: string | null;
  fiscal_year: string | null;
  invoice_issued_at: string | null;
}

export interface PosPaymentBundleRequest {
  payments: Array<{
    method: PosPaymentMethodDTO;
    amount_minor: number;
    tendered_minor?: number;
    ref_external?: string;
  }>;
  expected_order_total_minor?: number;
  expected_due_minor?: number;
}

export interface PosPaymentBundleDTO {
  order_id: string;
  shift_id: string;
  payments: Array<{
    id: string;
    method: PosPaymentMethodDTO;
    amount_minor: number;
    tendered_minor: number | null;
    change_minor: number | null;
    ref_external: string | null;
    paid_at: string;
  }>;
  total_amount_minor: number;
  payment_breakdown_minor: Record<string, number>;
  order_status: string;
  invoice_no: string | null;
  fiscal_year: string | null;
  invoice_issued_at: string | null;
}

export interface ReceiptBusinessDTO {
  brand_name: string;
  supplier_name: string;
  branch_name: string;
  address: string | null;
  gstin: string | null;
  gst_registration_type: string;
  is_composition: boolean;
  fssai_license_no: string | null;
  trade_license_no: string | null;
  state_code: string | null;
  timezone: string;
  upi_vpa: string | null;
}

export interface CreateOrderRequest {
  type: 'dine_in' | 'takeaway' | 'delivery' | 'session';
  shift_id: string;
  table_id?: string;
  lines: Array<{
    menu_item_id: string;
    qty: number;
    note?: string;
  }>;
  delivery_via?: 'inhouse' | 'zomato' | 'swiggy' | 'ubereats' | 'other_aggregator';
  customer_name?: string;
  customer_phone?: string;
  customer_gstin?: string;
  customer_address?: string;
  customer_state_code?: string;
  place_of_supply_state_code?: string;
}

const CUSTOMER_DIRECTORY_REVISION_HEADER = 'x-customer-directory-revision';
const CUSTOMER_DIRECTORY_COMPANY_HEADER = 'x-customer-directory-company-id';
const customerDirectoryRevisions = new Map<string, number>();

function authenticatedCompanyId(): string | null {
  const token = readAccessToken();
  const payload = token?.split('.')[1];
  if (!payload) return null;
  try {
    const padded = payload.replace(/-/g, '+').replace(/_/g, '/')
      .padEnd(Math.ceil(payload.length / 4) * 4, '=');
    const decoded = JSON.parse(atob(padded)) as { company_id?: unknown };
    return typeof decoded.company_id === 'string' ? decoded.company_id : null;
  } catch {
    return null;
  }
}

function captureCustomerDirectoryRevision(headers: Record<string, unknown> | undefined): void {
  const authenticatedCompany = authenticatedCompanyId();
  const headerCompany = headers?.[CUSTOMER_DIRECTORY_COMPANY_HEADER];
  const rawRevision = headers?.[CUSTOMER_DIRECTORY_REVISION_HEADER];
  if (typeof headerCompany !== 'string' || headerCompany !== authenticatedCompany) return;
  if (typeof rawRevision !== 'string' || !/^(0|[1-9][0-9]*)$/.test(rawRevision)) return;
  const revision = Number(rawRevision);
  if (!Number.isSafeInteger(revision) || revision < 0) return;
  customerDirectoryRevisions.set(headerCompany, revision);
}

export interface CustomerDirectoryEvidence {
  customer_directory_revision?: number;
  customer_directory_company_id?: string;
}

export function captureCustomerDirectoryEvidence(): CustomerDirectoryEvidence {
  const companyId = authenticatedCompanyId();
  if (!companyId) return {};
  const revision = customerDirectoryRevisions.get(companyId);
  return revision === undefined ? {} : {
    customer_directory_revision: revision,
    customer_directory_company_id: companyId,
  };
}

function customerDirectoryEvidenceForAction(actionId: string): CustomerDirectoryEvidence {
  const companyId = authenticatedCompanyId();
  if (!companyId) return {};
  const key = `customer-directory-action:${companyId}:${actionId}`;
  try {
    const stored = localStorage.getItem(key);
    if (stored !== null) {
      const parsed = JSON.parse(stored) as unknown;
      if (typeof parsed !== 'object' || parsed === null || Array.isArray(parsed)) {
        throw new Error('Saved customer directory action evidence is invalid.');
      }
      const evidence = parsed as CustomerDirectoryEvidence;
      const keys = Object.keys(evidence);
      if (keys.length === 0) return {};
      if (
        keys.some((key) => !['customer_directory_revision', 'customer_directory_company_id'].includes(key))
        || evidence.customer_directory_company_id !== companyId
        || !Number.isSafeInteger(evidence.customer_directory_revision)
        || (evidence.customer_directory_revision ?? -1) < 0
      ) throw new Error('Saved customer directory action evidence is invalid.');
      return evidence;
    }
    const captured = captureCustomerDirectoryEvidence();
    localStorage.setItem(key, JSON.stringify(captured));
    return captured;
  } catch (cause) {
    throw new Error('Customer directory action evidence could not be stored safely.', { cause });
  }
}

function clearCustomerDirectoryActionEvidence(actionId: string): void {
  const companyId = authenticatedCompanyId();
  if (!companyId) return;
  try { localStorage.removeItem(`customer-directory-action:${companyId}:${actionId}`); } catch { /* no-op */ }
}

// ----- Auth -----
export const auth = {
  login: (email: string, password: string) =>
    api.post<TokenPair>('/auth/login', { email, password }).then((r) => r.data),
  me: () => api.get<MeResponse>('/auth/me').then((r) => r.data),
  requestRegistration: (body: {
    email: string;
    name: string;
    phone?: string;
    password: string;
  }) => api.post<OtpChallengeDTO>('/auth/register/request', body).then((r) => r.data),
  confirmRegistration: (challenge_id: string, code: string) =>
    api.post<AccountActionDTO>('/auth/register/confirm', { challenge_id, code })
      .then((r) => r.data),
  requestPasswordReset: (email: string) =>
    api.post<OtpChallengeDTO>('/auth/password-reset/request', { email }).then((r) => r.data),
  confirmPasswordReset: (challenge_id: string, code: string, new_password: string) =>
    api.post<AccountActionDTO>('/auth/password-reset/confirm', {
      challenge_id,
      code,
      new_password,
    }).then((r) => r.data),
};

// ----- Menu -----
export const menu = {
  categories: () =>
    api.get<MenuCategoryDTO[]>('/menu/categories').then((r) => r.data),
  items: (category_id?: string) =>
    api
      .get<MenuItemDTO[]>('/menu/items', { params: category_id ? { category_id } : {} })
      .then((r) => r.data),
};

// ----- POS -----
export const pos = {
  receiptBusiness: () =>
    api.get<ReceiptBusinessDTO>('/pos/receipt-business').then((r) => r.data),
  createOrder: (
    req: CreateOrderRequest,
    idempotencyKey: string,
    capturedEvidence?: CustomerDirectoryEvidence | null,
  ) => {
    const actionId = `pos-order:${idempotencyKey}`;
    const evidence = req.customer_phone
      ? capturedEvidence === undefined
        ? customerDirectoryEvidenceForAction(actionId)
        : capturedEvidence ?? {}
      : {};
    return api
      .post<OrderDTO>('/pos/orders', {
        ...req,
        ...(req.customer_phone ? evidence : {}),
      }, {
        headers: { 'Idempotency-Key': idempotencyKey },
      })
      .then((r) => {
        if (capturedEvidence === undefined) clearCustomerDirectoryActionEvidence(actionId);
        return r.data;
      });
  },
  getOrder: (orderId: string) =>
    api.get<OrderDTO>(`/pos/orders/${orderId}`).then((r) => r.data),
  addLines: (
    orderId: string,
    lines: Array<{ menu_item_id: string; qty: number; note?: string }>,
    idempotencyKey: string,
  ) =>
    api
      .post<OrderDTO>(`/pos/orders/${orderId}/lines`, { lines }, {
        headers: { 'Idempotency-Key': idempotencyKey },
      })
      .then((r) => r.data),
  attachCustomer: (
    orderId: string,
    body: { customer_name?: string; customer_phone?: string },
    idempotencyKey: string,
    expectedCheckoutVersion: number,
    capturedEvidence?: CustomerDirectoryEvidence | null,
  ) => {
    const actionId = `pos-customer:${orderId}:${idempotencyKey}`;
    const evidence = body.customer_phone
      ? capturedEvidence === undefined
        ? customerDirectoryEvidenceForAction(actionId)
        : capturedEvidence ?? {}
      : {};
    return api
      .patch<OrderDTO>(`/pos/orders/${orderId}/customer`, {
        ...body,
        ...(body.customer_phone ? evidence : {}),
        expected_checkout_version: expectedCheckoutVersion,
      }, {
        headers: { 'Idempotency-Key': idempotencyKey },
      })
      .then((r) => {
        if (capturedEvidence === undefined) clearCustomerDirectoryActionEvidence(actionId);
        return r.data;
      });
  },
  sendToPos: (orderId: string) =>
    api.patch<OrderDTO>(`/pos/orders/${orderId}/send-to-pos`).then((r) => r.data),
  applyDiscount: (
    orderId: string,
    manual_discount_minor: number,
    idempotencyKey: string,
    expectedCheckoutVersion: number,
  ) =>
    api
      .patch<OrderDTO>(`/pos/orders/${orderId}/discount`, {
        manual_discount_minor,
        expected_checkout_version: expectedCheckoutVersion,
      }, {
        headers: { 'Idempotency-Key': idempotencyKey },
      })
      .then((r) => r.data),
  redeemPoints: (
    orderId: string,
    points: number,
    idempotencyKey: string,
    expectedCheckoutVersion: number,
    expectedProgramRevision?: number,
  ) =>
    api
      .patch<OrderDTO>(`/pos/orders/${orderId}/points`, {
        points,
        expected_checkout_version: expectedCheckoutVersion,
        ...(expectedProgramRevision !== undefined
          ? { expected_program_revision: expectedProgramRevision }
          : {}),
      }, {
        headers: { 'Idempotency-Key': idempotencyKey },
      })
      .then((r) => r.data),
  redeemReward: (
    orderId: string,
    reward_key: string,
    idempotencyKey: string,
    expectedCheckoutVersion: number,
    expectedProgramRevision?: number,
  ) =>
    api
      .patch<OrderDTO>(`/pos/orders/${orderId}/reward`, {
        reward_key,
        expected_checkout_version: expectedCheckoutVersion,
        ...(expectedProgramRevision !== undefined
          ? { expected_program_revision: expectedProgramRevision }
          : {}),
      }, {
        headers: { 'Idempotency-Key': idempotencyKey },
      })
      .then((r) => r.data),
  reviewRetainedMistake: (orderId: string, claimToken: string) =>
    api.get<RetainedMistakeReviewDTO>(`/pos/orders/${orderId}/retained-mistake-review`, {
      headers: { 'X-Checkout-Claim': claimToken },
    }).then((r) => r.data),
  correctRetainedMistake: (
    orderId: string, body: RetainedMistakeCorrectionRequest, claimToken: string, key: string,
  ) => api.post<RetainedMistakeCorrectionDTO>(`/pos/orders/${orderId}/retained-mistake-correction`, body, {
    headers: { 'X-Checkout-Claim': claimToken, 'Idempotency-Key': key },
  }).then((r) => r.data),
  voidOrder: (orderId: string, reason: string, checkoutClaimToken?: string) =>
    api.delete(`/pos/orders/${orderId}`, {
      data: { reason },
      headers: checkoutClaimToken ? { 'X-Checkout-Claim': checkoutClaimToken } : undefined,
    }).then(() => undefined),
  claimCheckout: (orderId: string, clientInstance = checkoutClientInstance()) =>
    api.post<CheckoutClaimDTO>(`/pos/orders/${orderId}/checkout-claim`, undefined, {
      headers: { 'X-Checkout-Client-Instance': clientInstance },
    })
      .then((r) => r.data),
  publishCheckout: (
    orderId: string,
    expectedCheckoutVersion: number,
    idempotencyKey: string,
    clientInstance = checkoutClientInstance(),
  ) =>
    api.post<CheckoutClaimDTO>(`/pos/orders/${orderId}/publish-checkout-claim`, {
      expected_checkout_version: expectedCheckoutVersion,
    }, {
      headers: {
        'Idempotency-Key': idempotencyKey,
        'X-Checkout-Client-Instance': clientInstance,
      },
    }).then((r) => r.data),
  releaseCheckout: (orderId: string, claimToken: string) =>
    api.delete(`/pos/orders/${orderId}/checkout-claim`, {
      headers: { 'X-Checkout-Claim': claimToken },
    }).then(() => undefined),
  recordPayment: (
    orderId: string,
    body: {
      method: 'cash' | 'card' | 'upi' | 'qr' | 'wallet';
      amount_minor: number;
      tendered_minor?: number;
      ref_external?: string;
      expected_order_total_minor?: number;
      expected_due_minor?: number;
      tip_minor?: number;
    },
    idempotencyKey: string,
    checkoutClaimToken?: string,
  ) =>
    api
      .post<PosPaymentDTO>(
        `/pos/orders/${orderId}/payments`,
        body,
        {
          headers: {
            'Idempotency-Key': idempotencyKey,
            ...(checkoutClaimToken ? { 'X-Checkout-Claim': checkoutClaimToken } : {}),
          },
        },
      )
      .then((r) => r.data),
  recordPaymentBundle: (
    orderId: string,
    body: PosPaymentBundleRequest,
    idempotencyKey: string,
    checkoutClaimToken?: string,
  ) =>
    api
      .post<PosPaymentBundleDTO>(
        `/pos/orders/${orderId}/payment-bundle`,
        body,
        {
          headers: {
            'Idempotency-Key': idempotencyKey,
            ...(checkoutClaimToken ? { 'X-Checkout-Claim': checkoutClaimToken } : {}),
          },
        },
      )
      .then((r) => r.data),
  finalizeZero: (orderId: string, idempotencyKey: string, checkoutClaimToken?: string) =>
    api
      .post<{
        order_id: string;
        amount_minor: 0;
        order_status: string;
        invoice_no: string | null;
        fiscal_year: string | null;
        invoice_issued_at: string | null;
      }>(
        `/pos/orders/${orderId}/finalize-zero`,
        undefined,
        {
          headers: {
            'Idempotency-Key': idempotencyKey,
            ...(checkoutClaimToken ? { 'X-Checkout-Claim': checkoutClaimToken } : {}),
          },
        },
      )
      .then((r) => r.data),
};

// =============================================================================
// STAFF — users + roles
// =============================================================================
export interface UserDTO {
  id: string;
  email: string;
  name: string;
  phone: string | null;
  status: 'active' | 'suspended';
  roles: string[];
  /** Exact internal role assignment, returned only to the protected audit owner. */
  managed_roles?: string[] | null;
  manual_discount_allowed?: boolean;
  last_login_at: string | null;
}

export interface RoleDTO {
  code: string;
  name: string;
  description: string | null;
}

export const staff = {
  listUsers: () => api.get<UserDTO[]>('/staff/users').then((r) => r.data),
  getUser: (id: string) => api.get<UserDTO>(`/staff/users/${id}`).then((r) => r.data),
  updateUser: (id: string, body: {
    name?: string; phone?: string | null; status?: 'active' | 'suspended'; role_code?: string;
    manual_discount_allowed?: boolean;
  }) => api.patch<UserDTO>(`/staff/users/${id}`, body).then((r) => r.data),
  deleteUser: (id: string) => api.delete(`/staff/users/${id}`),
  listRoles: () => api.get<RoleDTO[]>('/staff/roles').then((r) => r.data),
};

// =============================================================================
// ATTENDANCE — clock in / out + who's on shift
// =============================================================================
export interface OnShiftDTO {
  id: string;
  user_id: string;
  user_name: string | null;
  user_email: string | null;
  branch_id: string;
  branch_name: string | null;
  clock_in_at: string;
  notes: string | null;
}

export const attendance = {
  clockIn: (branch_id: string, notes?: string) =>
    api.post<{ id: string }>('/staff/attendance/clock-in', { branch_id, notes })
      .then((r) => r.data),
  clockOut: () =>
    api.post<{ id: string; clock_out_at: string }>('/staff/attendance/clock-out')
      .then((r) => r.data),
  onShift: () =>
    api.get<OnShiftDTO[]>('/staff/attendance/on-shift').then((r) => r.data),
};

// =============================================================================
// MENU — categories + items (CRUD)
// =============================================================================
export const menuAdmin = {
  createCategory: (body: {
    name: string;
    sort_order?: number;
    is_gaming_centre_catalog?: boolean;
  }) =>
    api.post<MenuCategoryDTO>('/menu/categories', body).then((r) => r.data),
  updateCategory: (id: string, body: {
    name?: string;
    sort_order?: number;
    is_gaming_centre_catalog?: boolean;
  }) =>
    api.patch<MenuCategoryDTO>(`/menu/categories/${id}`, body).then((r) => r.data),
  deleteCategory: (id: string) => api.delete(`/menu/categories/${id}`),
  createItem: (body: {
    category_id: string; sku: string; name: string;
    type: 'food' | 'drink' | 'dessert' | 'gaming' | 'event' | 'hookah' | 'streaming';
    base_price_minor: number; tax_rate: number; hsn_code?: string;
    price_includes_tax?: boolean; description?: string;
  }) => api.post<MenuItemDTO>('/menu/items', body).then((r) => r.data),
  updateItem: (id: string, body: Partial<{
    category_id: string; name: string; base_price_minor: number;
    tax_rate: number; hsn_code: string; price_includes_tax: boolean;
    description: string; is_available: boolean;
  }>) => api.patch<MenuItemDTO>(`/menu/items/${id}`, body).then((r) => r.data),
  deleteItem: (id: string) => api.delete(`/menu/items/${id}`),
};

// =============================================================================
// INVENTORY — ingredients + suppliers + GRN + adjustments
// =============================================================================
export interface IngredientDTO {
  id: string;
  sku: string;
  name: string;
  base_unit: 'ml' | 'g' | 'unit';
  current_qty: number;
  reorder_threshold: number;
  reorder_qty: number;
  avg_cost_minor: number;
}

export interface SupplierDTO {
  id: string;
  name: string;
  contact: string | null;
  gstin: string | null;
  payment_terms: string | null;
}

export interface BatchDTO {
  id: string;
  ingredient_id: string;
  received_at: string;
  expires_at: string | null;
  qty_on_hand: number;
  cost_per_unit_minor: number;
  lot_code: string | null;
}

export const inventory = {
  listBranches: () =>
    api.get<BranchReferenceDTO[]>('/inventory/branches').then((r) => r.data),
  listIngredients: () => api.get<IngredientDTO[]>('/inventory/ingredients').then((r) => r.data),
  createIngredient: (body: {
    sku: string; name: string; base_unit: 'ml' | 'g' | 'unit';
    reorder_threshold?: number; reorder_qty?: number;
  }) => api.post<IngredientDTO>('/inventory/ingredients', body).then((r) => r.data),
  updateIngredient: (id: string, body: Partial<{
    name: string; base_unit: 'ml' | 'g' | 'unit';
    reorder_threshold: number; reorder_qty: number;
  }>) => api.patch<IngredientDTO>(`/inventory/ingredients/${id}`, body).then((r) => r.data),
  deleteIngredient: (id: string) => api.delete(`/inventory/ingredients/${id}`),

  listSuppliers: () => api.get<SupplierDTO[]>('/inventory/suppliers').then((r) => r.data),
  createSupplier: (body: {
    name: string; contact?: string; gstin?: string; payment_terms?: string;
  }) => api.post<SupplierDTO>('/inventory/suppliers', body).then((r) => r.data),
  updateSupplier: (id: string, body: Partial<{
    name: string; contact: string; gstin: string; payment_terms: string;
  }>) => api.patch<SupplierDTO>(`/inventory/suppliers/${id}`, body).then((r) => r.data),
  deleteSupplier: (id: string) => api.delete(`/inventory/suppliers/${id}`),

  // Idempotency-Key is required server-side for both of these — a GRN or
  // adjustment creates/mutates rows with no natural unique key to catch a
  // duplicate resubmit, unlike most other creates in this app, so the
  // backend refuses the write outright without one (see inventory/router.py
  // _require_idempotency). Every caller must generate one per submission.
  postGRN: (body: {
    branch_id: string; supplier_id?: string;
    supplier_invoice_no?: string;
    supplier_invoice_amount_minor?: number;
    received_at?: string;
    notes?: string;
    lines: Array<{
      ingredient_id: string; qty: number; unit_cost_minor: number;
      expires_at?: string; lot_code?: string;
    }>;
  }, idempotencyKey: string) => api.post<{ ok: boolean; batches_created: number; batch_ids: string[] }>(
    '/inventory/grn', body, { headers: { 'Idempotency-Key': idempotencyKey } },
  ).then((r) => r.data),

  postAdjustment: (body: {
    ingredient_id: string; branch_id: string; qty_delta: number;
    type: 'waste' | 'damage' | 'transfer' | 'adjustment';
    note?: string;
  }, idempotencyKey: string) => api.post<{ id: string; remaining: number }>(
    '/inventory/adjustments', body, { headers: { 'Idempotency-Key': idempotencyKey } },
  ).then((r) => r.data),

  listBatches: (ingredient_id?: string) =>
    api.get<BatchDTO[]>('/inventory/batches', { params: ingredient_id ? { ingredient_id } : {} }).then((r) => r.data),
};

// =============================================================================
// RECIPES / BOM — what a menu item consumes at checkout (drives inventory
// deduction via app/services/inventory/deduction.py on the backend)
// =============================================================================
export interface RecipeLineDTO {
  id: string;
  ingredient_id: string;
  qty: number;
  wastage_pct: number; // fraction, e.g. 0.05 = 5% — not a percent
}

export interface RecipeDTO {
  id: string;
  menu_item_id: string;
  name: string;
  yield_qty: number;
  version: number;
  is_active: boolean;
  cost_minor: number;
  lines: RecipeLineDTO[];
}

export const recipes = {
  listByMenuItem: (menu_item_id: string) =>
    api.get<RecipeDTO[]>('/inventory/recipes', { params: { menu_item_id } }).then((r) => r.data),
  create: (body: {
    menu_item_id: string; name: string; yield_qty?: number;
    lines?: Array<{ ingredient_id: string; qty: number; wastage_pct?: number }>;
  }) => api.post<RecipeDTO>('/inventory/recipes', body).then((r) => r.data),
  update: (id: string, body: Partial<{ name: string; yield_qty: number }>) =>
    api.patch<RecipeDTO>(`/inventory/recipes/${id}`, body).then((r) => r.data),
  delete: (id: string) => api.delete(`/inventory/recipes/${id}`),

  addLine: (recipeId: string, body: { ingredient_id: string; qty: number; wastage_pct?: number }) =>
    api.post<RecipeLineDTO>(`/inventory/recipes/${recipeId}/lines`, body).then((r) => r.data),
  updateLine: (recipeId: string, lineId: string, body: Partial<{
    ingredient_id: string; qty: number; wastage_pct: number;
  }>) => api.patch<RecipeLineDTO>(`/inventory/recipes/${recipeId}/lines/${lineId}`, body).then((r) => r.data),
  deleteLine: (recipeId: string, lineId: string) =>
    api.delete(`/inventory/recipes/${recipeId}/lines/${lineId}`),
};

// =============================================================================
// FINANCE — expenses + partners + capital + assets
// =============================================================================
export type ExpensePaymentRail = 'cash' | 'card' | 'bank' | 'upi';
export type ExpenseCreatePaymentRail = ExpensePaymentRail;
export type ExpenseReceiptSource = 'camera' | 'gallery' | 'file';
export type ExpenseReceiptStatus = 'pending' | 'verified' | 'not_required' | 'rejected';

export interface ExpenseReceiptDTO {
  id: string;
  expense_id: string;
  original_filename: string;
  content_type: string;
  size_bytes: number;
  /** Compatibility alias accepted during a rolling backend update. */
  byte_size?: number;
  /** Present on Code30.2 responses; optional for rolling-update replay compatibility. */
  sha256?: string | null;
  source: ExpenseReceiptSource;
  status: ExpenseReceiptStatus;
  review_note: string | null;
  created_at: string;
}

export interface ExpenseReceiptReviewDTO {
  id: string;
  expense_id: string;
  status: ExpenseReceiptStatus;
  review_note: string | null;
  reviewed_by: string;
  created_at: string;
}

export interface ExpenseDTO {
  id: string;
  branch_id: string;
  /** Present for a cash paid-out linked to a specific open shift drawer. */
  shift_id?: string | null;
  category_id: string;
  supplier_id: string | null;
  amount_minor: number;
  paid_via: ExpensePaymentRail;
  paid_at: string;
  vendor_name: string | null;
  invoice_no: string | null;
  note: string | null;
  /** Optional only while web and API instances roll through the Code30.2 update. */
  receipt_count?: number;
  receipt_status?: ExpenseReceiptStatus;
  is_voided?: boolean;
  source_shift_status?: string | null;
  is_corrected?: boolean;
  correction?: FinanceSourceCorrectionDTO | null;
}

export interface FinanceSourceCorrectionDTO {
  id: string;
  source_type: 'expense' | 'manual_collection' | 'tip_payout' | 'supplier_payment';
  source_id: string;
  original_shift_id: string;
  settlement_shift_id: string;
  amount_minor: number;
  corrected_by: string;
  reason: string;
  corrected_at: string;
}

export interface PartnerDTO {
  id: string;
  name: string;
  share_pct: number;
  joined_at: string;
  notes: string | null;
  capital_balance_minor: number;
}

export interface CapitalEntryDTO {
  id: string;
  partner_id: string;
  type: 'invest' | 'withdraw';
  amount_minor: number;
  effective_at: string;
  settlement_account: 'cash' | 'bank' | 'upi' | 'historical_funds';
  source_ref: string | null;
  note: string | null;
  created_by: string | null;
  created_by_name: string | null;
  created_at: string;
  voided_at: string | null;
  voided_by: string | null;
  voided_by_name: string | null;
  void_reason: string | null;
  is_voided: boolean;
}

export type ManualCollectionMethod = 'cash' | 'upi' | 'card' | 'bank';
export type ManualCollectionSourceKind = 'manual_daily' | 'legacy_daily';

export interface ManualCollectionDTO {
  id: string;
  company_id: string;
  branch_id: string;
  shift_id?: string | null;
  business_date: string;
  method: ManualCollectionMethod;
  amount_minor: number;
  source_kind: ManualCollectionSourceKind;
  source_ref: string;
  idempotency_key: string;
  note: string | null;
  created_by: string;
  created_by_name: string | null;
  created_at: string;
  voided_at: string | null;
  voided_by: string | null;
  voided_by_name: string | null;
  void_reason: string | null;
  is_voided: boolean;
  source_shift_status?: string | null;
  is_corrected?: boolean;
  correction?: FinanceSourceCorrectionDTO | null;
}

export type TipPayoutMethod = 'cash' | 'upi' | 'card' | 'bank';

export interface TipPayoutDTO {
  id: string;
  company_id: string;
  branch_id: string;
  shift_id?: string | null;
  amount_minor: number;
  method: TipPayoutMethod;
  paid_at: string;
  note: string;
  idempotency_key: string;
  created_by: string;
  created_by_name: string | null;
  created_at: string;
  voided_at: string | null;
  voided_by: string | null;
  voided_by_name: string | null;
  void_reason: string | null;
  is_voided: boolean;
  source_shift_status?: string | null;
  is_corrected?: boolean;
  correction?: FinanceSourceCorrectionDTO | null;
}

export interface PartnerProfitShareDTO {
  partner_id: string;
  name: string;
  share_pct: number;
  capital_balance_minor: number;
  /** Compatibility value. Zero when the server cannot verify allocation costing. */
  profit_share_minor: number;
  authoritative_profit_share_minor?: number | null;
}

export interface AllocationConfidenceDTO {
  status: 'authoritative' | 'costing_incomplete' | 'costing_unavailable';
  inventory_orders_checked: number;
  inventory_lines_checked: number;
  unresolved_order_count: number;
  reason: string | null;
}

export interface PartnerPLReportDTO {
  period_start: string;
  period_end: string;
  net_profit_minor: number;
  /** Optional only during a rolling backend update; absence is not authoritative. */
  allocation_status?: 'authoritative' | 'costing_incomplete' | 'costing_unavailable';
  allocation_unavailable_reason?: string | null;
  costing_confidence?: AllocationConfidenceDTO;
  partners: PartnerProfitShareDTO[];
}

export interface DistributablePartnerShareDTO {
  partner_id: string;
  name: string;
  share_pct: number;
  capital_balance_minor: number;
  lifetime_withdrawn_minor: number;
  /** Compatibility value. Zero when the server cannot verify allocation costing. */
  distributable_share_minor: number;
  authoritative_distributable_share_minor?: number | null;
}

export interface DistributableProfitReportDTO {
  as_of: string;
  lifetime_net_profit_minor: number;
  lifetime_depreciation_minor: number;
  lifetime_withdrawn_minor: number;
  reserve_months: number;
  avg_monthly_cost_minor: number;
  reserve_minor: number;
  liquid_cash_minor: number;
  /** Optional only for rolling updates; never infer spendability from the legacy total. */
  spendable_cash_bank_minor?: number;
  cash_position?: {
    cash_on_hand_minor: number;
    bank_balance_minor: number;
    spendable_cash_bank_minor: number;
    settlement_receivables_minor: number;
  };
  profit_based_capacity_minor: number;
  cash_based_capacity_minor: number;
  /** Compatibility value. Zero when the server cannot verify allocation costing. */
  safe_to_distribute_minor: number;
  authoritative_safe_to_distribute_minor?: number | null;
  /** Optional only during a rolling backend update; absence is not authoritative. */
  allocation_status?: 'authoritative' | 'costing_incomplete' | 'costing_unavailable';
  allocation_unavailable_reason?: string | null;
  costing_confidence?: AllocationConfidenceDTO;
  partners: DistributablePartnerShareDTO[];
}

export interface AssetDTO {
  id: string;
  branch_id: string;
  name: string;
  type: string;
  purchase_minor: number;
  purchase_date: string;
  useful_life_months: number;
  salvage_minor: number;
  depreciation_method: string;
  notes: string | null;
  // Derived, recomputed live as of "now" by the backend — never stored.
  accumulated_depreciation_minor: number;
  book_value_minor: number;
}

export interface BusinessMetricsDTO {
  period_start: string;
  period_end: string;
  aov_minor: number;
  orders_count: number;
  mrr_minor: number;
  arr_minor: number;
  active_members_count: number;
  cac_minor: number | null;
  new_customers_count: number;
  marketing_spend_minor: number;
  ltv_minor: number;
  customers_count: number;
  burn_rate_minor: number;
}

export const finance = {
  listBranches: () =>
    api.get<BranchReferenceDTO[]>('/finance/branches').then((r) => r.data),
  listExpenses: (params?: { from_date?: string; to_date?: string }) =>
    api.get<ExpenseDTO[]>('/finance/expenses', { params }).then((r) => r.data),
  // Idempotency-Key is required server-side — Expense gets a fresh uuid4()
  // PK on every create with no natural key a duplicate could collide
  // against (unlike ingredient SKU or customer phone), so a retried write
  // after a flaky connection needs the header to avoid a silent duplicate.
  createExpense: (body: {
    branch_id: string; category_id: string; supplier_id?: string;
    amount_minor: number; paid_via: ExpenseCreatePaymentRail;
    paid_at: string; vendor_name?: string; invoice_no?: string; note?: string;
    shift_id?: string;
  }, idempotencyKey: string) =>
    api.post<ExpenseDTO>('/finance/expenses', body, {
      headers: { 'Idempotency-Key': idempotencyKey },
    }).then((r) => r.data),
  voidExpense: (id: string, reason: string) =>
    api.post<ExpenseDTO>(`/finance/expenses/${id}/void`, { reason }).then((r) => r.data),
  correctExpense: (
    id: string,
    body: { settlement_shift_id: string; reason: string },
    idempotencyKey: string,
  ) => api.post<FinanceSourceCorrectionDTO>(`/finance/expenses/${id}/corrections`, body, {
    headers: { 'Idempotency-Key': idempotencyKey },
  }).then((r) => r.data),
  listExpenseReceipts: (expenseId: string) =>
    api.get<ExpenseReceiptDTO[]>(`/finance/expenses/${expenseId}/receipts`)
      .then((r) => r.data),
  uploadExpenseReceipt: (
    expenseId: string,
    file: File,
    source: ExpenseReceiptSource,
    idempotencyKey: string,
  ) => {
    const body = new FormData();
    body.append('file', file);
    body.append('source', source);
    return api.post<ExpenseReceiptDTO>(`/finance/expenses/${expenseId}/receipts`, body, {
      headers: { 'Idempotency-Key': idempotencyKey },
    })
      .then((r) => r.data);
  },
  getExpenseReceiptContent: (receiptId: string) =>
    api.get<Blob>(`/finance/expense-receipts/${receiptId}/content`, {
      responseType: 'blob',
    }).then((r) => r.data),
  reviewExpenseReceipts: (
    expenseId: string,
    body: { status: ExpenseReceiptStatus; review_note?: string },
    idempotencyKey: string,
  ) => api.post<ExpenseReceiptReviewDTO>(`/finance/expenses/${expenseId}/receipt-review`, body, {
    headers: { 'Idempotency-Key': idempotencyKey },
  })
    .then((r) => r.data),

  listPartners: () => api.get<PartnerDTO[]>('/finance/partners').then((r) => r.data),
  createPartner: (body: {
    name: string; share_pct: number; joined_at: string; user_id?: string; notes?: string;
  }) => api.post<PartnerDTO>('/finance/partners', body).then((r) => r.data),
  updatePartner: (id: string, body: Partial<{ name: string; share_pct: number; notes: string }>) =>
    api.patch<PartnerDTO>(`/finance/partners/${id}`, body).then((r) => r.data),

  listCapital: (partner_id: string, include_voided = false) =>
    api.get<CapitalEntryDTO[]>(`/finance/partners/${partner_id}/capital`, {
      params: { include_voided },
    }).then((r) => r.data),
  // Idempotency-Key is required server-side now too — source_ref uniqueness
  // remains an independent safeguard against two different drafts citing
  // the same bank reference, but it never protected a plain retry (a
  // network-timeout resubmission with the exact same source_ref would have
  // 409'd instead of replaying cleanly).
  createCapitalEntry: (body: {
    partner_id: string; type: 'invest' | 'withdraw';
    amount_minor: number; effective_at: string;
    settlement_account: 'cash' | 'bank' | 'upi';
    source_ref: string; note?: string;
  }, idempotencyKey: string) =>
    api.post<CapitalEntryDTO>('/finance/capital-entries', body, {
      headers: { 'Idempotency-Key': idempotencyKey },
    }).then((r) => r.data),
  voidCapitalEntry: (id: string, reason: string) =>
    api.post<CapitalEntryDTO>(`/finance/capital-entries/${id}/void`, { reason })
      .then((r) => r.data),

  partnerProfitSplit: (params?: { period_start?: string; period_end?: string }) =>
    api.get<PartnerPLReportDTO>('/finance/pnl/partners', { params }).then((r) => r.data),

  distributableProfit: () =>
    api.get<DistributableProfitReportDTO>('/finance/distributable').then((r) => r.data),

  businessMetrics: (params?: { period_start?: string; period_end?: string }) =>
    api.get<BusinessMetricsDTO>('/finance/metrics', { params }).then((r) => r.data),

  listManualCollections: (params?: {
    from_date?: string;
    to_date?: string;
    branch_id?: string;
    include_voided?: boolean;
    limit?: number;
  }) => api.get<ManualCollectionDTO[]>('/finance/manual-collections', { params }).then((r) => r.data),
  createManualCollection: (body: {
    branch_id: string;
    shift_id?: string;
    business_date: string;
    method: ManualCollectionMethod;
    amount_minor: number;
    source_ref: string;
    note?: string;
  }, idempotencyKey: string) =>
    api.post<ManualCollectionDTO>('/finance/manual-collections', body, {
      headers: { 'Idempotency-Key': idempotencyKey },
    }).then((r) => r.data),
  voidManualCollection: (id: string, reason: string) =>
    api.post<ManualCollectionDTO>(`/finance/manual-collections/${id}/void`, { reason })
      .then((r) => r.data),
  correctManualCollection: (
    id: string,
    body: { settlement_shift_id: string; reason: string },
    idempotencyKey: string,
  ) => api.post<ManualCollectionDTO>(`/finance/manual-collections/${id}/corrections`, body, {
    headers: { 'Idempotency-Key': idempotencyKey },
  }).then((r) => r.data),

  listTipPayouts: (params?: {
    branch_id?: string;
    include_voided?: boolean;
    limit?: number;
  }) => api.get<TipPayoutDTO[]>('/finance/tip-payouts', { params }).then((r) => r.data),
  createTipPayout: (body: {
    branch_id: string;
    shift_id?: string;
    amount_minor: number;
    method: TipPayoutMethod;
    paid_at: string;
    note: string;
  }, idempotencyKey: string) =>
    api.post<TipPayoutDTO>('/finance/tip-payouts', body, {
      headers: { 'Idempotency-Key': idempotencyKey },
    }).then((r) => r.data),
  voidTipPayout: (id: string, reason: string) =>
    api.post<TipPayoutDTO>(`/finance/tip-payouts/${id}/void`, { reason })
      .then((r) => r.data),
  correctTipPayout: (
    id: string,
    body: { settlement_shift_id: string; reason: string },
    idempotencyKey: string,
  ) => api.post<TipPayoutDTO>(`/finance/tip-payouts/${id}/corrections`, body, {
    headers: { 'Idempotency-Key': idempotencyKey },
  }).then((r) => r.data),

  listAssets: () => api.get<AssetDTO[]>('/finance/assets').then((r) => r.data),
  // Idempotency-Key is required server-side — Asset has no unique
  // constraint at all, so a retried create after a flaky connection would
  // otherwise silently duplicate the fixed-asset register.
  createAsset: (body: {
    branch_id: string; name: string; type: string;
    purchase_minor: number; purchase_date: string;
    useful_life_months?: number; salvage_minor?: number; notes?: string;
  }, idempotencyKey: string) =>
    api.post<AssetDTO>('/finance/assets', body, {
      headers: { 'Idempotency-Key': idempotencyKey },
    }).then((r) => r.data),
};

// =============================================================================
// SETTINGS — company, branches, terminals, expense categories
// =============================================================================
export interface CompanyDTO {
  id: string;
  name: string;
  legal_name: string | null;
  currency: string;
  timezone: string;
  country: string | null;
  gstin: string | null;
  pan: string | null;
  gst_registration_type: string;
  is_composition: boolean;
  e_invoicing_enabled: boolean;
  fiscal_year_start_month: number;
  google_sheets_webhook_url: string | null;
  upi_vpa: string | null;
  payment_provider: string | null;
  payment_key_id: string | null;
  payment_secret_set: boolean;
}

export type GoogleSheetsExportMode = 'legacy_transactions' | 'daily_collections';

export interface GoogleSheetsSummaryBlockerStateDTO {
  business_date: string;
  blockers: string[];
}

export interface GoogleSheetsMirrorStatusDTO {
  enabled: boolean;
  connection_verified: boolean;
  webhook_url: string | null;
  configured_at: string | null;
  secret_configured: boolean;
  pending_count: number;
  held_count: number;
  quarantined_count: number;
  delivered_count: number;
  last_delivered_at: string | null;
  last_error: string | null;
  export_mode: GoogleSheetsExportMode;
  summary_branch_id: string | null;
  summary_branch_name: string | null;
  summary_timezone: string | null;
  summary_start_date: string | null;
  summary_last_scanned_at: string | null;
  summary_last_window_blockers: GoogleSheetsSummaryBlockerStateDTO[];
  summary_last_error: string | null;
}

export interface GoogleSheetsMirrorConfigureResultDTO extends GoogleSheetsMirrorStatusDTO {
  signing_secret: string | null;
}

export interface GoogleSheetsMirrorTestResultDTO {
  event_id: string;
  status: string;
  message: string;
}

/** Narrow branch identity returned by operational modules without admin access. */
export interface BranchReferenceDTO {
  id: string;
  name: string;
  code: string | null;
}

export interface BranchDTO extends BranchReferenceDTO {
  address: string | null;
  timezone: string | null;
  opens_at: string | null;
  closes_at: string | null;
  state_code: string | null;
  fssai_license_no: string | null;
  trade_license_no: string | null;
  branch_gstin: string | null;
}

export interface TerminalDTO {
  paid_bill_amendment_protocol?: number | null;
  paid_bill_action_outcome_protocol?: number | null;
  online_start_work_supported?: boolean;
  id: string;
  branch_id: string;
  name: string;
  purpose: 'cafe_pos' | 'gaming' | 'hybrid';
  is_active: boolean;
  device_id: string | null;
  last_seen_at: string | null;
}

export interface ExpenseCategoryDTO {
  id: string;
  name: string;
  code: string | null;
}

// =============================================================================
// NATIVE CLIENT HEALTH & ANDROID RELEASES — explicit release-controller plane
// =============================================================================
export type ClientDistributionChannel = 'direct' | 'play' | 'managed';

export type ClientUpdateState =
  | 'idle'
  | 'update_available'
  | 'downloading'
  | 'verifying'
  | 'verified'
  | 'installer_opened'
  | 'failed';

export type ClientUpdateErrorCode =
  | 'network_error'
  | 'http_error'
  | 'insufficient_storage'
  | 'invalid_metadata'
  | 'size_mismatch'
  | 'checksum_mismatch'
  | 'archive_unreadable'
  | 'package_mismatch'
  | 'version_mismatch'
  | 'signer_mismatch'
  | 'installer_permission_denied'
  | 'installer_unavailable'
  | 'installer_not_completed'
  | 'unknown';

export interface ClientInstallationDTO {
  installation_id: string;
  platform: 'android';
  distribution_channel: ClientDistributionChannel;
  version_name: string;
  version_code: number;
  pending_outbox_count: number;
  last_successful_sync_at: string | null;
  update_state: ClientUpdateState;
  update_error_code: ClientUpdateErrorCode | null;
  last_seen_at: string;
  is_stale: boolean;
  last_user_id: string | null;
  last_user_name: string | null;
  terminal_id: string | null;
  terminal_name: string | null;
}

export interface ClientInstallationListDTO {
  server_time: string;
  stale_after_hours: number;
  total: number;
  items: ClientInstallationDTO[];
}

export type GamingCleanupReconciliationStatus = 'reported' | 'approved' | 'applied' | 'superseded';

export interface GamingCleanupReconciliationDTO {
  id: string;
  installation_id: string;
  branch_id: string;
  terminal_id: string;
  station_id: string;
  local_action_id: string;
  server_session_id: string;
  revision: number;
  is_current: boolean;
  reported_local_state: string;
  local_evidence_revision: number;
  reported_app_version_name: string;
  reported_app_version_code: number;
  local_snapshot_sha256: string;
  start_request_hash: string;
  stop_request_hash: string;
  original_action_user_id: string;
  candidate_sha256: string;
  unresolved_child_count: number;
  cleanup_receipt_audit_id: number;
  review: {
    amount_minor: number | null;
    billable_minutes: number | null;
    started_at: string;
    ended_at: string;
  };
  status: GamingCleanupReconciliationStatus;
  reported_at: string;
  approved_at: string | null;
  approved_by: string | null;
  approval_reason: string | null;
  applied_at: string | null;
  applied_by: string | null;
  superseded_at: string | null;
  device_directive: 'wait_for_owner' | 'cleanup_retire' | 'already_applied' | 'superseded';
}

export interface GamingCleanupReconciliationListDTO {
  items: GamingCleanupReconciliationDTO[];
}

export type AndroidReleaseStatus = 'staged' | 'active' | 'withdrawn';

export interface AndroidReleaseDTO {
  id: string;
  channel: 'direct';
  version_code: number;
  version_name: string;
  update_url: string;
  release_notes: string;
  apk_sha256: string;
  apk_size_bytes: number;
  apk_signing_cert_sha256: string;
  manifest_sha256: string;
  /** Lowercase 40-character Git commit SHA recorded by the release workflow. */
  source_git_sha: string;
  /** Immutable release tag/ref; the backend requires v{version_name}. */
  source_release_ref: string;
  /** Canonical decimal string so 64-bit workflow IDs remain exact in JavaScript. */
  source_workflow_run_id: string;
  source_workflow_run_attempt: number;
  status: AndroidReleaseStatus;
  registered_at: string;
  activated_at: string | null;
  activated_by: string | null;
  withdrawn_at: string | null;
  withdrawn_by: string | null;
  updated_at: string;
  policy_fingerprint?: string;
}

export interface AndroidReleaseListDTO {
  total: number;
  items: AndroidReleaseDTO[];
}

// =============================================================================
// SYSTEM HEALTH — protected, sanitized operational aggregates
// =============================================================================
export type SystemHealthStatus = 'healthy' | 'degraded' | 'action_required';
export type SystemHealthDependencyStatus = 'operational' | 'unavailable';
export type ClientDiagnosticEventType = 'crash' | 'anr' | 'api_failure' | 'sync_stall';
export type ClientDiagnosticSeverity = 'warning' | 'error' | 'critical';
export type ClientDiagnosticComponent =
  | 'app'
  | 'auth'
  | 'gaming'
  | 'pos'
  | 'finance'
  | 'sync'
  | 'network'
  | 'updates'
  | 'storage';

export interface ClientDiagnosticSummaryDTO {
  server_time: string;
  window_hours: number;
  total: number;
  critical_count: number;
  affected_installations: number;
  offline_event_count: number;
  latest_event_at: string | null;
  counts_by_type: Record<ClientDiagnosticEventType, number>;
  counts_by_severity: Record<ClientDiagnosticSeverity, number>;
  counts_by_component: Record<ClientDiagnosticComponent, number>;
}

export interface SystemHealthDTO {
  status: SystemHealthStatus;
  server_time: string;
  retention_days: number;
  dependencies: {
    api: SystemHealthDependencyStatus;
    database: SystemHealthDependencyStatus;
    redis: SystemHealthDependencyStatus;
  };
  /**
   * Backup evidence is deliberately explicit. Code 15 does not infer host
   * backup success from an API process that cannot read the host monitor.
   */
  backups: {
    status: 'operational' | 'unavailable' | 'unknown';
    last_success_at: string | null;
    restore_tested_at: string | null;
    evidence_code: 'host_monitor_not_connected';
  };
  devices: {
    total: number;
    seen_last_24h: number;
    stale: number;
    with_pending_sync: number;
    sync_stalled: number;
    max_pending_outbox_count: number;
    stale_with_last_reported_pending: number;
    stale_max_last_reported_pending: number;
    latest_supported_version_code: number;
    outdated_installations: number;
  };
  diagnostics: ClientDiagnosticSummaryDTO;
  recommendations: string[];
}

// =============================================================================
// BUG REPORTS — staff submissions and the system-admin triage inbox
// =============================================================================
export type BugReportCategory =
  | 'crash'
  | 'incorrect_data'
  | 'payment'
  | 'sync'
  | 'permission'
  | 'performance'
  | 'usability'
  | 'other';

export type BugReportSeverity = 'low' | 'medium' | 'high' | 'critical';

export type BugReportStatus =
  | 'open'
  | 'acknowledged'
  | 'in_progress'
  | 'resolved'
  | 'closed'
  | 'rejected';

export type BugReportConnectivity = 'online' | 'offline' | 'unknown';

/**
 * Deliberately allowlisted device context. The inbox never renders arbitrary
 * diagnostic objects, tokens, request headers, or server traces.
 */
export interface BugReportClientContextDTO {
  platform: string;
  app_version: string | null;
  version_code: number | null;
  device_model: string | null;
  os_version: string | null;
  current_screen: string | null;
  last_action: string | null;
  error_code: string | null;
  branch_id: string | null;
  branch_name: string | null;
  terminal_id: string | null;
  terminal_name: string | null;
  connectivity: BugReportConnectivity;
  occurred_at: string | null;
}

export interface BugReportPublicReplyDTO {
  id: string;
  author_name: string;
  message: string;
  created_at: string;
}

export interface BugReportAttachmentDTO {
  id: string;
  filename: string;
  content_type: 'image/png' | 'image/jpeg' | 'image/webp';
  byte_size: number;
  sha256: string;
  created_at: string;
  expires_at: string;
  available: boolean;
}

export interface BugReportDTO {
  id: string;
  category: BugReportCategory;
  severity: BugReportSeverity;
  title: string;
  description: string;
  reproduction_steps: string | null;
  expected_behavior: string | null;
  actual_behavior: string | null;
  client_context: BugReportClientContextDTO;
  status: BugReportStatus;
  internal_resolution_note: string | null;
  public_replies: BugReportPublicReplyDTO[];
  attachments: BugReportAttachmentDTO[];
  reporter: {
    user_id: string;
    name: string;
    email: string;
  };
  status_changed_at: string | null;
  status_changed_by: string | null;
  created_at: string;
  updated_at: string;
  resolved_at: string | null;
  resolved_by: string | null;
}

export interface BugReportMineDTO {
  id: string;
  category: BugReportCategory;
  severity: BugReportSeverity;
  title: string;
  description: string;
  reproduction_steps: string | null;
  expected_behavior: string | null;
  actual_behavior: string | null;
  client_context: BugReportClientContextDTO;
  status: BugReportStatus;
  public_replies: BugReportPublicReplyDTO[];
  attachments: BugReportAttachmentDTO[];
  status_changed_at: string | null;
  resolved_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface BugReportSummaryDTO {
  counts_by_status: Record<BugReportStatus, number>;
  counts_by_severity: Record<BugReportSeverity, number>;
}

export interface BugReportListResponseDTO {
  items: BugReportDTO[];
  total: number;
  limit: number;
  offset: number;
  summary: BugReportSummaryDTO;
}

export interface BugReportMineListResponseDTO {
  items: BugReportMineDTO[];
  total: number;
  limit: number;
  offset: number;
}

export interface BugReportInboxSummaryDTO {
  active: number;
  unread: number;
  urgent_unread: number;
  critical_active: number;
  last_activity_at: string | null;
}

export interface BugReportListParams {
  q?: string;
  status?: BugReportStatus;
  severity?: BugReportSeverity;
  category?: BugReportCategory;
  platform?: string;
  reporter_user_id?: string;
  branch_id?: string;
  terminal_id?: string;
  created_from?: string;
  created_to?: string;
  limit?: number;
  offset?: number;
}

export interface BugReportCreateDTO {
  category: BugReportCategory;
  severity: BugReportSeverity;
  title: string;
  description: string;
  reproduction_steps?: string | null;
  expected_behavior?: string | null;
  actual_behavior?: string | null;
  client_context: {
    platform: string;
    app_version?: string | null;
    version_code?: number | null;
    device_model?: string | null;
    os_version?: string | null;
    current_screen?: string | null;
    last_action?: string | null;
    error_code?: string | null;
    branch_id?: string | null;
    branch_name?: string | null;
    terminal_id?: string | null;
    terminal_name?: string | null;
    connectivity?: BugReportConnectivity;
    occurred_at?: string | null;
  };
}

export interface BugReportUpdateDTO {
  status?: BugReportStatus;
  internal_resolution_note?: string | null;
}

export const bugReports = {
  submit: (body: BugReportCreateDTO, idempotencyKey: string) =>
    api.post<BugReportMineDTO>('/bug-reports', body, {
      headers: { 'Idempotency-Key': idempotencyKey },
    }).then((r) => r.data),
  mine: (params?: { limit?: number; offset?: number }, signal?: AbortSignal) =>
    api.get<BugReportMineListResponseDTO>('/bug-reports/mine', { params, signal })
      .then((r) => r.data),
  getMine: (id: string, signal?: AbortSignal) =>
    api.get<BugReportMineDTO>(`/bug-reports/mine/${id}`, { signal }).then((r) => r.data),
  list: (params?: BugReportListParams, signal?: AbortSignal) =>
    api.get<BugReportListResponseDTO>('/bug-reports', { params, signal }).then((r) => r.data),
  get: (id: string, signal?: AbortSignal) =>
    api.get<BugReportDTO>(`/bug-reports/${id}`, { signal }).then((r) => r.data),
  update: (id: string, body: BugReportUpdateDTO) =>
    api.patch<BugReportDTO>(`/bug-reports/${id}`, body).then((r) => r.data),
  inboxSummary: (signal?: AbortSignal) =>
    api.get<BugReportInboxSummaryDTO>('/bug-reports/inbox-summary', { signal })
      .then((r) => r.data),
  markRead: (id: string) => api.post<void>(`/bug-reports/${id}/read`).then(() => undefined),
  reply: (id: string, message: string, idempotencyKey: string) =>
    api.post<BugReportPublicReplyDTO>(
      `/bug-reports/${id}/public-replies`,
      { message },
      { headers: { 'Idempotency-Key': idempotencyKey } },
    ).then((r) => r.data),
  attachMine: (id: string, file: File, idempotencyKey: string) => {
    const body = new FormData();
    body.append('file', file);
    return api.post<BugReportAttachmentDTO>(`/bug-reports/mine/${id}/attachments`, body, {
      headers: { 'Idempotency-Key': idempotencyKey },
    }).then((r) => r.data);
  },
  mineAttachment: (reportId: string, attachmentId: string) =>
    api.get<Blob>(`/bug-reports/mine/${reportId}/attachments/${attachmentId}`, {
      responseType: 'blob',
    }).then((r) => r.data),
  inboxAttachment: (reportId: string, attachmentId: string) =>
    api.get<Blob>(`/bug-reports/${reportId}/attachments/${attachmentId}`, {
      responseType: 'blob',
    }).then((r) => r.data),
};

// =============================================================================
// AUDIT — full change history
// =============================================================================
export interface AuditEntryDTO {
  id: number;
  actor_user_id: string | null;
  actor_name: string | null;
  actor_email: string | null;
  action: string;
  entity_type: string;
  entity_id: string;
  before: Record<string, unknown> | null;
  after: Record<string, unknown> | null;
  ip: string | null;
  user_agent: string | null;
  terminal_id: string | null;
  request_id: string | null;
  client_platform: string | null;
  client_version_code: number | null;
  client_action_id: string | null;
  client_reported_at: string | null;
  client_was_offline: boolean | null;
  synced_at: string | null;
  reason: string | null;
  created_at: string;
}
export interface BusinessAuditEntryDTO extends AuditEntryDTO {
  action_code: string | null; action_label: string; category: string; stage: string; outcome: string;
  classification_source: string; catalogue_version: number; actor_kind: string;
  target_user_id: string | null; source_reference: string | null; operation_id: string | null;
  summary: string; business_details: Record<string, unknown> | null;
  actor_label_source: string; match_explanation: string | null;
  linked_bill_reference?: string | null; linked_bill_reference_basis?: string | null;
}
export interface AuditEventsPageDTO {
  activity_cursor?: string | null;
  entries: BusinessAuditEntryDTO[]; next_cursor: string | null; has_more: boolean;
  snapshot_max_id: number; loaded_count: number; matching_count: number; shop_timezone: string;
  date_filter_basis: string; count_basis: string; new_entries_available: boolean;
  snapshot_expires_in: number; scope: string;
}
export interface AuditCatalogueDTO {
  version: number; categories: string[]; outcomes: string[]; views: string[];
  actions: Array<{code: string; label: string; category: string; aliases: string[]; stages: string[]; outcomes: string[]}>;
}
export interface AuditEventFilters {
  view?: 'business' | 'all'; q?: string; code?: string; category?: string; outcome?: string;
  actor_user_id?: string; target_user_id?: string; reference?: string;
  date_from?: string; date_to?: string; entity_type?: string; entity_id?: string;
}
export interface AuditFacetsDTO {
  entity_types: string[];
  actions: string[];
}
export interface AuditUnlockDTO {
  audit_token: string;
  expires_in: number;
}
export interface PricingUnlockDTO {
  pricing_token: string;
  expires_in: number;
}

export const audit = {
  events: (params: AuditEventFilters & {limit?: number; cursor?: string}, token: string) =>
    api.get<AuditEventsPageDTO>('/admin/audit/events', {params, headers: {'X-Audit-Token': token}}).then(r => r.data),
  catalogue: (token: string) => api.get<AuditCatalogueDTO>('/admin/audit/catalogue', {headers: {'X-Audit-Token': token}}).then(r => r.data),
  unlock: (password: string) =>
    api.post<AuditUnlockDTO>('/admin/audit/unlock', { password }).then((r) => r.data),
  list: (params?: {
    limit?: number; entity_type?: string; action?: string;
    actor_user_id?: string; entity_id?: string; q?: string; area?: string;
  }, auditToken?: string) =>
    api
      .get<AuditEntryDTO[]>('/admin/audit', {
        params,
        headers: auditToken ? { 'X-Audit-Token': auditToken } : undefined,
      })
      .then((r) => r.data),
  facets: (auditToken?: string) =>
    api
      .get<AuditFacetsDTO>('/admin/audit/facets', {
        headers: auditToken ? { 'X-Audit-Token': auditToken } : undefined,
      })
      .then((r) => r.data),
};

export interface AccessCellDTO {
  role_code: string;
  module: string;
  default_allowed: boolean;
  override: boolean | null;
  allowed: boolean;
  default_access_level?: 'blocked' | 'partial' | 'full';
  access_level?: 'blocked' | 'partial' | 'full';
  effective_permissions?: string[];
  unavailable_permissions?: string[];
  ceiling_limited_permissions?: string[];
  configurable?: boolean;
}

export interface AccessControlDTO {
  roles: Record<string, string>;
  modules: string[];
  cells: AccessCellDTO[];
}

export const accessControl = {
  get: () => api.get<AccessControlDTO>('/admin/access-control').then((r) => r.data),
  update: (role_code: string, module: string, allowed: boolean | null) =>
    api.patch<AccessCellDTO>('/admin/access-control', { role_code, module, allowed })
      .then((r) => r.data),
};

export const pricingLock = {
  unlock: (password: string) =>
    api.post<PricingUnlockDTO>('/admin/pricing/unlock', { password }).then((r) => r.data),
};

// =============================================================================
// ACCOUNTING — Chart of Accounts, Trial Balance, Balance Sheet, GL
// =============================================================================
export interface AccountDTO {
  id: string; code: string; name: string;
  type: string; normal_side: string; is_active: boolean;
}
export interface TBLineDTO {
  account_code: string; account_name: string; account_type: string;
  debit_minor: number; credit_minor: number; balance_minor: number;
}
export interface TrialBalanceDTO {
  as_of: string; lines: TBLineDTO[];
  total_debit_minor: number; total_credit_minor: number; is_balanced: boolean;
}
export interface BSSectionDTO {
  section: string; lines: Array<{ name: string; amount_minor: number }>; total_minor: number;
}
export interface BalanceSheetDTO {
  as_of: string;
  assets: BSSectionDTO; liabilities: BSSectionDTO; equity: BSSectionDTO;
  is_balanced: boolean;
}
export interface GLEntryDTO {
  occurred_at: string; ref_type: string; ref_id: string | null;
  account_code: string; account_name: string;
  debit_minor: number; credit_minor: number; memo: string | null;
}

export const accounting = {
  chartOfAccounts: () => api.get<AccountDTO[]>('/accounting/chart-of-accounts').then((r) => r.data),
  trialBalance: (as_of?: string) =>
    api.get<TrialBalanceDTO>('/accounting/trial-balance', { params: as_of ? { as_of } : {} }).then((r) => r.data),
  balanceSheet: (as_of?: string) =>
    api.get<BalanceSheetDTO>('/accounting/balance-sheet', { params: as_of ? { as_of } : {} }).then((r) => r.data),
  generalLedger: (params?: { from_date?: string; to_date?: string; limit?: number }) =>
    api.get<GLEntryDTO[]>('/accounting/general-ledger', { params }).then((r) => r.data),
};

// =============================================================================
// INSIGHTS — inventory valuation, recipe margin, top items, growth, losses
// =============================================================================
export interface ValuationLineDTO {
  ingredient_id: string; sku: string; name: string;
  base_unit: string; current_qty: number;
  avg_cost_minor: number; valuation_minor: number;
  reorder_threshold: number; is_low_stock: boolean;
}
export interface InventoryValuationDTO {
  as_of: string; lines: ValuationLineDTO[];
  total_valuation_minor: number; low_stock_count: number;
}
export interface RecipeMarginDTO {
  menu_item_id: string; sku: string; name: string; type: string;
  sale_price_minor: number; cost_minor: number;
  margin_minor: number; margin_pct: number;
}
export interface CostingIssueDTO {
  menu_item_id: string; sku: string; name: string; type: string;
  issue: 'missing_recipe' | 'empty_recipe' | 'missing_ingredient_cost';
  detail: string;
}
export interface CostingCoverageDTO {
  inventory_item_count: number;
  fully_costed_item_count: number;
  incomplete_item_count: number;
  missing_recipe_count: number;
  empty_recipe_count: number;
  missing_ingredient_cost_count: number;
  is_complete: boolean;
  issues: CostingIssueDTO[];
}
export interface TopItemDTO {
  menu_item_id: string; name: string; type: string;
  qty_sold: number; revenue_minor: number;
}
export interface GrowthPeriodDTO {
  label: string; revenue_minor: number;
  refunds_minor: number;
  manual_collections_minor: number;
  memberships_minor: number;
  orders_count: number; avg_ticket_minor: number;
}
export interface GrowthDTO {
  current: GrowthPeriodDTO; previous: GrowthPeriodDTO;
  revenue_delta_pct: number; orders_delta_pct: number;
}
export interface HeatmapCellDTO {
  day_of_week: number; hour: number;
  revenue_minor: number; orders_count: number;
}
export interface LossLineDTO {
  ingredient_id: string; sku: string; name: string;
  qty_lost: number; cost_lost_minor: number; movement_count: number;
}
export interface LossesDTO {
  from_date: string; to_date: string;
  waste_minor: number; damage_minor: number; negative_stock_minor: number;
  total_loss_minor: number; lines: LossLineDTO[];
}

export const insights = {
  inventoryValuation: () =>
    api.get<InventoryValuationDTO>('/insights/inventory/valuation').then((r) => r.data),
  recipeMargin: () =>
    api.get<RecipeMarginDTO[]>('/insights/menu/recipe-margin').then((r) => r.data),
  costingCoverage: () =>
    api.get<CostingCoverageDTO>('/insights/inventory/costing-coverage').then((r) => r.data),
  growth: (period: 'mom' | 'yoy' | 'wow' = 'mom') =>
    api.get<GrowthDTO>('/insights/growth', { params: { period } }).then((r) => r.data),
  topItems: (params?: { from_date?: string; to_date?: string; limit?: number }) =>
    api.get<TopItemDTO[]>('/insights/top-items', { params }).then((r) => r.data),
  heatmap: (params?: { from_date?: string; to_date?: string }) =>
    api.get<HeatmapCellDTO[]>('/insights/heatmap', { params }).then((r) => r.data),
  losses: (params?: { from_date?: string; to_date?: string }) =>
    api.get<LossesDTO>('/insights/losses', { params }).then((r) => r.data),
};

// =============================================================================
// CUSTOMERS — phone-based loyalty
// =============================================================================
export interface CustomerDTO {
  id: string;
  name: string | null;
  phone: string;
  email: string | null;
  birthday: string | null;
  visit_count: number;
  total_spent_minor: number;
  loyalty_points: number;
  lifetime_gaming_points_earned: number;
  gaming_rank: string;
  gaming_rank_floor: number;
  next_gaming_rank: string | null;
  next_gaming_rank_floor: number | null;
  points_to_next_gaming_rank: number | null;
  /** Missing only when reading from a pre-0087 server/cache. */
  loyalty_program_revision?: number;
  /** Exact paise value for one generic point under the producing revision. */
  loyalty_point_value_minor?: number;
  last_visit_at: string | null;
  notes: string | null;
}

export interface PlaytimeProgramDTO {
  status: 'draft';
  rewards_enabled: false;
  messaging_enabled: false;
  threshold_paid_minutes: number;
  reward_minutes: number;
  company_whatsapp_phone: string | null;
  message_template_preview: string;
}

export interface PlaytimeLeaderboardItemDTO {
  rank: number;
  customer_id: string;
  name: string | null;
  masked_phone: string;
  total_played_minutes: number;
  qualifying_paid_minutes: number;
  draft_estimated_reward_minutes: number;
}

export interface PlaytimeLeaderboardDTO {
  items: PlaytimeLeaderboardItemDTO[];
  total: number;
  page: number;
  limit: number;
  program: PlaytimeProgramDTO;
}

export interface CustomerPlaytimeDTO {
  customer_id: string;
  customer_name: string | null;
  total_sessions: number;
  total_played_minutes: number;
  qualifying_paid_minutes: number;
  draft_estimated_reward_minutes: number;
  program: PlaytimeProgramDTO;
  history: Array<{
    session_id: string;
    station_name: string;
    ended_at: string | null;
    played_minutes: number;
    qualifying_paid_minutes: number;
    qualification_status: string;
  }>;
}

// =============================================================================
// MEMBERSHIPS — D Club tiers + subscriptions
// =============================================================================
export interface MembershipTierDTO {
  id: string;
  code: string;
  name: string;
  monthly_price_minor: number;
  annual_price_minor: number | null;
  food_discount_pct: number;
  gaming_discount_pct: number;
  hookah_discount_pct: number;
  point_multiplier: number;
  free_gaming_minutes_per_week: number;
  free_hookah_per_month: number;
  priority_booking: boolean;
  description: string | null;
  sort_order: number;
}

export interface SubscriptionDTO {
  id: string;
  customer_id: string;
  tier_id: string;
  tier_code: string;
  tier_name: string;
  billing_cycle: 'monthly' | 'annual';
  starts_at: string;
  expires_at: string;
  cancelled_at: string | null;
  revoked_at: string | null;
  auto_renew: boolean;
  amount_paid_minor: number;
  payment_id: string | null;
  payment_method: 'cash' | 'card' | 'upi' | 'razorpay' | null;
  payment_shift_id: string | null;
  payment_receipt_no: string | null;
  payment_paid_at: string | null;
  payment_evidence_occurred_at: string | null;
  payment_evidence_time_untrusted: boolean;
  payment_provider_evidence_reconciled: boolean;
  refund_id: string | null;
  refund_status: MembershipRefundStatus | null;
  refund_accepted_at: string | null;
  refunded_at: string | null;
  refund_method: 'cash' | 'card' | 'upi' | 'razorpay' | null;
  refund_receipt_no: string | null;
  refund_external_reference: string | null;
  refund_evidence_occurred_at: string | null;
  refund_evidence_time_untrusted: boolean;
  refund_provider_evidence_reconciled: boolean;
  refund_customer_spend_reconciled: boolean;
  is_active: boolean;
}

export type MembershipPaymentStatus =
  | 'accepted_payment_due'
  | 'cash_collection_in_progress'
  | 'provider_action_in_progress'
  | 'payment_completed_pending_posting'
  | 'settled'
  | 'withdrawn';

export interface MembershipPaymentTaskDTO {
  id: string;
  customer_id: string;
  tier_id: string;
  shift_id: string;
  billing_cycle: string;
  paid_via: 'cash' | 'card' | 'upi' | 'razorpay';
  amount_minor: number;
  customer_name: string | null;
  customer_phone: string;
  tier_code: string;
  tier_name: string;
  status: MembershipPaymentStatus;
  accepted_at: string;
  prepared_by: string;
  prepared_by_name: string | null;
  collection_started_at: string | null;
  value_completed_at: string | null;
  value_completed_by: string | null;
  value_completed_by_name: string | null;
  action_started_by: string | null;
  action_started_by_name: string | null;
  action_kind: 'cash_collection' | 'provider_payment' | null;
  settled_at: string | null;
  settled_by: string | null;
  settled_by_name: string | null;
  membership_id: string | null;
  payment_id: string | null;
  receipt_no: string | null;
  external_reference: string | null;
  evidence_occurred_at: string | null;
  evidence_time_untrusted: boolean;
  provider_evidence_reconciled: boolean;
  customer_spend_reconciled: boolean;
  resolution: string | null;
  resolved_at: string | null;
  resolved_by: string | null;
  resolved_by_name: string | null;
  action_state_verified: boolean;
  provider_verification_status: string | null;
  provider_verification_reference: string | null;
  provider_checked_at: string | null;
  cash_return_confirmed: boolean;
  action_takeover_confirmed: boolean;
  action_takeover_reason: string | null;
  client_action_id: string;
}

export type MembershipRefundStatus =
  | 'accepted_cash_due'
  | 'accepted_provider_due'
  | 'cash_handoff_in_progress'
  | 'provider_action_in_progress'
  | 'payout_completed_pending_posting'
  | 'settled'
  | 'withdrawn';

export interface MembershipRefundDTO {
  id: string;
  membership_id: string;
  payment_id: string;
  shift_id: string;
  method: 'cash' | 'card' | 'upi' | 'razorpay';
  amount_minor: number;
  accepted_at: string;
  status: MembershipRefundStatus;
  handoff_started_at: string | null;
  payout_completed_at: string | null;
  payout_completed_by: string | null;
  payout_completed_by_name: string | null;
  accepted_by: string | null;
  accepted_by_name: string | null;
  action_started_by: string | null;
  action_started_by_name: string | null;
  action_kind: 'cash_handoff' | 'provider_refund' | null;
  settled_at: string | null;
  settled_by: string | null;
  settled_by_name: string | null;
  reason: string;
  external_reference: string | null;
  receipt_no: string | null;
  entitlement_restored: boolean;
  customer_id: string | null;
  customer_name: string | null;
  customer_phone: string | null;
  tier_name: string | null;
  original_payment_receipt_no: string | null;
  resolution: string | null;
  resolution_reason: string | null;
  resolved_at: string | null;
  resolved_by: string | null;
  resolved_by_name: string | null;
  evidence_occurred_at: string | null;
  evidence_time_untrusted: boolean;
  provider_evidence_reconciled: boolean;
  customer_spend_reconciled: boolean;
  action_state_verified: boolean;
  provider_verification_status: string | null;
  provider_verification_reference: string | null;
  provider_checked_at: string | null;
  cash_return_confirmed: boolean;
  action_takeover_confirmed: boolean;
  action_takeover_reason: string | null;
}

export type MembershipRefundRequestDTO = {
  shift_id: string;
  expected_amount_minor: number;
  reason: string;
  method: 'cash' | 'card' | 'upi' | 'razorpay';
};

export interface MembershipCashSettlementRequestDTO {
  shift_id: string;
  expected_amount_minor: number;
  settled_at: string;
  cash_handed_over: true;
  action_takeover_confirmed?: boolean;
  action_takeover_reason?: string;
}

export interface MembershipCashWithdrawalRequestDTO {
  shift_id: string;
  cash_not_handed_over: true;
  reason: string;
}

export interface MembershipPaymentRequestCreateDTO {
  customer_id: string;
  tier_id: string;
  shift_id: string;
  expected_amount_minor: number;
  billing_cycle: 'monthly';
  paid_via: 'cash' | 'card' | 'upi';
  client_action_id: string;
}

export interface MembershipPaymentWithdrawalDTO {
  shift_id: string;
  expected_amount_minor: number;
  resolution:
    | 'payment_not_collected'
    | 'cash_not_collected'
    | 'cash_returned'
    | 'provider_not_completed'
    | 'provider_reversed';
  reason: string;
  external_reference?: string;
  action_state_verified?: boolean;
  provider_verification_status?: 'not_completed' | 'reversed';
  provider_verification_reference?: string;
  provider_evidence_occurred_at?: string;
  cash_return_confirmed?: boolean;
  action_takeover_confirmed?: boolean;
  action_takeover_reason?: string;
}

export interface MembershipRefundWithdrawalDTO {
  shift_id: string;
  expected_amount_minor: number;
  resolution:
    | 'cash_not_handed_over'
    | 'cash_returned'
    | 'provider_not_completed'
    | 'provider_reversed';
  reason: string;
  external_reference?: string;
  action_state_verified?: boolean;
  provider_verification_status?: 'not_completed' | 'reversed';
  provider_verification_reference?: string;
  provider_evidence_occurred_at?: string;
  cash_return_confirmed?: boolean;
  action_takeover_confirmed?: boolean;
  action_takeover_reason?: string;
}

/**
 * Web membership writes are deliberately online-only. These headers keep one
 * user gesture traceable and idempotent, but they are not an offline queue.
 */
export function membershipActionHeaders(
  actionId: string,
  occurredAt?: string,
): Record<string, string> {
  return {
    'Idempotency-Key': actionId,
    'X-Client-Action-Id': actionId,
    ...(occurredAt ? { 'X-Client-Occurred-At': occurredAt } : {}),
  };
}

export const memberships = {
  listTiers: () => api.get<MembershipTierDTO[]>('/memberships/tiers').then((r) => r.data),
  createTier: (body: Partial<MembershipTierDTO> & { code: string; name: string; monthly_price_minor: number }) =>
    api.post<MembershipTierDTO>('/memberships/tiers', body).then((r) => r.data),
  updateTier: (id: string, body: Partial<MembershipTierDTO>) =>
    api.patch<MembershipTierDTO>(`/memberships/tiers/${id}`, body).then((r) => r.data),
  // Direct /subscribe collection is intentionally not exposed. Current
  // clients must prepare -> begin -> complete -> finalize so a dropped
  // response can never hide whether customer/provider value moved.
  preparePayment: (body: MembershipPaymentRequestCreateDTO, actionId: string) =>
    api.post<MembershipPaymentTaskDTO>('/memberships/payment-requests', body, {
      headers: membershipActionHeaders(actionId),
    }).then((r) => r.data),
  listPaymentRequests: (params: {
    unresolved?: boolean;
    shift_id?: string;
    request_id?: string;
    client_action_id?: string;
    limit?: number;
  } = {}) => api.get<MembershipPaymentTaskDTO[]>('/memberships/payment-requests', {
    params: { unresolved: true, limit: 200, ...params },
  }).then((r) => r.data),
  beginCashCollection: (
    task: Pick<MembershipPaymentTaskDTO, 'id' | 'shift_id' | 'amount_minor'>,
    actionId: string,
  ) => api.post<MembershipPaymentTaskDTO>(
    `/memberships/payment-requests/${task.id}/begin-cash-collection`,
    {
      shift_id: task.shift_id,
      expected_amount_minor: task.amount_minor,
      ready_to_collect: true,
    },
    { headers: membershipActionHeaders(actionId) },
  ).then((r) => r.data),
  beginProviderPayment: (
    task: Pick<MembershipPaymentTaskDTO, 'id' | 'shift_id' | 'amount_minor'>,
    actionId: string,
  ) => api.post<MembershipPaymentTaskDTO>(
    `/memberships/payment-requests/${task.id}/begin-provider-action`,
    {
      shift_id: task.shift_id,
      expected_amount_minor: task.amount_minor,
      ready_to_start: true,
    },
    { headers: membershipActionHeaders(actionId) },
  ).then((r) => r.data),
  settlePayment: (
    task: Pick<MembershipPaymentTaskDTO, 'id' | 'shift_id' | 'amount_minor'>,
    body: {
      collected_at: string;
      payment_received: true;
      external_reference?: string;
      action_takeover_confirmed?: boolean;
      action_takeover_reason?: string;
    },
    actionId: string,
  ) => api.post<MembershipPaymentTaskDTO>(
    `/memberships/payment-requests/${task.id}/settle`,
    {
      shift_id: task.shift_id,
      expected_amount_minor: task.amount_minor,
      ...body,
    },
    { headers: membershipActionHeaders(actionId, body.collected_at) },
  ).then((r) => r.data),
  finalizePayment: (
    task: Pick<MembershipPaymentTaskDTO, 'id' | 'shift_id' | 'amount_minor'>,
    actionId: string,
  ) => api.post<MembershipPaymentTaskDTO>(
    `/memberships/payment-requests/${task.id}/finalize`,
    { shift_id: task.shift_id, expected_amount_minor: task.amount_minor },
    { headers: membershipActionHeaders(actionId) },
  ).then((r) => r.data),
  withdrawPayment: (
    taskId: string,
    body: MembershipPaymentWithdrawalDTO,
    actionId: string,
  ) => api.post<MembershipPaymentTaskDTO>(
    `/memberships/payment-requests/${taskId}/withdraw`,
    body,
    { headers: membershipActionHeaders(actionId) },
  ).then((r) => r.data),
  getCustomerSubscription: (customer_id: string) =>
    api.get<SubscriptionDTO | null>(`/memberships/customer/${customer_id}`).then((r) => r.data),
  getCustomerSubscriptionHistory: (customer_id: string) =>
    api.get<SubscriptionDTO[]>(`/memberships/customer/${customer_id}/history`).then((r) => r.data),
  cancel: (subscription_id: string, idempotencyKey: string) =>
    api.post<SubscriptionDTO>(`/memberships/${subscription_id}/cancel`, undefined, {
      headers: membershipActionHeaders(idempotencyKey),
    }).then((r) => r.data),
  // Refund creation only reserves the liability and holds benefits. Cash or
  // provider value may move only after the matching begin endpoint succeeds;
  // completion and accounting are then recorded as separate durable facts.
  refund: (
    subscription_id: string,
    body: MembershipRefundRequestDTO,
    idempotencyKey: string,
  ) =>
    api.post<MembershipRefundDTO>(`/memberships/${subscription_id}/refund`, body, {
      headers: membershipActionHeaders(idempotencyKey),
    }).then((r) => r.data),
  listRefundTasks: (params: {
    unresolved?: boolean;
    shift_id?: string;
    refund_id?: string;
    client_action_id?: string;
    limit?: number;
  } = {}) => api.get<MembershipRefundDTO[]>('/memberships/refunds', {
    params: { unresolved: true, limit: 200, ...params },
  }).then((r) => r.data),
  beginRefundCashHandoff: (
    task: Pick<MembershipRefundDTO, 'id' | 'shift_id' | 'amount_minor'>,
    actionId: string,
  ) => api.post<MembershipRefundDTO>(
    `/memberships/refunds/${task.id}/begin-cash-handoff`,
    {
      shift_id: task.shift_id,
      expected_amount_minor: task.amount_minor,
      ready_to_handover: true,
    },
    { headers: membershipActionHeaders(actionId) },
  ).then((r) => r.data),
  beginRefundProviderAction: (
    task: Pick<MembershipRefundDTO, 'id' | 'shift_id' | 'amount_minor'>,
    actionId: string,
  ) => api.post<MembershipRefundDTO>(
    `/memberships/refunds/${task.id}/begin-provider-action`,
    {
      shift_id: task.shift_id,
      expected_amount_minor: task.amount_minor,
      ready_to_start: true,
    },
    { headers: membershipActionHeaders(actionId) },
  ).then((r) => r.data),
  settleCashRefund: (
    refund_id: string,
    body: MembershipCashSettlementRequestDTO,
    idempotencyKey: string,
  ) =>
    api.post<MembershipRefundDTO>(`/memberships/refunds/${refund_id}/settle-cash`, body, {
      headers: membershipActionHeaders(idempotencyKey, body.settled_at),
    }).then((r) => r.data),
  settleProviderRefund: (
    task: Pick<MembershipRefundDTO, 'id' | 'shift_id' | 'amount_minor'>,
    body: {
      settled_at: string;
      provider_refund_completed: true;
      external_reference: string;
      action_takeover_confirmed?: boolean;
      action_takeover_reason?: string;
    },
    actionId: string,
  ) => api.post<MembershipRefundDTO>(
    `/memberships/refunds/${task.id}/settle-provider`,
    {
      shift_id: task.shift_id,
      expected_amount_minor: task.amount_minor,
      ...body,
    },
    { headers: membershipActionHeaders(actionId, body.settled_at) },
  ).then((r) => r.data),
  finalizeRefund: (
    task: Pick<MembershipRefundDTO, 'id' | 'shift_id' | 'amount_minor'>,
    actionId: string,
  ) => api.post<MembershipRefundDTO>(
    `/memberships/refunds/${task.id}/finalize`,
    { shift_id: task.shift_id, expected_amount_minor: task.amount_minor },
    { headers: membershipActionHeaders(actionId) },
  ).then((r) => r.data),
  withdrawRefund: (
    refundId: string,
    body: MembershipRefundWithdrawalDTO,
    actionId: string,
  ) => api.post<MembershipRefundDTO>(`/memberships/refunds/${refundId}/withdraw`, body, {
    headers: membershipActionHeaders(actionId),
  }).then((r) => r.data),
  withdrawCashRefund: (
    refund_id: string,
    body: MembershipCashWithdrawalRequestDTO,
    idempotencyKey: string,
  ) =>
    api.post<MembershipRefundDTO>(`/memberships/refunds/${refund_id}/withdraw-cash`, body, {
      headers: membershipActionHeaders(idempotencyKey),
    }).then((r) => r.data),
};

// =============================================================================
// KITCHEN DISPLAY SYSTEM
// =============================================================================
export interface KitchenLineDTO {
  menu_item_id: string;
  name: string;
  type: string;
  qty: number;
  notes: string | null;
}

export interface KitchenOrderDTO {
  id: string;
  invoice_no: string | null;
  type: string;
  table_code: string | null;
  customer_name: string | null;
  opened_at: string;
  kitchen_state: 'received' | 'preparing' | 'ready' | 'served';
  minutes_waiting: number;
  lines: KitchenLineDTO[];
}

export const kitchen = {
  queue: () => api.get<KitchenOrderDTO[]>('/kitchen/queue').then((r) => r.data),
  setState: (order_id: string, state: 'received' | 'preparing' | 'ready' | 'served') =>
    api.patch<KitchenOrderDTO>(`/kitchen/orders/${order_id}/state`, { state }).then((r) => r.data),
};

export interface RewardDTO {
  program_revision: number;
  key: string;
  name: string;
  description: string;
  points_cost: number;
  value_minor: number;
  min_rank: string;
  affordable: boolean;
}

export type LoyaltyRankKey = 'rookie' | 'player' | 'pro' | 'legend';
export type LoyaltyRewardKey =
  | 'extra_controller' | 'snack' | 'ps5_30' | 'ps5_60'
  | 'squad_night' | 'vr_legend' | 'legend_credit_1000';
export interface LoyaltyRankRuleDTO {
  key: LoyaltyRankKey;
  label: string;
  threshold: number;
  bonus_points: number;
}
export interface LoyaltyRewardRuleDTO {
  key: LoyaltyRewardKey;
  label: string;
  description: string;
  points_cost: number;
  value_minor: number;
  min_rank_key: LoyaltyRankKey;
  enabled: boolean;
}
export interface LoyaltyProgramRulesDTO {
  gaming_earn_points: number;
  gaming_earn_rupees: number;
  minor_per_point: number;
  ranks: LoyaltyRankRuleDTO[];
  rewards: LoyaltyRewardRuleDTO[];
}
export interface LoyaltyProgramDTO {
  company_id: string;
  revision: number;
  rules: LoyaltyProgramRulesDTO;
  published_by: string | null;
  published_at: string;
  value_of_100_points_minor: number;
  unresolved_reservation_count: number;
  unresolved_reservations: Array<{
    order_id: string;
    reference: string;
    status: string;
  }>;
}

export const customers = {
  list: (q?: string, signal?: AbortSignal, limit = 100) =>
    api.get<CustomerDTO[]>('/customers', {
      params: { ...(q ? { q } : {}), limit },
      signal,
    }).then((r) => {
      captureCustomerDirectoryRevision(r.headers as Record<string, unknown>);
      return r.data;
    }),
  byPhone: (phone: string) =>
    api.get<CustomerDTO | null>(`/customers/by-phone/${encodeURIComponent(phone)}`).then((r) => {
      captureCustomerDirectoryRevision(r.headers as Record<string, unknown>);
      return r.data;
    }),
  byGamingPhone: (phone: string) =>
    api.get<CustomerDTO | null>(`/customers/gaming-by-phone/${encodeURIComponent(phone)}`).then((r) => {
      captureCustomerDirectoryRevision(r.headers as Record<string, unknown>);
      return r.data;
    }),
  get: (id: string) => api.get<CustomerDTO>(`/customers/${id}`).then((r) => r.data),
  upsert: (body: { phone: string; name?: string; email?: string; birthday?: string; notes?: string }) =>
    api.post<CustomerDTO>('/customers', { ...body, ...captureCustomerDirectoryEvidence() }).then((r) => r.data),
  update: (id: string, body: Partial<{ name: string; phone: string; email: string; birthday: string; notes: string }>) =>
    api.patch<CustomerDTO>(`/customers/${id}`, body).then((r) => r.data),
  remove: (id: string) => api.delete<void>(`/customers/${id}`).then(() => undefined),
  rewardsByPhone: (phone: string) =>
    api.get<RewardDTO[]>(`/customers/by-phone/${encodeURIComponent(phone)}/rewards`).then((r) => r.data),
  playtimeProgram: () =>
    api.get<PlaytimeProgramDTO>('/customers/playtime/program-draft').then((r) => r.data),
  savePlaytimeProgram: (body: Pick<
    PlaytimeProgramDTO,
    'threshold_paid_minutes' | 'reward_minutes' | 'company_whatsapp_phone'
  >) => api.put<PlaytimeProgramDTO>('/customers/playtime/program-draft', body)
    .then((r) => r.data),
  playtimeLeaderboard: (
    params: { q?: string; page?: number; limit?: number } = {},
    signal?: AbortSignal,
  ) =>
    api.get<PlaytimeLeaderboardDTO>('/customers/playtime/leaderboard', { params, signal })
      .then((r) => r.data),
  playtime: (
    id: string,
    params: { limit?: number; offset?: number } = {},
    signal?: AbortSignal,
  ) => api.get<CustomerPlaytimeDTO>(`/customers/${id}/playtime`, { params, signal })
    .then((r) => r.data),
};

// =============================================================================
// PUBLIC — read-only (no auth) endpoints powering QR-table-ordering pages
// =============================================================================
export interface PublicMenuItemDTO {
  id: string;
  sku: string;
  name: string;
  type: string;
  base_price_minor: number;
  tax_rate: number;
  description: string | null;
  category_id: string;
  category_name: string;
  category_sort: number;
}

export interface PublicMenuDTO {
  company_name: string;
  company_gstin: string | null;
  categories: Array<{ id: string; name: string; sort_order: number }>;
  items: PublicMenuItemDTO[];
}

export const publicApi = {
  menu: () => api.get<PublicMenuDTO>('/public/menu').then((r) => r.data),
};

// =============================================================================
// OCR — receipts upload, verification queue, approve/reject
// =============================================================================
export interface OcrExtractionDTO {
  id: string;
  vendor_name: string | null;
  invoice_no: string | null;
  invoice_date: string | null;
  amount_minor: number | null;
  status: 'parsed' | 'needs_review' | 'approved' | 'rejected' | 'duplicate';
}

export const ocr = {
  listBranches: () =>
    api.get<BranchReferenceDTO[]>('/ocr/branches').then((r) => r.data),
  listQueue: () => api.get<OcrExtractionDTO[]>('/ocr/queue').then((r) => r.data),
  upload: (file: File, branch_id: string) => {
    const fd = new FormData();
    fd.append('file', file);
    fd.append('branch_id', branch_id);
    fd.append('source', 'manual');
    return api.post('/ocr/uploads', fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }).then((r) => r.data);
  },
  verify: (extraction_id: string, decision: 'approve' | 'reject' | 'edit', notes?: string) =>
    api.post(`/ocr/extractions/${extraction_id}/verify`, { decision, notes }),
};

// =============================================================================
// REPORTS — daily/monthly/quarterly/yearly P&L
// =============================================================================
export interface ReportRevenueDTO {
  food_minor: number;
  gaming_minor: number;
  hookah_minor: number;
  event_tickets_minor: number;
  memberships_minor: number;
  delivery_aggregator_minor: number;
  other_minor: number;
  manual_collections_minor: number;
  discounts_and_points_redeemed_minor: number;
  rounding_income_minor: number;
  rounding_expense_minor: number;
  round_off_minor: number;
  total_minor: number;
}
export interface ReportTaxDTO {
  cgst_minor: number;
  sgst_minor: number;
  igst_minor: number;
  cess_minor: number;
  total_minor: number;
}
export interface ReportPaymentsDTO {
  cash_minor: number;
  upi_minor: number;
  card_minor: number;
  bank_minor: number;
  qr_minor: number;
  wallet_minor: number;
  other_minor: number;
  total_minor: number;
}
export interface ReportExpenseLineDTO {
  category: string;
  amount_minor: number;
}
export interface TenderReclassificationDTO {
  id: string; branch_id: string; business_date: string; business_timezone: string;
  kind: 'applied' | 'unresolved'; cash_delta_minor: number; upi_delta_minor: number;
  total_difference_minor: number; basis: 'unallocated_owner_attestation'; recorded_at: string;
}
export interface ReportDataDTO {
  receipt_corrections_minor?: number;
  receipt_corrections_count?: number;
  effective_gross_revenue_minor?: number;
  effective_upi_received_minor?: number;
  tender_reclassifications?: TenderReclassificationDTO[];
  accounting_basis: 'operational_receipt';
  period: string;
  label: string;
  period_start: string;
  period_end: string;
  fiscal_year: string;
  orders_count: number;
  tickets_count: number;
  avg_ticket_minor: number;
  unissued_paid_orders_count: number;
  revenue: ReportRevenueDTO;
  tax_collected: ReportTaxDTO;
  payments_received: ReportPaymentsDTO;
  manual_collections_minor: number;
  tips_collected_minor: number;
  refunds_issued_minor: number;
  settled_refunds_issued_minor: number;
  membership_refunds_issued_minor: number;
  refunded_tips_minor: number;
  net_payments_received_minor: number;
  expenses: ReportExpenseLineDTO[];
  expense_total_minor: number;
  cogs_minor: number;
  // Straight-line equipment depreciation for this period, already
  // subtracted from net_profit_minor below.
  depreciation_minor: number;
  gross_revenue_minor: number;
  net_revenue_minor: number;
  gross_profit_minor: number;
  net_profit_minor: number;
}

export const reports = {
  daily: (on_date?: string) =>
    api.get<ReportDataDTO>('/reports/daily', {
      params: on_date ? { on_date } : {},
    }).then((r) => r.data),
  monthly: (yyyy_mm: string) =>
    api.get<ReportDataDTO>('/reports/monthly', { params: { yyyy_mm } }).then((r) => r.data),
  quarterly: (fy: string, q: number) =>
    api.get<ReportDataDTO>('/reports/quarterly', { params: { fy, q } }).then((r) => r.data),
  yearly: (fy: string) =>
    api.get<ReportDataDTO>('/reports/yearly', { params: { fy } }).then((r) => r.data),
  // Accountant-review CSV exports for GST filing (analytics.export permission).
  gstr1Csv: (yyyy_mm: string) =>
    downloadCsv('/reports/gstr1.csv', { yyyy_mm }, `GSTR1-${yyyy_mm}.csv`),
  gstr3bCsv: (yyyy_mm: string) =>
    downloadCsv('/reports/gstr3b.csv', { yyyy_mm }, `GSTR3B-${yyyy_mm}.csv`),
};

// =============================================================================
// ANALYTICS — dashboard
// =============================================================================
export interface DashboardKPIsDTO {
  date: string;
  revenue_food_minor: number;
  revenue_gaming_minor: number;
  revenue_hookah_minor: number;
  revenue_events_minor: number;
  revenue_memberships_minor: number;
  revenue_manual_collections_minor: number;
  discounts_and_points_redeemed_minor: number;
  revenue_total_minor: number;
  orders_count: number;
  tickets_count: number;
  avg_ticket_minor: number;
  inventory_value_minor: number;
  low_stock_items: number;
  open_sessions: number;
  net_profit_minor: number;
}

export const analytics = {
  dashboard: (on_date?: string) =>
    api.get<DashboardKPIsDTO>('/analytics/dashboard', { params: on_date ? { on_date } : {} }).then((r) => r.data),
  // Full period P&L CSV export (analytics.export permission).
  exportCsv: (period_start: string, period_end: string) =>
    downloadCsv(
      '/analytics/export.csv',
      { period_start, period_end },
      `dcompany-analytics-${period_start}-to-${period_end}.csv`,
    ),
};

// =============================================================================
// POS — orders + shifts (list)
// =============================================================================
export interface OrderListItemDTO {
  id: string;
  invoice_no: string | null;
  type: string;
  status: string;
  table_id: string | null;
  source_label: string | null;
  total_minor: number;
  items_count: number;
  customer_name: string | null;
  created_at: string;
  held_at: string | null;
  checkout_version: number;
  /** Authoritative collected amount and remaining refund capacity. */
  paid_minor: number;
  refundable_minor: number;
  pending_refund_minor: number;
  /** Exact distinct payment rails recorded by the server. */
  payment_methods: Array<'cash' | 'card' | 'upi' | 'qr' | 'wallet'>;
}

export type PosPaymentMethodDTO = 'cash' | 'card' | 'upi' | 'qr' | 'wallet';

export interface ReceiptLineHistoryDTO {
  id: string;
  menu_item_id: string;
  menu_item_name: string;
  menu_item_type: string;
  variant_id: string | null;
  variant_snapshot: Record<string, unknown> | null;
  modifiers: Array<Record<string, unknown>>;
  /** Exact server decimal; do not coerce this into floating-point money math. */
  qty: string;
  unit_price_minor: number;
  line_total_minor: number;
  discount_minor: number;
  hsn_or_sac: string | null;
  /** Exact server decimal percentage. */
  tax_rate: string;
  taxable_value_minor: number;
  cgst_minor: number;
  sgst_minor: number;
  igst_minor: number;
  cess_minor: number;
  note: string | null;
  voided_at: string | null;
  voided_by: string | null;
  voided_by_name: string | null;
  void_reason: string | null;
  created_at: string;
  updated_at: string;
}

export interface ReceiptPaymentHistoryDTO {
  original_method?: PosPaymentMethodDTO | null;
  original_tendered_minor?: number | null; original_change_minor?: number | null;
  tender_correction_id?: string | null; tender_correction_recorded_at?: string | null;
  id: string;
  shift_id: string;
  method: PosPaymentMethodDTO;
  amount_minor: number;
  tendered_minor: number | null;
  change_minor: number | null;
  reference: string | null;
  paid_at: string;
  recorded_by: string | null;
  recorded_by_name: string | null;
  created_at: string;
}

export interface ReceiptRefundHistoryDTO {
  id: string;
  request_id: string | null;
  company_id: string | null;
  branch_id: string | null;
  terminal_id: string | null;
  settlement_shift_id: string | null;
  approved_by: string;
  approved_by_name: string | null;
  manager_override_user_id: string | null;
  manager_override_user_name: string | null;
  reason_code: string;
  amount_minor: number;
  mode: string;
  settlement_method: PosPaymentMethodDTO | null;
  settled_at: string | null;
  settled_by: string | null;
  settled_by_name: string | null;
  external_reference: string | null;
  provider_settled_at: string | null;
  client_occurred_at: string | null;
  captured_time_reconciled: boolean | null;
  provider_evidence_reconciled: boolean | null;
  settlement_idempotency_key: string | null;
  receipt_no: string | null;
  receipt_fiscal_year: string | null;
  receipt_issued_at: string | null;
  customer_spend_reconciled: boolean | null;
  loyalty_reconciliation_state: string | null;
  note: string | null;
  created_at: string;
  updated_at: string;
}

export interface ReceiptGamingSessionHistoryDTO {
  id: string;
  station_id: string;
  station_code: string;
  station_name: string;
  station_type: string;
  source_shift_id: string;
  started_by: string;
  started_by_name: string | null;
  stopped_by: string | null;
  stopped_by_name: string | null;
  sent_to_pos_by: string | null;
  sent_to_pos_by_name: string | null;
  started_at: string;
  stopped_at: string | null;
  sent_to_pos_at: string | null;
  billing_mode: string;
  rate_per_hour_minor: number;
  package_id: string | null;
  package_price_minor_snapshot: number | null;
  package_duration_minutes_snapshot: number | null;
  package_variant_snapshot: string | null;
  effective_package_price_minor_snapshot?: number | null;
  effective_package_duration_minutes_snapshot?: number | null;
  effective_package_variant_snapshot?: string | null;
  extension_package_minor?: number | null;
  extension_controller_surcharge_minor?: number | null;
  booked_controller_surcharge_minor?: number | null;
  late_friend_charge_minor?: number | null;
  timer_minutes: number | null;
  paused_minutes: number;
  billable_minutes: number | null;
  amount_minor: number | null;
  created_at: string;
  updated_at: string;
}

/** Immutable, server-authoritative receipt shared by web and native clients. */
export interface ReceiptCorrectionDTO {
  id: string;
  kind: 'payment_not_received_full_mistake';
  amount_minor: number;
  accounting_at: string;
  payout_minor: 0;
  label: string;
  stock_restored?: boolean;
  restored_movement_count?: number;
  inventory_increase_minor?: number;
}
export interface ReceiptCorrectionPreviewDTO {
  kind: 'payment_not_received_full_mistake';
  order_id: string;
  invoice_no: string | null;
  payment_id: string | null;
  amount_minor: number;
  eligible: boolean;
  blockers: string[];
  source_fingerprint: string;
  lines: Array<{line_id: string; name: string; quantity: string; total_minor: number}>;
  financial_effect: false;
  payout_minor: 0;
  commit_available: boolean;
}
export interface ReceiptStockCorrectionPreviewDTO extends ReceiptCorrectionPreviewDTO {
  stock_fingerprint: string;
  stock_movements: Array<{movement_id: string; batch_id: string; ingredient_id: string; ingredient_name: string; base_unit: "ml" | "g" | "unit"; quantity: string; cost_per_unit_minor: number}>;
  inventory_increase_minor: number;
}
export interface ReceiptCorrectionCommitDTO {
  order_id: string;
  source_fingerprint: string;
  no_funds_received: true;
  all_items_not_supplied: true;
  acknowledges_no_payout: true;
  reason: string;
}
export interface ReceiptStockCorrectionCommitDTO extends ReceiptCorrectionCommitDTO {
  restore_stock: true;
  stock_never_consumed: true;
  stock_fingerprint: string;
}
export interface ReceiptStockCorrectionResultDTO extends ReceiptCorrectionResultDTO {
  stock_restored: true;
  restored_movement_count: number;
  inventory_increase_minor: number;
}
export interface ReceiptCorrectionResultDTO {
  id: string;
  order_id: string;
  payment_id: string;
  original_shift_id: string;
  invoice_no: string;
  kind: 'payment_not_received_full_mistake';
  amount_minor: number;
  accounting_at: string;
  payout_minor: 0;
  original_records_unchanged: true;
}
export const receiptCorrections = {
  stockPreview: (orderId: string) => api.post<ReceiptStockCorrectionPreviewDTO>(
    '/pos/receipt-corrections/stock/preview', {order_id: orderId},
  ).then(r => r.data),
  stockCommit: (body: ReceiptStockCorrectionCommitDTO, key: string, token: string) => api.post<ReceiptStockCorrectionResultDTO>(
    '/pos/receipt-corrections/stock/commit', body, {headers: {'Idempotency-Key': key, 'X-Tender-Token': token}},
  ).then(r => r.data),
  preview: (orderId: string) => api.post<ReceiptCorrectionPreviewDTO>(
    '/pos/receipt-corrections/preview', {order_id: orderId},
  ).then(r => r.data),
  commit: (body: ReceiptCorrectionCommitDTO, key: string) => api.post<ReceiptCorrectionResultDTO>(
    '/pos/receipt-corrections/commit', body, {headers: {'Idempotency-Key': key}},
  ).then(r => r.data),
};

export interface ReceiptHistoryDTO {
  paid_bill_amendment?: PaidBillSummary | null;
  corrected_minor?: number;
  receipt_correction?: ReceiptCorrectionDTO | null;
  order_id: string;
  company_id: string;
  branch_id: string;
  terminal_id: string;
  shift_id: string;
  shift_opened_by: string | null;
  shift_opened_by_name: string | null;
  shift_opened_at: string | null;
  shift_closed_at: string | null;
  opened_by: string;
  opened_by_name: string | null;
  invoice_no: string;
  fiscal_year: string;
  checkout_version: number;
  status: string;
  order_type: string;
  table_id: string | null;
  subtotal_minor: number;
  discount_minor: number;
  manual_discount_minor: number;
  points_redeemed_minor: number;
  cgst_minor: number;
  sgst_minor: number;
  igst_minor: number;
  cess_minor: number;
  tax_minor: number;
  round_off_minor: number;
  tip_minor: number;
  total_minor: number;
  paid_minor: number;
  refunded_minor: number;
  pending_refund_minor: number;
  refundable_minor: number;
  net_collected_minor: number;
  customer_name: string | null;
  customer_phone: string | null;
  customer_gstin: string | null;
  customer_address: string | null;
  customer_state_code: string | null;
  place_of_supply_state_code: string | null;
  is_reverse_charge: boolean;
  irn: string | null;
  irn_ack_no: string | null;
  irn_acknowledged_at: string | null;
  e_invoice_qr: string | null;
  notes: string | null;
  opened_at: string;
  held_at: string | null;
  closed_at: string;
  invoice_issued_at: string;
  created_at: string;
  updated_at: string;
  lines: ReceiptLineHistoryDTO[];
  payments: ReceiptPaymentHistoryDTO[];
  refunds: ReceiptRefundHistoryDTO[];
  gaming_sessions: ReceiptGamingSessionHistoryDTO[];
}

export interface ReceiptHistoryPageDTO {
  date_filter_basis?: string; shop_timezone?: string | null;
  items: ReceiptHistoryDTO[];
  next_cursor: string | null;
  has_more: boolean;
}

export interface ShiftDTO {
  receipt_corrections_minor?: number;
  receipt_corrections?: ReceiptCorrectionDTO[];
  effective_net_collections_minor?: number;
  effective_upi_collections_minor?: number;
  collection_basis?: 'original_recorded_shift'; tender_correction_minor?: number;
  reconstructed_cash_collections_minor?: number | null; reconstructed_upi_collections_minor?: number | null;
  reconstructed_expected_minor?: number | null;
  id: string;
  branch_id: string;
  terminal_id: string | null;
  status: 'open' | 'closed';
  opened_at: string;
  closed_at: string | null;
  opening_float_minor: number;
  expected_minor: number | null;
  counted_minor: number | null;
  variance_minor: number | null;
  pos_sales_minor: number;
  membership_sales_minor: number;
  gross_collections_minor: number;
  settled_pos_refunds_minor: number;
  settled_membership_refunds_minor: number;
  total_refunds_minor: number;
  net_collections_minor: number;
  /** Optional while older servers remain in the rolling-upgrade window. */
  cash_collections_minor?: number;
  card_collections_minor?: number;
  upi_collections_minor?: number;
  other_collections_minor?: number;
  /** @deprecated Use gross_collections_minor. This alias is not net sales. */
  total_sales_minor: number;
  opened_by: string;
  opened_by_name: string | null;
  opened_by_email: string | null;
  /** Null is a pre-0069 row; revision 1 is the durable shift lifecycle protocol. */
  opening_protocol_revision?: number | null;
  /** Client class only. The server never exposes the causal tablet identity. */
  opening_client_platform?: 'web' | 'android' | 'ios' | null;
  /** Present on servers that retain the staff identity responsible for closure. */
  closed_by?: string | null;
  closed_by_name?: string | null;
  closed_by_email?: string | null;
}

export interface ShiftCloseResultDTO {
  id: string;
  status: string;
  variance_minor: number;
  closed_by?: string | null;
  closed_by_name?: string | null;
  recovery_close?: boolean;
}

export interface ShiftRecoveryCloseDTO {
  counted_minor: number;
  reason: string;
  acknowledge_origin_tablet_quarantined: true;
}

export interface ShiftRecoveryCandidateDTO {
  id: string;
  branch_id: string;
  terminal_id: string;
  terminal_name: string;
  terminal_device_id: string | null;
  terminal_is_active: boolean;
  opened_at: string;
  opened_by: string;
  opened_by_name: string | null;
  opening_float_minor: number;
  expected_minor: number;
  opening_protocol_revision: number;
  opening_client_platform: 'android';
  opening_client_installation_recorded: boolean;
}

const HELD_ORDERS_PAGE_SIZE = 500;

export interface HeldOrdersResult {
  rows: OrderListItemDTO[];
  warning: string | null;
}

async function listHeldOrders(isCurrent: () => boolean): Promise<HeldOrdersResult> {
  const rows = new Map<string, OrderListItemDTO>();
  const cursors = new Set<string>();
  let cursor: string | undefined;
  let warning: string | null = null;
  while (isCurrent()) {
    try {
      const response = await api.get<OrderListItemDTO[]>('/pos/orders', {
        params: { status: ['held'], limit: HELD_ORDERS_PAGE_SIZE, ...(cursor && { held_cursor: cursor }) },
      });
      if (!isCurrent()) break;
      const page = response.data;
      for (const row of page) rows.set(row.id, row);
      if (response.headers?.['x-held-orders-page'] !== '1') {
        if (cursor || page.length >= HELD_ORDERS_PAGE_SIZE) {
          warning = 'The server returned a partial bill queue. Older verified bills are still shown. Refresh to check for more.';
        }
        break;
      }
      const next = response.headers?.['x-next-held-order-cursor'];
      if (next == null) break;
      if (typeof next !== 'string' || !next.trim() || !page.length || cursors.has(next)) {
        warning = 'The server could not finish paging through incoming bills. Refresh the queue to try again.';
        break;
      }
      cursors.add(next);
      cursor = next;
    } catch (error) {
      if (!cursor) throw error;
      warning = 'The remaining incoming bills could not be loaded. Refresh the queue to try again.';
      break;
    }
  }
  return { rows: [...rows.values()], warning };
}

export const orders = {
  listHeld: listHeldOrders,
  list: (params?: {
    from_date?: string; to_date?: string; limit?: number;
    status?: Array<'open' | 'held' | 'paid' | 'void' | 'refunded'>; table_id?: string;
  }) =>
    api.get<OrderListItemDTO[]>('/pos/orders', { params }).then((r) => r.data),
  get: (id: string) => api.get<OrderDTO>(`/pos/orders/${id}`).then((r) => r.data),
  holdForCheckout: (
    id: string,
    body: { expected_checkout_version: number; reason: string },
    idempotencyKey: string,
  ) => api.patch<OrderDTO>(`/pos/orders/${id}/hold-for-checkout`, body, {
    headers: { 'Idempotency-Key': idempotencyKey },
  }).then((r) => r.data),
};

export interface ReceiptFiltersDTO {
  date_from?: string; date_to?: string; station_id?: string; amount_minor?: number;
  method?: PosPaymentMethodDTO; staff_user_id?: string;
}
export interface ReceiptInvestigationDTO {
  shop_timezone?: string | null;
  receipt: ReceiptHistoryDTO;
  participant_intervals: Array<{id: string; gaming_session_id: string; participant_identity_id: string;
    customer_id: string | null; guest_name: string | null; joined_at: string; joined_play_elapsed_ms: number;
    join_timing_source: string; joined_by: string; left_at: string | null; left_play_elapsed_ms: number | null;
    leave_timing_source: string | null; left_by: string | null; settlement_line_id: string | null;
    settlement_id: string | null; charge_basis: string}>;
  participant_charges: Array<{id: string; gaming_session_id: string; participant_identity_id: string;
    settlement_id: string; play_elapsed_ms: number; interval_count: number; charge_minor: number; basis: string}>;
  addons: Array<{id: string; gaming_session_id: string; client_line_id: string; menu_item_id: string;
    menu_item_name_snapshot: string; qty: number; unit_price_minor: number; line_total_minor: number;
    created_at: string; created_by: string; voided_at: string | null; voided_by: string | null;
    void_reason: string | null; provenance: string}>;
  audit_source_references: string[]; historical_evidence_note: string; invoice_date_basis: string;
}
export const receipts = {
  investigate: (id: string) => api.get<ReceiptInvestigationDTO>(`/pos/receipts/${id}/investigation`).then(r => r.data),
  list: (params?: ReceiptFiltersDTO & { cursor?: string; limit?: number; q?: string }) =>
    api.get<ReceiptHistoryPageDTO>('/pos/receipts', { params }).then((r) => r.data),
  get: (orderId: string) =>
    api.get<ReceiptHistoryDTO>(`/pos/receipts/${orderId}`).then((r) => r.data),
};

export const shifts = {
  list: (only_open = false) =>
    // The business-day view groups immutable drawer segments. Request the
    // server's supported maximum so an older day is not silently shown with
    // only part of its shift history.
    api.get<ShiftDTO[]>('/pos/shifts', { params: { only_open, limit: 200 } }).then((r) => r.data),
  listRecoveryCandidates: () =>
    api.get<ShiftRecoveryCandidateDTO[]>('/pos/shifts/recovery-candidates')
      .then((r) => r.data),
  open: (opening_float_minor: number) =>
    api.post<{ id: string; status: string }>('/pos/shifts/open', { opening_float_minor })
      .then((r) => r.data),
  close: (id: string, counted_minor: number) =>
    api.post<ShiftCloseResultDTO>(`/pos/shifts/${id}/close`, { counted_minor })
      .then((r) => r.data),
  recoverAndroidClose: (
    id: string,
    body: ShiftRecoveryCloseDTO,
    idempotencyKey: string,
  ) =>
    api.post<ShiftCloseResultDTO>(`/pos/shifts/${id}/recover-close`, body, {
      headers: { 'Idempotency-Key': idempotencyKey },
    })
      .then((r) => r.data),
};

// =============================================================================
// POS REFUNDS — server-reserved, staged money movement
// =============================================================================
export type PosRefundStatus =
  | 'accepted_cash_due'
  | 'accepted_provider_due'
  | 'cash_handoff_in_progress'
  | 'cash_handed_over_pending_accounting'
  | 'provider_payout_in_progress'
  | 'provider_completed_pending_accounting'
  | 'settled'
  | 'withdrawn';

export interface PosRefundRequestDTO {
  id: string;
  order_id: string;
  shift_id: string;
  branch_id: string;
  terminal_id: string;
  amount_minor: number;
  reason_code: string;
  mode: 'cash' | 'original';
  settlement_method: 'cash' | 'card' | 'upi' | 'qr' | 'wallet';
  status: PosRefundStatus;
  accepted_at: string;
  accepted_by: string | null;
  accepted_by_name: string | null;
  handoff_started_at: string | null;
  handoff_started_by: string | null;
  handoff_started_by_name: string | null;
  cash_handed_over_at: string | null;
  cash_handed_over_recorded_at: string | null;
  cash_handed_over_by: string | null;
  cash_handed_over_by_name: string | null;
  provider_payout_started_at: string | null;
  provider_payout_started_by: string | null;
  provider_payout_started_by_name: string | null;
  provider_completed_at: string | null;
  provider_completion_recorded_at: string | null;
  provider_completed_by: string | null;
  provider_completed_by_name: string | null;
  settled_at: string | null;
  settled_by: string | null;
  settled_by_name: string | null;
  client_occurred_at: string | null;
  captured_time_reconciled: boolean | null;
  provider_evidence_reconciled: boolean | null;
  withdrawn_at: string | null;
  withdrawn_by: string | null;
  withdrawn_by_name: string | null;
  provider_verification_status: string | null;
  provider_verification_reference: string | null;
  provider_verified_at: string | null;
  external_reference: string | null;
  receipt_no: string | null;
  refund_id: string | null;
  client_action_id: string;
  customer_spend_reconciled: boolean | null;
  loyalty_reconciliation_state:
    | 'not_applicable'
    | 'applied'
    | 'legacy_redemption_restored'
    | 'legacy_unknown'
    | null;
  note: string | null;
}

type RefundActionHeaders = Record<string, string>;

/**
 * Every refund mutation has its own idempotency identity. The web client is
 * online-only, so it deliberately never sets X-Offline-Captured or queues a
 * request for later. X-Client-Occurred-At remains useful audit provenance for
 * actions that carry a physical/provider completion timestamp.
 */
export function refundActionHeaders(
  actionId: string,
  occurredAt?: string,
): RefundActionHeaders {
  return {
    'Idempotency-Key': actionId,
    'X-Client-Action-Id': actionId,
    ...(occurredAt ? { 'X-Client-Occurred-At': occurredAt } : {}),
  };
}

export const refunds = {
  getRequest: (id: string) => api.get<PosRefundRequestDTO>(`/pos/refund-requests/${encodeURIComponent(id)}`).then(r => r.data),
  listOrders: () => orders.list({ status: ['paid', 'refunded'], limit: 500 }),
  listRequests: (params: {
    unresolved: boolean;
    shift_id?: string;
    client_action_id?: string;
    limit?: number;
  }) => api.get<PosRefundRequestDTO[]>('/pos/refund-requests', { params })
    .then((r) => r.data),
  request: (body: {
    order_id: string;
    shift_id: string;
    reason_code: string;
    amount_minor: number;
    expected_paid_minor: number;
    expected_refundable_minor: number;
    mode: 'cash' | 'original';
    client_action_id: string;
    note?: string;
  }, actionId: string) => api.post<PosRefundRequestDTO>('/pos/refund-requests', body, {
    headers: refundActionHeaders(actionId),
  }).then((r) => r.data),
  beginCashHandoff: (
    id: string,
    shiftId: string,
    amountMinor: number,
    actionId: string,
  ) => api.post<PosRefundRequestDTO>(`/pos/refund-requests/${id}/begin-cash-handoff`, {
    shift_id: shiftId,
    expected_amount_minor: amountMinor,
    ready_to_handover: true,
  }, { headers: refundActionHeaders(actionId) }).then((r) => r.data),
  settleCash: (
    id: string,
    shiftId: string,
    amountMinor: number,
    settledAt: string,
    actionId: string,
  ) => api.post<PosRefundRequestDTO>(`/pos/refund-requests/${id}/settle-cash`, {
    shift_id: shiftId,
    expected_amount_minor: amountMinor,
    cash_handed_over: true,
    settled_at: settledAt,
  }, { headers: refundActionHeaders(actionId, settledAt) }).then((r) => r.data),
  finalizeCash: (
    id: string,
    shiftId: string,
    amountMinor: number,
    actionId: string,
  ) => api.post<PosRefundRequestDTO>(`/pos/refund-requests/${id}/finalize-cash`, {
    shift_id: shiftId,
    expected_amount_minor: amountMinor,
  }, { headers: refundActionHeaders(actionId) }).then((r) => r.data),
  withdrawCash: (
    id: string,
    shiftId: string,
    amountMinor: number,
    reason: string,
    withdrawnAt: string,
    actionId: string,
  ) => api.post<PosRefundRequestDTO>(`/pos/refund-requests/${id}/withdraw-cash`, {
    shift_id: shiftId,
    expected_amount_minor: amountMinor,
    cash_not_handed_over: true,
    reason,
    withdrawn_at: withdrawnAt,
  }, { headers: refundActionHeaders(actionId, withdrawnAt) }).then((r) => r.data),
  resolveCashHandoff: (
    id: string,
    shiftId: string,
    amountMinor: number,
    reason: string,
    resolvedAt: string,
    actionId: string,
  ) => api.post<PosRefundRequestDTO>(`/pos/refund-requests/${id}/resolve-cash-handoff`, {
    shift_id: shiftId,
    expected_amount_minor: amountMinor,
    cash_not_handed_over: true,
    drawer_unchanged: true,
    reason,
    resolved_at: resolvedAt,
  }, { headers: refundActionHeaders(actionId, resolvedAt) }).then((r) => r.data),
  beginProviderPayout: (
    id: string,
    shiftId: string,
    amountMinor: number,
    actionId: string,
  ) => api.post<PosRefundRequestDTO>(`/pos/refund-requests/${id}/begin-provider-payout`, {
    shift_id: shiftId,
    expected_amount_minor: amountMinor,
    ready_to_start_provider_payout: true,
  }, { headers: refundActionHeaders(actionId) }).then((r) => r.data),
  settleProvider: (
    id: string,
    shiftId: string,
    amountMinor: number,
    externalReference: string,
    providerSettledAt: string,
    actionId: string,
  ) => api.post<PosRefundRequestDTO>(`/pos/refund-requests/${id}/settle-provider`, {
    shift_id: shiftId,
    expected_amount_minor: amountMinor,
    provider_completed: true,
    external_reference: externalReference,
    provider_settled_at: providerSettledAt,
  }, { headers: refundActionHeaders(actionId, providerSettledAt) }).then((r) => r.data),
  finalizeProvider: (
    id: string,
    shiftId: string,
    amountMinor: number,
    actionId: string,
  ) => api.post<PosRefundRequestDTO>(`/pos/refund-requests/${id}/finalize-provider`, {
    shift_id: shiftId,
    expected_amount_minor: amountMinor,
  }, { headers: refundActionHeaders(actionId) }).then((r) => r.data),
  withdrawProvider: (
    id: string,
    shiftId: string,
    amountMinor: number,
    reason: string,
    withdrawnAt: string,
    actionId: string,
  ) => api.post<PosRefundRequestDTO>(`/pos/refund-requests/${id}/withdraw-provider`, {
    shift_id: shiftId,
    expected_amount_minor: amountMinor,
    provider_not_completed: true,
    reason,
    withdrawn_at: withdrawnAt,
  }, { headers: refundActionHeaders(actionId, withdrawnAt) }).then((r) => r.data),
  resolveProviderPayout: (
    id: string,
    shiftId: string,
    amountMinor: number,
    providerStatus: 'no_matching_transaction' | 'provider_declined' | 'provider_reversed',
    verificationReference: string,
    reason: string,
    checkedAt: string,
    actionId: string,
  ) => api.post<PosRefundRequestDTO>(`/pos/refund-requests/${id}/resolve-provider-payout`, {
    shift_id: shiftId,
    expected_amount_minor: amountMinor,
    provider_not_completed: true,
    provider_status: providerStatus,
    verification_reference: verificationReference,
    provider_checked_at: checkedAt,
    reason,
  }, { headers: refundActionHeaders(actionId, checkedAt) }).then((r) => r.data),
};

// =============================================================================
// TABLES — floors + tables + reservations
// =============================================================================
export interface FloorDTO {
  id: string;
  branch_id: string;
  name: string;
}

export interface TableDTO {
  id: string;
  floor_id: string;
  code: string;
  seats: number;
  shape: 'rect' | 'round' | 'booth';
  x: number;
  y: number;
  status: 'available' | 'occupied' | 'reserved' | 'cleaning' | 'merged';
}

export const tables = {
  list: () => api.get<TableDTO[]>('/tables').then((r) => r.data),
  listFloors: () => api.get<FloorDTO[]>('/tables/floors').then((r) => r.data),
  createFloor: (body: { name: string; branch_id?: string }) =>
    api.post<FloorDTO>('/tables/floors', body).then((r) => r.data),
  create: (body: {
    floor_id?: string; code: string; seats: number;
    shape?: 'rect' | 'round' | 'booth'; x?: number; y?: number;
  }) => api.post<TableDTO>('/tables', body).then((r) => r.data),
  update: (id: string, body: Partial<{
    code: string; seats: number; shape: 'rect' | 'round' | 'booth'; x: number; y: number;
  }>) => api.patch<TableDTO>(`/tables/${id}`, body).then((r) => r.data),
  updateStatus: (id: string, status: TableDTO['status']) =>
    api.patch<TableDTO>(`/tables/${id}/status`, { status }).then((r) => r.data),
  delete: (id: string) => api.delete(`/tables/${id}`),
};

// =============================================================================
// RESERVATIONS — table bookings (backed by /tables/reservations)
// =============================================================================
export interface ReservationDTO {
  id: string;
  table_id: string;
  table_code: string;
  guest_name: string;
  party_size: number;
  contact: string | null;
  starts_at: string;
  ends_at: string;
  notes: string | null;
  status: 'held' | 'seated' | 'no_show' | 'cancelled';
  created_at: string;
}

export const reservations = {
  list: (params?: { from_date?: string; to_date?: string; status?: ReservationDTO['status'][] }) =>
    api.get<ReservationDTO[]>('/tables/reservations', { params }).then((r) => r.data),
  create: (body: {
    table_id: string; guest_name: string; party_size: number;
    contact?: string; starts_at: string; ends_at: string; notes?: string;
  }) => api.post<{ id: string; status: string }>('/tables/reservations', body).then((r) => r.data),
  updateStatus: (id: string, status: 'seated' | 'no_show' | 'cancelled') =>
    api.patch<ReservationDTO>(`/tables/reservations/${id}/status`, { status }).then((r) => r.data),
};

// =============================================================================
// GAMING — stations + sessions
// =============================================================================
export interface StationDTO {
  id: string;
  branch_id: string;
  code: string;
  name: string;
  type: 'ps5' | 'vr' | 'simulator' | 'projector' | 'hookah' | 'streaming';
  rate_per_hour_minor: number;
  is_active: boolean;
}

export interface GameSessionDTO {
  id: string;
  station_id: string;
  shift_id: string | null;
  status: 'active' | 'paused' | 'ended' | 'cancelled';
  start_at: string;
  end_at: string | null;
  timer_minutes: number | null;
  timer_ends_at: string | null;
  paused_minutes: number;
  paused_at?: string | null;
  /** Includes any migrated legacy paused_minutes; do not add/subtract both. */
  paused_duration_ms?: number;
  /** Rollout gate: only new pauses are blocked on incompatible tablet fleets. */
  pause_available?: boolean;
  pause_version?: number;
  last_pause_transition_at?: string | null;
  timer_alarm_version?: number;
  billable_minutes: number | null;
  amount_minor: number | null;
  customer_id?: string | null;
  customer_name?: string | null;
  customer_phone?: string | null;
  rate_per_hour_minor: number | null;
  order_id: string | null;
  cancel_reason: string | null;
  server_play_elapsed_ms?: number | null;
  void_reason_required?: boolean | null;
  cancellation_receipt_id?: string | null;
  cancellation_idempotency_key?: string | null;
  cancellation_request_hash?: string | null;
  billing_mode: 'hourly' | 'package' | 'legacy_ambiguous';
  package_id: string | null;
  package_price_minor_snapshot: number | null;
  package_duration_minutes_snapshot: number | null;
  package_variant_snapshot: string | null;
  package_station_type_snapshot: string | null;
  /** Absent only when talking to a pre-Code22 backend during a coordinated rollout. */
  package_pricing_tier_snapshot?: 'standard' | 'premium' | null;
  extra_controllers: number;
  participant_revision?: number;
  billing_revision?: number;
  effective_package_id?: string | null;
  effective_package_price_minor?: number | null;
  effective_package_duration_minutes?: number | null;
  effective_package_variant?: string | null;
  effective_package_station_type?: string | null;
  effective_package_pricing_tier?: 'standard' | 'premium' | null;
}

export interface GamingSessionCancelReview {
  idempotencyKey: string;
  expected_participant_revision?: number;
  expected_billing_revision?: number;
  expected_amount_minor?: number;
}

export function gamingSessionCancelBody(reason: string | null, review?: GamingSessionCancelReview) {
  return {
    reason,
    expected_order_id: null,
    ...(review?.expected_participant_revision === undefined ? {} : {
      expected_participant_revision: review.expected_participant_revision,
    }),
    ...(review?.expected_billing_revision === undefined ? {} : {
      expected_billing_revision: review.expected_billing_revision,
    }),
    ...(review?.expected_amount_minor === undefined ? {} : {
      expected_amount_minor: review.expected_amount_minor,
    }),
  };
}

export interface GamingParticipantDTO {
  id: string;
  participant_identity_id?: string | null;
  customer_id: string | null;
  guest_name?: string | null;
  joined_at: string;
  joined_play_elapsed_ms: number;
  left_at: string | null;
  left_play_elapsed_ms: number | null;
  join_revision: number;
  leave_revision: number | null;
}

export interface GamingParticipantStateDTO {
  session_id: string;
  participant_revision: number;
  active_friend_count: number;
  current_player_count: number;
  max_player_count: number;
  participants: GamingParticipantDTO[];
}

export type GamingParticipantJoinBody = {
  expected_participant_revision: number;
  participant_identity_id?: string;
  customer_id?: string;
  guest_name?: string;
  customer_name?: string;
  customer_phone?: string;
  customer_directory_revision?: number;
  customer_directory_company_id?: string;
};

export interface GamingPackageAmendBody {
  target_package_id: string;
  expected_timer_minutes: number;
  expected_amount_minor: number;
  expected_pause_version: number;
  expected_participant_revision: number;
  expected_billing_revision: number;
  expected_target_price_minor: number;
  expected_target_duration_minutes: number;
  expected_target_variant: string;
}

/**
 * Protected-owner compare-and-swap evidence for a pre-authoritative-pause row.
 * The explicit nulls are material preconditions, not optional fields.
 */
export interface LegacyPausedSessionResolutionDTO {
  expected_status: 'paused';
  expected_paused_at: null;
  expected_pause_version: 0;
  expected_end_at: null;
  expected_order_id: null;
  expected_billable_minutes: null;
  expected_paused_duration_ms: number;
  expected_amount_minor: number | null;
  ended_at: string;
  billable_minutes: number;
  amount_minor: number;
  timing_evidence_reviewed: true;
  reason: string;
}

export interface GamingPackageDTO {
  id: string;
  /** Missing only on a pre-Code22 server; unsafe rows are not offered for new tariff starts. */
  code?: string;
  station_type: string;
  pricing_tier: 'standard' | 'premium' | string;
  variant: string;
  included_players: number;
  max_players: number;
  kind: 'base' | 'extension';
  name: string;
  duration_minutes: number;
  price_minor: number;
}

export interface GamingBookingDTO {
  id: string;
  station_id: string;
  station_code: string;
  starts_at: string;
  ends_at: string;
  guest_name: string;
  contact: string | null;
  party_size: number;
  deposit_minor: number;
  status: 'held' | 'consumed' | 'no_show' | 'cancelled';
  created_at: string;
}

export interface GamingReconciliationDTO {
  order_id: string;
  amount_minor: number;
  source_shift_id: string;
  target_shift_id: string;
  already_linked: boolean;
}

export interface GamingPosTargetShiftDTO {
  shift_id: string;
  terminal_id: string;
  terminal_name: string;
  opened_by: string;
  opened_by_name: string;
  opened_at: string;
}

export interface GamingPosHandoffDTO {
  order_id: string;
  amount_minor: number;
  source_shift_id: string;
  source_terminal_id: string;
  target_shift_id: string;
  target_terminal_id: string;
  already_linked: boolean;
}

export interface GamingSessionAddonModifierSelectionDTO {
  modifier_id: string;
  qty: number;
}

export interface GamingSessionAddonCreateDTO {
  client_line_id: string;
  menu_item_id: string;
  variant_id?: string | null;
  modifiers: GamingSessionAddonModifierSelectionDTO[];
  qty: number;
  expected_unit_price_minor: number;
  note?: string | null;
}

export interface GamingSessionAddonDTO {
  id: string;
  gaming_session_id: string;
  client_line_id: string;
  menu_item_id: string;
  menu_item_name: string;
  menu_item_type: 'food' | 'drink' | 'dessert';
  variant_id: string | null;
  variant_snapshot: Record<string, unknown> | null;
  modifiers: Array<Record<string, unknown>>;
  qty: number;
  catalog_unit_price_minor: number;
  unit_price_minor: number;
  line_total_minor: number;
  discount_minor: number;
  hsn_or_sac: string | null;
  tax_rate: number;
  taxable_value_minor: number;
  cgst_minor: number;
  sgst_minor: number;
  igst_minor: number;
  cess_minor: number;
  note: string | null;
  created_by: string;
  created_terminal_id: string;
  created_at: string;
  voided_at: string | null;
  voided_by: string | null;
  void_reason: string | null;
}

export const gaming = {
  listStations: () => api.get<StationDTO[]>('/gaming/stations').then((r) => r.data),
  createStation: (body: {
    code: string; name: string;
    type: 'ps5' | 'vr' | 'simulator' | 'projector' | 'hookah' | 'streaming';
    rate_per_hour_minor: number; branch_id?: string; notes?: string;
  }) => api.post<StationDTO>('/gaming/stations', body).then((r) => r.data),
  updateStation: (id: string, body: Partial<{
    name: string; rate_per_hour_minor: number; is_active: boolean; notes: string;
  }>) => api.patch<StationDTO>(`/gaming/stations/${id}`, body).then((r) => r.data),
  deleteStation: (id: string) => api.delete(`/gaming/stations/${id}`),

  /** One database snapshot: status transitions cannot straddle separate list reads. */
  listOperationalSessions: () => api.get<GameSessionDTO[]>('/gaming/sessions', {
    params: {
      unbilled_only: true,
      limit: 500,
    },
  }).then((r) => r.data),

  listSessions: (
    status?: 'active' | 'paused' | 'ended',
    options?: { unbilledOnly?: boolean; limit?: number },
  ) => api.get<GameSessionDTO[]>('/gaming/sessions', {
    params: {
      ...(status ? { status } : {}),
      ...(options?.unbilledOnly ? { unbilled_only: true } : {}),
      ...(options?.limit ? { limit: options.limit } : {}),
    },
  }).then((r) => r.data),
  getSession: (id: string) =>
    api.get<GameSessionDTO>(`/gaming/sessions/${id}`).then((r) => r.data),
  listPackages: (station_type?: string) =>
    api.get<GamingPackageDTO[]>('/gaming/packages', {
      params: station_type ? { station_type } : {},
    }).then((r) => r.data),
  listSessionAddons: (id: string) =>
    api.get<GamingSessionAddonDTO[]>(`/gaming/sessions/${id}/addons`)
      .then((r) => r.data),
  addSessionAddon: (
    id: string,
    body: GamingSessionAddonCreateDTO,
    idempotencyKey: string,
  ) => api.post<GamingSessionAddonDTO>(`/gaming/sessions/${id}/addons`, body, {
    headers: { 'Idempotency-Key': idempotencyKey },
  }).then((r) => r.data),
  voidSessionAddon: (
    id: string,
    addonId: string,
    reason: string,
    idempotencyKey: string,
  ) => api.post<GamingSessionAddonDTO>(
    `/gaming/sessions/${id}/addons/${addonId}/void`,
    { reason },
    { headers: { 'Idempotency-Key': idempotencyKey } },
  ).then((r) => r.data),
  startSession: (body: {
    station_id: string; shift_id: string; customer_id?: string; customer_name?: string; customer_phone?: string;
    timer_minutes?: number; package_id?: string; extra_controllers?: number; player_count?: number;
    expected_rate_per_hour_minor: number;
    expected_package_price_minor?: number;
    expected_package_duration_minutes?: number;
    expected_package_variant?: string;
  }, idempotencyKey: string) => {
    const actionId = `gaming-start:${idempotencyKey}`;
    const hasPhoneOnlyIdentity = !body.customer_id && Boolean(body.customer_phone);
    return api.post<GameSessionDTO>('/gaming/sessions/start', {
      ...body,
      ...(hasPhoneOnlyIdentity
        ? customerDirectoryEvidenceForAction(actionId)
        : {}),
    }, {
      headers: { 'Idempotency-Key': idempotencyKey },
    }).then((r) => {
      if (hasPhoneOnlyIdentity) clearCustomerDirectoryActionEvidence(actionId);
      return r.data;
    });
  },
  setSessionTimer: (id: string, timer_minutes: number | null) =>
    api.patch<GameSessionDTO>(`/gaming/sessions/${id}/timer`, { timer_minutes }).then((r) => r.data),
  pauseSession: (id: string, body: { reason: string; expected_pause_version: number }, idempotencyKey: string) =>
    api.post<GameSessionDTO>(`/gaming/sessions/${id}/pause`, body, {
      headers: { 'Idempotency-Key': idempotencyKey },
    }).then((r) => r.data),
  resumeSession: (id: string, body: { reason: string; expected_pause_version: number }, idempotencyKey: string) =>
    api.post<GameSessionDTO>(`/gaming/sessions/${id}/resume`, body, {
      headers: { 'Idempotency-Key': idempotencyKey },
    }).then((r) => r.data),
  transferSession: (
    id: string,
    expectedSourceStationId: string,
    targetStationId: string,
    idempotencyKey: string,
  ) => api.post<GameSessionDTO>(`/gaming/sessions/${id}/transfer`, {
    expected_source_station_id: expectedSourceStationId,
    target_station_id: targetStationId,
  }, {
    headers: { 'Idempotency-Key': idempotencyKey },
  }).then((r) => r.data),
  extendSessionTimer: (
    id: string,
    expectedTimerMinutes: number | null,
    additionalMinutes: number,
    idempotencyKey: string,
  ) => api.post<GameSessionDTO>(`/gaming/sessions/${id}/extend-timer`, {
    // Keep the explicit null: it is the compare-and-swap snapshot for an
    // open timer, not an omitted optional field.
    expected_timer_minutes: expectedTimerMinutes,
    additional_minutes: additionalMinutes,
  }, {
    headers: { 'Idempotency-Key': idempotencyKey },
  }).then((r) => r.data),
  extendSessionWithPackage: (
    id: string,
    selectedPackage: Pick<
      GamingPackageDTO,
      'id' | 'price_minor' | 'duration_minutes' | 'variant'
    >,
    expectedSession: { timer_minutes: number; amount_minor: number; billing_revision?: number },
    idempotencyKey: string,
  ) =>
    api.post<GameSessionDTO>(`/gaming/sessions/${id}/extend`, {
      package_id: selectedPackage.id,
      expected_package_price_minor: selectedPackage.price_minor,
      expected_package_duration_minutes: selectedPackage.duration_minutes,
      expected_package_variant: selectedPackage.variant,
      expected_timer_minutes: expectedSession.timer_minutes,
      expected_amount_minor: expectedSession.amount_minor,
      ...(expectedSession.billing_revision === undefined
        ? {} : { expected_billing_revision: expectedSession.billing_revision }),
    }, {
      headers: { 'Idempotency-Key': idempotencyKey },
    }).then((r) => r.data),
  stopSession: (id: string, idempotencyKey: string, expected?: {
    participant_revision: number;
    billing_revision: number;
  }) =>
    api.post<GameSessionDTO>(`/gaming/sessions/${id}/stop`, expected ? {
      expected_participant_revision: expected.participant_revision,
      expected_billing_revision: expected.billing_revision,
    } : undefined, {
      headers: { 'Idempotency-Key': idempotencyKey },
    }).then((r) => r.data),
  amendSessionPackage: (id: string, body: GamingPackageAmendBody, idempotencyKey: string) =>
    api.post<GameSessionDTO>(`/gaming/sessions/${id}/amend-package`, body, {
      headers: { 'Idempotency-Key': idempotencyKey },
    }).then((r) => r.data),
  listSessionParticipants: (id: string) =>
    api.get<GamingParticipantStateDTO>(`/gaming/sessions/${id}/participants`).then((r) => r.data),
  joinSessionParticipant: (
    id: string,
    body: GamingParticipantJoinBody,
    idempotencyKey: string,
  ) => api.post<GamingParticipantStateDTO>(`/gaming/sessions/${id}/participants/join`, body, {
    headers: { 'Idempotency-Key': idempotencyKey },
  }).then((r) => r.data),
  leaveSessionParticipant: (
    id: string,
    participantId: string,
    expectedParticipantRevision: number,
    idempotencyKey: string,
  ) => api.post<GamingParticipantStateDTO>(
    `/gaming/sessions/${id}/participants/${participantId}/leave`,
    { expected_participant_revision: expectedParticipantRevision },
    { headers: { 'Idempotency-Key': idempotencyKey } },
  ).then((r) => r.data),
  resolveLegacyPausedSession: (
    id: string,
    body: LegacyPausedSessionResolutionDTO,
    idempotencyKey: string,
  ) => api.post<GameSessionDTO>(`/gaming/sessions/${id}/resolve-legacy-pause`, body, {
    headers: { 'Idempotency-Key': idempotencyKey },
  }).then((r) => r.data),
  repairSessionBilling: (
    id: string,
    amountMinor: number,
    reason: string,
    idempotencyKey: string,
  ) => api.post<GameSessionDTO>(`/gaming/sessions/${id}/repair-billing`, {
    // Explicit null is the protected compare-and-swap precondition: repair
    // only a row whose authoritative billed amount is still absent.
    expected_amount_minor: null,
    amount_minor: amountMinor,
    reason,
  }, {
    headers: { 'Idempotency-Key': idempotencyKey },
  }).then((r) => r.data),
  cancelSession: (id: string, reason: string | null, review?: GamingSessionCancelReview) =>
    api.post<GameSessionDTO>(`/gaming/sessions/${id}/cancel`, gamingSessionCancelBody(reason, review),
      review ? { headers: { 'Idempotency-Key': review.idempotencyKey } } : undefined).then((r) => r.data),
  sendToPos: (id: string) =>
    api.post<{ order_id: string; amount_minor: number }>(`/gaming/sessions/${id}/send-to-pos`)
      .then((r) => r.data),
  listPosTargetShifts: (id: string) =>
    api.get<GamingPosTargetShiftDTO[]>(`/gaming/sessions/${id}/pos-target-shifts`)
      .then((r) => r.data),
  handoffToPos: (id: string, target_shift_id: string) =>
    api.post<GamingPosHandoffDTO>(`/gaming/sessions/${id}/handoff-to-pos`, {
      target_shift_id,
    }).then((r) => r.data),
  reconcileToPos: (id: string, target_shift_id: string, reason: string) =>
    api.post<GamingReconciliationDTO>(`/gaming/sessions/${id}/reconcile-to-pos`, {
      target_shift_id,
      reason,
    }).then((r) => r.data),

  listBookings: (params?: {
    from_date?: string; to_date?: string; status?: GamingBookingDTO['status'][];
  }) => api.get<GamingBookingDTO[]>('/gaming/bookings', { params }).then((r) => r.data),
  createBooking: (body: {
    station_id: string; starts_at: string; ends_at: string; guest_name: string;
    contact?: string; party_size?: number; deposit_minor?: number;
  }) => api.post<{ id: string; status: string }>('/gaming/bookings', body).then((r) => r.data),
  updateBookingStatus: (id: string, status: 'consumed' | 'no_show' | 'cancelled') =>
    api.patch<GamingBookingDTO>(`/gaming/bookings/${id}/status`, { status }).then((r) => r.data),
};

// =============================================================================
// EVENTS — projector screenings, ticket sales, check-in
// =============================================================================
export interface EventDTO {
  id: string;
  name: string;
  description: string | null;
  event_type: 'football' | 'cricket' | 'movie' | 'esports' | 'other';
  screen: string;
  starts_at: string;
  ends_at: string | null;
  capacity: number;
  sold: number;
  remaining: number;
  base_ticket_price_minor: number;
  sac_code: string;
  tax_rate: number;
  status: 'scheduled' | 'live' | 'ended' | 'cancelled';
  poster_url: string | null;
}

export interface EventTicketDTO {
  id: string;
  ticket_no: string;
  event_id: string;
  event_name: string;
  customer_name: string | null;
  customer_phone: string | null;
  seat: string | null;
  price_paid_minor: number;
  status: 'sold' | 'checked_in' | 'cancelled' | 'refunded' | 'no_show';
  checked_in_at: string | null;
}

export const events = {
  listUpcoming: () => api.get<EventDTO[]>('/events/upcoming').then((r) => r.data),
  listAll: (include_past = true) =>
    api.get<EventDTO[]>('/events/all', { params: { include_past } }).then((r) => r.data),
  get: (id: string) => api.get<EventDTO>(`/events/${id}`).then((r) => r.data),
  create: (body: {
    name: string; description?: string;
    event_type: 'football' | 'cricket' | 'movie' | 'esports' | 'other';
    screen?: string; starts_at: string; ends_at?: string;
    capacity: number; base_ticket_price_minor: number;
    poster_url?: string; branch_id?: string;
  }) => api.post<EventDTO>('/events', body).then((r) => r.data),
  update: (id: string, body: Partial<{
    name: string; description: string;
    event_type: 'football' | 'cricket' | 'movie' | 'esports' | 'other';
    screen: string; starts_at: string; ends_at: string;
    capacity: number; base_ticket_price_minor: number;
    poster_url: string;
    status: 'scheduled' | 'live' | 'ended' | 'cancelled';
  }>) => api.patch<EventDTO>(`/events/${id}`, body).then((r) => r.data),
  delete: (id: string) => api.delete(`/events/${id}`),

  // Idempotency-Key is required server-side — ticket_no is computed fresh
  // from the current sold count on every call, so it's not a safe dedup
  // fallback; a retry after a dropped response would otherwise silently
  // double-issue tickets and double-consume capacity.
  sellTickets: (event_id: string, body: {
    customer_name: string; customer_phone?: string;
    seat?: string; qty?: number; note?: string;
  }, idempotencyKey: string) =>
    api.post<EventTicketDTO[]>(`/events/${event_id}/tickets`, body, {
      headers: { 'Idempotency-Key': idempotencyKey },
    }).then((r) => r.data),
  listTickets: (event_id: string) =>
    api.get<EventTicketDTO[]>(`/events/${event_id}/tickets`).then((r) => r.data),
  checkIn: (event_id: string, ticket_id: string) =>
    api.post<EventTicketDTO>(`/events/${event_id}/tickets/${ticket_id}/check-in`)
      .then((r) => r.data),
};

export const clientInstallations = {
  list: (params: {
    stale_after_hours?: number;
    limit?: number;
    offset?: number;
  } = {}) => api.get<ClientInstallationListDTO>('/client-installations', { params })
    .then((r) => r.data),
  listGamingCleanupReconciliations: () =>
    api.get<GamingCleanupReconciliationListDTO>(
      '/client-installations/gaming-cleanup-reconciliations',
    ).then((r) => r.data),
  approveGamingCleanupReconciliation: (
    reconciliationId: string,
    expectedCandidateSha256: string,
    reason: string,
    idempotencyKey: string,
  ) => api.post<GamingCleanupReconciliationDTO>(
    `/client-installations/gaming-cleanup-reconciliations/${reconciliationId}/approve`,
    { expected_candidate_sha256: expectedCandidateSha256, reason },
    { headers: { 'Idempotency-Key': idempotencyKey } },
  ).then((r) => r.data),
};

export interface AndroidUpdatePolicyDTO {
  mode: 'inherit' | 'optional' | 'required'; revision: number;
  environment_minimum_version_code: number; minimum_supported_version_code: number;
  required_release_id: string | null; required_release_fingerprint: string | null;
  active_release: AndroidReleaseDTO | null; reason: string | null; updated_at: string | null;
}
export interface AndroidUpdatePolicyWriteDTO {
  mode: 'optional' | 'required'; expected_revision: number; reason: string;
  release_id?: string; expected_release_fingerprint?: string;
}
export const androidUpdatePolicy = {
  get: () => api.get<AndroidUpdatePolicyDTO>('/client-updates/android/policy').then(r => r.data),
  set: (body: AndroidUpdatePolicyWriteDTO) => api.put<AndroidUpdatePolicyDTO>('/client-updates/android/policy', body).then(r => r.data),
};

export const androidReleases = {
  list: (limit = 100) =>
    api.get<AndroidReleaseListDTO>('/client-updates/android/releases', {
      params: { limit },
    }).then((r) => r.data),
  activate: (releaseId: string) =>
    api.post<AndroidReleaseDTO>(`/client-updates/android/releases/${releaseId}/activate`)
      .then((r) => r.data),
  withdraw: (releaseId: string) =>
    api.post<AndroidReleaseDTO>(`/client-updates/android/releases/${releaseId}/withdraw`)
      .then((r) => r.data),
};

export interface ClientDiagnosticEventDTO {
  id: string; installation_id: string; client_event_id: string; actor_user_id: string | null;
  terminal_id: string | null; event_type: ClientDiagnosticEventType; severity: ClientDiagnosticSeverity;
  occurred_at: string; received_at: string; version_name: string; version_code: number;
  os_api_level: number; component: ClientDiagnosticComponent; reason_code: string;
  failure_fingerprint: string | null; http_status: number | null; duration_bucket: string | null;
  connectivity: string; pending_outbox_count: number | null;
}
export const diagnosticEvents = {
  list: (params: {event_type?: ClientDiagnosticEventType; limit?: number; offset?: number}, signal?: AbortSignal) =>
    api.get<{items: ClientDiagnosticEventDTO[]; total: number; limit: number; offset: number; retention_days: number}>(
      '/client-diagnostics/events', {params, signal}).then(response => response.data),
};

export const systemHealth = {
  get: (signal?: AbortSignal) =>
    api.get<SystemHealthDTO>('/client-diagnostics/system-health', { signal })
      .then((r) => r.data),
};

// =============================================================================
// REMOTE ASSISTANCE — owner-only, consented ERP-window support
// =============================================================================
export type RemoteAssistanceSharingCapability =
  | 'available'
  | 'permission_required'
  | 'unsupported';

export type RemoteAssistanceGrantKind = 'one_time' | 'anytime';
export type RemoteAssistanceGrantStatus =
  | 'requested'
  | 'active'
  | 'declined'
  | 'revoked'
  | 'expired'
  | 'consumed';
export type RemoteAssistanceSessionStatus = 'requested' | 'active' | 'ended' | 'expired';
export type RemoteAssistanceCommandStatus = 'pending' | 'acknowledged' | 'rejected';
export type RemoteAssistanceDeviceKeyStatus = 'pending' | 'active' | 'revoked' | 'expired';
export type RemoteAssistanceEndReason =
  | 'owner_ended'
  | 'user_ended'
  | 'permission_revoked'
  | 'capture_stopped'
  | 'app_backgrounded'
  | 'grant_revoked'
  | 'grant_declined'
  | null;

export interface RemoteAssistanceDeviceDTO {
  installation_id: string;
  terminal_id: string | null;
  terminal_name: string | null;
  version_name: string;
  version_code: number;
  last_user_id: string | null;
  last_user_name: string | null;
  last_seen_at: string;
  remote_support_last_seen_at: string | null;
  is_remote_online: boolean;
  protocol_version: number | null;
  sharing_capability: RemoteAssistanceSharingCapability | null;
  device_key_id: string | null;
  device_key_status: RemoteAssistanceDeviceKeyStatus | null;
  device_key_fingerprint_sha256: string | null;
  device_key_approved_at: string | null;
  pending_device_key_id: string | null;
  pending_device_key_enrolled_by_user_id: string | null;
  pending_device_key_enrolled_by_name: string | null;
  pending_device_key_enrolled_at: string | null;
  pending_device_key_expires_at: string | null;
  pairing_required: boolean;
  grant_status: RemoteAssistanceGrantStatus | null;
  current_grant_id: string | null;
  current_grant_kind: RemoteAssistanceGrantKind | null;
  current_grant_expires_at: string | null;
  current_grant_responded_by_user_id: string | null;
  current_grant_responded_by_name: string | null;
  current_grant_responded_at: string | null;
  session_status: RemoteAssistanceSessionStatus | null;
  current_session_id: string | null;
  current_session_expires_at: string | null;
  current_session_next_sequence: number | null;
}

export interface RemoteAssistanceDeviceListDTO {
  server_time: string;
  online_within_seconds: number;
  total: number;
  items: RemoteAssistanceDeviceDTO[];
}

export interface RemoteAssistanceDeviceKeyAdminDTO {
  key_id: string;
  installation_id: string;
  status: RemoteAssistanceDeviceKeyStatus;
  fingerprint_sha256: string | null;
  enrolled_by_user_id: string;
  enrolled_by_name: string | null;
  enrolled_at: string;
  pending_expires_at: string;
  approved_by_user_id: string | null;
  approved_by_name: string | null;
  approved_at: string | null;
  revoked_by_user_id: string | null;
  revoked_by_name: string | null;
  revoked_at: string | null;
}

export interface RemoteAssistanceGrantDTO {
  id: string;
  installation_id: string;
  kind: RemoteAssistanceGrantKind;
  status: RemoteAssistanceGrantStatus;
  requested_by_user_id: string;
  requested_by_name: string | null;
  responded_by_user_id: string | null;
  responded_by_name: string | null;
  requested_at: string;
  expires_at: string;
  responded_at: string | null;
  revoked_at: string | null;
  consumed_at: string | null;
}

export interface RemoteAssistanceSessionDTO {
  id: string;
  installation_id: string;
  grant_id: string;
  status: RemoteAssistanceSessionStatus;
  duration_seconds: number;
  requested_by_user_id: string;
  requested_by_name: string | null;
  started_by_user_id: string | null;
  started_by_name: string | null;
  ended_by_user_id: string | null;
  ended_by_name: string | null;
  requested_at: string;
  request_expires_at: string;
  started_at: string | null;
  expires_at: string | null;
  ended_at: string | null;
  end_reason: RemoteAssistanceEndReason;
  next_sequence: number;
}

export interface RemoteAssistanceSessionListDTO {
  total: number;
  limit: number;
  offset: number;
  items: RemoteAssistanceSessionDTO[];
}

export interface RemoteAssistanceCommandDTO {
  command_id: string;
  session_id: string;
  sequence: number;
  type: RemoteAssistanceCommandType;
  module: RemoteAssistanceModule | null;
  status: RemoteAssistanceCommandStatus;
  issued_by_user_id: string;
  issued_at: string;
  resolved_by_user_id: string | null;
  resolved_at: string | null;
  rejection_reason_code: string | null;
}

export interface RemoteAssistanceRequestResultDTO {
  grant: RemoteAssistanceGrantDTO;
  session: RemoteAssistanceSessionDTO;
}

export interface RemoteAssistanceFrameDTO {
  blob: Blob;
  frame_id: string | null;
  sequence: number | null;
  width: number | null;
  height: number | null;
  received_at: string | null;
}

function finiteHeaderNumber(value: unknown): number | null {
  const number = Number(value);
  return Number.isFinite(number) && number >= 0 ? number : null;
}

/**
 * The complete endpoint surface intentionally lives in one object. Callers
 * cannot construct an arbitrary command body; every command passes through
 * the shared ERP-only allowlist first.
 */
export const remoteAssistance = {
  listDevices: (signal?: AbortSignal) =>
    api.get<RemoteAssistanceDeviceListDTO>('/remote-assistance/devices', { signal })
      .then((r) => r.data),
  listSessions: (
    params: {
      installation_id?: string;
      status?: RemoteAssistanceSessionStatus;
      limit?: number;
      offset?: number;
    } = {},
    signal?: AbortSignal,
  ) => api.get<RemoteAssistanceSessionListDTO>('/remote-assistance/sessions', {
    params,
    signal,
  }).then((r) => r.data),
  approveDeviceKey: (
    keyId: string,
    body: { approval_id: string; pairing_code: string },
  ) => api.post<RemoteAssistanceDeviceKeyAdminDTO>(
    `/remote-assistance/device-keys/${keyId}/approve`,
    body,
  ).then((r) => r.data),
  revokeDeviceKey: (keyId: string, revocationId: string) =>
    api.post<RemoteAssistanceDeviceKeyAdminDTO>(
      `/remote-assistance/device-keys/${keyId}/revoke`,
      { revocation_id: revocationId },
    ).then((r) => r.data),
  requestGrant: (body: {
    request_id: string;
    installation_id: string;
    grant_kind: RemoteAssistanceGrantKind;
    grant_ttl_seconds: number;
    session_ttl_seconds: number;
  }) => api.post<RemoteAssistanceRequestResultDTO>('/remote-assistance/requests', body)
    .then((r) => r.data),
  createSession: (body: {
    session_id: string;
    installation_id: string;
    grant_id: string;
    session_ttl_seconds: number;
  }) => api.post<RemoteAssistanceSessionDTO>('/remote-assistance/sessions', body)
    .then((r) => r.data),
  startSession: (sessionId: string, startId: string) =>
    api.post<RemoteAssistanceSessionDTO>(
      `/remote-assistance/sessions/${sessionId}/start`,
      { start_id: startId },
    ).then((r) => r.data),
  sendCommand: (
    sessionId: string,
    command: SafeRemoteAssistanceCommand,
    sequence: number,
    commandId: string,
    signal?: AbortSignal,
  ) => {
    const body: RemoteAssistanceCommandRequest = buildRemoteAssistanceCommand(
      command,
      sequence,
      commandId,
    );
    return api.post<RemoteAssistanceCommandDTO>(
      `/remote-assistance/sessions/${sessionId}/commands`,
      body,
      { signal },
    ).then((r) => r.data);
  },
  getCommand: (sessionId: string, commandId: string, signal?: AbortSignal) =>
    api.get<RemoteAssistanceCommandDTO>(
      `/remote-assistance/sessions/${sessionId}/commands/${commandId}`,
      { signal },
    ).then((r) => r.data),
  endSession: (sessionId: string, endId: string) =>
    api.post<RemoteAssistanceSessionDTO>(
      `/remote-assistance/sessions/${sessionId}/end`,
      { end_id: endId },
    ).then((r) => r.data),
  revokeGrant: (grantId: string, revokeId: string) =>
    api.post<RemoteAssistanceGrantDTO>(
      `/remote-assistance/grants/${grantId}/revoke`,
      { revoke_id: revokeId },
    ).then((r) => r.data),
  frame: (sessionId: string, signal?: AbortSignal) =>
    api.get<Blob>(`/remote-assistance/sessions/${sessionId}/frame`, {
      responseType: 'blob',
      signal,
    }).then((r): RemoteAssistanceFrameDTO => ({
      blob: r.data,
      frame_id: (r.headers?.['x-frame-id'] as string | undefined) ?? null,
      sequence: finiteHeaderNumber(r.headers?.['x-frame-sequence']),
      width: finiteHeaderNumber(r.headers?.['x-frame-width']),
      height: finiteHeaderNumber(r.headers?.['x-frame-height']),
      received_at: (r.headers?.['x-frame-received-at'] as string | undefined) ?? null,
    })),
};

export const settings = {
  getCompany: () => api.get<CompanyDTO>('/settings/company').then((r) => r.data),
  updateCompany: (body: Partial<CompanyDTO>) =>
    api.patch<CompanyDTO>('/settings/company', body).then((r) => r.data),
  getLoyaltyProgram: (signal?: AbortSignal) =>
    api.get<LoyaltyProgramDTO>('/settings/loyalty-program', { signal }).then((r) => r.data),
  publishLoyaltyProgram: (
    body: { expected_revision: number; rules: LoyaltyProgramRulesDTO },
    idempotencyKey: string,
  ) => api.put<LoyaltyProgramDTO>('/settings/loyalty-program', body, {
    headers: { 'Idempotency-Key': idempotencyKey },
  }).then((r) => r.data),
  getGoogleSheetsMirror: () =>
    api.get<GoogleSheetsMirrorStatusDTO>('/settings/google-sheets').then((r) => r.data),
  configureGoogleSheetsMirror: (body: {
    webhook_url: string;
    rotate_secret?: boolean;
    export_mode?: GoogleSheetsExportMode;
    summary_branch_id?: string;
    summary_start_date?: string;
  }) =>
    api.post<GoogleSheetsMirrorConfigureResultDTO>('/settings/google-sheets/configure', body)
      .then((r) => r.data),
  testGoogleSheetsMirror: () =>
    api.post<GoogleSheetsMirrorTestResultDTO>('/settings/google-sheets/test')
      .then((r) => r.data),
  retryGoogleSheetsMirror: () =>
    api.post<GoogleSheetsMirrorStatusDTO>('/settings/google-sheets/retry-quarantined')
      .then((r) => r.data),
  disconnectGoogleSheetsMirror: () =>
    api.delete<GoogleSheetsMirrorStatusDTO>('/settings/google-sheets').then((r) => r.data),

  listBranches: () => api.get<BranchDTO[]>('/settings/branches').then((r) => r.data),
  createBranch: (body: Partial<BranchDTO>, idempotencyKey: string) =>
    api.post<BranchDTO>('/settings/branches', body, {
      headers: { 'Idempotency-Key': idempotencyKey },
    }).then((r) => r.data),
  updateBranch: (id: string, body: Partial<BranchDTO>) =>
    api.patch<BranchDTO>(`/settings/branches/${id}`, body).then((r) => r.data),

  listTerminals: (branch_id?: string) =>
    api.get<TerminalDTO[]>('/settings/terminals', { params: branch_id ? { branch_id } : {} }).then((r) => r.data),
  createTerminal: (
    body: {
      branch_id: string;
      name: string;
      purpose: TerminalDTO['purpose'];
      device_id?: string;
    },
    idempotencyKey: string,
  ) => api.post<TerminalDTO>('/settings/terminals', body, {
    headers: { 'Idempotency-Key': idempotencyKey },
  }).then((r) => r.data),
  updateTerminal: (id: string, body: {
    name?: string;
    purpose?: TerminalDTO['purpose'];
    is_active?: boolean;
    device_id?: string | null;
  }) =>
    api.patch<TerminalDTO>(`/settings/terminals/${id}`, body).then((r) => r.data),
  deleteTerminal: (id: string) => api.delete(`/settings/terminals/${id}`),

  listExpenseCategories: () =>
    api.get<ExpenseCategoryDTO[]>('/settings/expense-categories').then((r) => r.data),
  createExpenseCategory: (body: { name: string; code?: string }) =>
    api.post<ExpenseCategoryDTO>('/settings/expense-categories', body).then((r) => r.data),
};

// Owner corrections are online commands; callers retain one exact action key/body.
export type TenderScopeDTO = 'payment' | 'daily' | 'history' | 'receipt_stock';
export interface PaymentTenderPreviewDTO {
  payment_id: string; order_id: string; invoice_no: string; branch_id: string;
  business_date: string; business_timezone: string; source_fingerprint: string; amount_minor: number;
  original_method: 'cash'; effective_method: 'upi'; before_cash_minor: number; before_upi_minor: number;
  after_cash_minor: number; after_upi_minor: number; total_change_minor: 0;
  evidence_kind: 'owner_attestation'; original_shift_record_unchanged: boolean;
}
export interface DailyTenderPreviewDTO {
  branch_id: string; business_date: string; business_timezone: string; source_fingerprint: string;
  recorded_cash_minor: number; recorded_upi_minor: number; recorded_total_minor: number;
  attestation_scope: 'cash_upi_only'; unchanged_other_rails: Record<string, number>;
  recorded_all_rails_total_minor: number; source_allocation: 'unallocated_owner_attestation'; physical_cash_count: false;
}
export interface PaymentTenderCommitDTO {payment_id: string; source_fingerprint: string; reason: string; evidence_reference?: string | null}
export interface DailyTenderCommitDTO {branch_id: string; business_date: string; source_fingerprint: string;
  actual_cash_minor: number; actual_upi_minor: number; reason: string; evidence_reference?: string | null}
export interface TenderReceiptDTO {
  id: string; receipt_reference: string; operation: 'payment_method_corrected' | 'daily_collections_reconciled' | 'daily_actuals_recorded';
  financial_effect: boolean; company_id: string; branch_id: string; business_date: string; business_timezone: string;
  recorded_by: string; recorded_at: string; reason: string; evidence_kind: string; evidence_reference: string | null;
  source_fingerprint: string; idempotency_key: string; source_allocation: string; total_difference_minor: number;
  payment_id: string | null; order_id: string | null; invoice_no: string | null; shift_id: string | null;
  original_method: string | null; effective_method: string | null; amount_minor: number | null;
  original_tendered_minor: number | null; original_change_minor: number | null; accounting_at: string | null;
  kind: 'applied' | 'unresolved' | null; before_cash_minor: number | null; before_upi_minor: number | null;
  actual_cash_minor: number | null; actual_upi_minor: number | null; cash_delta_minor: number | null; upi_delta_minor: number | null;
}
const tenderHeaders = (token: string, key?: string) => ({'X-Tender-Token': token, ...(key ? {'Idempotency-Key': key} : {})});
export const tenderCorrections = {
  unlock: (branch_id: string, scope: TenderScopeDTO, password: string) =>
    api.post<{token: string; history_token: string; expires_in: number}>('/finance/tender-corrections/unlock', {branch_id, scope, password}).then(r => r.data),
  preparePayment: (payment_id: string, token: string) =>
    api.post<PaymentTenderPreviewDTO>('/finance/tender-corrections/payment/prepare', {payment_id}, {headers: tenderHeaders(token)}).then(r => r.data),
  prepareDaily: (body: {branch_id: string; business_date: string}, token: string) =>
    api.post<DailyTenderPreviewDTO>('/finance/tender-corrections/daily/prepare', body, {headers: tenderHeaders(token)}).then(r => r.data),
  commitPayment: (body: PaymentTenderCommitDTO, key: string, token: string) =>
    api.post<TenderReceiptDTO>('/finance/tender-corrections/payment/commit', body, {headers: tenderHeaders(token,key)}).then(r => r.data),
  commitDaily: (body: DailyTenderCommitDTO, key: string, token: string) =>
    api.post<TenderReceiptDTO>('/finance/tender-corrections/daily/commit', body, {headers: tenderHeaders(token,key)}).then(r => r.data),
  history: (params: {branch_id: string; business_date?: string; payment_id?: string; limit?: number}, token: string) =>
    api.get<TenderReceiptDTO[]>('/finance/tender-corrections/history', {params, headers: tenderHeaders(token)}).then(r => r.data),
};
