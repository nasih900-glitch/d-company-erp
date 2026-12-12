package cloud.dcompany.erp.ui.screens.gaming

import androidx.compose.foundation.gestures.detectDragGesturesAfterLongPress
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.absoluteOffset
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.State
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.res.imageResource
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.CustomAccessibilityAction
import androidx.compose.ui.semantics.customActions
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.dp
import androidx.compose.ui.zIndex
import cloud.dcompany.erp.R
import cloud.dcompany.erp.ui.ReviewLayoutController
import cloud.dcompany.erp.ui.StationFloorPosition
import kotlin.math.roundToInt

@Composable
internal fun GamingFloorControls(
    floorVisible: Boolean,
    onToggleView: () -> Unit,
    layout: ReviewLayoutController,
    stations: List<Station>,
    onBringForward: (String) -> Unit,
) {
    var pickerOpen by remember { mutableStateOf(false) }
    Row(
        Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(
            if (floorVisible) "Station floor" else "Stations",
            style = MaterialTheme.typography.titleSmall,
            modifier = Modifier.padding(end = 8.dp),
        )
        TextButton(onClick = onToggleView) { Text(if (floorVisible) "View list" else "View floor") }
        if (floorVisible) {
            TextButton(onClick = { layout.setLocked(!layout.state.locked) }) {
                Text(if (layout.state.locked) "Arrange stations" else "Done arranging")
            }
            if (!layout.state.locked) {
                Box {
                    TextButton(onClick = { pickerOpen = true }) { Text("Bring forward") }
                    DropdownMenu(expanded = pickerOpen, onDismissRequest = { pickerOpen = false }) {
                        stations.forEach { station ->
                            DropdownMenuItem(text = { Text(station.name) }, onClick = {
                                pickerOpen = false
                                onBringForward(station.id)
                            })
                        }
                    }
                }
            }
        }
    }
}

/** Keep the visible cards on the same floor while a station-type filter is active. */
@Composable
internal fun GamingStationFloor(
    state: GamingUiState,
    orderedIds: List<String>,
    stations: List<Station>,
    layout: ReviewLayoutController,
    wallClock: State<Long>,
    focusedId: String?,
    frontId: String?,
    bringForward: (String) -> Unit,
    onSelect: (String) -> Unit,
    gesturesEnabled: Boolean,
    modifier: Modifier = Modifier,
    minimumHeight: Dp = 0.dp,
    scrollViewport: Boolean = false,
) {
    val editing = !layout.state.locked
    val sharedPs5Artwork = if (stations.any { stationFilterId(it.type) == "ps5" }) {
        ImageBitmap.imageResource(R.drawable.station_ps5_original)
    } else null
    val density = LocalDensity.current
    val indexById = remember(orderedIds) { orderedIds.withIndex().associate { it.value to it.index } }
    BoxWithConstraints(modifier.fillMaxWidth().testTag("gaming-station-floor")) {
        val gap = 10.dp
        val columns = (maxWidth / 170.dp).toInt().coerceIn(1, 4)
        val rows = (orderedIds.size + columns - 1) / columns
        // The prototype floor uses the full row. Capping the cards at 238dp left
        // a large unused gutter on the 1200dp reference composition.
        val tileWidth = ((maxWidth - gap * columns) / columns).coerceAtLeast(1.dp)
        val tileHeight = (117.dp * density.fontScale.coerceAtLeast(1f))
        val minimumFloorHeight = if (scrollViewport && constraints.hasBoundedHeight) {
            maxOf(minimumHeight, maxHeight)
        } else minimumHeight
        val floorHeight = maxOf(minimumFloorHeight, (tileHeight + gap) * rows + 54.dp)
        val xTravel = with(density) { (maxWidth - tileWidth).toPx().coerceAtLeast(0f) }
        val yTravel = with(density) { (floorHeight - tileHeight).toPx().coerceAtLeast(0f) }
        val rowStepPx = with(density) { (tileHeight + gap).toPx() }
        // Pixel movement updates placement only. The account preference is written once, on drop.
        Box(
            Modifier.fillMaxWidth()
                .then(if (scrollViewport) Modifier.verticalScroll(rememberScrollState()) else Modifier)
                .height(floorHeight).clipToBounds(),
        ) {
            for (station in stations) {
                val index = indexById[station.id]
                if (index != null) key(station.id) {
                    val defaultX = if (columns == 1) 0.5f else (index % columns).toFloat() / (columns - 1)
                    val defaultY = if (yTravel > 0f) (index / columns) * rowStepPx / yTravel else 0f
                    val point = layout.state.stationPositions[station.id] ?: StationFloorPosition(defaultX, defaultY)
                    val origin = Offset(point.xFraction * xTravel, point.yFraction * yTravel)
                    var draggingAt by remember(layout) { mutableStateOf<Offset?>(null) }
                    val latestBringForward by rememberUpdatedState(bringForward)
                    val drag = if (editing && gesturesEnabled) {
                        Modifier.pointerInput(station.id, origin, xTravel, yTravel) {
                            try {
                                detectDragGesturesAfterLongPress(
                                    onDragStart = {
                                        latestBringForward(station.id)
                                        draggingAt = origin
                                    },
                                    onDrag = { event, amount ->
                                        event.consume()
                                        val next = (draggingAt ?: origin) + amount
                                        draggingAt = Offset(next.x.coerceIn(0f, xTravel), next.y.coerceIn(0f, yTravel))
                                    },
                                    onDragEnd = {
                                        draggingAt?.let { end ->
                                            layout.placeStation(
                                                station.id,
                                                if (xTravel == 0f) point.xFraction else end.x / xTravel,
                                                if (yTravel == 0f) point.yFraction else end.y / yTravel,
                                            )
                                        }
                                        draggingAt = null
                                    },
                                    onDragCancel = { draggingAt = null },
                                )
                            } finally {
                                draggingAt = null
                            }
                        }
                    } else Modifier
                    val accessibleMoves = if (editing) Modifier.semantics {
                        customActions = listOf(
                            "Move left" to Offset(-0.1f, 0f), "Move right" to Offset(0.1f, 0f),
                            "Move up" to Offset(0f, -0.1f), "Move down" to Offset(0f, 0.1f),
                        ).map { (label, step) ->
                            CustomAccessibilityAction(label) {
                                latestBringForward(station.id)
                                layout.placeStation(station.id, point.xFraction + step.x, point.yFraction + step.y)
                                true
                            }
                        }
                    } else Modifier
                    Box(
                        Modifier.absoluteOffset {
                            val offset = draggingAt ?: origin
                            IntOffset(offset.x.roundToInt(), offset.y.roundToInt())
                        }.size(tileWidth, tileHeight)
                            .zIndex(if (frontId == station.id) 1f else 0f)
                            .then(drag),
                    ) {
                        val session = state.activeFor(station.id)
                        GamingStationTile(
                            station = station, session = session, sessionAddons = session?.let(state::addonsFor).orEmpty(),
                            packages = state.packages, wallClock = wallClock,
                            selected = editing && frontId == station.id, focused = station.id == focusedId,
                            combinedBillSnapshotMinor = session?.let(state::pendingBillSnapshotMinor),
                            onSelect = { if (editing) latestBringForward(station.id) else onSelect(station.id) },
                            compact = true, dense = true, compactHeight = true,
                            compactRowHeight = tileHeight, arranging = editing,
                            sharedPs5Artwork = sharedPs5Artwork,
                            modifier = Modifier.fillMaxSize().then(accessibleMoves),
                        )
                    }
                }
            }
        }
    }
}
