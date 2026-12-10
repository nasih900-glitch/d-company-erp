package cloud.dcompany.erp.core.db

import androidx.room.Room
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import cloud.dcompany.erp.core.checkout.SplitPaymentLeg
import cloud.dcompany.erp.core.checkout.SplitPaymentPolicy
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.runBlocking
import java.util.UUID
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class HeldOrderDaoRecoveryTest {

    private lateinit var db: ErpDatabase
    private lateinit var dao: HeldOrderDao

    @Before
    fun setUp() {
        db = Room.inMemoryDatabaseBuilder(
            InstrumentationRegistry.getInstrumentation().targetContext,
            ErpDatabase::class.java,
        ).build()
        dao = db.heldOrderDao()
    }

    @After
    fun tearDown() {
        db.close()
    }

    @Test
    fun rejectedPaymentRetryPreservesIdentityAndAccountLockUntilServerConfirmation() = runBlocking {
        val original = payment(localId = "stable-payment-id", targetOrderId = "order-1")
        assertTrue(dao.insertPayment(original) >= 0L)

        // Process recreation or a stale second confirmation cannot create a
        // second settlement for the same server order.
        assertEquals(
            -1L,
            dao.insertPayment(payment(localId = "different-id", targetOrderId = "order-1")),
        )

        dao.markPaymentRejected(original.localId, "Checkout total changed")
        val rejected = dao.observeUnresolvedPayments().first().single()
        assertEquals(HeldOrderPaymentState.REJECTED, rejected.syncState)
        assertEquals("Checkout total changed", rejected.lastError)
        assertEquals(rejected, dao.paymentForTarget(original.targetOrderId))
        assertEquals(rejected, dao.observePayment(original.localId).first())

        val rejectedLock = db.outboxSafetyDao().unresolvedGroups().single()
        assertEquals("held_order_payments", rejectedLock.resource)
        assertEquals(HeldOrderPaymentState.REJECTED, rejectedLock.state)
        assertEquals(1, rejectedLock.count)

        assertEquals(1, dao.retryRejectedPayment(original.localId))
        // Guarded state transition makes stale UI/double taps harmless.
        assertEquals(0, dao.retryRejectedPayment(original.localId))

        val pending = dao.observeUnresolvedPayments().first().single()
        assertEquals(
            rejected.copy(syncState = HeldOrderPaymentState.PENDING, lastError = null),
            pending,
        )
        assertEquals("stable-payment-id", pending.localId)
        assertEquals("order-1", pending.targetOrderId)

        val pendingLock = db.outboxSafetyDao().unresolvedGroups().single()
        assertEquals(HeldOrderPaymentState.PENDING, pendingLock.state)

        dao.markPaymentSynced(original.localId)
        assertTrue(dao.observeUnresolvedPayments().first().isEmpty())
        assertTrue(db.outboxSafetyDao().unresolvedGroups().isEmpty())
    }

    @Test
    fun alarmSnapshotsExposeAuthoritativeRowsAndEveryLocallyConfirmedTarget() = runBlocking {
        val order = HeldOrderCacheEntity(
            id = "order-1",
            invoiceNo = null,
            type = "dine_in",
            sourceLabel = "Table 4",
            totalMinor = 12_500,
            paidMinor = 0,
            itemsCount = 2,
            customerName = null,
            createdAt = "2026-08-26T09:55:00Z",
            heldAt = "2026-08-26T10:00:00Z",
            checkoutVersion = 7,
        )
        dao.replace(listOf(order))
        dao.insertPayment(payment(localId = "payment-1", targetOrderId = order.id))
        dao.markPaymentRejected("payment-1", "Manager review required")

        assertEquals(listOf(order), dao.allForAlarms())
        assertEquals(order, dao.orderForAlarm(order.id))
        assertEquals(listOf(order.id), dao.confirmedTargetIdsForAlarms())
    }

    @Test
    fun splitPaymentPlanSurvivesDatabaseCloseAndReopenAsOneRetryRow() {
        runBlocking {
            val context = InstrumentationRegistry.getInstrumentation().targetContext
            val name = "split-payment-restart-${UUID.randomUUID()}.db"
            val storedPlan = SplitPaymentPolicy.encode(
                SplitPaymentPolicy.create(
                    12_500,
                    listOf(
                        SplitPaymentLeg("cash", 5_000, 10_000),
                        SplitPaymentLeg("upi", 7_500),
                    ),
                ),
            )
            try {
                val first = Room.databaseBuilder(context, ErpDatabase::class.java, name).build()
                assertTrue(
                    first.heldOrderDao().insertPayment(
                        payment("split-payment", "order-split").copy(method = storedPlan),
                    ) >= 0L,
                )
                first.close()

                val reopened = Room.databaseBuilder(context, ErpDatabase::class.java, name).build()
                val rows = reopened.heldOrderDao().pushablePayments()
                assertEquals(1, rows.size)
                assertEquals("split-payment", rows.single().localId)
                assertEquals(storedPlan, rows.single().method)
                val decoded = requireNotNull(
                    SplitPaymentPolicy.decodeStoredMethod(rows.single().method),
                )
                assertEquals(12_500L, decoded.totalMinor)
                assertEquals(10_000L, decoded.cashTenderedMinor)
                reopened.close()
            } finally {
                context.deleteDatabase(name)
            }
        }
    }

    private fun cachedBill(id: String, version: Long = 1) = HeldOrderCacheEntity(
        id = id, invoiceNo = null, type = "session", sourceLabel = "Station $id",
        totalMinor = 10_000, paidMinor = 0, itemsCount = 1, customerName = null,
        createdAt = "2026-01-01T00:00:00Z", heldAt = null, checkoutVersion = version,
    )

    @Test
    fun refreshCannotUndoConcurrentHandoffEditOrRemoval() = runBlocking {
        val before = listOf("removed", "edited", "paid", "still-held").map { cachedBill(it) }
        dao.upsertAll(before)
        val base = dao.allForAlarms().associateBy { it.id }
        val edited = cachedBill("edited", 2).copy(totalMinor = 500)
        val new = cachedBill("new-handoff")
        dao.upsertAll(listOf(edited, new))
        dao.deleteById("removed")
        dao.reconcileSnapshot(base, listOf(cachedBill("removed"), cachedBill("edited"), cachedBill("still-held")), true)
        assertEquals(setOf(edited, new, cachedBill("still-held")), dao.allForAlarms().toSet())
    }

    @Test
    fun partialRefreshMergesNewBillsWhileKeepingUnseenAndNewerBills() = runBlocking {
        val current = cachedBill("existing", 3)
        val unseen = cachedBill("other-page")
        dao.upsertAll(listOf(current, unseen))
        val base = dao.allForAlarms().associateBy { it.id }
        val discovered = cachedBill("new")
        dao.reconcileSnapshot(base, listOf(current.copy(checkoutVersion = 1), discovered), false)
        assertEquals(setOf(current, unseen, discovered), dao.allForAlarms().toSet())
    }

    private fun payment(localId: String, targetOrderId: String) = LocalHeldOrderPaymentEntity(
        localId = localId,
        targetOrderId = targetOrderId,
        method = "upi",
        amountMinor = 12_500,
        tenderedMinor = null,
        expectedTotalMinor = 12_500,
        expectedDueMinor = 12_500,
        claimToken = "claim-token",
        claimExpiresAtMillis = 2_000,
        claimOrderVersion = 7,
        createdAtMillis = 1_000,
        syncState = HeldOrderPaymentState.PENDING,
    )
}
