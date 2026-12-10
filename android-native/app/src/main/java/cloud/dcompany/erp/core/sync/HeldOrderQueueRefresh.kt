package cloud.dcompany.erp.core.sync

import cloud.dcompany.erp.core.db.HeldOrderCacheEntity
import cloud.dcompany.erp.core.net.OrderListItem
import kotlinx.coroutines.CancellationException

internal const val HELD_ORDER_PAGE_SIZE = 500

internal data class HeldOrderPage(val rows: List<OrderListItem>, val supportsPaging: Boolean, val next: String?)

internal class IncompleteHeldOrderQueue(message: String) : Exception(message)

internal data class HeldOrderQueueSnapshot(val rows: List<HeldOrderCacheEntity>, val warning: String? = null)

internal suspend fun readHeldOrderPages(fetch: suspend (String?) -> HeldOrderPage): HeldOrderQueueSnapshot {
    val received = linkedMapOf<String, HeldOrderCacheEntity>()
    val seenCursors = mutableSetOf<String>()
    var cursor: String? = null
    fun partial(message: String = "The held bill list is incomplete. Saved bills were kept. Refresh POS to check the remaining bills.") =
        HeldOrderQueueSnapshot(received.values.toList(), message)
    while (true) {
        val page = try {
            fetch(cursor)
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (failure: Exception) {
            if (cursor == null) throw failure
            return partial()
        }
        if (page.rows.size > HELD_ORDER_PAGE_SIZE) return partial()
        for (row in page.rows) {
            if (row.id.isBlank() || row.status != "held" || row.id in received) return partial()
            received[row.id] = HeldOrderCacheEntity(
                id = row.id, invoiceNo = row.invoiceNo, type = row.type, sourceLabel = row.sourceLabel,
                totalMinor = row.totalMinor, paidMinor = row.paidMinor, itemsCount = row.itemsCount,
                customerName = row.customerName, createdAt = row.createdAt, heldAt = row.heldAt,
                checkoutVersion = row.checkoutVersion,
            )
        }
        if (!page.supportsPaging) {
            // Build 90's endpoint silently caps a list. Show what it returned,
            // but only a short first page proves absent bills may be removed.
            if (cursor != null) return partial()
            if (page.rows.size >= HELD_ORDER_PAGE_SIZE) {
                return partial("This server returned its limit of $HELD_ORDER_PAGE_SIZE held bills. Other saved bills were kept.")
            }
            return HeldOrderQueueSnapshot(received.values.toList())
        }
        val next = page.next ?: return HeldOrderQueueSnapshot(received.values.toList())
        if (next.isBlank() || page.rows.isEmpty() || !seenCursors.add(next)) return partial()
        cursor = next
    }
}

/** A failure fetching paid/refunded history must never suppress an independently readable held queue. */
internal suspend fun refreshOrderWorkspaces(held: suspend () -> Unit, refundHistory: suspend () -> Unit) {
    val heldFailure = try {
        held()
        null
    } catch (cancelled: CancellationException) {
        throw cancelled
    } catch (failure: Exception) {
        failure
    }
    try {
        refundHistory()
    } catch (cancelled: CancellationException) {
        throw cancelled
    } catch (failure: Exception) {
        if (heldFailure == null) throw failure
        heldFailure.addSuppressed(failure)
    }
    if (heldFailure != null) throw heldFailure
}
