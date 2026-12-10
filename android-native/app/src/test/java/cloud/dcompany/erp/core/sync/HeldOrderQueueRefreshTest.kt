package cloud.dcompany.erp.core.sync

import cloud.dcompany.erp.core.net.OrderListItem
import java.io.IOException
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertThrows
import org.junit.Test

class HeldOrderQueueRefreshTest {
    private fun bill(index: Int) = OrderListItem(id = index.toString(), type = "session", status = "held")

    @Test
    fun legacyFullPageIsVisibleWithoutTreatingMissingBillsAsPaid() = runBlocking {
        val result = readHeldOrderPages { cursor ->
            assertNull(cursor)
            HeldOrderPage((1..HELD_ORDER_PAGE_SIZE).map(::bill), supportsPaging = false, next = null)
        }
        assertEquals(HELD_ORDER_PAGE_SIZE, result.rows.size)
        assertNotNull(result.warning)
        assertNull(readHeldOrderPages { HeldOrderPage(listOf(bill(1)), false, null) }.warning)
    }

    @Test
    fun completeKeysetResultIncludesEveryPageAndRecognizesAnExactFinalPage() = runBlocking {
        val calls = mutableListOf<String?>()
        val result = readHeldOrderPages { cursor ->
            calls += cursor
            if (cursor == null) HeldOrderPage((1..500).map(::bill), true, "second")
            else HeldOrderPage((501..1000).map(::bill), true, null)
        }
        assertEquals(listOf(null, "second"), calls)
        assertNull(result.warning)
        assertEquals((1..1000).map { it.toString() }, result.rows.map { it.id })
    }

    @Test
    fun failedLaterPageKeepsKnownBillsAndCancellationStillPropagates() = runBlocking {
        val result = readHeldOrderPages {
            if (it != null) throw IOException("offline")
            HeldOrderPage(listOf(bill(1)), true, "next")
        }
        assertEquals(listOf("1"), result.rows.map { it.id })
        assertNotNull(result.warning)
        assertThrows(CancellationException::class.java) {
            runBlocking {
                readHeldOrderPages {
                    if (it != null) throw CancellationException("scope changed")
                    HeldOrderPage(listOf(bill(1)), true, "next")
                }
            }
        }
        Unit
    }

    @Test
    fun repeatedCursorOrDuplicateOrderCannotTriggerAuthoritativeDeletion() = runBlocking {
        val repeated = readHeldOrderPages { cursor ->
            HeldOrderPage(listOf(bill(if (cursor == null) 1 else 2)), true, "same")
        }
        assertNotNull(repeated.warning)
        val duplicate = readHeldOrderPages { cursor ->
            HeldOrderPage(listOf(bill(1)), true, if (cursor == null) "next" else null)
        }
        assertNotNull(duplicate.warning)
        assertEquals(1, duplicate.rows.size)
    }

    @Test
    fun heldBillsAndRefundableHistoryAreFetchedIndependently() {
        val calls = mutableListOf<String>()
        assertThrows(IOException::class.java) {
            runBlocking {
                refreshOrderWorkspaces({ calls += "held" }, { calls += "refunds"; throw IOException("paid history") })
            }
        }
        assertEquals(listOf("held", "refunds"), calls)
        calls.clear()
        assertThrows(IOException::class.java) {
            runBlocking {
                refreshOrderWorkspaces({ calls += "held"; throw IOException("held queue") }, { calls += "refunds" })
            }
        }
        assertEquals(listOf("held", "refunds"), calls)
    }
}
