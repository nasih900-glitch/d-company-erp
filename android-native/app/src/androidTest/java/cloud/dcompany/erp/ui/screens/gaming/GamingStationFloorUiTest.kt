package cloud.dcompany.erp.ui.screens.gaming

import androidx.activity.ComponentActivity
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.semantics.SemanticsActions
import androidx.compose.ui.semantics.getOrNull
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performTouchInput
import androidx.compose.ui.unit.dp
import cloud.dcompany.erp.ui.ReviewLayoutController
import cloud.dcompany.erp.ui.ReviewLayoutSnapshot
import cloud.dcompany.erp.ui.theme.DCompanyTheme
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test

class GamingStationFloorUiTest {
    @get:Rule val compose = createAndroidComposeRule<ComponentActivity>()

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
