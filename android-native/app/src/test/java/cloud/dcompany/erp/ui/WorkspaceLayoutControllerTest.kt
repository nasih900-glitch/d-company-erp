package cloud.dcompany.erp.ui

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
