package cloud.dcompany.erp.ui.screens.gaming

import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.width
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.test.assertHasClickAction
import androidx.compose.ui.test.assertHeightIsAtLeast
import androidx.compose.ui.test.assertIsEnabled
import androidx.compose.ui.test.assertTextEquals
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.assertIsNotEnabled
import androidx.compose.ui.test.assertIsSelected
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.onAllNodesWithContentDescription
import androidx.compose.ui.test.onAllNodesWithTag
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.test.performTouchInput
import androidx.compose.ui.unit.dp
import cloud.dcompany.erp.core.auth.CacheScope
import cloud.dcompany.erp.core.auth.CacheScopeLease
import cloud.dcompany.erp.core.auth.GamingAccess
import cloud.dcompany.erp.core.net.MeResponse
import cloud.dcompany.erp.ui.theme.DCompanyTheme
import cloud.dcompany.erp.ui.ReviewLayoutController
import cloud.dcompany.erp.ui.ReviewLayoutSnapshot
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotSame
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test

/** True Activity recreation, with a fresh initially empty catalogue before Room projection arrives. */
class GamingDraftRecreationUiTest {
    @get:Rule val compose = createAndroidComposeRule<ComponentActivity>()
    private val me = MeResponse("owner", "owner@example.test", "Owner", listOf("owner"),
        companyId = "company", branchId = null, effectivePermissions = listOf("gaming.sessions.manage"))
    private fun authority(generation: Long = 1, profile: MeResponse = me, terminal: String = "till") =
        gamingDraftAuthority(profile, CacheScopeLease(CacheScope(profile.userId, profile.companyId,
            profile.branchId, terminal), generation), terminal)
    private val currentAuthority = mutableStateOf(authority())
    private val stations = (1..2).map { Station("ps5-$it", "PS5-$it", "PS5 Station $it", "ps5", 12_000) }
    private val loaded = GamingUiState(
        catalogueLoaded = true, stations = stations, everSynced = true, refreshing = false,
        activeShiftId = "fixture-shift", activeShiftServerConfirmed = true,
        packages = listOf(
            GamingPackage(id = "single-30", code = "single-30", stationType = "ps5", variant = "single",
                kind = "base", name = "Single30", durationMinutes = 30, priceMinor = 8_000),
            GamingPackage(id = "dual-30", code = "dual-30", stationType = "ps5", variant = "dual",
                kind = "base", name = "Dual30", durationMinutes = 30, priceMinor = 10_000,
                includedPlayers = 2, maxPlayers = 4),
            GamingPackage(id = "dual-60", code = "dual-60", stationType = "ps5", variant = "dual",
                kind = "base", name = "Dual60", durationMinutes = 60, priceMinor = 15_000,
                includedPlayers = 2, maxPlayers = 4),
        ),
    )
    private val projection = mutableStateOf(loaded)
    private var selectedId: String? = null
    private var useFloorFixture = false
    private var prepareStartCalls = 0

    @Composable private fun Fixture() {
        DCompanyTheme {
            GamingDraftScope(currentAuthority.value) {
                var selected by rememberSaveable { mutableStateOf<String?>(null) }
                var detailsOpen by rememberSaveable { mutableStateOf(!useFloorFixture) }
                var floorVisible by rememberSaveable { mutableStateOf(true) }
                val floorLayout = if (useFloorFixture) {
                    remember { ReviewLayoutController(ReviewLayoutSnapshot(locked = true)) {} }
                } else null
                val state = projection.value
                LaunchedEffect(state.catalogueLoaded, state.stations, selected) {
                    selected = resolveGamingCommandStationId(state.stations.map(Station::id), selected, state.catalogueLoaded)
                }
                selectedId = selected
                if (!state.catalogueLoaded) Text("Loading scoped catalogue")
                else Box(Modifier.width(1280.dp).height(744.dp).testTag("gaming-draft-fixture-root")) {
                    GamingCommandWorkspace(
                        state = state, access = GamingAccess(canManageSessions = true),
                        filters = listOf(StationFilter("all", "All")), selectedFilter = "all",
                        visibleStations = state.stations, selectedStationId = selected,
                        showDetail = detailsOpen, focusStationId = null, focusRequested = false,
                        startTerminalBlockMessage = null,
                        wallClock = remember { mutableLongStateOf(1_779_989_200_000L) }, attentionCount = 0,
                        onSelectFilter = {}, onSelectStation = { selected = it; detailsOpen = true },
                        onBackToBoard = { if (useFloorFixture) detailsOpen = false },
                        onOpenAttention = {}, onRefresh = {}, onStart = {},
                        onPrepareStart = { prepareStartCalls++ },
                        onConfirmStart = { _, _, _, _, _, _, _, _ -> error("Read-only fixture must not start") },
                        onStop = { _, _ -> }, onSend = {}, onCancelUnbilled = {}, onExtendTimer = {},
                        onExtendPackage = { _, _ -> }, onTransfer = {}, onPauseResume = {}, onReconcile = {},
                        onRepairBilling = {}, onResolveLegacyStart = {}, onDiscardPackageExtension = {},
                        onAddItems = {}, onVoidAddon = { _, _ -> }, onReviewRejectedAddon = {}, onManageParticipants = {},
                        reviewLayout = floorLayout,
                        floorOrder = if (useFloorFixture) state.stations.map(Station::id) else null,
                        floorVisible = floorVisible,
                        onToggleFloor = { floorVisible = !floorVisible },
                    )
                }
            }
        }
    }

    private fun addPlayerControl() = if (
        compose.onAllNodesWithContentDescription("Add player").fetchSemanticsNodes().isNotEmpty()
    ) compose.onNodeWithContentDescription("Add player") else compose.onNodeWithText("Add player")

    private fun assertFourPlayers() {
        if (compose.onAllNodesWithTag("gaming-booked-player-count").fetchSemanticsNodes().isNotEmpty()) {
            compose.onNodeWithTag("gaming-booked-player-count").performScrollTo().assertTextEquals("4/4")
        } else {
            compose.onNodeWithTag("gaming-mode-dual").performScrollTo().assertTextEquals("Dual 4")
        }
    }

    private fun chooseDualFourSixty() {
        compose.onNodeWithTag("gaming-station-ps5-2").performClick()
        compose.onNodeWithTag("gaming-mode-dual").performScrollTo().performClick()
        repeat(2) { addPlayerControl().performScrollTo().performClick() }
        compose.onNodeWithTag("gaming-mode-dual").performScrollTo().assertIsDisplayed().assertIsSelected()
        assertFourPlayers()
        addPlayerControl().performScrollTo().assertIsDisplayed().assertIsNotEnabled()
        compose.onNodeWithText("2 extra controllers · 60.00 surcharge").performScrollTo().assertIsDisplayed()
        compose.onNodeWithContentDescription("Choose 60 minutes, 210.00").assertDoesNotExist()
        compose.onNodeWithContentDescription("Session duration dial").performTouchInput {
            down(Offset(width * 0.50f, height * 0.90f))
            repeat(12) { step ->
                val angle = Math.toRadians((90f + (step + 1) * 15f).toDouble())
                moveTo(Offset(width * (0.5f + 0.4f * kotlin.math.cos(angle).toFloat()),
                    height * (0.5f + 0.4f * kotlin.math.sin(angle).toFloat())), delayMillis = 16)
            }
            up()
        }
        compose.onNodeWithContentDescription("Choose 60 minutes, 210.00").assertIsDisplayed()
        assertStartAction("Start 60 min · 210.00", "ps5-2")
        compose.runOnIdle { assertEquals("ps5-2", selectedId) }
    }

    private fun assertStartAction(expected: String, stationId: String) {
        val start = compose.onNodeWithTag("gaming-start-action")
            .performScrollTo()
            .assertIsDisplayed()
            .assertHasClickAction()
            .assertIsEnabled()
            .assertHeightIsAtLeast(48.dp)
            .assertTextEquals(expected)
        val target = start.fetchSemanticsNode().boundsInRoot
        val visible = listOf(
            compose.onNodeWithTag("gaming-draft-fixture-root").fetchSemanticsNode().boundsInRoot,
            compose.onNodeWithTag("gaming-inline-expansion-$stationId").fetchSemanticsNode().boundsInRoot,
            compose.onNodeWithTag("gaming-control-pane").fetchSemanticsNode().boundsInRoot,
            compose.onNodeWithTag("gaming-detail-viewport").fetchSemanticsNode().boundsInRoot,
        ).reduce(::intersection)
        assertTrue("Start must have non-empty bounds: $target", target.width > 0f && target.height > 0f)
        assertTrue("Start must be fully contained in the visible detail viewport: target=$target visible=$visible",
            target.left >= visible.left - 1f && target.top >= visible.top - 1f &&
                target.right <= visible.right + 1f && target.bottom <= visible.bottom + 1f)
    }

    private fun intersection(left: Rect, right: Rect): Rect = Rect(
        left = maxOf(left.left, right.left),
        top = maxOf(left.top, right.top),
        right = minOf(left.right, right.right),
        bottom = minOf(left.bottom, right.bottom),
    )

    // Use the same composition ancestry on both Activity instances, as onCreate does.
    // Different setContent lambda callsites have different implicit rememberSaveable keys.
    private fun installFixtureContent(activity: ComponentActivity) {
        activity.setContent { Fixture() }
    }

    private fun recreateWithInitialEmpty(authority: GamingDraftAuthority?) {
        val previousActivity = compose.activity
        compose.activityRule.scenario.recreate()
        compose.activityRule.scenario.onActivity { activity ->
            assertNotSame(previousActivity, activity)
            currentAuthority.value = authority
            projection.value = GamingUiState()
            installFixtureContent(activity)
        }
    }

    @Test fun floorDefersControlsThenRetainsDraftAcrossListAndRecreation() {
        useFloorFixture = true
        compose.activityRule.scenario.onActivity(::installFixtureContent)
        compose.onNodeWithTag("gaming-station-floor").assertIsDisplayed()
        compose.onNodeWithTag("gaming-station-board").assertDoesNotExist()
        compose.onNodeWithTag("gaming-start-action").assertDoesNotExist()
        compose.runOnIdle { assertEquals(0, prepareStartCalls) }

        compose.onNodeWithText("View list").performClick()
        compose.onNodeWithTag("gaming-station-board").assertIsDisplayed()
        compose.onNodeWithTag("gaming-start-action").assertDoesNotExist()
        compose.runOnIdle { assertEquals(0, prepareStartCalls) }
        compose.onNodeWithText("View floor").performClick()
        compose.onNodeWithTag("gaming-station-floor").assertIsDisplayed()
        chooseDualFourSixty()
        compose.runOnIdle { assertEquals(1, prepareStartCalls) }

        compose.onNodeWithTag("gaming-station-details-ps5-2").performScrollTo().performClick()
        compose.onNodeWithTag("gaming-station-floor").assertIsDisplayed()
        compose.onNodeWithTag("gaming-start-action").assertDoesNotExist()
        compose.onNodeWithText("View list").performClick()
        compose.onNodeWithTag("gaming-station-board").assertIsDisplayed()
        compose.onNodeWithText("View floor").performClick()
        compose.onNodeWithTag("gaming-station-ps5-2").performClick()
        assertStartAction("Start 60 min · 210.00", "ps5-2")
        compose.runOnIdle { assertEquals(1, prepareStartCalls) }

        compose.onNodeWithTag("gaming-station-details-ps5-2").performScrollTo().performClick()
        recreateWithInitialEmpty(authority())
        compose.onNodeWithText("Loading scoped catalogue").assertIsDisplayed()
        compose.runOnIdle { projection.value = loaded }
        compose.onNodeWithTag("gaming-station-floor").assertIsDisplayed()
        compose.onNodeWithTag("gaming-start-action").assertDoesNotExist()
        compose.onNodeWithTag("gaming-station-ps5-2").performClick()
        assertStartAction("Start 60 min · 210.00", "ps5-2")
        assertFourPlayers()
    }

    @Test fun realActivityRecreationRestoresStationAndTariffAfterInitialEmptyCatalogue() {
        compose.activityRule.scenario.onActivity(::installFixtureContent)
        chooseDualFourSixty()
        recreateWithInitialEmpty(authority())
        compose.onNodeWithText("Loading scoped catalogue").assertIsDisplayed()
        compose.onNodeWithTag("gaming-start-action").assertDoesNotExist()
        compose.runOnIdle { assertEquals("ps5-2", selectedId); projection.value = loaded }
        assertStartAction("Start 60 min · 210.00", "ps5-2")
        compose.onNodeWithTag("gaming-mode-dual").performScrollTo().assertIsDisplayed().assertIsSelected()
        assertFourPlayers()
        addPlayerControl().performScrollTo().assertIsDisplayed().assertIsNotEnabled()
        compose.onNodeWithText("2 extra controllers · 60.00 surcharge").performScrollTo().assertIsDisplayed()
        compose.runOnIdle {
            assertEquals("ps5-2", selectedId)
            projection.value = loaded.copy(stations = listOf(stations.first()))
        }
        assertStartAction("Start 30 min · 80.00", "ps5-1")
        compose.runOnIdle { assertEquals("ps5-1", selectedId) }
    }

    @Test fun recreationWithNewLoginGenerationCannotRestoreOldStationOrTariff() {
        compose.activityRule.scenario.onActivity(::installFixtureContent); chooseDualFourSixty()
        recreateWithInitialEmpty(authority(generation = 2))
        compose.runOnIdle { projection.value = loaded }
        assertStartAction("Start 30 min · 80.00", "ps5-1")
        compose.runOnIdle { assertEquals("ps5-1", selectedId) }
    }

    @Test fun changedProfileAndTerminalResetWhileMissingLeaseExposesNoDraftAction() {
        compose.activityRule.scenario.onActivity(::installFixtureContent); chooseDualFourSixty()
        recreateWithInitialEmpty(authority(profile = me.copy(effectivePermissions = emptyList()), terminal = "other-till"))
        compose.runOnIdle { projection.value = loaded }
        assertStartAction("Start 30 min · 80.00", "ps5-1")
        compose.runOnIdle { assertEquals("ps5-1", selectedId); currentAuthority.value = null }
        compose.onNodeWithText("Verifying Gaming workspace. Draft actions are unavailable.").assertIsDisplayed()
        compose.onNodeWithTag("gaming-start-action").assertDoesNotExist()
    }

    @Test fun endedStationHeaderUsesReadablePaymentDuePresentation() {
        projection.value = loaded.copy(sessions = listOf(GameSession(
            id = "ended", stationId = "ps5-1", shiftId = "fixture-shift", status = "ended",
            startAt = "2026-10-19T00:00:00Z", endAt = "2026-10-19T00:30:00Z", amountMinor = 8_000,
        )))
        compose.activityRule.scenario.onActivity(::installFixtureContent)
        compose.onNodeWithText("Paymentdue").assertDoesNotExist()
        compose.onNodeWithTag("gaming-selected-status").assertIsDisplayed().assertTextEquals("Payment due")
    }
}
