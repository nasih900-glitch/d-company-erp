package cloud.dcompany.erp.core.sync

import androidx.room.withTransaction
import cloud.dcompany.erp.core.db.ErpDatabase
import cloud.dcompany.erp.core.db.HeldOrderCacheEntity
import cloud.dcompany.erp.core.db.HeldOrderPaymentState
import cloud.dcompany.erp.core.net.Order
import cloud.dcompany.erp.ui.screens.gaming.toHeldOrderCache
import cloud.dcompany.erp.ui.screens.gaming.SessionPosResult
import java.io.IOException
import kotlinx.coroutines.CancellationException

/** Once the order link is known, retries read the order without repeating the handoff. */
internal suspend fun resolveGamingPosDelivery(
    retained: SessionPosResult?,
    canReadOrders: Boolean,
    sourceShiftId: String?,
    sourceTerminalId: String?,
    send: suspend () -> SessionPosResult,
    retain: suspend (SessionPosResult) -> Unit,
    read: suspend (String) -> Order,
): SessionPosResult {
    val receipt = retained ?: send()
    check(receipt.orderId.isNotBlank() && receipt.amountMinor >= 0) { "Incomplete Gaming POS receipt." }
    if (!canReadOrders) return receipt.copy(order = null)
    val embedded = receipt.order
    if (embedded != null) {
        check(!sourceShiftId.isNullOrBlank() && !sourceTerminalId.isNullOrBlank() &&
            embedded.shiftId == sourceShiftId && embedded.terminalId == sourceTerminalId &&
            embedded.totalMinor == receipt.amountMinor && embedded.isVerifiedPosDetail(receipt.orderId)
        ) { "Gaming receipt does not match this POS order, shift or terminal." }
        return receipt
    }

    if (retained == null) retain(receipt)
    // The exact order GET on older servers enforces the caller's terminal and branch. A
    // refusal from this READ cannot turn the already confirmed financial write into a rejection.
    val order = try {
        read(receipt.orderId)
    } catch (cancelled: CancellationException) {
        throw cancelled
    } catch (failure: Exception) {
        throw IOException("The server confirmed this Gaming bill. Its POS detail is waiting to sync.", failure)
    }
    check(order.isVerifiedPosDetail(receipt.orderId)) { "Incomplete Gaming POS order detail." }
    return receipt.copy(order = order)
}

private fun Order.isVerifiedPosDetail(orderId: String): Boolean =
    id == orderId && status in setOf("held", "open", "paid", "void", "cancelled", "refunded") &&
        type.isNotBlank() && checkoutVersion > 0 && totalMinor >= 0 && paidMinor >= 0 &&
        (status != "held" || ((createdAt.isNotBlank() || !openedAt.isNullOrBlank()) && lines.isNotEmpty()))

/** Preserve newer local payment/edit evidence and publish both sides of a confirmed handoff atomically. */
internal suspend fun ErpDatabase.commitGamingPosDelivery(
    localSessionId: String,
    serverSessionId: String,
    receipt: SessionPosResult,
    priorHeld: HeldOrderCacheEntity?,
) = withTransaction {
    val held = heldOrderDao()
    receipt.order?.let { order ->
        val cached = held.orderForAlarm(order.id)
        // A competing payment, void or edit may have won after the network read started.
        if (cached == priorHeld && (cached == null || cached.checkoutVersion <= order.checkoutVersion)) {
            if (order.status != "held") {
                held.deleteById(order.id)
            } else if (held.paymentForTarget(order.id)?.syncState != HeldOrderPaymentState.SYNCED) {
                held.upsertAll(listOf(order.toHeldOrderCache()))
            }
        }
    }
    gamingDao().markSessionSent(localSessionId, receipt.orderId, receipt.amountMinor)
    gamingDao().markCachedSessionSent(serverSessionId, receipt.orderId, receipt.amountMinor)
}
