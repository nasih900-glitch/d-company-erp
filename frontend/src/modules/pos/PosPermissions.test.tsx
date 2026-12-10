// @vitest-environment happy-dom
import { act, Suspense } from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import type { Me } from '@/modules/auth/AuthContext';
import PosWorkspace from './PosWorkspace';
import LivePOSScreen from './LivePOSScreen';
import { clearOwnerWorkspaces } from '@/lib/owner-workspace';
import type { HeldOrdersResult, OrderDTO, OrderListItemDTO } from '@/lib/erp-api';
import { normalizePosRetryDraft, type PosRetryDraft } from '@/lib/retry-drafts';

const mocks = vi.hoisted(() => ({
  refreshOrders: undefined as undefined | (() => void), listHeld: vi.fn(), getSession: vi.fn(),
  me: null as Me | null, orders: vi.fn(), receipts: vi.fn(), create: vi.fn(), claim: vi.fn(), publish: vi.fn(), pay: vi.fn(), bundle: vi.fn(), void: vi.fn(), discount: vi.fn(), release: vi.fn(), getOrder: vi.fn(),
}));
vi.mock('@/modules/auth/AuthContext', () => ({ useAuth: () => ({ me: mocks.me, demo: false, terminalId: 'terminal', terminalReady: true, terminalOptions: [] }) }));
vi.mock('@/components/ui/Notifications', () => ({ useNotifications: () => ({ success: vi.fn(), info: vi.fn(), error: vi.fn(), warning: vi.fn() }) }));
vi.mock('@/lib/realtime', () => ({
  subscribeRealtime: (resource: string, listener: () => void) => {
    if (resource === 'orders') mocks.refreshOrders = listener;
    return () => { if (mocks.refreshOrders === listener) mocks.refreshOrders = undefined; };
  },
}));
vi.mock('@/hooks/useRealtimeRefresh', () => ({ useRealtimeRefresh: () => undefined }));
vi.mock('@/lib/erp-api', () => ({
  menu: {
    items: async () => [{ id: 'drink', name: 'Test Cola', sku: 'COLA', type: 'drink', category_id: 'drinks', is_available: true, base_price_minor: 1000, tax_rate: 0, hsn_code: null, price_includes_tax: false, variants: [], modifier_groups: [] }],
    categories: async () => [{ id: 'drinks', name: 'Drinks', is_gaming_centre_catalog: true }],
  },
  shifts: { list: async () => [{ id: 'shift', company_id: 'company', branch_id: 'branch', terminal_id: 'terminal', status: 'open', opened_by: 'actor', opened_at: '2026-11-07T08:00:00Z', opening_float_minor: 0, pos_collections_minor: 0, membership_collections_minor: 0, gross_collections_minor: 0 }] },
  orders: { list: mocks.orders, listHeld: mocks.listHeld, get: mocks.getOrder },
  receipts: { list: mocks.receipts },
  gaming: { listStations: async () => [], getSession: mocks.getSession },
  staff: { listUsers: async () => [] },
  customers: {}, memberships: {},
  captureCustomerDirectoryEvidence: vi.fn(),
  settings: { getLoyaltyProgram: async () => ({ company_id: 'company', revision: 1, rules: { minor_per_point: 1 } }) },
  pos: {
    createOrder: mocks.create, claimCheckout: mocks.claim, publishCheckout: mocks.publish, recordPayment: mocks.pay,
    recordPaymentBundle: mocks.bundle, voidOrder: mocks.void, applyDiscount: mocks.discount, releaseCheckout: mocks.release, getOrder: mocks.getOrder,
    receiptBusiness: async () => ({ brand_name: 'Test Shop', supplier_name: 'Test Shop', branch_name: 'Shop', address: null, gstin: null, gst_registration_type: 'unregistered', is_composition: false, fssai_license_no: null, trade_license_no: null, state_code: '32', timezone: 'Asia/Kolkata', upi_vpa: null }),
  },
}));

let root: Root, host: HTMLDivElement;
const identity: Me = {
  user_id: 'actor', company_id: 'company', branch_id: 'branch', name: 'Staff', email: 'staff@example.test',
  roles: ['auditor'], protected_access: false, audit_access: false, release_control_access: false,
  accessible_modules: ['pos', 'gaming'], effective_permissions: ['pos.read', 'gaming.read'],
};
beforeEach(() => {
  vi.clearAllMocks(); clearOwnerWorkspaces(); localStorage.clear(); localStorage.setItem('terminal_id', 'terminal');
  (globalThis as typeof globalThis & { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;
  Object.defineProperty(navigator, 'locks', { configurable: true, value: {
    request: (_name: string, _options: unknown, callback: (lock: { name: string }) => Promise<unknown>) => callback({ name: _name }),
  } });
  mocks.me = identity;
  mocks.listHeld.mockImplementation(async (): Promise<HeldOrdersResult> => ({
    rows: await mocks.orders(), warning: null,
  }));
  mocks.orders.mockResolvedValue([]); mocks.receipts.mockResolvedValue({ items: [], next_cursor: null, has_more: false });
  mocks.release.mockResolvedValue({});
  host = document.createElement('div'); document.body.append(host); root = createRoot(host);
});
afterEach(async () => { await act(async () => root.unmount()); host.remove(); localStorage.clear(); });
async function render(node: React.ReactNode, route = '/pos?resume=held') {
  await act(async () => { root.render(<MemoryRouter initialEntries={[route]}><Suspense fallback={<p>Loading workspace</p>}>{node}</Suspense></MemoryRouter>); });
}
async function clickText(text: string) {
  const button = [...document.querySelectorAll('button')].find((element) => element.textContent?.trim().includes(text));
  expect(button, text).toBeDefined();
  await act(async () => button?.click());
}
function expectNoMutation() {
  for (const mutation of [mocks.create, mocks.claim, mocks.publish, mocks.pay, mocks.bundle, mocks.void]) expect(mutation).not.toHaveBeenCalled();
}

it('Viewer route mounts receipt operations and never mounts checkout, claim or payment effects', async () => {
  preparedBill(false);
  mocks.me = identity;
  await import('./OrdersAndShiftsScreen');
  await render(<PosWorkspace />);
  expect(host.textContent).toContain('Operations');
  expect(host.textContent).not.toContain('POS · Live');
  expect(mocks.receipts).toHaveBeenCalled();
  expectNoMutation();
});

it('explicit empty permissions cannot mount live checkout despite an Owner title and protected flag', async () => {
  mocks.me = { ...identity, roles: ['owner'], protected_access: true, effective_permissions: [] };
  await import('./OrdersAndShiftsScreen'); await render(<PosWorkspace />);
  expect(host.textContent).not.toContain('POS · Live');
  expectNoMutation();
});

it('Store Staff live POS can build a sale and edit manual discounts while queued POS void is absent', async () => {
  mocks.me = { ...identity, roles: ['store_staff'], effective_permissions: ['pos.read', 'pos.write', 'pos.discount.large', 'pos.shift.open', 'pos.shift.close', 'gaming.read', 'gaming.write', 'menu.read'] };
  mocks.orders.mockResolvedValue([{ id: 'held', status: 'held', source_label: 'Gaming table', total_minor: 1000, items_count: 1, created_at: new Date().toISOString(), held_at: new Date().toISOString() }]);
  await render(<LivePOSScreen />);
  expect(host.textContent).toContain('POS · Live');
  expect(host.textContent).not.toContain('NaN');
  await clickText('Test Cola');
  expect(document.querySelector('[aria-label="Increase Test Cola quantity"]')).not.toBeNull();
  expect(document.querySelector('[aria-label="Custom discount amount in rupees"]')).not.toBeNull();
  await clickText('Incoming orders');
  expect(host.textContent).toContain('Gaming table');
  expect(document.querySelector('button[title="Void this queued order with a reason"]')).toBeNull();
  expect(mocks.void).not.toHaveBeenCalled();
});

function gamingBill(id: string): OrderListItemDTO {
  return {
    id, invoice_no: null, type: 'session', status: 'held', table_id: null,
    source_label: id, total_minor: 1000, items_count: 1, customer_name: null,
    created_at: new Date().toISOString(), held_at: null, checkout_version: 1,
    paid_minor: 0, refundable_minor: 0, pending_refund_minor: 0, payment_methods: [],
  };
}

function canUseRegister() {
  mocks.me = { ...identity, roles: ['store_staff'], effective_permissions: ['pos.read', 'pos.write', 'menu.read'] };
}

it.each(['success', 'failure'])('keeps the new Gaming bill when an older queue refresh finishes with %s', async (outcome) => {
  canUseRegister();
  await render(<LivePOSScreen />);
  let resolveOld!: (rows: OrderListItemDTO[]) => void;
  let rejectOld!: (error: Error) => void;
  mocks.orders.mockReturnValueOnce(new Promise<OrderListItemDTO[]>((resolve, reject) => {
    resolveOld = resolve;
    rejectOld = reject;
  }));
  await clickText('Incoming orders');
  expect(mocks.refreshOrders).toBeTypeOf('function');
  mocks.orders.mockResolvedValueOnce([gamingBill('Newly sent PS5 bill')]);
  await act(async () => { mocks.refreshOrders!(); });
  await act(async () => {
    if (outcome === 'success') resolveOld([gamingBill('Superseded bill')]);
    else rejectOld(new Error('Superseded refresh failed'));
  });
  expect(host.textContent).toContain('Newly sent PS5 bill');
  expect(host.textContent).not.toContain('Superseded');
  expect(host.textContent).not.toContain('Retry queue');
  expectNoMutation();
});

it('keeps previously seen bills during a partial refresh, drops paid rows after a full refresh, and excludes private drafts', async () => {
  canUseRegister();
  const previous = gamingBill('Previously seen bill');
  const incoming = gamingBill('New incoming bill');
  const privateDraft = { ...gamingBill('Private open draft'), status: 'open' };
  mocks.listHeld.mockResolvedValue({ rows: [previous], warning: null });
  await render(<LivePOSScreen />);
  await clickText('Incoming orders');
  expect(host.textContent).toContain(previous.id);
  mocks.listHeld.mockResolvedValueOnce({ rows: [incoming, privateDraft], warning: 'Only the first page loaded' });
  await act(async () => { mocks.refreshOrders!(); });
  expect(host.textContent).toContain(incoming.id);
  expect(host.textContent).toContain(previous.id);
  expect(host.textContent).toContain('Only the first page loaded');
  expect(host.textContent).not.toContain(privateDraft.id);
  mocks.listHeld.mockResolvedValueOnce({ rows: [incoming], warning: null });
  await act(async () => { mocks.refreshOrders!(); });
  expect(host.textContent).not.toContain(previous.id);
  expect(host.textContent).not.toContain('Retry queue');
  expect(host.textContent).toContain(incoming.id);
  expectNoMutation();
});

it('does not merge bills from the previous cashier into a new cashier’s partial queue', async () => {
  canUseRegister();
  const oldBill = gamingBill('First cashier bill');
  mocks.listHeld.mockResolvedValue({ rows: [oldBill], warning: null });
  await render(<LivePOSScreen />);
  await clickText('Incoming orders');
  expect(host.textContent).toContain(oldBill.id);
  let finishOld!: (result: HeldOrdersResult) => void;
  mocks.listHeld.mockReturnValueOnce(new Promise<HeldOrdersResult>((resolve) => { finishOld = resolve; }));
  await act(async () => { mocks.refreshOrders!(); });
  mocks.me = { ...mocks.me!, user_id: 'second-cashier' };
  const nextBill = gamingBill('Second cashier bill');
  mocks.listHeld.mockResolvedValue({ rows: [nextBill], warning: 'Partial queue' });
  await render(<LivePOSScreen />);
  await act(async () => { finishOld({ rows: [oldBill], warning: null }); });
  expect(host.textContent).toContain(nextBill.id);
  expect(host.textContent).toContain('Partial queue');
  expect(host.textContent).not.toContain(oldBill.id);
  expectNoMutation();
});

function preparedBill(held: boolean) {
  mocks.me = { ...identity, roles: ['store_staff'], effective_permissions: ['pos.read', 'pos.write', 'pos.discount.large', 'pos.shift.open', 'pos.shift.close', 'gaming.read', 'gaming.write', 'menu.read'] };
  const order: OrderDTO = {
    id: 'prepared', invoice_no: null, fiscal_year: null, status: 'held', type: 'takeaway', table_id: null, source_label: 'Prepared test bill',
    subtotal_minor: 1000, discount_minor: 0, manual_discount_minor: 0, points_redeemed_minor: 0, points_redeemed: 0,
    cgst_minor: 0, sgst_minor: 0, igst_minor: 0, cess_minor: 0, tax_minor: 0, round_off_minor: 0, tip_minor: 0,
    total_minor: 1000, paid_minor: 0, due_minor: 1000, free_gaming_minutes_applied: 0, free_hookah_count_applied: 0,
    delivery_via: null, place_of_supply_state_code: '32', customer_name: null, customer_phone: null, customer_gstin: null, customer_state_code: null,
    opened_at: new Date().toISOString(), closed_at: null, invoice_issued_at: null, held_at: new Date().toISOString(), checkout_version: 1,
    lines: [{ menu_item_id: 'drink', variant_id: null, modifiers: null, name: 'Test Cola', sku: 'COLA', hsn_or_sac: '2202', qty: 1,
      unit_price_minor: 1000, line_total_minor: 1000, taxable_value_minor: 1000, tax_rate: 0, cgst_minor: 0, sgst_minor: 0, igst_minor: 0, note: null }],
  };
  mocks.getOrder.mockResolvedValue(order);
  mocks.claim.mockResolvedValue({ order_id: order.id, claim_token: 'fresh-claim', expires_at: new Date(Date.now() + 600_000).toISOString(), order_total_minor: 1000, due_minor: 1000, paid_minor: 0, order_version: 1 });
  const snapshot = { shiftId: 'shift', cart: [], orderType: 'takeaway' as const, deliveryVia: 'inhouse' as const, deliveryStateCode: '32', customerName: '', customerPhone: '', customerDirectoryEvidenceCaptured: true as const };
  const draft: PosRetryDraft = {
    version: 2, shiftId: 'shift', cart: [], orderType: 'takeaway', deliveryVia: 'inhouse', deliveryStateCode: '32', customerName: '', customerPhone: '',
    resumingOrderId: held ? order.id : undefined,
    retry: { key: 'saved-attempt', phase: 'awaiting_payment', paymentMethod: 'card', pendingOrderId: order.id, resumingOrderId: held ? order.id : undefined,
      orderTotalMinor: 1000, paymentAmountMinor: 1000, checkoutClaimRequired: true,
      checkoutClaimToken: 'saved-claim', checkoutClaimOrderVersion: 1, checkoutClaimExpiresAt: new Date(Date.now() + 600_000).toISOString(), snapshot },
  };
  expect(normalizePosRetryDraft(draft)?.retry?.key).toBe('saved-attempt');
  localStorage.setItem('pos-draft:company:branch:actor:terminal', JSON.stringify(draft));
  return order;
}

it.each(['match', 'open-draft', 'other-session', 'other-shift'])('verifies an exact Gaming link beyond a capped queue (%s)', async (scenario) => {
  const order = preparedBill(false);
  const draftKey = 'pos-draft:company:branch:actor:terminal';
  localStorage.removeItem(draftKey);
  const target = { ...order, id: 'sent-bill', type: 'session', status: scenario === 'open-draft' ? 'open' : 'held' };
  mocks.getOrder.mockResolvedValue(target);
  mocks.getSession.mockResolvedValue({
    order_id: scenario === 'other-session' ? 'other-bill' : target.id,
    shift_id: scenario === 'other-shift' ? 'other-shift' : 'shift',
  });
  mocks.listHeld.mockResolvedValue({ rows: [gamingBill('visible-bill')], warning: 'Legacy capped list' });
  await render(<LivePOSScreen />, '/pos?incoming=sent-bill&session=session&shift=shift&terminal=terminal');
  expect(mocks.getOrder).toHaveBeenCalledWith('sent-bill');
  expect(mocks.getSession).toHaveBeenCalledExactlyOnceWith('session');
  if (scenario !== 'match') {
    await act(async () => { mocks.refreshOrders!(); });
    expect(mocks.getOrder).toHaveBeenCalledTimes(1);
  }
  const draft = JSON.parse(localStorage.getItem(draftKey) ?? '{}') as PosRetryDraft;
  if (scenario === 'match') expect(draft.resumingOrderId).toBe(target.id);
  else expect(draft.resumingOrderId).toBeFalsy();
  expectNoMutation();
});

it('discards a delayed exact bill lookup after staff leave the register', async () => {
  const base = preparedBill(false);
  const draftKey = 'pos-draft:company:branch:actor:terminal';
  localStorage.removeItem(draftKey);
  const target: OrderDTO = { ...base, id: 'delayed-order', type: 'session' };
  let finishLookup!: (order: OrderDTO) => void;
  mocks.getOrder.mockReturnValueOnce(new Promise<OrderDTO>((resolve) => { finishLookup = resolve; }));
  mocks.listHeld.mockResolvedValue({ rows: [], warning: 'Legacy capped list' });
  await render(<LivePOSScreen />, '/pos?incoming=delayed-order&session=session&shift=shift&terminal=terminal');
  expect(mocks.getOrder).toHaveBeenCalledWith(target.id);
  await render(<p>Left the register</p>);
  await act(async () => { finishLookup(target); });
  expect(mocks.getSession).not.toHaveBeenCalled();
  const draft = JSON.parse(localStorage.getItem(draftKey) ?? '{}') as PosRetryDraft;
  expect(draft.resumingOrderId).toBeFalsy();
  expectNoMutation();
});

it('Store Staff can cancel a held payment by releasing its claim without POS void authority', async () => {
  preparedBill(true); await render(<LivePOSScreen />);
  expect(document.body.textContent).toContain('Recover checkout');
  await clickText('No payment · Cancel');
  await clickText('Cancel bill');
  expect(mocks.release).toHaveBeenCalledWith('prepared', 'fresh-claim');
  expect(mocks.void).not.toHaveBeenCalled();
  expect(mocks.pay).not.toHaveBeenCalled();
  expect(document.querySelector('[role="dialog"]')).toBeNull();
});

it('discarding a saved direct bill requires Owner review and preserves the attempt for Store Staff', async () => {
  preparedBill(false); await render(<LivePOSScreen />);
  expect(document.body.textContent).toContain('Recover checkout');
  expect(document.querySelector('[role="dialog"]')?.textContent).toContain('An Owner must review it to discard the unpaid bill');
  expect([...document.querySelectorAll('button')].some((button) => /No payment · Cancel|Cancel bill|Cancel prepared bill/.test(button.textContent ?? ''))).toBe(false);
  expect(mocks.void).not.toHaveBeenCalled();
  expect(mocks.pay).not.toHaveBeenCalled();
  const retained = JSON.parse(localStorage.getItem('pos-draft:company:branch:actor:terminal') ?? '{}') as PosRetryDraft;
  expect(retained.retry?.key).toBe('saved-attempt');
  expect(retained.retry?.pendingOrderId).toBe('prepared');
});
