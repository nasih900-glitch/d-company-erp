package cloud.dcompany.erp.review

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.setValue
import androidx.compose.ui.ExperimentalComposeUiApi
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.testTagsAsResourceId
import cloud.dcompany.erp.core.auth.GamingAccess
import cloud.dcompany.erp.ui.ReviewLayoutController
import cloud.dcompany.erp.ui.screens.gaming.GameSession
import cloud.dcompany.erp.ui.screens.gaming.GamingCommandWorkspace
import cloud.dcompany.erp.ui.screens.gaming.GamingPackage
import cloud.dcompany.erp.ui.screens.gaming.GamingUiState
import cloud.dcompany.erp.ui.screens.gaming.Station
import cloud.dcompany.erp.ui.screens.gaming.stationFilterId
import cloud.dcompany.erp.ui.screens.gaming.stationFilters
import java.time.Instant
import kotlinx.coroutines.delay
import kotlinx.coroutines.isActive

@OptIn(ExperimentalComposeUiApi::class)
@Composable
internal fun GamingReviewSpecimen(reviewLayout: ReviewLayoutController?) {
    val stations = remember {
        listOf(
            Station("demo-ps5-3", "PS5-3", "Station 3", "ps5", 12_000),
            Station("demo-ps5-4", "PS5-4", "Station 4", "ps5", 12_000),
            Station("demo-ps5-5", "PS5-5", "Station 5", "ps5", 12_000),
            Station("demo-racing", "SIM-1", "Racing Simulator", "racing", 16_000),
            Station("demo-vr", "VR-1", "VR Pod", "vr", 18_000),
            Station("demo-streaming", "STREAM-1", "Streaming Booth", "streaming", 10_000),
            Station("demo-shisha", "SHISHA-1", "Shisha Table", "shisha", 10_000),
        )
    }
    val packages = remember {
        listOf(
            GamingPackage(
                id = "demo-single-30", code = "demo-single-30", stationType = "ps5",
                variant = "single", kind = "base", name = "Single 30",
                durationMinutes = 30, priceMinor = 8_000,
            ),
            GamingPackage(
                id = "demo-single-60", code = "demo-single-60", stationType = "ps5",
                variant = "single", kind = "base", name = "Single 60",
                durationMinutes = 60, priceMinor = 12_000,
            ),
            GamingPackage(
                id = "demo-dual-30", code = "demo-dual-30", stationType = "ps5",
                variant = "dual", includedPlayers = 2, maxPlayers = 4,
                kind = "base", name = "Dual 30", durationMinutes = 30, priceMinor = 10_000,
            ),
            GamingPackage(
                id = "demo-racing-30", code = "demo-racing-30", stationType = "racing",
                variant = "simdrive", kind = "base", name = "Racing 30",
                durationMinutes = 30, priceMinor = 8_000,
            ),
            GamingPackage(
                id = "demo-vr-30", code = "demo-vr-30", stationType = "vr",
                variant = "vr_games", kind = "base", name = "VR 30",
                durationMinutes = 30, priceMinor = 9_000,
            ),
        )
    }
    val sessions = remember {
        listOf(
            GameSession(
                id = "demo-session-active", stationId = "demo-ps5-3",
                shiftId = "demo-shift", status = "active",
                startAt = Instant.now().minusSeconds(18 * 60L + 24L).toString(),
                timerMinutes = 60, amountMinor = 12_000, billingMode = "package",
                packageId = "demo-single-60", packagePriceMinorSnapshot = 12_000,
                packageDurationMinutesSnapshot = 60, packageVariantSnapshot = "single",
                packageStationTypeSnapshot = "ps5", packagePricingTierSnapshot = "standard",
                ratePerHourMinor = 12_000,
            ),
            GameSession(
                id = "demo-session-paused", stationId = "demo-ps5-5",
                shiftId = "demo-shift", status = "paused",
                startAt = Instant.now().minusSeconds(42 * 60L).toString(),
                pausedAt = Instant.now().minusSeconds(4 * 60L).toString(),
                timerMinutes = 60, amountMinor = 12_000, billingMode = "package",
                packageId = "demo-single-60", packagePriceMinorSnapshot = 12_000,
                packageDurationMinutesSnapshot = 60, packageVariantSnapshot = "single",
                packageStationTypeSnapshot = "ps5", packagePricingTierSnapshot = "standard",
                ratePerHourMinor = 12_000,
            ),
        )
    }
    val state = remember(stations, packages, sessions) {
        GamingUiState(
            catalogueLoaded = true,
            stations = stations,
            packages = packages,
            sessions = sessions,
            everSynced = true,
            refreshing = false,
            activeShiftId = "demo-shift",
            activeShiftServerConfirmed = true,
            online = false,
        )
    }
    val stationOrder = reviewLayout?.state?.stationOrder.orEmpty()
    val orderedStations = remember(stationOrder, stations) {
        val stationsById = stations.associateBy(Station::id)
        (stationOrder.mapNotNull(stationsById::get) + stations).distinctBy(Station::id)
    }
    val filters = remember(stations) { stationFilters(stations) }
    var selectedFilter by rememberSaveable { mutableStateOf("all") }
    val visibleStations = remember(orderedStations, selectedFilter) {
        if (selectedFilter == "all") orderedStations
        else orderedStations.filter { stationFilterId(it.type) == selectedFilter }
    }
    val moveStation: (String, String) -> Unit = { id, target ->
        val ids = orderedStations.map(Station::id)
        val targetIndex = ids.indexOf(target)
        if (targetIndex >= 0 && id in ids && id != target) {
            val reordered = ids.toMutableList().apply {
                remove(id)
                add(targetIndex, id)
            }
            reviewLayout?.setStationOrder(reordered)
        }
    }
    var selectedStationId by rememberSaveable { mutableStateOf("demo-ps5-3") }
    var showDetail by rememberSaveable { mutableStateOf(true) }
    val wallClock = remember { mutableLongStateOf(System.currentTimeMillis()) }
    LaunchedEffect(Unit) {
        while (isActive) {
            delay(1_000L)
            wallClock.longValue = System.currentTimeMillis()
        }
    }

    BackHandler(enabled = showDetail) { showDetail = false }
    Box(Modifier.fillMaxSize().semantics { testTagsAsResourceId = true }) {
        GamingCommandWorkspace(
            state = state,
            access = GamingAccess(canManageSessions = false),
            filters = filters,
            selectedFilter = selectedFilter,
            visibleStations = visibleStations,
            selectedStationId = selectedStationId,
            showDetail = showDetail,
            focusStationId = null,
            focusRequested = false,
            startTerminalBlockMessage = null,
            wallClock = wallClock,
            attentionCount = 0,
            onSelectFilter = { filter ->
                selectedFilter = filter
                showDetail = false
            },
            onSelectStation = { id ->
                selectedStationId = id
                showDetail = true
            },
            onBackToBoard = { showDetail = false },
            onOpenAttention = {},
            onRefresh = {},
            onStart = {},
            onConfirmStart = { _, _, _, _, _, _, _, _ -> },
            onStop = { _, _ -> },
            onSend = {},
            onCancelUnbilled = {},
            onExtendTimer = {},
            onExtendPackage = { _, _ -> },
            onTransfer = {},
            onPauseResume = {},
            onReconcile = {},
            onRepairBilling = {},
            onResolveLegacyStart = {},
            onDiscardPackageExtension = {},
            onAddItems = {},
            onVoidAddon = { _, _ -> },
            onReviewRejectedAddon = {},
            onManageParticipants = {},
            reviewLayout = reviewLayout,
            onReviewStationMoved = moveStation.takeIf { reviewLayout != null },
            showAlarmPermissionNotice = false,
        )
    }
}
