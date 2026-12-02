package cloud.dcompany.erp.ui.screens.gaming

import androidx.compose.foundation.gestures.detectDragGesturesAfterLongPress
import androidx.compose.foundation.gestures.detectHorizontalDragGestures
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.LayoutCoordinates
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.IntSize
import androidx.compose.ui.unit.dp
import androidx.compose.ui.zIndex
import cloud.dcompany.erp.ui.ReviewLayoutController
import cloud.dcompany.erp.ui.ReviewPanelLayout
import kotlin.math.abs
import kotlin.math.roundToInt

@Composable
internal fun Modifier.gamingReviewStationSwipe(onSwipe: (Int) -> Unit): Modifier {
    val dispatch by rememberUpdatedState(onSwipe)
    val threshold = with(LocalDensity.current) { 56.dp.toPx() }
    return pointerInput(threshold) {
        var distance = 0f
        detectHorizontalDragGestures(
            onDragStart = { distance = 0f },
            onDragEnd = {
                if (abs(distance) >= threshold) dispatch(if (distance < 0f) 1 else -1)
            },
        ) { _, delta -> distance += delta }
    }
}

internal class GamingReviewPanelPlacement(
    private val layout: ReviewLayoutController,
    private val panelKey: String,
) {
    var viewport: LayoutCoordinates? = null
    var inlineSlot: LayoutCoordinates? = null

    fun origin(paneSize: IntSize): Offset? {
        val host = viewport?.takeIf { it.isAttached } ?: return null
        savedOrigin(host.size)?.let { return constrain(it, paneSize, host.size) }
        val slot = inlineSlot?.takeIf { it.isAttached } ?: return null
        return host.localPositionOf(slot, Offset.Zero)
    }

    fun constrain(point: Offset, paneSize: IntSize): Offset {
        val host = viewport?.takeIf { it.isAttached } ?: return point
        return constrain(point, paneSize, host.size)
    }

    private fun constrain(point: Offset, paneSize: IntSize, boardSize: IntSize): Offset {
        // Allow either edge of the full-width pane to overhang the board.
        // Keep most of it visible so the next hold can always pick it up.
        val visibleWidth = minOf(paneSize.width, boardSize.width) * 0.65f
        val verticalTravel = (boardSize.height - paneSize.height).toFloat()
        return Offset(
            point.x.coerceIn(visibleWidth - paneSize.width, boardSize.width - visibleWidth),
            point.y.coerceIn(minOf(0f, verticalTravel), maxOf(0f, verticalTravel)),
        )
    }

    private fun savedOrigin(boardSize: IntSize): Offset? {
        val panel = layout.state.panels[panelKey] ?: return null
        val x = panel.xFraction ?: return null
        val y = panel.yFraction ?: return null
        return Offset(x * boardSize.width, y * boardSize.height)
    }

    fun offset(boardSize: IntSize, paneHeightPx: Int): IntOffset {
        val position = constrain(
            savedOrigin(boardSize) ?: Offset.Zero,
            IntSize(boardSize.width, paneHeightPx),
            boardSize,
        )
        return IntOffset(position.x.roundToInt(), position.y.roundToInt())
    }

    fun drop(point: Offset) {
        val boardSize = viewport?.takeIf { it.isAttached }?.size ?: return
        if (boardSize.width <= 0 || boardSize.height <= 0) return
        layout.setPanel(
            panelKey,
            ReviewPanelLayout(xFraction = point.x / boardSize.width, yFraction = point.y / boardSize.height),
        )
    }
}

@Composable
internal fun Modifier.gamingReviewPanelMotion(placement: GamingReviewPanelPlacement): Modifier {
    var translation by remember(placement) { mutableStateOf(Offset.Zero) }
    return graphicsLayer {
        translationX = translation.x
        translationY = translation.y
    }.pointerInput(placement) {
        var origin: Offset? = null
        var travelled = Offset.Zero
        // Reserve a pane drag only after a hold, so the dial, taps and scroll retain their gestures.
        detectDragGesturesAfterLongPress(
            onDragStart = {
                origin = placement.origin(size)
                travelled = Offset.Zero
            },
            onDragCancel = { translation = Offset.Zero },
            onDragEnd = {
                if (translation != Offset.Zero) origin?.let { placement.drop(it + translation) }
                translation = Offset.Zero
            },
        ) { _, drag ->
            origin?.let {
                travelled += drag
                translation = placement.constrain(it + travelled, size) - it
            }
        }
    }
}

@Composable
internal fun Modifier.gamingReviewStationReorder(
    verticalOnly: Boolean = true,
    onDrop: (Offset) -> Unit,
): Modifier {
    val commit by rememberUpdatedState(onDrop)
    var dragging by remember { mutableStateOf(false) }
    var distance by remember { mutableStateOf(Offset.Zero) }
    return zIndex(if (dragging) 1f else 0f).graphicsLayer {
        translationX = distance.x
        translationY = distance.y
    }.pointerInput(verticalOnly) {
        detectDragGesturesAfterLongPress(
            onDragStart = { dragging = true },
            onDragCancel = {
                dragging = false
                distance = Offset.Zero
            },
            onDragEnd = {
                val drop = distance
                dragging = false
                distance = Offset.Zero
                if (drop != Offset.Zero) commit(drop)
            },
        ) { _, drag -> distance += if (verticalOnly) Offset(0f, drag.y) else drag }
    }
}
