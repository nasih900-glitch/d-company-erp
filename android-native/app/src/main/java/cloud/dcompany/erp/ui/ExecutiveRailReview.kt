package cloud.dcompany.erp.ui

import androidx.compose.foundation.gestures.detectDragGesturesAfterLongPress
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.input.pointer.pointerInput

/** Keeps the drag preview transient while the account owns the committed layout. */
internal class ExecutiveRailReview(private val layout: ReviewLayoutController) {
    val onRight: Boolean get() = layout.state.sidebarOnRight
    val itemOrder: List<String> get() = layout.state.sidebarOrder
    val locked: Boolean get() = layout.state.locked
    private var dragOffset by mutableFloatStateOf(0f)
    val dragTranslation: Float get() = if (locked) 0f else dragOffset

    fun moveRail(deltaX: Float, travel: Float) {
        if (locked) return
        dragOffset = if (onRight) {
            (dragOffset + deltaX).coerceIn(-travel, 0f)
        } else {
            (dragOffset + deltaX).coerceIn(0f, travel)
        }
    }

    fun dockRail(travel: Float) {
        val position = if (onRight) travel + dragOffset else dragOffset
        if (!locked && travel > 0f) layout.setSidebarOnRight(position >= travel / 2)
        cancelRailDrag()
    }

    fun cancelRailDrag() {
        dragOffset = 0f
    }

    fun moveItem(items: List<Destination>, from: Destination, to: Destination) {
        val source = items.indexOf(from)
        val target = items.indexOf(to)
        if (locked || source < 0 || target < 0 || source == target) return
        val ordered = items.toMutableList().apply { add(target, removeAt(source)) }
        layout.setSidebarOrder(ordered.map { it.name })
    }
}

@Composable
internal fun Modifier.reviewRailLongDrag(
    gestureKey: Any,
    onStart: () -> Unit = {},
    onDrag: (Offset) -> Unit,
    onDrop: () -> Unit,
    onCancel: () -> Unit,
): Modifier {
    val start by rememberUpdatedState(onStart)
    val drag by rememberUpdatedState(onDrag)
    val finish by rememberUpdatedState(onDrop)
    val cancel by rememberUpdatedState(onCancel)
    return pointerInput(gestureKey) {
        detectDragGesturesAfterLongPress(
            onDragStart = { start() },
            onDragEnd = { finish() },
            onDragCancel = { cancel() },
            onDrag = { _, delta -> drag(delta) },
        )
    }
}
