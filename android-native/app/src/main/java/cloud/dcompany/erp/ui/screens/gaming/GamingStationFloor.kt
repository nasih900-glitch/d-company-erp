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
import androidx.compose.foundation.ScrollState
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.staticCompositionLocalOf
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
import androidx.compose.ui.layout.Layout
import androidx.compose.ui.res.imageResource
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.CustomAccessibilityAction
import androidx.compose.ui.semantics.customActions
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.Density
import androidx.compose.ui.unit.Constraints
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.IntSize
import androidx.compose.ui.unit.dp
import androidx.compose.ui.zIndex
import cloud.dcompany.erp.R
import cloud.dcompany.erp.ui.ReviewLayoutController
import cloud.dcompany.erp.ui.StationFloorPosition
import kotlin.math.roundToInt

/** Decoration eligibility is confined to the locked, explicitly sized floor. */
internal val LocalGamingLockedFloor = staticCompositionLocalOf { false }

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
    // This owner survives switching between locked placement and arranging.
    val viewportScroll = rememberScrollState()
    if (!editing && scrollViewport) {
        LockedGamingStationFloor(
            state, stations, indexById, orderedIds.size, layout.state.stationPositions,
            wallClock, focusedId, frontId, onSelect, sharedPs5Artwork, viewportScroll,
            modifier, minimumHeight,
        )
        return
    }
    BoxWithConstraints(modifier.fillMaxWidth().testTag("gaming-station-floor")) {
        val minimumFloorHeight = if (scrollViewport && constraints.hasBoundedHeight) {
            maxOf(minimumHeight, maxHeight)
        } else minimumHeight
        val geometry = gamingStationFloorGeometry(maxWidth, minimumFloorHeight, orderedIds.size, density)
        val tileWidth = geometry.tileWidth
        val tileHeight = geometry.tileHeight
        val floorHeight = geometry.floorHeight
        val xTravel = geometry.xTravel
        val yTravel = geometry.yTravel
        // Pixel movement updates placement only. The account preference is written once, on drop.
        Box(
            Modifier.fillMaxWidth()
                .then(if (scrollViewport) Modifier.verticalScroll(viewportScroll) else Modifier)
                .height(floorHeight).clipToBounds(),
        ) {
            for (station in stations) {
                val index = indexById[station.id]
                if (index != null) key(station.id) {
                    val point = layout.state.stationPositions[station.id] ?: geometry.defaultPosition(index)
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


internal data class GamingStationFloorGeometry(
    val columns: Int,
    val tileWidth: Dp,
    val tileHeight: Dp,
    val floorHeight: Dp,
    val xTravel: Float,
    val yTravel: Float,
    val rowStepPx: Float,
) {
    fun defaultPosition(index: Int): StationFloorPosition = StationFloorPosition(
        if (columns == 1) 0.5f else (index % columns).toFloat() / (columns - 1),
        if (yTravel > 0f) (index / columns) * rowStepPx / yTravel else 0f,
    )
}

internal fun gamingStationFloorGeometry(
    availableWidth: Dp,
    minimumHeight: Dp,
    stationCount: Int,
    density: Density,
): GamingStationFloorGeometry {
    val gap = 10.dp
    val columns = (availableWidth / 170.dp).toInt().coerceIn(1, 4)
    val rows = (stationCount + columns - 1) / columns
    // Preserve fractional Dp travel before independently rounding each card and position.
    val tileWidth = ((availableWidth - gap * columns) / columns).coerceAtLeast(1.dp)
    val tileHeight = 117.dp * density.fontScale.coerceAtLeast(1f)
    val floorHeight = maxOf(minimumHeight, (tileHeight + gap) * rows + 54.dp)
    return with(density) {
        GamingStationFloorGeometry(
            columns, tileWidth, tileHeight, floorHeight,
            (availableWidth - tileWidth).toPx().coerceAtLeast(0f),
            (floorHeight - tileHeight).toPx().coerceAtLeast(0f),
            (tileHeight + gap).toPx(),
        )
    }
}

/** Only the enclosing viewport measure writes this value, before measuring its scroll content. */
private class GamingFloorMeasurement {
    var geometry: GamingStationFloorGeometry? = null
}

@Composable
private fun LockedGamingStationFloor(
    state: GamingUiState,
    stations: List<Station>,
    indexById: Map<String, Int>,
    stationCount: Int,
    savedPositions: Map<String, StationFloorPosition>,
    wallClock: State<Long>,
    focusedId: String?,
    frontId: String?,
    onSelect: (String) -> Unit,
    sharedPs5Artwork: ImageBitmap?,
    scrollState: ScrollState,
    modifier: Modifier,
    minimumHeight: Dp,
) {
    val density = LocalDensity.current
    val measurement = remember { GamingFloorMeasurement() }
    val placedStations = remember(stations, indexById) { stations.filter { it.id in indexById } }
    val tileHeight = 117.dp * density.fontScale.coerceAtLeast(1f)
    Layout(
        modifier = modifier.fillMaxWidth().testTag("gaming-station-floor"),
        content = {
            Layout(
                modifier = Modifier.fillMaxWidth().verticalScroll(scrollState).clipToBounds(),
                content = {
                    CompositionLocalProvider(LocalGamingLockedFloor provides true) {
                        placedStations.forEach { station ->
                            key(station.id) {
                                val session = state.activeFor(station.id)
                                GamingStationTile(
                                    station = station, session = session, sessionAddons = session?.let(state::addonsFor).orEmpty(),
                                    packages = state.packages, wallClock = wallClock,
                                    selected = false, focused = station.id == focusedId,
                                    combinedBillSnapshotMinor = session?.let(state::pendingBillSnapshotMinor),
                                    onSelect = { onSelect(station.id) },
                                    compact = true, dense = true, compactHeight = true,
                                    compactRowHeight = tileHeight, arranging = false,
                                    sharedPs5Artwork = sharedPs5Artwork,
                                    modifier = Modifier.fillMaxSize(),
                                )
                            }
                        }
                    }
                },
            ) { measurables, constraints ->
                val geometry = checkNotNull(measurement.geometry)
                val tileConstraints = Constraints.fixed(
                    geometry.tileWidth.roundToPx().coerceIn(0, constraints.maxWidth),
                    geometry.tileHeight.roundToPx(),
                )
                val cards = measurables.map { it.measure(tileConstraints) }
                layout(constraints.maxWidth, geometry.floorHeight.roundToPx()) {
                    cards.forEachIndexed { index, card ->
                        val stationId = placedStations[index].id
                        val point = savedPositions[stationId]
                            ?: geometry.defaultPosition(indexById.getValue(stationId))
                        // Box first aligns the card to logical TopStart, then applies its absolute offset.
                        val base = Alignment.TopStart.align(
                            IntSize(card.width, card.height),
                            IntSize(constraints.maxWidth, geometry.floorHeight.roundToPx()),
                            layoutDirection,
                        )
                        card.place(
                            base.x + (point.xFraction * geometry.xTravel).roundToInt(),
                            base.y + (point.yFraction * geometry.yTravel).roundToInt(),
                            zIndex = if (frontId == stationId) 1f else 0f,
                        )
                    }
                }
            }
        },
    ) { measurables, constraints ->
        val viewportMinimum = if (constraints.hasBoundedHeight) {
            maxOf(minimumHeight, constraints.maxHeight.toDp())
        } else minimumHeight
        measurement.geometry = gamingStationFloorGeometry(
            constraints.maxWidth.toDp(), viewportMinimum, stationCount, this,
        )
        val viewport = measurables.single().measure(constraints)
        layout(viewport.width, viewport.height) { viewport.place(0, 0) }
    }
}
