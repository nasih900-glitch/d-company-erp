import { beforeEach, describe, expect, it, vi } from 'vitest';

import { api } from './api';
import { orders } from './erp-api';

vi.mock('./api', () => ({ api: { get: vi.fn() } }));

describe('incoming bill pagination', () => {
  const get = vi.mocked(api.get);
  const first = Array.from({ length: 500 }, (_, index) => ({ id: String(index), status: 'held' }));
  const pageHeaders = { 'x-held-orders-page': '1' };
  const nextHeaders = { ...pageHeaders, 'x-next-held-order-cursor': 'opaque==.token' };
  beforeEach(() => get.mockReset());

  it('finds a newly sent bill after the oldest 500, forwards the opaque cursor and deduplicates moved rows', async () => {
    const updated = { ...first[0], total_minor: 1200 };
    const gaming = { id: 'sent-from-gaming', status: 'held' };
    get.mockResolvedValueOnce({ data: first, headers: nextHeaders })
      .mockResolvedValueOnce({ data: [updated, gaming], headers: pageHeaders });
    const result = await orders.listHeld(() => true);
    expect(result.warning).toBeNull();
    expect(result.rows).toHaveLength(501);
    expect(result.rows.at(-1)).toEqual(gaming);
    expect(result.rows[0]).toEqual(updated);
    expect(get.mock.calls).toEqual([
      ['/pos/orders', { params: { limit: 500, status: ['held'] } }],
      ['/pos/orders', { params: { limit: 500, status: ['held'], held_cursor: 'opaque==.token' } }],
    ]);
  });

  it('distinguishes a capped legacy list from an exactly full and complete cursor-aware list', async () => {
    get.mockResolvedValueOnce({ data: first, headers: {} })
      .mockResolvedValueOnce({ data: first, headers: pageHeaders })
      .mockResolvedValueOnce({ data: [], headers: {} });
    expect((await orders.listHeld(() => true)).warning).toMatch(/partial/i);
    expect((await orders.listHeld(() => true)).warning).toBeNull();
    expect(await orders.listHeld(() => true)).toEqual({ rows: [], warning: null });
    expect(get).toHaveBeenCalledTimes(3);
  });

  it('returns verified pages when a continuation fails or the server repeats a cursor', async () => {
    get.mockResolvedValueOnce({ data: first, headers: nextHeaders }).mockRejectedValueOnce(new Error('offline'))
      .mockResolvedValueOnce({ data: first, headers: nextHeaders })
      .mockResolvedValueOnce({ data: [first[0]], headers: nextHeaders });
    for (let i = 0; i < 2; i++) {
      const result = await orders.listHeld(() => true);
      expect(result.warning).toBeTruthy();
      expect(result.rows).toEqual(first);
    }
    expect(get).toHaveBeenCalledTimes(4);
  });

  it('skips further pages if a different terminal or refresh supersedes the request', async () => {
    let current = true;
    get.mockImplementationOnce(async () => {
      current = false;
      return { data: first, headers: nextHeaders };
    });
    await orders.listHeld(() => current);
    expect(get).toHaveBeenCalledTimes(1);
  });
});
