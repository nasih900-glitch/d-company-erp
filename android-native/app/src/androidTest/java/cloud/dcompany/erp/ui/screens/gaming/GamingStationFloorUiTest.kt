package cloud.dcompany.erp.ui.screens.gaming

import androidx.activity.ComponentActivity
import android.graphics.Bitmap
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.LocalLayoutDirection
import androidx.compose.ui.unit.Density
import androidx.compose.ui.unit.LayoutDirection
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.semantics.SemanticsActions
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.semantics.getOrNull
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.assertHasClickAction
import androidx.compose.ui.test.captureToImage
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.test.getUnclippedBoundsInRoot
import androidx.compose.ui.test.performTouchInput
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.IntSize
import cloud.dcompany.erp.ui.ReviewLayoutController
import cloud.dcompany.erp.ui.ReviewLayoutSnapshot
import cloud.dcompany.erp.ui.StationFloorPosition
import cloud.dcompany.erp.ui.theme.DCompanyTheme
import cloud.dcompany.erp.ui.theme.AppearancePreference
import org.junit.Assert.assertEquals
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test

class GamingStationFloorUiTest {
    @get:Rule val compose = createAndroidComposeRule<ComponentActivity>()

    @Test
    fun idleFloorLayoutKeepsCardPixelsArtworkBoundsAndClickIntent() {
        data class Case(
            val station: Station,
            val width: Dp,
            val fontScale: Float,
            val direction: LayoutDirection,
            val appearance: AppearancePreference,
        )
        val cases = listOf(
            Case(Station("idle", "PS", "North console", "ps5", 12_000), 238.dp, 1f,
                LayoutDirection.Ltr, AppearancePreference.Night),
            Case(Station("idle", "ST", "A longer streaming booth name", "streaming", 12_000), 170.5.dp, 1.3f,
                LayoutDirection.Rtl, AppearancePreference.Day),
            Case(Station("idle", "VR", "North VR pod", "vr", 12_000, isActive = false), 238.dp, 1.3f,
                LayoutDirection.Ltr, AppearancePreference.Night),
            Case(Station("idle", "ST", "Streaming booth", "streaming", 12_000), 170.5.dp, 1f,
                LayoutDirection.Rtl, AppearancePreference.Night),
        )
        val current = mutableStateOf(cases.first())
        val lean = mutableStateOf(false)
        val clock = mutableLongStateOf(0L)
        val opened = mutableListOf<String>()
        compose.setContent {
            val density = LocalDensity.current
            val case = current.value
            CompositionLocalProvider(
                LocalDensity provides Density(density.density, case.fontScale),
                LocalLayoutDirection provides case.direction,
                LocalGamingLockedFloor provides lean.value,
            ) {
                DCompanyTheme(case.appearance) {
                    val height = 117.dp * case.fontScale.coerceAtLeast(1f)
                    Box(Modifier.width(case.width).height(height)) {
                        GamingStationTile(
                            station = case.station, session = null, sessionAddons = emptyList(),
                            packages = emptyList(), wallClock = clock, selected = false, focused = false,
                            combinedBillSnapshotMinor = null, onSelect = { opened += case.station.id },
                            compact = true, dense = true, compactHeight = true,
                            compactRowHeight = height, modifier = Modifier.fillMaxSize(),
                        )
                    }
                }
            }
        }
        fun snapshot(): Pair<IntSize, IntArray> {
            val captured = compose.onNodeWithTag("gaming-station-idle").captureToImage().asAndroidBitmap()
            val readable = if (captured.config == Bitmap.Config.HARDWARE) {
                checkNotNull(captured.copy(Bitmap.Config.ARGB_8888, false))
            } else captured
            return try {
                val pixels = IntArray(readable.width * readable.height)
                readable.getPixels(pixels, 0, readable.width, 0, 0, readable.width, readable.height)
                IntSize(readable.width, readable.height) to pixels
            } finally {
                readable.recycle()
                if (readable !== captured) captured.recycle()
            }
        }
        cases.forEach { case ->
            compose.runOnIdle { current.value = case; lean.value = false; opened.clear() }
            compose.mainClock.advanceTimeBy(1_000L)
            compose.waitForIdle()
            val card = compose.onNodeWithTag("gaming-station-idle").assertHasClickAction()
            val description = card.fetchSemanticsNode().config[SemanticsProperties.ContentDescription]
            val original = snapshot()
            val artTag = "gaming-station-mark-" + stationFilterId(case.station.type)
            val originalArt = compose.onNodeWithTag(artTag, useUnmergedTree = true).getUnclippedBoundsInRoot()
            compose.runOnIdle { lean.value = true }
            val optimized = snapshot()
            assertEquals("Card dimensions must match for $case", original.first, optimized.first)
            assertArrayEquals("Idle card pixels must match for $case", original.second, optimized.second)
            assertEquals(originalArt, compose.onNodeWithTag(artTag, useUnmergedTree = true).getUnclippedBoundsInRoot())
            assertEquals(description, card.fetchSemanticsNode().config[SemanticsProperties.ContentDescription])
            card.assertHasClickAction().performClick()
            compose.runOnIdle { lean.value = false }
            card.assertHasClickAction().performClick()
            compose.runOnIdle { assertEquals(listOf(case.station.id, case.station.id), opened) }
        }
    }

    @Test
    fun sharedViewportMatchesOriginalFloorGeometryForSavedAndDefaultPositions() {
        val stations = (1..5).map { Station("ps-$it", "PS-$it", "Station $it", "ps5", 12_000) }
        val visible = mutableStateOf(stations)
        val merged = mutableStateOf(false)
        val width = mutableStateOf(640.dp)
        val fontScale = mutableStateOf(1f)
        val direction = mutableStateOf(LayoutDirection.Ltr)
        val state = GamingUiState(stations = stations)
        val layout = ReviewLayoutController(
            ReviewLayoutSnapshot(
                locked = true,
                stationPositions = mapOf("ps-1" to StationFloorPosition(.63f, .44f)),
            ),
        ) {}
        val clock = mutableLongStateOf(0L)
        compose.setContent {
            val density = LocalDensity.current
            CompositionLocalProvider(
                LocalDensity provides Density(density.density, fontScale.value),
                LocalLayoutDirection provides direction.value,
            ) {
            DCompanyTheme {
                Box(Modifier.width(width.value).height(320.dp)) {
                    if (merged.value) {
                        GamingStationFloor(
                            state, stations.map { it.id }, visible.value, layout, clock,
                            null, null, {}, {}, true,
                            modifier = Modifier.fillMaxSize(), scrollViewport = true,
                        )
                    } else {
                        BoxWithConstraints(Modifier.fillMaxSize()) {
                            GamingStationFloor(
                                state, stations.map { it.id }, visible.value, layout, clock,
                                null, null, {}, {}, true,
                                modifier = Modifier.verticalScroll(rememberScrollState()),
                                minimumHeight = maxHeight,
                            )
                        }
                    }
                }
            }
            }
        }
        fun positions() = visible.value.associate { station ->
            station.id to compose.onNodeWithTag("gaming-station-${station.id}").getUnclippedBoundsInRoot()
        }
        val original = positions()
        compose.runOnIdle { merged.value = true }
        assertEquals(original, positions())
        compose.runOnIdle { visible.value = listOf(stations.first(), stations.last()) }
        val filtered = positions()
        assertEquals(original.filterKeys { it in filtered }, filtered)
        compose.runOnIdle { merged.value = false }
        assertEquals(filtered, positions())

        listOf(320.dp to 1f, 639.5.dp to 1.3f, 700.dp to 1f).forEach { (nextWidth, nextScale) ->
            compose.runOnIdle {
                visible.value = stations
                width.value = nextWidth
                fontScale.value = nextScale
                direction.value = LayoutDirection.Rtl
            }
            val before = positions()
            compose.runOnIdle { merged.value = true }
            assertEquals("Fractional/scaled RTL placement must match the original floor", before, positions())
            compose.runOnIdle { merged.value = false }
        }
    }

    @Test
    fun lockedViewportRetainsVisibleStationWhenArrangingChanges() {
        val stations = (1..15).map { Station("ps-$it", "PS-$it", "Station $it", "ps5", 12_000) }
        val state = GamingUiState(stations = stations)
        val layout = ReviewLayoutController(ReviewLayoutSnapshot(locked = true)) {}
        val clock = mutableLongStateOf(0L)
        compose.setContent {
            DCompanyTheme {
                Box(Modifier.width(640.dp).height(240.dp)) {
                    GamingStationFloor(
                        state, stations.map { it.id }, stations, layout, clock,
                        null, null, {}, {}, true,
                        modifier = Modifier.fillMaxSize(), scrollViewport = true,
                    )
                }
            }
        }
        val last = compose.onNodeWithTag("gaming-station-ps-15").performScrollTo()
        val before = last.getUnclippedBoundsInRoot()
        val viewport = compose.onNodeWithTag("gaming-station-floor").getUnclippedBoundsInRoot()
        assertTrue("The last station must be brought into the viewport", before.top >= viewport.top && before.bottom <= viewport.bottom + 1.dp)
        compose.runOnIdle { layout.setLocked(false) }
        assertEquals("Arranging must preserve the scroll position", before, last.getUnclippedBoundsInRoot())
        compose.runOnIdle { layout.setLocked(true) }
        assertEquals("Locking must preserve the scroll position", before, last.getUnclippedBoundsInRoot())
    }

    @Test
    fun heldStationRemainsAtDropAfterFilteringAndReopeningTheLayout() {
        val ps = Station("ps", "PS", "PlayStation 5", "ps5", 12000)
        val vr = Station("vr", "VR", "Virtual reality", "vr", 10000)
        val state = GamingUiState(stations = listOf(ps, vr))
        val visible = mutableStateOf(state.stations)
        val saved = mutableListOf<ReviewLayoutSnapshot>()
        val layout = mutableStateOf(ReviewLayoutController(ReviewLayoutSnapshot()) { saved += it })
        val clock = mutableLongStateOf(0L)
        val front = mutableStateOf<String?>(null)
        val opened = mutableListOf<String>()
        compose.setContent {
            DCompanyTheme {
                GamingStationFloor(
                    state, listOf(ps.id, vr.id), visible.value, layout.value, clock,
                    focusedId = null, frontId = front.value, bringForward = { front.value = it },
                    onSelect = { opened += it }, gesturesEnabled = true,
                    modifier = Modifier.fillMaxWidth(), minimumHeight = 320.dp,
                )
            }
        }
        val tile = compose.onNodeWithTag("gaming-station-ps")
        val editSemantics = tile.fetchSemanticsNode().config
        assertEquals("Bring station forward", editSemantics[SemanticsActions.OnClick].label)
        assertEquals(listOf("Move left", "Move right", "Move up", "Move down"),
            editSemantics[SemanticsActions.CustomActions].map { it.label })
        val initial = tile.fetchSemanticsNode().boundsInRoot.topLeft
        tile.performTouchInput { down(center) }
        compose.mainClock.advanceTimeBy(1_000)
        tile.performTouchInput {
            moveTo(center + Offset(17f, 37f))
            up()
        }
        compose.waitForIdle()
        val afterDrop = tile.fetchSemanticsNode().boundsInRoot.topLeft
        assertTrue("Station should stay below its original row", afterDrop.y > initial.y + 10)
        compose.runOnIdle {
            assertTrue(opened.isEmpty())
            assertEquals(1, saved.size)
            assertTrue(saved.single().stationPositions.containsKey(ps.id))
            visible.value = listOf(ps)
            layout.value = ReviewLayoutController(saved.single().copy(locked = true)) {}
        }
        assertEquals(afterDrop, tile.fetchSemanticsNode().boundsInRoot.topLeft)
        assertTrue(tile.fetchSemanticsNode().config.getOrNull(SemanticsActions.CustomActions).isNullOrEmpty())
        tile.performClick()
        compose.runOnIdle { assertEquals(listOf(ps.id), opened) }
    }
}
