package cloud.dcompany.erp.core.sync

import cloud.dcompany.erp.core.net.ApiException
import cloud.dcompany.erp.core.net.Order
import cloud.dcompany.erp.core.net.OrderLine
import cloud.dcompany.erp.ui.screens.gaming.SessionPosResult
import kotlinx.coroutines.runBlocking
import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class GamingPosDeliveryTest {
    private val order = Order(
        id = "bill", openedAt = "2026-12-10T10:00:00Z", status = "held", type = "session",
        shiftId = "shift", terminalId = "pad", totalMinor = 8000, lines = listOf(OrderLine(name = "Game")),
    )
    private val receipt = SessionPosResult(order.id, order.totalMinor, order)

    @Test fun olderAndExtendedWireReceiptsDecodeWithTheirAuthoritativeTimestamps() {
        val old = Json.decodeFromString<SessionPosResult>("""{"order_id":"bill","amount_minor":8000}""")
        assertEquals(receipt.copy(order = null), old)
        val extended = Json.decodeFromString<SessionPosResult>("""{
            "order_id":"bill","amount_minor":8000,
            "order":{"id":"bill","opened_at":"2026-12-10T10:00:00Z","status":"held","type":"session",
                "shift_id":"shift","terminal_id":"pad","total_minor":8000,"lines":[{"name":"Game"}]}
        }""")
        assertEquals(receipt, extended)
    }

    @Test fun validatedEmbeddedReceiptRequiresNoSecondNetworkRead() = runBlocking {
        val actual = resolveGamingPosDelivery(null, true, "shift", "pad", { receipt },
            { throw AssertionError("the receipt can commit atomically") }, { throw AssertionError("extra GET") })
        assertEquals(receipt, actual)
    }

    @Test fun lostOldServerOrderReadRetriesByRetainedIdWithoutAnotherHandoff() = runBlocking {
        val oldReceipt = receipt.copy(order = null)
        var saved: SessionPosResult? = null
        var sends = 0
        val first = runCatching {
            resolveGamingPosDelivery(null, true, "shift", "pad", { sends++; oldReceipt }, { saved = it },
                { throw ApiException("temporarily unavailable", 503) })
        }
        assertTrue(first.isFailure)
        assertTrue(mustReplayUnconfirmedWrite(first.exceptionOrNull() as Exception))
        assertEquals(oldReceipt, saved)
        val alreadyPaid = order.copy(status = "paid", checkoutVersion = 2, totalMinor = 7500, paidMinor = 7500)
        val result = resolveGamingPosDelivery(saved, true, "shift", "pad", { sends++; oldReceipt },
            { throw AssertionError("receipt already retained") }, { id -> assertEquals(order.id, id); alreadyPaid })
        assertEquals(1, sends)
        assertEquals(alreadyPaid, result.order)
    }

    @Test fun invalidSummaryOrWrongEmbeddedOrderNeverConfirmsDelivery() = runBlocking {
        listOf(
            receipt.copy(orderId = " "), receipt.copy(amountMinor = -1),
            receipt.copy(order = order.copy(id = "different")), receipt.copy(order = order.copy(totalMinor = 7900)),
            receipt.copy(order = order.copy(terminalId = "other")), receipt.copy(order = order.copy(shiftId = null)),
            receipt.copy(order = order.copy(status = "")), receipt.copy(order = order.copy(lines = emptyList())),
        ).forEach { invalid ->
            assertTrue(runCatching {
                resolveGamingPosDelivery(null, true, "shift", "pad", { invalid },
                    { throw AssertionError("did not expect retain") }, { throw AssertionError("did not expect fallback read") })
            }.exceptionOrNull() is IllegalStateException)
        }
    }

    @Test fun cashierWithoutPosReadNeverFetchesOrCachesOrderDetails() = runBlocking {
        val result = resolveGamingPosDelivery(null, false, "shift", "pad", { receipt },
            { throw AssertionError("unexpected retain") }, { throw AssertionError("unauthorized GET") })
        assertEquals(receipt.copy(order = null), result)
    }
}
