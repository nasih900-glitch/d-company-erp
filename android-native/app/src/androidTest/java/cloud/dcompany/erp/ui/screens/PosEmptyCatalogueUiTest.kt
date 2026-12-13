package cloud.dcompany.erp.ui.screens

import android.content.res.Configuration
import android.graphics.Bitmap
import android.graphics.Rect as AndroidRect
import android.view.WindowManager
import androidx.activity.ComponentActivity
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.safeDrawing
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.material3.Surface
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.MutableState
import androidx.compose.runtime.State
import androidx.compose.runtime.mutableStateOf
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.test.ComposeTimeoutException
import androidx.compose.ui.test.assert
import androidx.compose.ui.test.assertHeightIsAtLeast
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.assertIsEnabled
import androidx.compose.ui.test.assertIsFocused
import androidx.compose.ui.test.assertIsNotEnabled
import androidx.compose.ui.test.assertIsNotFocused
import androidx.compose.ui.test.assertIsSelected
import androidx.compose.ui.test.assertCountEquals
import androidx.compose.ui.test.click
import androidx.compose.ui.test.getUnclippedBoundsInRoot
import androidx.compose.ui.test.SemanticsMatcher
import androidx.compose.ui.test.hasContentDescription
import androidx.compose.ui.test.hasAnyAncestor
import androidx.compose.ui.test.hasScrollAction
import androidx.compose.ui.test.hasTestTag
import androidx.compose.ui.test.hasScrollToIndexAction
import androidx.compose.ui.test.hasSetTextAction
import androidx.compose.ui.test.hasText
import androidx.compose.ui.test.isDialog
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.test.performScrollToIndex
import androidx.compose.ui.test.performScrollToKey
import androidx.compose.ui.test.performScrollToNode
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performImeAction
import androidx.compose.ui.test.performTextReplacement
import androidx.compose.ui.test.performTouchInput
import androidx.compose.ui.test.swipeUp
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.unit.dp
import androidx.core.view.ViewCompat
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.test.ext.junit.runners.AndroidJUnit4
import cloud.dcompany.erp.core.auth.PosAccess
import cloud.dcompany.erp.core.checkout.SplitPaymentPlan
import cloud.dcompany.erp.core.db.HeldOrderCacheEntity
import cloud.dcompany.erp.core.db.MenuCategoryEntity
import cloud.dcompany.erp.core.db.MenuItemEntity
import cloud.dcompany.erp.core.db.SyncState
import cloud.dcompany.erp.core.net.CustomerRewardEligibility
import cloud.dcompany.erp.core.sync.OutboxWorkStatus
import cloud.dcompany.erp.ui.Destination
import cloud.dcompany.erp.ui.WorkspaceFeatureProfiles
import cloud.dcompany.erp.ui.WorkspaceScaffold
import cloud.dcompany.erp.ui.WorkspacePresentationPolicy
import cloud.dcompany.erp.ui.captureToImage
import cloud.dcompany.erp.ui.components.SyncAvailabilityProblem
import cloud.dcompany.erp.ui.presentationPolicy
import cloud.dcompany.erp.ui.screens.settings.LoyaltyProgramRulesDto
import cloud.dcompany.erp.ui.screens.settings.LoyaltyRankRuleDto
import cloud.dcompany.erp.ui.screens.settings.LoyaltyRewardRuleDto
import cloud.dcompany.erp.ui.theme.DCompanyTheme
import org.junit.Rule
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File

@RunWith(AndroidJUnit4::class)
class PosEmptyCatalogueUiTest {
    @get:Rule
    val compose = createAndroidComposeRule<ComponentActivity>()

    @Test
    fun savedGamingBillRemainsVisibleAndPayableWhenProductCatalogueIsEmpty() {
        val gamingLine = CartLine(
            lineId = "gaming-line",
            item = MenuItemEntity(
                id = "gaming-session",
                categoryId = "gaming",
                sku = "SESSION-PS5",
                name = "PS5 Station 1 · Standard · 3 players",
                type = "gaming",
                basePriceMinor = 18_000,
                taxRate = 0.0,
                hsnCode = null,
                priceIncludesTax = true,
                isAvailable = false,
                description = null,
            ),
            qty = 1,
            unitPriceMinor = 18_000,
        )
        val state = PosUiState(
            // This is the production edge: the saved bill can be reconstructed
            // from its immutable line snapshot even if the mutable catalogue
            // has no products at all.
            items = emptyList(),
            operationalItems = emptyList(),
            cart = listOf(gamingLine),
            menuEmpty = true,
            everSynced = true,
            online = true,
            activeShiftId = "shift-1",
            canCollectPayment = true,
            draftState = SyncState.DRAFT,
            draftLocalId = "draft-1",
            draftRevision = 1L,
        )

        var checkoutPreparations = 0
        render(state, onPrepareDirectCheckout = { checkoutPreparations++ })

        compose.onNodeWithText("The menu is empty").assertIsDisplayed()
        compose.onNodeWithText("Current order").assertIsDisplayed()
        compose.onNodeWithText("PS5 Station 1 · Standard · 3 players").assertIsDisplayed()
        compose.onNodeWithText("Split").assertIsDisplayed()
        compose.onNodeWithText("Take payment").assertIsDisplayed().assertIsEnabled().performClick()
        compose.runOnIdle { assertEquals(1, checkoutPreparations) }
    }

    @Test
    fun inlineCashEntryNormalisesCommaRejectsMalformedEditAndResetsForNextBill() {
        val cola = menuItem("cola", "Audit Cola", 10_000L)
        val state = mutableStateOf(
            PosUiState(
                items = listOf(cola),
                operationalItems = listOf(cola),
                cart = listOf(CartLine("cola-line-a", cola, qty = 1, unitPriceMinor = 10_000L)),
                online = true,
                activeShiftId = "shift-1",
                canCollectPayment = true,
                draftState = SyncState.DRAFT,
                draftLocalId = "draft-a",
                draftRevision = 1L,
            ),
        )
        renderDynamic(state)

        val cashEntry = compose.onNodeWithTag("pos-inline-cash-received")
        cashEntry.assertIsDisplayed().performTextReplacement("100,50")
        cashEntry.assert(
            SemanticsMatcher.expectValue(
                SemanticsProperties.EditableText,
                AnnotatedString("100.50"),
            ),
        )

        // Invalid input remains visible as the last valid amount. It must not
        // be stripped into a different amount that staff never entered.
        cashEntry.performTextReplacement("100x50")
        cashEntry.assert(
            SemanticsMatcher.expectValue(
                SemanticsProperties.EditableText,
                AnnotatedString("100.50"),
            ),
        )

        compose.runOnIdle {
            state.value = state.value.copy(
                cart = listOf(CartLine("cola-line-b", cola, qty = 1, unitPriceMinor = 10_000L)),
                draftLocalId = "draft-b",
                draftRevision = 1L,
            )
        }
        compose.waitForIdle()
        compose.onNodeWithTag("pos-inline-cash-received").assert(
            SemanticsMatcher.expectValue(
                SemanticsProperties.EditableText,
                AnnotatedString(""),
            ),
        )
    }

    @Test
    fun onlineSplitSelectionFallsBackToPayableCashWhenConnectionDrops() {
        val cola = menuItem("cola", "Audit Cola", 5_000L)
        val state = mutableStateOf(
            PosUiState(
                items = listOf(cola),
                operationalItems = listOf(cola),
                cart = listOf(CartLine("cola-line", cola, qty = 1, unitPriceMinor = 5_000L)),
                online = true,
                activeShiftId = "shift-1",
                canCollectPayment = true,
                draftState = SyncState.DRAFT,
                draftLocalId = "draft-offline",
                draftRevision = 3L,
            ),
        )
        val captures = mutableListOf<Pair<String, Long>>()
        renderDynamic(
            state = state,
            onCapture = { method, tendered, _ ->
                captures += method to tendered
                true
            },
        )

        compose.onNodeWithText("Split").assertIsDisplayed().assertIsEnabled().performClick()
        compose.runOnIdle { state.value = state.value.copy(online = false) }
        compose.waitForIdle()

        compose.onNodeWithTag("pos-inline-cash-received").assertIsDisplayed().assertIsEnabled()
        compose.onNodeWithTag("pos-take-payment").assertIsDisplayed().assertIsEnabled().performClick()
        compose.onNodeWithText("Split tender").assertDoesNotExist()
        compose.onNode(
            hasText("Cash received") and hasAnyAncestor(isDialog()),
        ).assertIsDisplayed()
        compose.onNodeWithContentDescription("Digit 5").performScrollTo().performClick()
        compose.onNodeWithContentDescription("Digit 0").performScrollTo().performClick()
        compose.onNodeWithText("Confirm Cash · 50.00")
            .assertIsDisplayed().assertIsEnabled().performClick()
        compose.runOnIdle { assertEquals(listOf("cash" to 5_000L), captures) }
    }

    @Test
    fun catalogueAndOrderRemainSideBySideAtBothApprovedTabletSizes() {
        val category = MenuCategoryEntity("audit", "Audit menu", 0, false)
        val cola = menuItem("cola", "Audit Cola", 5_000L)
        val crisps = menuItem("crisps", "Audit Crisps", 3_000L)
        // Content bounds after status bars, the 68dp brand bar and 68dp bottom nav.
        val viewport = mutableStateOf(1_280 to 616)
        val actions = mutableListOf<String>()
        renderDynamic(
            state = mutableStateOf(
                PosUiState(
                    categories = listOf(category),
                    items = listOf(cola, crisps),
                    operationalCategories = listOf(category),
                    operationalItems = listOf(cola, crisps),
                    cart = listOf(
                        CartLine("cola-line", cola, qty = 1, unitPriceMinor = 5_000L),
                        CartLine("crisps-line", crisps, qty = 2, unitPriceMinor = 3_000L),
                    ),
                    online = true,
                    activeShiftId = "shift-1",
                    canCollectPayment = true,
                    draftState = SyncState.DRAFT,
                    draftLocalId = "draft-1",
                    draftRevision = 1L,
                ),
            ),
            viewportSize = viewport,
            onAddItem = { actions += "add:${it.id}" },
            onIncrementLine = { actions += "increment:$it" },
            onClearCart = { actions += "clear" },
            onPrepareDirectCheckout = { actions += "pay" },
        )

        for ((size, filename) in listOf(
            (1_280 to 616) to "pos-1280x800-content.png",
            (960 to 416) to "pos-960x600-content.png",
        )) {
            compose.runOnIdle { viewport.value = size }
            compose.waitForIdle()
            val catalog = compose.onNodeWithTag("pos-catalog").getUnclippedBoundsInRoot()
            val cart = compose.onNodeWithTag("pos-cart").getUnclippedBoundsInRoot()
            val root = compose.onNodeWithTag("pos-layout-root").getUnclippedBoundsInRoot()
            assertTrue("Catalog and cart must remain side by side at $size", catalog.right <= cart.left)
            assertTrue("Cart must fit within the content viewport at $size", cart.right <= root.right)
            assertTrue("Cart must fit vertically at $size", cart.bottom <= root.bottom)
            compose.onNodeWithText("Split").assertIsDisplayed()
            compose.onNodeWithTag("pos-take-payment").assertIsDisplayed().assertIsEnabled()
            writeLayoutScreenshot(filename)
        }

        compose.onNodeWithTag("pos-product-crisps").performClick()
        compose.onNodeWithContentDescription("Increase Audit Cola quantity from 1")
            .assertIsDisplayed().assertIsEnabled().performClick()
        compose.onNodeWithText("Clear").performClick()
        compose.onNodeWithTag("pos-take-payment").performClick()
        compose.runOnIdle {
            assertEquals(listOf("add:crisps", "increment:cola-line", "clear", "pay"), actions)
        }
    }

    @Test
    fun favouriteStarPromotesAndUnpinsWithoutAddingToTheOrder() {
        val category = MenuCategoryEntity("audit", "Audit menu", 0, false)
        val cola = menuItem("cola", "Audit Cola", 5_000L)
        val crisps = menuItem("crisps", "Audit Crisps", 3_000L)
        val favourites = mutableStateOf(emptySet<String>())
        val actions = mutableListOf<String>()
        renderDynamic(
            state = mutableStateOf(
                PosUiState(
                    operationalCategories = listOf(category),
                    operationalItems = listOf(cola, crisps),
                    online = true,
                ),
            ),
            onAddItem = { actions += "add:${it.id}" },
            favouriteItemIds = favourites,
            onToggleFavourite = { id ->
                actions += "pin:$id"
                favourites.value = if (id in favourites.value) favourites.value - id else favourites.value + id
            },
        )

        val colaTile = compose.onNodeWithTag("pos-product-cola")
        val crispsTile = compose.onNodeWithTag("pos-product-crisps")
        val star = compose.onNodeWithContentDescription("Pin Audit Crisps to favourites")
            .assertIsEnabled().assertHeightIsAtLeast(48.dp)
        assertTrue(colaTile.getUnclippedBoundsInRoot().left < crispsTile.getUnclippedBoundsInRoot().left)
        star.performTouchInput { click() }
        compose.waitForIdle()
        assertTrue(crispsTile.getUnclippedBoundsInRoot().left < colaTile.getUnclippedBoundsInRoot().left)
        compose.runOnIdle { assertEquals(listOf("pin:crisps"), actions) }

        crispsTile.performTouchInput { click() }
        compose.onNodeWithContentDescription("Unpin Audit Crisps from favourites").performTouchInput { click() }
        compose.waitForIdle()
        assertTrue(colaTile.getUnclippedBoundsInRoot().left < crispsTile.getUnclippedBoundsInRoot().left)
        compose.runOnIdle { assertEquals(listOf("pin:crisps", "add:crisps", "pin:crisps"), actions) }
    }

    @Test
    fun longProductNameWrapsWhileCategoryRemainsAvailableThroughFilterAndSemantics() {
        val category = MenuCategoryEntity("audit", "Cold drinks", 0, false)
        val longDrink = menuItem(
            "long-drink",
            "House mango passion fruit cooler large",
            12_500L,
        )
        val actions = mutableListOf<String>()
        renderDynamic(
            state = mutableStateOf(
                PosUiState(
                    categories = listOf(category),
                    items = listOf(longDrink),
                    operationalCategories = listOf(category),
                    operationalItems = listOf(longDrink),
                    online = true,
                    activeShiftId = "shift-1",
                    canCollectPayment = true,
                ),
            ),
            viewportSize = mutableStateOf(960 to 416),
            onAddItem = { actions += it.id },
        )

        compose.onAllNodesWithText("Cold drinks").assertCountEquals(1)
        compose.onNodeWithText(longDrink.sku).assertIsDisplayed()
        compose.onNodeWithTag("pos-product-${longDrink.id}").assertHeightIsAtLeast(48.dp)
        val nameBounds = compose.onNodeWithText(longDrink.name)
            .assertIsDisplayed().getUnclippedBoundsInRoot()
        assertTrue(
            "Long product names should use more than one text line",
            nameBounds.bottom - nameBounds.top > 24.dp,
        )
        compose.onNodeWithContentDescription(
            "Add ${longDrink.name}, 125.00, Cold drinks to the current order",
        ).assertIsDisplayed().performClick()
        compose.runOnIdle { assertEquals(listOf("long-drink"), actions) }
    }

    @Test
    fun compactImeHeightKeepsCheckoutPinnedAndThreeItemCartScrollable() {
        val items = listOf(
            menuItem("cola", "Audit Cola", 5_000L),
            menuItem("crisps", "Audit Crisps", 3_000L),
            menuItem("long-drink", "House mango passion fruit cooler large", 12_500L),
        )
        val state = PosUiState(
            items = items,
            operationalItems = items,
            cart = items.mapIndexed { index, item ->
                CartLine("line-$index", item, qty = index + 1, unitPriceMinor = item.basePriceMinor)
            },
            online = true,
            activeShiftId = "shift-1",
            canCollectPayment = true,
            draftState = SyncState.DRAFT,
            draftLocalId = "draft-ime",
            draftRevision = 1L,
        )

        compose.setContent {
            DCompanyTheme {
                Box(
                    Modifier.width(622.dp).height(195.dp)
                        .testTag("pos-ime-cart-viewport"),
                ) {
                    CartPanel(
                        state = state,
                        compact = true,
                        severelyConstrained = true,
                        canWrite = true,
                        canDiscount = true,
                        onIncrementLine = {},
                        onDecrementLine = {},
                        onClear = {},
                        onEditDetails = {},
                        paymentMethod = "cash",
                        cashTendered = "",
                        onPaymentMethodChanged = {},
                        onCashTenderedChanged = {},
                        modifier = Modifier.fillMaxSize(),
                        onPay = {},
                    )
                }
            }
        }

        val viewport = compose.onNodeWithTag("pos-ime-cart-viewport")
            .getUnclippedBoundsInRoot()
        val total = compose.onNodeWithTag("pos-cart-total")
            .assertIsDisplayed().getUnclippedBoundsInRoot()
        val action = compose.onNodeWithTag("pos-take-payment")
            .assertIsDisplayed().assertIsEnabled().getUnclippedBoundsInRoot()
        compose.onNodeWithText("Cash").assertIsDisplayed()
        compose.onNodeWithText("UPI").assertIsDisplayed()
        compose.onNodeWithText("Split").assertIsDisplayed()
        assertTrue("Total must remain pinned inside the IME-height cart", total.bottom <= viewport.bottom)
        assertTrue(
            "Payment action must remain fully visible and at least 48dp high: action=$action viewport=$viewport",
            action.bottom <= viewport.bottom && action.bottom - action.top >= 48.dp,
        )

        val pinnedAction = action
        val thirdLine = hasContentDescription(
            "Increase House mango passion fruit cooler large quantity from 3",
        )
        compose.onNode(hasScrollToIndexAction()).performScrollToNode(thirdLine)
        compose.onNode(thirdLine).assertIsDisplayed()
        assertEquals(
            "Scrolling three cart items must not move the checkout action",
            pinnedAction,
            compose.onNodeWithTag("pos-take-payment").getUnclippedBoundsInRoot(),
        )
    }

    @Test
    fun cashEntryKeepsFocusAndAcceptsInputAcrossImeHeightTransition() {
        val cola = menuItem("cola", "Audit Cola", 5_000L)
        val height = mutableStateOf(520.dp)
        val tendered = mutableStateOf("")
        val state = PosUiState(
            items = listOf(cola),
            operationalItems = listOf(cola),
            cart = listOf(CartLine("cola-line", cola, qty = 1, unitPriceMinor = 5_000L)),
            online = true,
            activeShiftId = "shift-1",
            canCollectPayment = true,
            draftState = SyncState.DRAFT,
            draftLocalId = "draft-focus",
            draftRevision = 1L,
        )

        compose.setContent {
            DCompanyTheme {
                Box(
                    Modifier.width(622.dp).height(height.value)
                        .testTag("pos-resizing-cart-viewport"),
                ) {
                    CartPanel(
                        state = state,
                        compact = height.value < 480.dp,
                        severelyConstrained = height.value < 240.dp,
                        canWrite = true,
                        canDiscount = true,
                        onIncrementLine = {},
                        onDecrementLine = {},
                        onClear = {},
                        onEditDetails = {},
                        paymentMethod = "cash",
                        cashTendered = tendered.value,
                        onPaymentMethodChanged = {},
                        onCashTenderedChanged = { tendered.value = it },
                        modifier = Modifier.fillMaxSize(),
                        onPay = {},
                    )
                }
            }
        }

        compose.onNodeWithTag("pos-inline-cash-received")
            .assertIsDisplayed().performClick().assertIsFocused()
            .performTextReplacement("50")
        compose.runOnIdle {
            assertEquals("50", tendered.value)
            height.value = 195.dp
        }
        compose.waitForIdle()

        compose.onNodeWithTag("pos-inline-cash-received")
            .assertIsDisplayed().assertIsFocused()
            .performTextReplacement("60")
        compose.runOnIdle { assertEquals("60", tendered.value) }
        val viewport = compose.onNodeWithTag("pos-resizing-cart-viewport")
            .getUnclippedBoundsInRoot()
        val action = compose.onNodeWithTag("pos-take-payment")
            .assertIsDisplayed().assertIsEnabled().getUnclippedBoundsInRoot()
        assertTrue(
            "Focused cash entry must keep the payment action fully visible after IME resize",
            action.bottom <= viewport.bottom && action.bottom - action.top >= 48.dp,
        )
    }

    @Test
    fun posCartQueryCategoryAndScrollSurviveRealWorkspaceTabNavigation() {
        val drinksCategory = MenuCategoryEntity("drinks", "Drinks", 0, false)
        val snacksCategory = MenuCategoryEntity("snacks", "Snacks", 1, false)
        val drinks = (1..30).map { index ->
            menuItem(
                id = "drink-$index",
                name = "Audit Drink ${index.toString().padStart(2, '0')}",
                priceMinor = 1_000L + index,
            ).copy(categoryId = drinksCategory.id)
        }
        val snack = menuItem("snack-1", "Audit Snack", 2_000L)
            .copy(categoryId = snacksCategory.id)
        val state = mutableStateOf(
            PosUiState(
                categories = listOf(drinksCategory, snacksCategory),
                items = drinks + snack,
                operationalCategories = listOf(drinksCategory, snacksCategory),
                operationalItems = drinks + snack,
                online = true,
                activeShiftId = "shift-retention",
                canCollectPayment = true,
                draftState = SyncState.DRAFT,
                draftLocalId = "draft-retention",
                draftRevision = 1L,
            ),
        )
        val destination = mutableStateOf(Destination.Pos)

        renderDynamic(
            state = state,
            onAddItem = { item ->
                state.value = state.value.copy(
                    cart = state.value.cart + CartLine(
                        lineId = "line-${item.id}",
                        item = item,
                        qty = 1,
                        unitPriceMinor = item.basePriceMinor,
                    ),
                )
            },
            onSelectCategory = { categoryId ->
                state.value = state.value.copy(selectedCategoryId = categoryId)
            },
            workspaceDestination = destination,
        )

        compose.onNodeWithText("Drinks").performClick().assertIsSelected()
        compose.onNode(
            hasSetTextAction() and hasText("Search items…"),
        ).performTextReplacement("Audit Drink")
        // Record the catalogue position after the platform keyboard releases its viewport.
        compose.runOnIdle {
            val window = compose.activity.window
            WindowCompat.getInsetsController(window, window.decorView)
                .hide(WindowInsetsCompat.Type.ime())
        }
        compose.waitUntil(5_000L) {
            compose.runOnIdle {
                val insets = ViewCompat.getRootWindowInsets(compose.activity.window.decorView)
                insets != null && !insets.isVisible(WindowInsetsCompat.Type.ime()) &&
                    insets.getInsets(WindowInsetsCompat.Type.ime()).bottom == 0
            }
        }
        compose.waitForIdle()
        val productGrid = hasScrollToIndexAction() and
            hasAnyAncestor(hasTestTag("pos-catalog")) and
            SemanticsMatcher.keyIsDefined(SemanticsProperties.VerticalScrollAxisRange)
        compose.onAllNodes(productGrid).assertCountEquals(1)
        compose.onNode(productGrid).performScrollToKey("drink-30")
        compose.onNodeWithTag("pos-product-drink-30").assertIsDisplayed().performClick()
        compose.onAllNodesWithText("Audit Drink 30").assertCountEquals(2)

        compose.onNodeWithContentDescription("Shift. Open, review and close today's shift").performClick()
        compose.onNodeWithTag("workspace-away-from-pos").assertIsDisplayed()
        compose.onNodeWithContentDescription("POS. Take orders and payments").performClick()

        compose.onNodeWithText("Drinks").assertIsSelected()
        compose.onNode(
            hasSetTextAction() and SemanticsMatcher.expectValue(
                SemanticsProperties.EditableText,
                AnnotatedString("Audit Drink"),
            ),
        ).assertIsDisplayed()
        // This assertion deliberately does not scroll. The last tile is visible only if
        // WorkspaceScaffold restored the product grid's non-zero LazyGrid position.
        compose.onNodeWithTag("pos-product-drink-30").assertIsDisplayed()
        compose.onAllNodesWithText("Audit Drink 30").assertCountEquals(2)
        compose.runOnIdle {
            assertEquals("drinks", state.value.selectedCategoryId)
            assertEquals(listOf("drink-30"), state.value.cart.map { it.item.id })
            assertEquals(listOf(1), state.value.cart.map { it.qty })
            assertEquals("draft-retention", state.value.draftLocalId)
            assertEquals(1L, state.value.draftRevision)
            assertEquals(SyncState.DRAFT, state.value.draftState)
        }
    }

    private fun menuItem(id: String, name: String, priceMinor: Long) = MenuItemEntity(
        id = id,
        categoryId = "audit",
        sku = id.uppercase(),
        name = name,
        type = "food",
        basePriceMinor = priceMinor,
        taxRate = 0.0,
        hsnCode = null,
        priceIncludesTax = true,
        isAvailable = true,
        description = null,
    )

    private fun writeLayoutScreenshot(filename: String) {
        val output = File(requireNotNull(compose.activity.getExternalFilesDir(null)), filename)
        val bitmap = compose.onNodeWithTag("pos-layout-root").captureToImage().asAndroidBitmap()
        try {
            output.outputStream().use { stream ->
                check(bitmap.compress(Bitmap.CompressFormat.PNG, 100, stream))
            }
        } finally {
            bitmap.recycle()
        }
    }

    @Test
    fun registerOpensUnpaidGamingBillForVerificationInline() = openUnpaidGamingBill(screenWidthDp = 1280)

    @Test
    fun registerOpensUnpaidGamingBillForVerificationInCompactDialog() = openUnpaidGamingBill(screenWidthDp = 600)

    private fun openUnpaidGamingBill(screenWidthDp: Int) {
        val review = heldDiscountReview(0, 23_000L, 23_000L, 1L)
        val order = HeldOrderCacheEntity(
            id = review.orderId, invoiceNo = "QA-23", type = "gaming", sourceLabel = review.sourceLabel,
            totalMinor = review.totalMinor, paidMinor = 0, itemsCount = 1, customerName = null,
            createdAt = "2026-01-01T12:00:00Z", heldAt = null,
        )
        val state = mutableStateOf(PosUiState(
            online = true, canCollectPayment = true, activeShiftId = "shift-1", heldOrders = listOf(order),
        ))
        val requests = mutableListOf<String>()
        renderDynamic(
            state = state, screenWidthDpOverride = screenWidthDp,
            onPrepareHeldOrder = {
                requests += it.id
                state.value = state.value.copy(heldOrderReview = review)
            },
            onConfirmHeldOrder = { _, _, _ -> error("Selecting a bill must not collect payment") },
        )
        compose.onNodeWithText("Bills (1)").assertIsEnabled().performClick()
        compose.onNodeWithText("Awaiting payment (1)").assertIsDisplayed()
        compose.onNodeWithText("PS5 Station 3").assertIsEnabled().performClick()
        compose.onNodeWithText("Review PS5 Station 3").assertIsDisplayed()
        compose.onNodeWithTag("pos-bill-queue").assertDoesNotExist()
        compose.runOnIdle { assertEquals(listOf(order.id), requests) }
    }

    @Test
    fun heldGamingBillRemainsDiscountableAndPayableWhenProductCatalogueIsEmpty() {
        val appliedDiscounts = mutableListOf<Pair<String, Long>>()
        val state = PosUiState(
            items = emptyList(),
            operationalItems = emptyList(),
            menuEmpty = true,
            everSynced = true,
            online = true,
            activeShiftId = "shift-1",
            canCollectPayment = true,
            heldOrderReview = HeldOrderReview(
                orderId = "held-gaming-1",
                shiftIdAtReview = "shift-1",
                sourceLabel = "PS5 Station 2",
                invoiceNo = null,
                type = "gaming",
                subtotalMinor = 18_000,
                discountMinor = 0,
                manualDiscountMinor = 0,
                pointsRedeemedMinor = 0,
                pointsRedeemed = 0,
                taxMinor = 0,
                roundOffMinor = 0,
                tipMinor = 0,
                totalMinor = 18_000,
                paidMinor = 0,
                dueMinor = 18_000,
                checkoutVersion = 1,
                maxManualDiscountMinor = 18_000,
                lines = listOf(
                    HeldOrderReviewLine(
                        identity = "gaming-line",
                        name = "PS5 Station 2 · Dual · 60 min",
                        quantity = 1.0,
                        unitPriceMinor = 18_000,
                        discountMinor = 0,
                        lineTotalMinor = 18_000,
                        variantName = null,
                        modifiers = emptyList(),
                        note = null,
                    ),
                ),
            ),
        )

        renderDynamic(
            state = mutableStateOf(state),
            onUpdateHeldOrderDiscount = { id, amount -> appliedDiscounts += id to amount },
            productionWindowInsets = true,
        )

        compose.onNodeWithText("Review PS5 Station 2").assertIsDisplayed()
        compose.onNodeWithText("PS5 Station 2 · Dual · 60 min").assertIsDisplayed()
        compose.onNode(hasSetTextAction()).assertIsDisplayed().assertIsEnabled()
        compose.onNodeWithText("Continue to payment · 180.00")
            .assertIsDisplayed()
            .assertIsEnabled()
        compose.onNode(hasSetTextAction()).performClick().performTextReplacement("30")
        fun keyboardBottom(): Int = compose.runOnIdle {
            val insets = ViewCompat.getRootWindowInsets(compose.activity.window.decorView)
            insets?.getInsets(WindowInsetsCompat.Type.ime())?.bottom ?: 0
        }
        val unappliedMessage = hasText("Apply this edited amount or restore", substring = true)
        val continueAction = hasTestTag("pos-held-review-continue")
        // An interaction collection keeps the IDs from its first fetch, even when empty.
        fun currentNodeCount(matcher: SemanticsMatcher): Int = compose.onAllNodes(matcher)
            .fetchSemanticsNodes(atLeastOneRootRequired = false).size
        fun waitForImePhase(phase: String, ready: () -> Boolean) {
            try {
                compose.waitUntil(5_000, ready)
            } catch (timeout: ComposeTimeoutException) {
                throw ComposeTimeoutException(
                    "Held bill IME $phase did not settle within 5000ms. keyboardBottom=${keyboardBottom()} " +
                        "warningNodes=${currentNodeCount(unappliedMessage)} " +
                        "continueNodes=${currentNodeCount(continueAction)}",
                ).apply { initCause(timeout) }
            }
        }
        // The decor view receives IME insets separately from the Compose layout that uses them.
        waitForImePhase("show") {
            keyboardBottom() > 0 && currentNodeCount(unappliedMessage) == 0 && currentNodeCount(continueAction) == 0
        }
        val discountAction = compose.onNodeWithTag("pos-held-review-apply-discount")
            .assertIsDisplayed().assertIsEnabled().assertHeightIsAtLeast(48.dp).fetchSemanticsNode()
        compose.onNode(unappliedMessage).assertDoesNotExist()
        compose.runOnIdle {
            val visibleWindow = AndroidRect()
            compose.activity.window.decorView.getWindowVisibleDisplayFrame(visibleWindow)
            val coordinates = discountAction.layoutInfo.coordinates
            val screenTop = coordinates.localToScreen(Offset.Zero).y
            assertTrue(
                "The complete Apply discount target must fit above the keyboard",
                screenTop >= visibleWindow.top && screenTop + coordinates.size.height <= visibleWindow.bottom &&
                    discountAction.boundsInRoot.height >= coordinates.size.height - 1f,
            )
        }
        compose.onNode(continueAction).assertDoesNotExist()
        compose.onNode(hasSetTextAction()).performImeAction()
        waitForImePhase("hide") {
            keyboardBottom() == 0 && currentNodeCount(unappliedMessage) == 1 && currentNodeCount(continueAction) == 1
        }
        compose.onNode(hasSetTextAction()).assertIsNotFocused()
        compose.onNode(unappliedMessage).assertIsDisplayed()
        compose.onNode(continueAction).assertIsDisplayed().assertIsNotEnabled()
        compose.onNodeWithTag("pos-held-review-apply-discount")
            .assertIsDisplayed().assertIsEnabled().performClick()
        compose.runOnIdle { assertEquals(listOf("held-gaming-1" to 3_000L), appliedDiscounts) }
    }

    @Test
    fun refreshedHeldReviewDoesNotReplaceVisibleDiscountSuccessNotice() {
        verifyHeldDiscountNoticeLayering(noticeBeforeRefresh = true)
    }

    @Test
    fun discountSuccessNoticeAlsoLayersOverAnAlreadyRefreshedHeldReview() {
        verifyHeldDiscountNoticeLayering(noticeBeforeRefresh = false)
    }

    @Test
    fun directCustomerBenefitsAreEditedBeforePaymentControlsExist() {
        val review = DirectCheckoutReview(
            localId = "direct-1",
            revision = 1,
            orderId = "server-direct-1",
            shiftId = "shift-1",
            subtotalMinor = 12_000,
            discountMinor = 0,
            pointsRedeemedMinor = 0,
            pointsRedeemed = 0,
            taxMinor = 0,
            roundOffMinor = 0,
            totalMinor = 12_000,
            dueMinor = 12_000,
            checkoutVersion = 7,
        )
        render(
            PosUiState(
                online = true,
                activeShiftId = "shift-1",
                canCollectPayment = true,
                customerPhone = "9999999999",
                customerLoyaltyPoints = 100,
                directCheckoutReview = review,
            ),
            presentation = WorkspacePresentationPolicy(
                showsMemberships = false,
                showsRestaurantOperations = false,
                showsCustomers = true,
                showsEvents = false,
                singleHybridTerminalOnly = true,
            ),
        )

        compose.onNodeWithText("Review live bill · 120.00").assertIsDisplayed()
        compose.onNodeWithText("Use points").performScrollTo().assertIsDisplayed().assertIsEnabled()
        compose.onNodeWithText("Continue to payment").assertIsDisplayed().assertIsEnabled()
        compose.onNodeWithText("Cash").assertDoesNotExist()
    }

    @Test
    fun publishedDirectClaimShowsPaymentButNoLongerOffersBillEdits() {
        render(
            PosUiState(
                online = true,
                activeShiftId = "shift-1",
                canCollectPayment = true,
                customerPhone = "9999999999",
                customerLoyaltyPoints = 100,
                preparedDirectCheckout = PreparedDirectCheckout(
                    localId = "direct-1",
                    revision = 1,
                    orderId = "server-direct-1",
                    shiftIdAtClaim = "shift-1",
                    subtotalMinor = 12_000,
                    discountMinor = 0,
                    pointsRedeemedMinor = 0,
                    pointsRedeemed = 0,
                    taxMinor = 0,
                    roundOffMinor = 0,
                    totalMinor = 12_000,
                    dueMinor = 12_000,
                    claimToken = "claim-1",
                    claimExpiresAtMillis = Long.MAX_VALUE,
                    claimOrderVersion = 8,
                ),
            ),
        )

        compose.onNodeWithTag("pos-payment-confirmation-inline").assertIsDisplayed()
        compose.onNodeWithText("Direct POS bill · 120.00").assertIsDisplayed()
        compose.onNodeWithText("Cash").assertIsDisplayed().assertIsEnabled()
        compose.onNodeWithText("Use points").assertDoesNotExist()
        compose.onNodeWithText("Continue to payment").assertDoesNotExist()
    }

    @Test
    fun expiredDirectClaimRefreshGetsOneFreshConfirmationWithoutDoubleCapture() {
        fun prepared(claimToken: String) = PreparedDirectCheckout(
            localId = "direct-1",
            revision = 1,
            orderId = "server-direct-1",
            shiftIdAtClaim = "shift-1",
            subtotalMinor = 12_000,
            discountMinor = 0,
            pointsRedeemedMinor = 0,
            pointsRedeemed = 0,
            taxMinor = 0,
            roundOffMinor = 0,
            totalMinor = 12_000,
            dueMinor = 12_000,
            claimToken = claimToken,
            claimExpiresAtMillis = Long.MAX_VALUE,
            claimOrderVersion = 8,
        )
        val state = mutableStateOf(
            PosUiState(
                online = true,
                activeShiftId = "shift-1",
                canCollectPayment = true,
                preparedDirectCheckout = prepared("claim-a"),
            ),
        )
        var attempts = 0
        renderDynamic(
            state = state,
            onCapture = { _, _, _ ->
                attempts += 1
                if (attempts == 1) {
                    // The ViewModel rejected the expired claim before Room and
                    // persisted a refreshed claim for the same order/version.
                    state.value = state.value.copy(
                        preparedDirectCheckout = prepared("claim-b"),
                    )
                    false
                } else {
                    true
                }
            },
        )

        compose.onNodeWithText("UPI").assertIsEnabled().performClick()
        compose.onNodeWithText("Confirm UPI · 120.00").assertIsEnabled().performClick()
        compose.waitForIdle()
        compose.runOnIdle { assertEquals(1, attempts) }
        compose.onNodeWithText("Payment submitted once").assertDoesNotExist()

        compose.onNodeWithText("UPI").assertIsEnabled().performClick()
        compose.onNodeWithText("Confirm UPI · 120.00").assertIsEnabled().performClick()
        compose.waitForIdle()
        compose.runOnIdle { assertEquals(2, attempts) }
        compose.onNodeWithText("Payment submitted once").assertIsDisplayed().assertIsNotEnabled()
        compose.onNodeWithText("Payment submitted once").performClick()
        compose.runOnIdle { assertEquals(2, attempts) }
    }

    @Test
    fun heldSplitCheckoutResetsForChangedClaimAndKeepsFinalActionReachable() {
        val viewport = mutableStateOf(1_024 to 640)
        val state = mutableStateOf(
            PosUiState(
                online = true,
                activeShiftId = "shift-1",
                canCollectPayment = true,
                preparedHeldCheckout = preparedHeldCheckout("claim-a"),
            ),
        )
        val submitted = mutableListOf<Pair<String, SplitPaymentPlan>>()
        renderDynamic(
            state = state,
            viewportSize = viewport,
            onConfirmHeldOrderSplit = { orderId, plan ->
                submitted += orderId to plan
                true
            },
        )

        compose.onNodeWithTag("pos-payment-confirmation-inline").assertIsDisplayed()
        compose.onNodeWithText("Split tender").assertIsEnabled().performClick()
        compose.onNodeWithText("Cash amount").assertIsDisplayed()

        compose.runOnIdle {
            state.value = state.value.copy(
                preparedHeldCheckout = preparedHeldCheckout("claim-b"),
            )
        }
        compose.waitForIdle()
        compose.onNodeWithText("Cash amount").assertDoesNotExist()
        compose.onNodeWithText("Split tender").assertIsEnabled().performClick()
        compose.onNodeWithText("Cash amount").performTextReplacement("60")
        compose.onNodeWithText("UPI amount").performTextReplacement("60")
        compose.onNodeWithText("Cash received").performTextReplacement("60")

        val actions = compose.onNodeWithTag("pos-payment-confirmation-actions")
            .assertIsDisplayed().getUnclippedBoundsInRoot()
        val root = compose.onNodeWithTag("pos-layout-root").getUnclippedBoundsInRoot()
        assertTrue("Payment actions must remain in the checkout pane: actions=$actions root=$root",
            actions.top >= root.top && actions.bottom <= root.bottom)
        compose.onNodeWithText("Confirm split · 120.00")
            .assertIsDisplayed().assertIsEnabled().performClick()
        compose.runOnIdle {
            assertEquals(1, submitted.size)
            assertEquals("held-1", submitted.single().first)
            assertEquals(12_000L, submitted.single().second.totalMinor)
            assertEquals(listOf("cash", "upi"), submitted.single().second.legs.map { it.method })
        }
        compose.onNodeWithText("Payment submitted once").assertIsNotEnabled().performClick()
        compose.runOnIdle { assertEquals(1, submitted.size) }
    }

    @Test
    fun retainedNoticeKeepsHeldCashPresetsCompleteAbovePinnedActions() {
        val viewport = mutableStateOf(1_280 to 616)
        renderDynamic(
            state = mutableStateOf(
                PosUiState(
                    online = true,
                    activeShiftId = "shift-1",
                    canCollectPayment = true,
                    notice = "Held-order payment confirmed by the server. Total ₹30.00. " +
                        "No further collection is needed.",
                    preparedHeldCheckout = preparedHeldCheckout(
                        claimToken = "retained-banner-claim",
                        subtotalMinor = 27_000L,
                        totalMinor = 27_000L,
                        dueMinor = 27_000L,
                    ),
                ),
            ),
            viewportSize = viewport,
        )

        compose.onNodeWithTag("pos-inline-notice").assertIsDisplayed()
        compose.onNodeWithTag("pos-payment-confirmation-inline").assertIsDisplayed()
        val presetNode = compose.onNodeWithContentDescription(
            "Set Cash received to 270.00",
        ).assertIsDisplayed().assertHeightIsAtLeast(48.dp)
        val bodyViewportNode = compose.onNodeWithTag(
            "pos-payment-confirmation-body-viewport",
            useUnmergedTree = true,
        ).assertIsDisplayed()
        val bodyScrollNode = compose.onNode(
            hasScrollAction() and hasAnyAncestor(
                hasTestTag("pos-payment-confirmation-body-viewport"),
            ),
            useUnmergedTree = true,
        ).assertIsDisplayed()
        val initialScroll = bodyScrollNode.fetchSemanticsNode()
            .config[SemanticsProperties.VerticalScrollAxisRange].value()
        for (attempt in 0 until 3) {
            val presetBounds = presetNode.getUnclippedBoundsInRoot()
            val viewportBounds = bodyViewportNode.getUnclippedBoundsInRoot()
            if (presetBounds.top >= viewportBounds.top && presetBounds.bottom <= viewportBounds.bottom) {
                break
            }
            bodyViewportNode.performTouchInput { swipeUp(durationMillis = 250) }
            compose.waitForIdle()
        }
        val finalScroll = bodyScrollNode.fetchSemanticsNode()
            .config[SemanticsProperties.VerticalScrollAxisRange].value()
        assertTrue(
            "Physical reveal must advance the actual inline payment body: " +
                "initial=$initialScroll final=$finalScroll",
            finalScroll > initialScroll,
        )
        writeLayoutScreenshot("pos-held-cash-presets-visible.png")

        val preset = presetNode.assertIsDisplayed().assertHeightIsAtLeast(48.dp)
            .getUnclippedBoundsInRoot()
        val bodyViewport = bodyViewportNode.getUnclippedBoundsInRoot()
        val actions = compose.onNodeWithTag("pos-payment-confirmation-actions")
            .assertIsDisplayed().assertHeightIsAtLeast(48.dp).getUnclippedBoundsInRoot()
        val root = compose.onNodeWithTag("pos-layout-root").getUnclippedBoundsInRoot()
        assertTrue(
            "Held cash preset must be fully visible in the clipped payment body: " +
                "preset=$preset viewport=$bodyViewport",
            preset.top >= bodyViewport.top && preset.bottom <= bodyViewport.bottom,
        )
        assertTrue(
            "The clipped payment body must end above pinned actions: " +
                "viewport=$bodyViewport actions=$actions",
            bodyViewport.bottom <= actions.top,
        )
        assertTrue(
            "Pinned payment actions must remain inside the POS root: actions=$actions root=$root",
            actions.left >= root.left && actions.top >= root.top &&
                actions.right <= root.right && actions.bottom <= root.bottom,
        )
        assertTrue(
            "The clipped payment body must remain inside the POS root: viewport=$bodyViewport root=$root",
            bodyViewport.left >= root.left && bodyViewport.top >= root.top &&
                bodyViewport.right <= root.right && bodyViewport.bottom <= root.bottom,
        )
        compose.onNodeWithText("Enter cash received").assertIsDisplayed().assertIsNotEnabled()
    }

    @Test
    fun heldZeroCompletionStaysInlineAndFailsClosedOfflineAndWhileBusy() {
        val viewport = mutableStateOf(1_024 to 640)
        val state = mutableStateOf(
            PosUiState(
                online = false,
                activeShiftId = "shift-1",
                canCollectPayment = true,
                preparedHeldCheckout = preparedHeldCheckout(
                    claimToken = "zero-claim",
                    subtotalMinor = 12_000L,
                    discountMinor = 12_000L,
                    totalMinor = 0L,
                    dueMinor = 0L,
                ),
            ),
        )
        var completions = 0
        renderDynamic(
            state = state,
            viewportSize = viewport,
            onConfirmHeldOrderZero = { completions += 1 },
        )

        compose.onNodeWithTag("pos-benefit-confirmation-inline").assertIsDisplayed()
        compose.onNodeWithText("Reconnect to complete").assertIsNotEnabled()
        compose.runOnIdle { state.value = state.value.copy(online = true, checkoutBusy = true) }
        compose.onNodeWithText("Completion unavailable").assertIsNotEnabled()
        compose.runOnIdle { state.value = state.value.copy(checkoutBusy = false) }

        val actions = compose.onNodeWithTag("pos-benefit-confirmation-actions")
            .assertIsDisplayed().getUnclippedBoundsInRoot()
        val root = compose.onNodeWithTag("pos-layout-root").getUnclippedBoundsInRoot()
        assertTrue("Zero-total completion must remain reachable: actions=$actions root=$root",
            actions.top >= root.top && actions.bottom <= root.bottom)
        compose.onNodeWithText("COMPLETE BENEFIT · 0 DUE")
            .assertIsDisplayed().assertIsEnabled().performClick()
        compose.runOnIdle { assertEquals(1, completions) }
        compose.onNodeWithText("Completion submitted once").assertIsNotEnabled().performClick()
        compose.runOnIdle { assertEquals(1, completions) }
    }

    @Test
    fun heldGamingInlinePaymentAndZeroCompletionHideGenericVoid() {
        verifyHeldGenericVoidEligibility(screenWidthDp = 1024, inline = true)
    }

    @Test
    fun heldGamingDialogPaymentAndZeroCompletionHideGenericVoid() {
        verifyHeldGenericVoidEligibility(screenWidthDp = 600, inline = false)
    }

    private fun verifyHeldGenericVoidEligibility(screenWidthDp: Int, inline: Boolean) {
        val state = mutableStateOf(
            PosUiState(
                online = true,
                activeShiftId = "shift-1",
                canCollectPayment = true,
                preparedHeldCheckout = preparedHeldCheckout("session-positive"),
            ),
        )
        renderDynamic(
            state = state,
            viewportSize = mutableStateOf(screenWidthDp to 640),
            screenWidthDpOverride = screenWidthDp,
        )
        fun checkout(type: String, zero: Boolean) {
            compose.runOnIdle {
                state.value = state.value.copy(
                    preparedHeldCheckout = if (zero) {
                        preparedHeldCheckout(
                            claimToken = "$type-zero",
                            discountMinor = 12_000L,
                            totalMinor = 0L,
                            dueMinor = 0L,
                            type = type,
                        )
                    } else {
                        preparedHeldCheckout(claimToken = "$type-positive", type = type)
                    },
                )
            }
            if (inline) {
                val tag = if (zero) "pos-benefit-confirmation-inline" else "pos-payment-confirmation-inline"
                compose.onNodeWithTag(tag).assertIsDisplayed()
                compose.onNode(isDialog()).assertDoesNotExist()
            } else {
                compose.onNode(isDialog()).assertExists()
            }
            if (zero) {
                compose.onNodeWithText("COMPLETE BENEFIT · 0 DUE").assertIsEnabled()
            } else {
                compose.onNodeWithText("Enter cash received").assertExists()
            }
        }

        for (zero in listOf(false, true)) {
            checkout(type = "session", zero = zero)
            compose.onNodeWithText("Void bill").assertDoesNotExist()

            checkout(type = "dine_in", zero = zero)
            compose.onNodeWithText("Void bill").assertIsEnabled()
        }
    }

    @Test
    fun namedRewardRequiresReviewAndDispatchesItsStableKeyOnce() {
        val dispatched = mutableListOf<String>()
        render(
            PosUiState(
                online = true,
                activeShiftId = "shift-1",
                canCollectPayment = true,
                customerPhone = "9999999999",
                customerLoyaltyPoints = 100,
                loyaltyProgramRevision = 4,
                loyaltyProgramRules = LoyaltyProgramRulesDto(
                    gamingEarnPoints = 2,
                    gamingEarnRupees = 10,
                    minorPerPoint = 11,
                    ranks = listOf(
                        LoyaltyRankRuleDto("rookie", "Rookie", 0, 0),
                        LoyaltyRankRuleDto("player", "Player", 200, 50),
                        LoyaltyRankRuleDto("pro", "Pro", 500, 150),
                        LoyaltyRankRuleDto("legend", "Legend", 1_000, 300),
                    ),
                    rewards = listOf(
                        LoyaltyRewardRuleDto(
                            key = "snack",
                            label = "Free snack or drink",
                            description = "One fixed credit on this bill",
                            pointsCost = 60,
                            valueMinor = 4_000,
                            minRankKey = "rookie",
                            enabled = true,
                        ),
                    ),
                ),
                directCheckoutReview = DirectCheckoutReview(
                    localId = "direct-reward-1",
                    revision = 1,
                    orderId = "server-reward-1",
                    shiftId = "shift-1",
                    subtotalMinor = 12_000,
                    discountMinor = 0,
                    pointsRedeemedMinor = 0,
                    pointsRedeemed = 0,
                    taxMinor = 0,
                    roundOffMinor = 0,
                    totalMinor = 12_000,
                    dueMinor = 12_000,
                    checkoutVersion = 7,
                ),
            ),
            eligibleRewardCatalog = EligibleRewardCatalogState(
                phone = "9999999999",
                programRevision = 4,
                rewards = listOf(
                    CustomerRewardEligibility(
                        programRevision = 4,
                        key = "snack",
                        name = "Free snack or drink",
                        description = "One fixed credit on this bill",
                        pointsCost = 60,
                        valueMinor = 4_000,
                        minRank = "Rookie",
                        affordable = true,
                    ),
                ),
                verified = true,
            ),
            onRedeemDirectReward = { dispatched += it.key },
        )

        compose.onNodeWithText("Free snack or drink · 60 pts → 40.00")
            .performScrollTo().assertIsDisplayed().assertIsEnabled().performClick()
        compose.runOnIdle { assertTrue(dispatched.isEmpty()) }
        compose.onNodeWithText("Review Free snack or drink")
            .performScrollTo().assertIsDisplayed()
        compose.onNodeWithText(
            "60 points → 40.00 fixed bill credit · program revision 4",
        ).performScrollTo().assertIsDisplayed()
        compose.onNodeWithText("Confirm reward")
            .performScrollTo().assertIsDisplayed().assertIsEnabled().performClick()
        compose.runOnIdle { assertEquals(listOf("snack"), dispatched) }
    }

    private fun render(
        state: PosUiState,
        presentation: WorkspacePresentationPolicy =
            WorkspaceFeatureProfiles.Active.presentationPolicy(),
        onUpdateHeldOrderDiscount: (String, Long) -> Unit = { _, _ -> },
        onPrepareDirectCheckout: () -> Unit = {},
        onRedeemDirectReward: (ReviewedRewardRedemption) -> Unit = {},
        eligibleRewardCatalog: EligibleRewardCatalogState = EligibleRewardCatalogState(),
    ) {
        renderDynamic(
            state = mutableStateOf(state),
            presentation = presentation,
            onUpdateHeldOrderDiscount = onUpdateHeldOrderDiscount,
            onPrepareDirectCheckout = onPrepareDirectCheckout,
            onRedeemDirectReward = onRedeemDirectReward,
            eligibleRewardCatalog = eligibleRewardCatalog,
        )
    }

    private fun renderDynamic(
        state: State<PosUiState>,
        presentation: WorkspacePresentationPolicy =
            WorkspaceFeatureProfiles.Active.presentationPolicy(),
        onUpdateHeldOrderDiscount: (String, Long) -> Unit = { _, _ -> },
        onDismissNotice: () -> Unit = {},
        onPrepareDirectCheckout: () -> Unit = {},
        onCapture: (String, Long, DirectPaymentConfirmation) -> Boolean = { _, _, _ -> true },
        onCaptureSplit: (SplitPaymentPlan, DirectPaymentConfirmation) -> Boolean = { _, _ -> true },
        onConfirmDirectZero: () -> Unit = {},
        onConfirmHeldOrder: (String, String, Long) -> Boolean = { _, _, _ -> true },
        onConfirmHeldOrderSplit: (String, SplitPaymentPlan) -> Boolean = { _, _ -> true },
        onConfirmHeldOrderZero: (String) -> Unit = {},
        onRedeemDirectReward: (ReviewedRewardRedemption) -> Unit = {},
        eligibleRewardCatalog: EligibleRewardCatalogState = EligibleRewardCatalogState(),
        onAddItem: (MenuItemEntity) -> Unit = {},
        onIncrementLine: (String) -> Unit = {},
        onSelectCategory: (String?) -> Unit = {},
        onClearCart: () -> Unit = {},
        viewportSize: State<Pair<Int, Int>>? = null,
        workspaceDestination: MutableState<Destination>? = null,
        screenWidthDpOverride: Int? = null,
        productionWindowInsets: Boolean = false,
        favouriteItemIds: State<Set<String>>? = null,
        onToggleFavourite: ((String) -> Unit)? = null,
        onPrepareHeldOrder: (HeldOrderCacheEntity) -> Unit = {},
    ) {
        if (productionWindowInsets) {
            compose.activityRule.scenario.onActivity { activity ->
                WindowCompat.setDecorFitsSystemWindows(activity.window, false)
                activity.window.setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE)
            }
        }
        compose.setContent {
            DCompanyTheme {
                Surface(Modifier.fillMaxSize(), color = MaterialTheme.colorScheme.background) {
                    val viewportModifier = viewportSize?.value?.let { (widthDp, heightDp) ->
                        Modifier.width(widthDp.dp).height(heightDp.dp)
                    } ?: Modifier.fillMaxSize()
                    // Surface propagates its full-window minimum constraints to its
                    // direct child. A loose parent lets this test exercise the
                    // requested content viewport instead of silently using 1280x900.
                    val rootModifier = if (productionWindowInsets) {
                        Modifier.windowInsetsPadding(WindowInsets.safeDrawing)
                    } else Modifier
                    Box(Modifier.fillMaxSize().then(rootModifier)) {
                    Box(
                        viewportModifier.background(MaterialTheme.colorScheme.background)
                            .testTag("pos-layout-root"),
                    ) {
                        val posContent: @Composable () -> Unit = {
                        PosScreen(
                            state = state.value,
                            recentReceipts = emptyList(),
                            canonicalReceipts = emptyList(),
                            receiptHistoryHasMore = false,
                            receiptHistoryLoading = false,
                            receiptHistoryError = null,
                            unacknowledgedReceipt = null,
                            access = PosAccess(
                                canCreateAndCollect = true,
                                canVoid = true,
                                canApplyDiscount = true,
                            ),
                            onAccessChanged = {},
                            onAdd = onAddItem,
                            onAddConfigured = { _, _, _, _ -> },
                            onRemove = {},
                            onIncrementLine = onIncrementLine,
                            onDecrementLine = {},
                            onSelectCategory = onSelectCategory,
                            onClearCart = onClearCart,
                            onUpdateDraftDetails = { _, _, _, _ -> },
                            onRefresh = {},
                            onPrepareDirectCheckout = onPrepareDirectCheckout,
                            onContinueDirectCheckout = {},
                            onDismissDirectCheckout = {},
                            onConfirmDirectZero = onConfirmDirectZero,
                            onRedeemDirectPoints = {},
                            onRedeemDirectReward = onRedeemDirectReward,
                            onCapture = onCapture,
                            onCaptureSplit = onCaptureSplit,
                            onRetryRejectedSale = {},
                            onRetryHeldPayment = {},
                            onPrepareHeldOrder = onPrepareHeldOrder,
                            onUpdateHeldOrderDiscount = onUpdateHeldOrderDiscount,
                            onContinueHeldOrder = {},
                            onConfirmHeldOrder = onConfirmHeldOrder,
                            onConfirmHeldOrderSplit = onConfirmHeldOrderSplit,
                            onConfirmHeldOrderZero = onConfirmHeldOrderZero,
                            onVoidOrder = { _, _, _ -> },
                            onDismissHeldOrderReview = {},
                            onDismissHeldOrder = {},
                            onDismissNotice = onDismissNotice,
                            onAcknowledgeReceipt = {},
                            onRefreshReceiptHistory = {},
                            onLoadMoreReceiptHistory = {},
                            onOpenCanonicalReceipt = {},
                            onFocusOldestOverdue = {},
                            onSnoozeOverdue = {},
                            onUnmuteOverdue = {},
                            onDismissHeldFocus = {},
                            eligibleRewardCatalog = eligibleRewardCatalog,
                            presentation = presentation,
                            favouriteItemIds = favouriteItemIds?.value.orEmpty(),
                            onToggleFavourite = onToggleFavourite,
                        )
                        }
                        val posScreen: @Composable () -> Unit = {
                            if (screenWidthDpOverride == null) {
                                posContent()
                            } else {
                                val configuration = Configuration(LocalConfiguration.current).apply {
                                    screenWidthDp = screenWidthDpOverride
                                }
                                CompositionLocalProvider(LocalConfiguration provides configuration, content = posContent)
                            }
                        }
                        val activeDestination = workspaceDestination
                        if (activeDestination == null) {
                            posScreen()
                        } else {
                            WorkspaceScaffold(
                                destinations = listOf(Destination.Pos, Destination.Shift),
                                currentDestination = activeDestination.value,
                                employeeName = "Fixture cashier",
                                locationLabel = "Fixture till",
                                connectivityProblem = SyncAvailabilityProblem.NONE,
                                outboxWorkStatus = OutboxWorkStatus(),
                                syncing = false,
                                canChangeTill = false,
                                onOpenSupport = {},
                                onChangeTill = {},
                                onSignOut = {},
                                onDestinationChanged = { activeDestination.value = it },
                            ) { destination, _ ->
                                when (destination) {
                                    Destination.Pos -> posScreen()
                                    Destination.Shift -> Box(
                                        Modifier.fillMaxSize().testTag("workspace-away-from-pos"),
                                    )
                                    else -> error("Unexpected fixture destination: $destination")
                                }
                            }
                        }
                    }
                    }
                }
            }
        }
    }

    private fun verifyHeldDiscountNoticeLayering(noticeBeforeRefresh: Boolean) {
        val initialReview = heldDiscountReview(
            manualDiscountMinor = 0L,
            totalMinor = 23_000L,
            dueMinor = 23_000L,
            checkoutVersion = 1L,
        )
        val refreshedReview = heldDiscountReview(
            manualDiscountMinor = 2_000L,
            totalMinor = 21_000L,
            dueMinor = 21_000L,
            checkoutVersion = 2L,
        )
        val notice = "Manual discount ₹20.00 applied. Review the refreshed total before payment."
        val state = mutableStateOf(
            PosUiState(
                items = emptyList(),
                operationalItems = emptyList(),
                menuEmpty = true,
                everSynced = true,
                online = true,
                activeShiftId = "shift-1",
                canCollectPayment = true,
                heldOrderReview = initialReview,
            ),
        )
        val updates = mutableListOf<Pair<String, Long>>()
        renderDynamic(
            state = state,
            onUpdateHeldOrderDiscount = { orderId, amount -> updates += orderId to amount },
            onDismissNotice = { state.value = state.value.copy(notice = null) },
        )

        // This helper verifies how the success notice and refreshed held-bill
        // review layer. Exercise the entry's touch fallback so the assertion
        // does not race a still-opening platform IME; keyboard Done/focus is
        // covered independently by the held-bill input test above.
        compose.onNodeWithContentDescription("Clear Manual discount")
            .performScrollTo().assertIsEnabled().performClick()
        compose.onNodeWithContentDescription("Digit 2")
            .performScrollTo().assertIsEnabled().performClick()
        compose.onNodeWithContentDescription("Digit 0")
            .performScrollTo().assertIsEnabled().performClick()
        compose.onNodeWithTag("pos-held-review-apply-discount")
            .assertIsDisplayed().assertIsEnabled().performClick()
        compose.runOnIdle {
            assertEquals(listOf("held-notice-1" to 2_000L), updates)
        }

        if (noticeBeforeRefresh) {
            compose.runOnIdle { state.value = state.value.copy(notice = notice) }
            compose.onNodeWithTag("pos-inline-notice").assertIsDisplayed()
            compose.onNodeWithText(notice).assertIsDisplayed()
            compose.runOnIdle { state.value = state.value.copy(heldOrderReview = refreshedReview) }
        } else {
            compose.runOnIdle { state.value = state.value.copy(heldOrderReview = refreshedReview) }
            compose.waitForIdle()
            compose.runOnIdle { state.value = state.value.copy(notice = notice) }
        }

        compose.onNodeWithTag("pos-inline-notice")
            .assertIsDisplayed()
            .assert(
                SemanticsMatcher.expectValue(
                    SemanticsProperties.LiveRegion,
                    LiveRegionMode.Polite,
                ),
            )
        compose.onNodeWithTag("pos-held-review-inline").assertIsDisplayed()
        compose.onNodeWithText(notice).assertIsDisplayed()
        compose.onNodeWithText("Dismiss").assertIsDisplayed().performClick()
        compose.waitForIdle()

        compose.onNodeWithText(notice).assertDoesNotExist()
        compose.onNodeWithTag("pos-inline-notice").assertDoesNotExist()
        compose.onNodeWithTag("pos-held-review-inline").assertIsDisplayed()
        compose.onNodeWithText("Review PS5 Station 3").assertIsDisplayed()
        compose.onNode(hasSetTextAction()).assert(
            SemanticsMatcher.expectValue(
                SemanticsProperties.EditableText,
                AnnotatedString("20"),
            ),
        ).assertIsEnabled()
        compose.onNodeWithTag("pos-held-review-apply-discount")
            .assertIsDisplayed().assertIsNotEnabled()
        compose.onNodeWithText("Continue to payment · 210.00")
            .assertIsDisplayed().assertIsEnabled()
        compose.runOnIdle {
            assertEquals(listOf("held-notice-1" to 2_000L), updates)
        }
    }

    private fun heldDiscountReview(
        manualDiscountMinor: Long,
        totalMinor: Long,
        dueMinor: Long,
        checkoutVersion: Long,
    ) = HeldOrderReview(
        orderId = "held-notice-1",
        shiftIdAtReview = "shift-1",
        sourceLabel = "PS5 Station 3",
        invoiceNo = null,
        type = "gaming",
        subtotalMinor = 23_000L,
        discountMinor = manualDiscountMinor,
        manualDiscountMinor = manualDiscountMinor,
        pointsRedeemedMinor = 0L,
        pointsRedeemed = 0,
        taxMinor = 0L,
        roundOffMinor = 0L,
        tipMinor = 0L,
        totalMinor = totalMinor,
        paidMinor = 0L,
        dueMinor = dueMinor,
        checkoutVersion = checkoutVersion,
        maxManualDiscountMinor = 23_000L,
        lines = listOf(
            HeldOrderReviewLine(
                identity = "held-notice-line",
                name = "PS5 Station 3 · Solo · 60 min",
                quantity = 1.0,
                unitPriceMinor = 23_000L,
                discountMinor = manualDiscountMinor,
                lineTotalMinor = totalMinor,
                variantName = null,
                modifiers = emptyList(),
                note = null,
            ),
        ),
    )

    private fun preparedHeldCheckout(
        claimToken: String,
        subtotalMinor: Long = 12_000L,
        discountMinor: Long = 0L,
        totalMinor: Long = 12_000L,
        dueMinor: Long = 12_000L,
        type: String = "session",
    ) = PreparedHeldCheckout(
        orderId = "held-1",
        shiftIdAtClaim = "shift-1",
        sourceLabel = "PS5 Station 1",
        type = type,
        subtotalMinor = subtotalMinor,
        discountMinor = discountMinor,
        manualDiscountMinor = 0L,
        pointsRedeemedMinor = 0L,
        pointsRedeemed = 0,
        taxMinor = 0L,
        roundOffMinor = 0L,
        tipMinor = 0L,
        totalMinor = totalMinor,
        paidMinor = 0L,
        dueMinor = dueMinor,
        claimToken = claimToken,
        claimExpiresAtMillis = Long.MAX_VALUE,
        claimOrderVersion = 8L,
    )

}
