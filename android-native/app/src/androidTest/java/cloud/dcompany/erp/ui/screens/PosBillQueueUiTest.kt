package cloud.dcompany.erp.ui.screens

import androidx.compose.material3.MaterialTheme
import androidx.compose.ui.test.assertIsNotEnabled
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import cloud.dcompany.erp.core.db.HeldOrderCacheEntity
import cloud.dcompany.erp.core.db.PosReceiptEntity
import cloud.dcompany.erp.core.db.PosReceiptSource
import org.junit.Assert.assertEquals
import org.junit.Rule
import org.junit.Test

class PosBillQueueUiTest {
    @get:Rule val compose = createComposeRule()

    private val held = HeldOrderCacheEntity(
        id = "held-order", invoiceNo = "INV-1", type = "gaming", sourceLabel = "Station One",
        totalMinor = 8_000, paidMinor = 2_000, itemsCount = 1, customerName = null,
        createdAt = "2026-01-01T12:00:00Z", heldAt = null,
    )

    private val receipt = PosReceiptEntity(
        receiptId = "receipt", orderId = "settled-order", paymentId = "payment", shiftId = "shift",
        sourceKind = PosReceiptSource.DIRECT, sourceLabel = "Counter sale", customerName = null,
        customerPhone = null, orderNote = null, subtotalMinor = 5_000, discountMinor = 0, taxMinor = 0,
        roundOffMinor = 0, totalMinor = 5_000, dueBeforePaymentMinor = 5_000, method = "upi",
        amountMinor = 5_000, billAmountMinor = 5_000, tipMinor = 0, tenderedMinor = null,
        changeMinor = null, refExternal = null, paidAt = null, orderStatus = "paid",
        invoiceNo = "INV-2", fiscalYear = null, invoiceIssuedAt = null, linesJson = "[]",
        createdAtMillis = 1L, acknowledgedAtMillis = 2L,
    )

    @Test
    fun offlineHeldBillIsBlockedButTheReceiptAndRecoveryCanBeOpened() {
        val actions = mutableListOf<String>()
        compose.setContent {
            MaterialTheme {
                PosBillQueue(
                    state = PosUiState(online = false, heldOrders = listOf(held), pendingCount = 1),
                    receipts = listOf(receipt), blockedReason = "Reconnect to verify the bill.",
                    overdueOrderIds = emptySet(), onSelectHeld = { actions += it.id },
                    onOpenReceipt = { actions += it.receiptId }, onOpenRecovery = { actions += "recovery" },
                    onDismissFocus = {},
                )
            }
        }
        compose.onNodeWithText("Station One").assertIsNotEnabled()
        compose.onNodeWithText("Reconnect to verify the bill.").assertExists()
        compose.onNodeWithText("Counter sale").performClick()
        compose.onNodeWithText("Review saved payments").performClick()
        compose.runOnIdle { assertEquals(listOf("receipt", "recovery"), actions) }
    }

    @Test
    fun openingAnUnpaidBillOnlyRequestsReviewForItsOrderId() {
        val actions = mutableListOf<String>()
        compose.setContent {
            MaterialTheme {
                PosBillQueue(
                    state = PosUiState(online = true, heldOrders = listOf(held)),
                    receipts = listOf(receipt), blockedReason = null, overdueOrderIds = emptySet(),
                    onSelectHeld = { actions += it.id }, onOpenReceipt = { actions += it.receiptId },
                    onOpenRecovery = { actions += "recovery" }, onDismissFocus = {},
                )
            }
        }
        compose.onNodeWithText("Station One").performClick()
        compose.runOnIdle { assertEquals(listOf("held-order"), actions) }
    }
}
