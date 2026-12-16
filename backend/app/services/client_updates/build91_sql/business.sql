SELECT jsonb_build_object('schema_version', 1)
    || to_jsonb(b0)
    || to_jsonb(b1)
    || to_jsonb(b2)
    || to_jsonb(b3)
    || to_jsonb(b4)
    || to_jsonb(b5)
    || to_jsonb(b6)
    || to_jsonb(b7)
    || to_jsonb(b8)
FROM
(
SELECT
    count(*) FILTER (WHERE status = 'open') AS open_shifts,
    count(*) FILTER (
        WHERE status NOT IN ('open', 'closed', 'reconciled')
    ) AS invalid_shift_statuses
FROM shifts
) b0
CROSS JOIN
(
SELECT
    count(*) FILTER (WHERE status IN ('open', 'held')) AS open_or_held_orders,
    count(*) FILTER (
        WHERE status NOT IN ('open', 'paid', 'void', 'refunded', 'held')
    ) AS invalid_order_statuses
FROM orders
) b1
CROSS JOIN
(
SELECT count(*) AS unacknowledged_kitchen_cancellations
FROM order_lines AS line
JOIN orders AS order_row ON order_row.id = line.order_id
WHERE line.kitchen_released_at IS NOT NULL
  AND line.voided_at IS NOT NULL
  AND line.kitchen_void_acknowledged_at IS NULL
) b2
CROSS JOIN
(
SELECT
    count(*) FILTER (
        WHERE status IN ('active', 'paused')
    ) AS active_or_paused_gaming_sessions,
    count(*) FILTER (
        WHERE status = 'ended' AND order_id IS NULL
    ) AS ended_gaming_awaiting_pos_or_void,
    count(*) FILTER (
        WHERE status NOT IN ('active', 'paused', 'ended', 'cancelled')
    ) AS invalid_gaming_session_statuses
FROM gaming_sessions
) b3
CROSS JOIN
(
SELECT count(*) AS unresolved_pos_refund_requests
FROM pos_refund_requests AS request
WHERE NOT EXISTS (
        SELECT 1 FROM refunds AS refund WHERE refund.request_id = request.id
    )
  AND NOT EXISTS (
        SELECT 1
        FROM pos_refund_withdrawals AS withdrawal
        WHERE withdrawal.refund_request_id = request.id
    )
) b4
CROSS JOIN
(
SELECT count(*) AS unresolved_membership_payment_requests
FROM membership_payment_requests AS request
WHERE NOT EXISTS (
        SELECT 1
        FROM membership_payments AS payment
        WHERE payment.request_id = request.id
    )
  AND NOT EXISTS (
        SELECT 1
        FROM membership_payment_request_resolutions AS resolution
        WHERE resolution.request_id = request.id
    )
) b5
CROSS JOIN
(
SELECT count(*) AS unresolved_membership_refunds
FROM membership_refunds AS refund
WHERE NOT EXISTS (
        SELECT 1
        FROM membership_refund_settlements AS settlement
        WHERE settlement.refund_id = refund.id
    )
  AND NOT EXISTS (
        SELECT 1
        FROM membership_refund_resolutions AS resolution
        WHERE resolution.refund_id = refund.id
    )
) b6
CROSS JOIN
(
SELECT count(*) AS unresolved_membership_refund_recoveries
FROM membership_refund_attempt_recoveries AS recovery
WHERE NOT EXISTS (
    SELECT 1
    FROM membership_refund_attempt_resolutions AS resolution
    WHERE resolution.recovery_id = recovery.id
)
) b7
CROSS JOIN
(
SELECT
    count(*) FILTER (
        WHERE status = 'pending'
    ) AS google_sheets_pending_deliveries,
    count(*) FILTER (
        WHERE status = 'leased'
    ) AS google_sheets_leased_deliveries,
    count(*) FILTER (
        WHERE status = 'quarantined'
    ) AS google_sheets_quarantined_deliveries
FROM google_sheets_deliveries
) b8;
