package cloud.dcompany.erp.ui.screens.gaming

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.wrapContentHeight
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.width
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.SideEffect
import androidx.compose.runtime.mutableStateOf
import androidx.compose.ui.Modifier
import androidx.compose.ui.Alignment
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.LocalLayoutDirection
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.unit.Density
import androidx.compose.ui.unit.LayoutDirection
import androidx.compose.ui.test.assertTextEquals
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.getUnclippedBoundsInRoot
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.junit4.StateRestorationTester
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.unit.dp
import cloud.dcompany.erp.ui.screens.shift.ShiftBlockerActions
import cloud.dcompany.erp.ui.theme.DCompanyTheme
import org.junit.Assert.assertEquals
import org.junit.Assert.assertSame
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test

class GamingNextActionUiTest {
    @get:Rule val compose = createComposeRule()

    @Test fun headlineWashKeepsOriginalClampedAndFractionalGeometryInBothDirections() {
        val directMeasure = mutableStateOf(false)
        val width = mutableStateOf(640.dp)
        val direction = mutableStateOf(LayoutDirection.Ltr)
        compose.setContent {
            CompositionLocalProvider(
                LocalDensity provides Density(1.25f, 1.3f),
                LocalLayoutDirection provides direction.value,
            ) {
                DCompanyTheme {
                    val textBlock: @Composable (Modifier) -> Unit = { modifier ->
                        Column(
                            modifier.padding(start = 10.dp, top = 4.dp, bottom = 4.dp)
                                .testTag("headline-width-region"),
                        ) { Spacer(Modifier.fillMaxWidth().height(24.dp)) }
                    }
                    Box(Modifier.width(width.value).height(96.dp)) {
                        if (directMeasure.value) {
                            Box(Modifier.fillMaxSize()) {
                                Box(
                                    Modifier.wrapContentHeight().align(Alignment.CenterStart)
                                        .testTag("headline-width-wash").gamingHeadlineWashMeasure(),
                                ) { textBlock(Modifier.fillMaxWidth()) }
                            }
                        } else {
                            BoxWithConstraints(Modifier.fillMaxSize()) {
                                val washWidth = minOf(maxWidth, 580.dp)
                                Box(
                                    Modifier.width(washWidth).wrapContentHeight().align(Alignment.CenterStart)
                                        .testTag("headline-width-wash"),
                                ) { textBlock(Modifier.width((washWidth - 40.dp).coerceAtLeast(1.dp))) }
                            }
                        }
                    }
                }
            }
        }
        fun bounds() = listOf("headline-width-wash", "headline-width-region").map {
            compose.onNodeWithTag(it).getUnclippedBoundsInRoot()
        }
        listOf(LayoutDirection.Ltr, LayoutDirection.Rtl).forEach { nextDirection ->
            listOf(39.5.dp, 320.dp, 579.5.dp, 641.5.dp).forEach { nextWidth ->
                compose.runOnIdle {
                    directMeasure.value = false
                    width.value = nextWidth
                    direction.value = nextDirection
                }
                val original = bounds()
                compose.runOnIdle { directMeasure.value = true }
                assertEquals("Wash and text bounds must match at $nextWidth $nextDirection", original, bounds())
            }
        }
    }

    @Test fun perStationBookingDraftSurvivesResponsiveBranchChangesAndReturningToAStation() {
        val portrait = mutableStateOf(false)
        val selected = mutableStateOf("ps5-2")
        val stations = listOf(Station("ps5-1", "PS5-1", "PS5 Station 1", "ps5", 12000),
            Station("ps5-2", "PS5-2", "PS5 Station 2", "ps5", 12000))
        val packages = listOf(
            GamingPackage("single-30", "single-30", "ps5", variant = "single", kind = "base", name = "Single 30", durationMinutes = 30, priceMinor = 8000),
            GamingPackage("dual-60", "dual-60", "ps5", variant = "dual", includedPlayers = 2,
                maxPlayers = 4, kind = "base", name = "Dual 60", durationMinutes = 60, priceMinor = 15000))
        var observed: Map<String, GamingStartSelectionState> = emptyMap()
        compose.setContent {
            DCompanyTheme {
                val selections = rememberGamingStationStartSelections(stations, packages)
                SideEffect { observed = selections }
                val editor: @Composable () -> Unit = {
                    StartSessionEditor(station = stations.first { it.id == selected.value }, packages = packages,
                        onDismiss = {}, onConfirm = { _, _, _, _, _, _ -> }, embedded = true,
                        externallyHostedDial = true, pinActions = true, selectionState = selections.getValue(selected.value))
                }
                if (portrait.value) Column(Modifier.width(284.dp).height(620.dp)) { editor() }
                else Row(Modifier.width(380.dp).height(500.dp)) { editor() }
            }
        }
        compose.runOnIdle {
            observed.getValue("ps5-2").apply {
                selectedVariant.value = "dual"; playerCount.intValue = 4; selectedPackageId.value = "dual-60"
                customerQuery.value = "Synthetic draft"
            }
        }
        compose.onNodeWithText("Start 60 min · 210.00").assertIsDisplayed()
        compose.onNodeWithTag("gaming-booked-player-count").assertTextEquals("4/4").assertIsDisplayed()
        compose.runOnIdle { portrait.value = true }
        compose.onNodeWithText("Start 60 min · 210.00").assertIsDisplayed()
        compose.onNodeWithTag("gaming-booked-player-count").assertTextEquals("4/4").assertIsDisplayed()
        compose.runOnIdle {
            assertEquals("Synthetic draft", observed.getValue("ps5-2").customerQuery.value)
            selected.value = "ps5-1"
        }
        compose.onNodeWithText("Start 30 min · 80.00").assertIsDisplayed()
        compose.runOnIdle { selected.value = "ps5-2" }
        compose.onNodeWithText("Start 60 min · 210.00").assertIsDisplayed()
        compose.onNodeWithTag("gaming-booked-player-count").assertTextEquals("4/4").assertIsDisplayed()
    }

    @Test fun unopenedStationsHaveNoDraftAndVisitedSelectionsRestoreWithoutCustomerData() {
        val restoration = StateRestorationTester(compose)
        val requested = mutableStateOf(emptySet<String>())
        val authority = mutableStateOf("company|cashier-a|branch")
        val stations = (1..3).map { Station("ps5-$it", "PS5-$it", "Station $it", "ps5", 12_000) }
        var observed: Map<String, GamingStartSelectionState> = emptyMap()
        restoration.setContent {
            val selections = rememberGamingStationStartSelections(
                stations, emptyList(), authority.value, requested.value,
            )
            SideEffect { observed = selections }
        }
        compose.runOnIdle {
            assertTrue("A closed station board must not build any booking editor", observed.isEmpty())
            requested.value = setOf("ps5-2", "unknown")
        }
        lateinit var first: GamingStartSelectionState
        compose.runOnIdle {
            assertEquals(setOf("ps5-2"), observed.keys)
            first = observed.getValue("ps5-2")
            first.playerCount.intValue = 4
            first.selectedVariant.value = "dual"
            first.selectedPackageId.value = "dual-60"
            first.customerQuery.value = "Private customer draft"
            requested.value = emptySet()
        }
        compose.runOnIdle {
            assertSame(first, observed.getValue("ps5-2"))
            requested.value = setOf("ps5-1")
        }
        compose.runOnIdle {
            assertEquals(setOf("ps5-1", "ps5-2"), observed.keys)
            assertSame(first, observed.getValue("ps5-2"))
            assertEquals("Private customer draft", observed.getValue("ps5-2").customerQuery.value)
            requested.value = emptySet()
        }
        restoration.emulateSavedInstanceStateRestore()
        compose.runOnIdle {
            assertEquals(setOf("ps5-1", "ps5-2"), observed.keys)
            val restored = observed.getValue("ps5-2")
            assertEquals(4, restored.playerCount.intValue)
            assertEquals("dual", restored.selectedVariant.value)
            assertEquals("dual-60", restored.selectedPackageId.value)
            assertEquals("", restored.customerQuery.value)
            authority.value = "company|cashier-b|branch"
        }
        compose.runOnIdle {
            assertTrue("A different login must start without the previous cashier's visited editors", observed.isEmpty())
            requested.value = setOf("ps5-2")
        }
        compose.runOnIdle {
            assertEquals(1, observed.getValue("ps5-2").playerCount.intValue)
            assertEquals("", observed.getValue("ps5-2").customerQuery.value)
        }
    }

    @Test fun nextShiftActionsStayVisibleAndDoNotMoveThePrimaryButtonBaseline() {
        val blocked = mutableStateOf(true)
        compose.setContent {
            DCompanyTheme {
                Box(Modifier.width(380.dp).height(500.dp)) {
                    StartSessionEditor(
                        station = Station("station", "PS5-1", "PS5 Station 1", "ps5", 12000),
                        packages = listOf(GamingPackage("base", "base-single-30", "ps5",
                            variant = "single", kind = "base", name = "Single 30 min", durationMinutes = 30, priceMinor = 8000)),
                        onDismiss = {}, onConfirm = { _, _, _, _, _, _ -> },
                        embedded = true, externallyHostedDial = true, pinActions = true,
                        startEnabled = !blocked.value,
                        startBlockMessage = if (blocked.value) "Open a shift before starting." else null,
                        blockerActions = {
                            if (blocked.value) ShiftBlockerActions(true, true, {}, {})
                        },
                    )
                }
            }
        }
        // No options scroll is needed to find the action beside the blocked Start.
        compose.onNodeWithTag("open-shift-here").assertIsDisplayed()
        compose.onNodeWithTag("sync-shift-here").assertIsDisplayed()
        val before = compose.onNodeWithTag("gaming-primary-action-host").getUnclippedBoundsInRoot()
        compose.runOnIdle { blocked.value = false }
        val after = compose.onNodeWithTag("gaming-primary-action-host").getUnclippedBoundsInRoot()
        assertEquals(before, after)
    }
    @Test fun changingAuthenticatedOwnerDiscardsCustomerDraftEvenWithIdenticalStationIds() {
        val authority=mutableStateOf("company|owner-a|branch")
        val station=Station("same-station","PS5-1","PS5 Station 1","ps5",12000)
        var observed:Map<String,GamingStartSelectionState> = emptyMap()
        compose.setContent {
            val selections=rememberGamingStationStartSelections(listOf(station),emptyList(),authority.value)
            SideEffect {observed=selections}
        }
        compose.runOnIdle {observed.getValue(station.id).customerQuery.value="Owner A private draft"}
        compose.runOnIdle {authority.value="company|owner-b|branch"}
        compose.runOnIdle {assertEquals("",observed.getValue(station.id).customerQuery.value)}
    }

}
