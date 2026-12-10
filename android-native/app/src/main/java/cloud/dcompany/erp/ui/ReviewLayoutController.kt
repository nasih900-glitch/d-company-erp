package cloud.dcompany.erp.ui

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import kotlinx.serialization.Serializable

@Serializable
internal data class ReviewPanelLayout(
    val xFraction: Float? = null,
    val yFraction: Float? = null,
    val tucked: Boolean = false,
)

@Serializable
internal data class StationFloorPosition(val xFraction: Float, val yFraction: Float)

@Serializable
internal data class ReviewLayoutSnapshot(
    val sidebarOnRight: Boolean = false,
    val sidebarOrder: List<String> = emptyList(),
    val stationOrder: List<String> = emptyList(),
    val panels: Map<String, ReviewPanelLayout> = emptyMap(),
    val locked: Boolean = false,
    val useBottomDock: Boolean = false,
    val stationPositions: Map<String, StationFloorPosition> = emptyMap(),
)

/** One controller owns the workspace layout and last action for a single login. */
internal class ReviewLayoutController(
    initial: ReviewLayoutSnapshot,
    private val save: (ReviewLayoutSnapshot) -> Unit,
) {
    var state by mutableStateOf(initial)
        private set
    private var previous by mutableStateOf<ReviewLayoutSnapshot?>(null)
    var activePanelKey by mutableStateOf<String?>(null)

    val canUndo: Boolean get() = previous != null && !state.locked

    fun setBottomDock(enabled: Boolean) = edit { copy(useBottomDock = enabled) }

    fun setSidebarOnRight(onRight: Boolean) = edit { copy(sidebarOnRight = onRight) }

    fun setSidebarOrder(order: List<String>) = edit { copy(sidebarOrder = order.distinct()) }

    fun setStationOrder(order: List<String>) = edit { copy(stationOrder = order.distinct()) }

    fun placeStation(id: String, xFraction: Float, yFraction: Float) {
        if (id.isBlank() || !xFraction.isFinite() || !yFraction.isFinite()) return
        val point = StationFloorPosition(xFraction.coerceIn(0f, 1f), yFraction.coerceIn(0f, 1f))
        edit { copy(stationPositions = stationPositions + (id to point)) }
    }

    fun moveStation(order: List<String>, visibleOrder: List<String>, from: String, to: String) {
        val sourceIndex = visibleOrder.indexOf(from)
        val targetIndex = visibleOrder.indexOf(to)
        if (sourceIndex < 0 || targetIndex < 0 || sourceIndex == targetIndex) return
        val moved = visibleOrder.toMutableList().apply { add(targetIndex, removeAt(sourceIndex)) }
        val replacements = visibleOrder.zip(moved).toMap()
        setStationOrder((order + state.stationOrder).distinct().map { replacements[it] ?: it })
    }

    private fun ReviewLayoutSnapshot.withPanel(key: String, panel: ReviewPanelLayout?): ReviewLayoutSnapshot {
        val saved = panel?.takeUnless { it == ReviewPanelLayout() }
        return copy(panels = if (saved == null) panels - key else panels + (key to saved))
    }

    fun setPanel(key: String, panel: ReviewPanelLayout?) = edit { withPanel(key, panel) }

    fun restoreTuckedPanel(key: String) {
        val panel = state.panels[key]?.takeIf { it.tucked } ?: return
        val restored = panel.copy(tucked = false)
        if (state.locked) publish(state.withPanel(key, restored)) else setPanel(key, restored)
    }

    fun setLocked(locked: Boolean) = publish(state.copy(locked = locked))

    fun reset() = edit { ReviewLayoutSnapshot(useBottomDock = useBottomDock) }

    fun undo() {
        if (state.locked) return
        val old = previous ?: return
        previous = null
        publish(old)
    }

    private fun edit(change: ReviewLayoutSnapshot.() -> ReviewLayoutSnapshot) {
        if (state.locked) return
        val next = state.change()
        if (next == state) return
        previous = state
        publish(next)
    }

    private fun publish(next: ReviewLayoutSnapshot) {
        if (next == state) return
        state = next
        save(next)
    }
}
