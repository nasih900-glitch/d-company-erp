package cloud.dcompany.erp.ui.screens.reports

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.unit.dp
import cloud.dcompany.erp.core.auth.CacheScopeLease
import cloud.dcompany.erp.ui.components.SectionCard
import java.time.OffsetDateTime
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.util.UUID
import kotlinx.coroutines.CancellationException
import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import retrofit2.http.GET
import retrofit2.http.Path
import retrofit2.http.Query

internal interface ReportsStationHoursApi {
    @GET("reports/station-hours")
    suspend fun stationHours(
        @Query("from_date") fromDate: String,
        @Query("to_date") toDate: String,
    ): ReportsStationHoursWire

    @GET("reports/station-hours/{station_id}/sessions")
    suspend fun stationHistory(
        @Path("station_id") stationId: String,
        @Query("from_date") fromDate: String,
        @Query("to_date") toDate: String,
    ): ReportsStationHistoryWire
}

internal data class ReportsStationHoursRequest(
    val lease: CacheScopeLease,
    val periodStart: String,
    val periodEnd: String,
    val timezone: String,
    val overviewFetchedAtMillis: Long,
)

internal fun ReportsUiState.stationHoursRequest(): ReportsStationHoursRequest? {
    if (surface != ReportsSurface.OVERVIEW || operationalTab != ReportsOperationalTab.DEVICES ||
        !access.canReadOverview || overviewStale || overviewDenied
    ) return null
    val scopeLease = lease ?: return null
    val data = overview?.takeIf { it.branchId == scopeLease.scope.branchId } ?: return null
    val fetchedAtMillis = overviewFetchedAtMillis ?: return null
    return ReportsStationHoursRequest(
        scopeLease, data.periodStart, data.periodEnd, data.timezone, fetchedAtMillis,
    )
}

@Serializable
internal data class ReportsStationHoursRowWire(
    @SerialName("station_id") val stationId: String,
    @SerialName("station_code") val stationCode: String,
    @SerialName("station_name") val stationName: String,
    @SerialName("verified_play_ms") val verifiedPlayMs: Long,
    @SerialName("verified_sessions_count") val verifiedSessionsCount: Int,
)

@Serializable
internal data class ReportsStationHoursWire(
    @SerialName("branch_id") val branchId: String,
    @SerialName("period_start") val periodStart: String,
    @SerialName("period_end") val periodEnd: String,
    val timezone: String,
    @SerialName("verified_play_ms") val verifiedPlayMs: Long,
    @SerialName("verified_sessions_count") val verifiedSessionsCount: Int,
    @SerialName("unallocated_sessions_count") val unallocatedSessionsCount: Int,
    val stations: List<ReportsStationHoursRowWire>,
) {
    fun validate(request: ReportsStationHoursRequest): ReportsStationHoursWire {
        val branch = request.lease.scope.branchId
        if (branch == null || branchId != branch ||
            periodStart != request.periodStart || periodEnd != request.periodEnd ||
            timezone != request.timezone
        ) throw ReportsContractException("Station hours belong to a different branch or date range.")
        if (verifiedPlayMs < 0 || verifiedSessionsCount < 0 || unallocatedSessionsCount < 0 ||
            stations.map { it.stationId }.toSet().size != stations.size ||
            stations.any {
                !isCanonicalStationId(it.stationId) || it.stationCode.isBlank() ||
                    it.stationName.isBlank() || it.verifiedPlayMs < 0 ||
                    it.verifiedSessionsCount !in 0..verifiedSessionsCount ||
                    (it.verifiedSessionsCount == 0 && it.verifiedPlayMs != 0L)
            }
        ) throw ReportsContractException("Station hours could not be verified.")
        var remaining = verifiedPlayMs
        for (station in stations) {
            if (station.verifiedPlayMs > remaining) {
                throw ReportsContractException("Station hours do not match the reported total.")
            }
            remaining -= station.verifiedPlayMs
        }
        if (remaining != 0L) {
            throw ReportsContractException("Station hours do not match the reported total.")
        }
        return this
    }
}

internal fun isCanonicalStationId(value: String): Boolean =
    runCatching { UUID.fromString(value).toString() == value }.getOrDefault(false)

internal data class ReportsStationHistoryRequest(
    val report: ReportsStationHoursRequest,
    val stationId: String,
)

@Serializable
internal data class ReportsStationSessionWire(
    @SerialName("session_id") val sessionId: String,
    @SerialName("completed_at") val completedAt: String,
    @SerialName("verified_play_ms") val verifiedPlayMs: Long,
)

@Serializable
internal data class ReportsStationHistoryWire(
    @SerialName("branch_id") val branchId: String,
    @SerialName("station_id") val stationId: String,
    @SerialName("period_start") val periodStart: String,
    @SerialName("period_end") val periodEnd: String,
    val timezone: String,
    val sessions: List<ReportsStationSessionWire>,
    @SerialName("has_more") val hasMore: Boolean,
) {
    fun validate(request: ReportsStationHistoryRequest): ReportsStationHistoryWire {
        val report = request.report
        if (branchId != report.lease.scope.branchId || stationId != request.stationId ||
            periodStart != report.periodStart || periodEnd != report.periodEnd || timezone != report.timezone
        ) throw ReportsContractException("Station history belongs to a different station, branch or date range.")
        val zone = ZoneId.of(timezone)
        val scopeDates = periodStart..periodEnd
        if (sessions.size > 50 || (hasMore && sessions.size != 50) ||
            sessions.map { it.sessionId }.toSet().size != sessions.size ||
            sessions.any { row ->
                !isCanonicalStationId(row.sessionId) || row.verifiedPlayMs < 0 ||
                    runCatching {
                        OffsetDateTime.parse(row.completedAt).atZoneSameInstant(zone).toLocalDate()
                            .toString() !in scopeDates
                    }.getOrDefault(true)
            }
        ) throw ReportsContractException("Station history could not be verified.")
        return this
    }
}

@Composable
internal fun StationHoursPanel(
    state: ReportsUiState,
    load: suspend (ReportsStationHoursRequest) -> ReportsStationHoursWire,
    loadHistory: (suspend (ReportsStationHistoryRequest) -> ReportsStationHistoryWire)?,
    stationService: ReportsStationServiceActions? = null,
) {
    val request = state.stationHoursRequest()
    var selectedStation by remember(request) { mutableStateOf<ReportsStationHoursRowWire?>(null) }
    val result = if (request == null) null else key(request) {
        val response by produceState<Result<ReportsStationHoursWire>?>(null) {
            value = try {
                Result.success(load(request))
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (error: Exception) {
                Result.failure(error)
            }
        }
        response
    }
    SectionCard(
        title = "Station hours",
        subtitle = "Play time for sessions completed in this period, excluding pauses.",
        modifier = Modifier.fillMaxWidth().testTag("reports-station-hours"),
    ) {
        Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
            when {
                request == null -> Text("Refresh the report to verify station hours for this range.")
                result == null -> Text("Loading station hours…")
                else -> result.fold(
                    onSuccess = { report ->
                        StationHoursTotals(
                            report,
                            onSelect = loadHistory?.let {
                                { station -> selectedStation = station }
                            },
                        )
                    },
                    onFailure = { Text(reportLoadError(it)) },
                )
            }
        }
    }
    val station = selectedStation
    if (station != null && request != null && loadHistory != null) {
        key(request, station.stationId) {
            StationHistoryDialog(
                station, ReportsStationHistoryRequest(request, station.stationId), loadHistory, stationService,
                onClose = { selectedStation = null },
            )
        }
    }
}

@Composable
private fun StationHoursTotals(
    report: ReportsStationHoursWire,
    onSelect: ((ReportsStationHoursRowWire) -> Unit)?,
) {
    Text(
        "Verified total · ${stationPlayDuration(report.verifiedPlayMs)}",
        style = MaterialTheme.typography.titleMedium,
    )
    val unknown = report.unallocatedSessionsCount
    if (unknown > 0) {
        val sessions = if (unknown == 1) "1 completed session" else "$unknown completed sessions"
        Text(
            "$sessions could not be assigned to a station with verified history.",
            style = MaterialTheme.typography.bodyMedium,
        )
    }
    if (report.stations.isEmpty()) Text("No stations in this branch.")
    report.stations.forEach { station ->
        val modifier = if (onSelect == null) Modifier else Modifier.clickable(
            role = Role.Button,
            onClickLabel = "Open station history",
            onClick = { onSelect(station) },
        )
        Row(
            modifier.fillMaxWidth().heightIn(min = 48.dp).testTag("station-history-${station.stationId}"),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Column(Modifier.weight(1f)) {
                Text(station.stationName, style = MaterialTheme.typography.bodyLarge)
                Text(station.stationCode, style = MaterialTheme.typography.bodySmall)
            }
            Text(
                when {
                    station.verifiedSessionsCount > 0 -> stationPlayDuration(station.verifiedPlayMs)
                    unknown > 0 -> "No verified play time"
                    else -> "No completed play"
                },
                style = MaterialTheme.typography.bodyMedium,
            )
            if (onSelect != null) Text("›", style = MaterialTheme.typography.titleMedium)
        }
    }
}

@Composable
private fun StationHistoryDialog(
    station: ReportsStationHoursRowWire,
    request: ReportsStationHistoryRequest,
    load: suspend (ReportsStationHistoryRequest) -> ReportsStationHistoryWire,
    stationService: ReportsStationServiceActions?,
    onClose: () -> Unit,
) {
    val response by produceState<Result<ReportsStationHistoryWire>?>(null) {
        value = try {
            Result.success(load(request))
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (error: Exception) {
            Result.failure(error)
        }
    }
    AlertDialog(
        onDismissRequest = onClose,
        modifier = Modifier.testTag("station-history-dialog"),
        title = { Text(station.stationName) },
        text = {
            Column(
                Modifier.heightIn(max = 420.dp).verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(12.dp),
            ) {
                if (stationService != null) StationServicePanel(request, stationService)
                Text("Verified play · ${request.report.periodStart} to ${request.report.periodEnd}")
                val result = response
                if (result == null) Text("Loading station history…")
                else result.fold(onSuccess = { history ->
                    if (history.sessions.isEmpty()) Text("No verified sessions for this station and date range.")
                    else StationHistoryList(history)
                }, onFailure = { Text(reportLoadError(it)) })
            }
        },
        confirmButton = { TextButton(onClick = onClose) { Text("Close") } },
    )
}

@Composable
private fun StationHistoryList(history: ReportsStationHistoryWire) {
    val formatter = remember(history.timezone) {
        DateTimeFormatter.ofPattern("dd MMM yyyy, HH:mm").withZone(ZoneId.of(history.timezone))
    }
    if (history.hasMore) Text("Showing the latest 50 verified sessions. Choose a shorter date range for earlier sessions.")
    Column {
        history.sessions.forEach { row ->
            Row(
                Modifier.fillMaxWidth().padding(vertical = 6.dp),
                horizontalArrangement = Arrangement.spacedBy(12.dp),
            ) {
                Text(formatter.format(OffsetDateTime.parse(row.completedAt)), Modifier.weight(1f))
                Text(stationPlayDuration(row.verifiedPlayMs))
            }
        }
    }
}

internal fun stationPlayDuration(milliseconds: Long): String {
    if (milliseconds in 1..999) return "<1 sec"
    val seconds = milliseconds / 1_000
    val hours = seconds / 3_600
    val minutes = seconds / 60 % 60
    return when {
        hours > 0 -> "$hours hr $minutes min"
        minutes > 0 -> "$minutes min ${seconds % 60} sec"
        else -> "$seconds sec"
    }
}
