package cloud.dcompany.erp.ui

import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Test

class WorkspaceLayoutControllerTest {
    @Test
    fun `reordering one station filter preserves other stations and is undoable`() {
        val original = listOf("ps5-1", "racing-1", "ps5-2", "vr-1")
        val saved = mutableListOf<ReviewLayoutSnapshot>()
        val controller = ReviewLayoutController(
            ReviewLayoutSnapshot(stationOrder = original),
            { saved += it },
        )

        controller.moveStation(
            order = original,
            visibleOrder = listOf("ps5-1", "ps5-2"),
            from = "ps5-2",
            to = "ps5-1",
        )

        assertEquals(listOf("ps5-2", "racing-1", "ps5-1", "vr-1"), saved.single().stationOrder)
        controller.undo()
        assertEquals(original, saved.last().stationOrder)
        assertFalse(controller.canUndo)
    }

    @Test
    fun `a saved Build 90 layout can freely place stations without changing its row order`() {
        val old = Json.decodeFromString<ReviewLayoutSnapshot>("""{"stationOrder":["ps","vr"]}""")
        val saved = mutableListOf<ReviewLayoutSnapshot>()
        val controller = ReviewLayoutController(old) { saved += it }

        controller.placeStation("ps", 0.23f, 0.74f)
        controller.placeStation("vr", -2f, 4f)
        val restored = Json.decodeFromString<ReviewLayoutSnapshot>(Json.encodeToString(saved.last()))
        assertEquals(listOf("ps", "vr"), restored.stationOrder)
        assertEquals(StationFloorPosition(0.23f, 0.74f), restored.stationPositions["ps"])
        assertEquals(StationFloorPosition(0f, 1f), restored.stationPositions["vr"])
        controller.undo()
        assertEquals(mapOf("ps" to StationFloorPosition(0.23f, 0.74f)), controller.state.stationPositions)
    }

    @Test
    fun `locked layout and invalid coordinates cannot replace a saved station position`() {
        val initial = ReviewLayoutSnapshot(stationPositions = mapOf("a" to StationFloorPosition(0.5f, 0.8f)))
        val controller = ReviewLayoutController(initial) {}
        controller.placeStation("a", Float.NaN, 0f)
        controller.placeStation("a", 0f, Float.POSITIVE_INFINITY)
        assertEquals(initial, controller.state)
        controller.setLocked(true)
        controller.placeStation("a", 1f, 0f)
        assertEquals(initial.stationPositions, controller.state.stationPositions)
    }

    @Test
    fun `locked layout ignores moves and restores a tucked panel in place`() {
        val panel = ReviewPanelLayout(xFraction = 0.2f, yFraction = 0.8f, tucked = true)
        val saved = mutableListOf<ReviewLayoutSnapshot>()
        val controller = ReviewLayoutController(
            ReviewLayoutSnapshot(panels = mapOf("station" to panel), locked = true),
            { saved += it },
        )

        controller.setSidebarOnRight(true)
        controller.setPanel("station", null)
        controller.restoreTuckedPanel("station")

        assertEquals(panel.copy(tucked = false), saved.single().panels.getValue("station"))
        assertFalse(controller.state.sidebarOnRight)
        assertFalse(controller.canUndo)
    }
}
