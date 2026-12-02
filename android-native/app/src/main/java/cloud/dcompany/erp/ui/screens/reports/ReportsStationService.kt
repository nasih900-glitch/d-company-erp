package cloud.dcompany.erp.ui.screens.reports

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.unit.dp
import java.time.OffsetDateTime
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.util.UUID
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.launch
import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.Header
import retrofit2.http.POST
import retrofit2.http.Path

internal interface ReportsStationServiceApi {
    @GET("reports/station-hours/{station_id}/service")
    suspend fun service(@Path("station_id") stationId: String): ReportsStationServiceWire

    @POST("gaming/stations/{station_id}/service")
    suspend fun recordService(
        @Path("station_id") stationId: String,
        @Header("Idempotency-Key") key: String,
        @Body capture: ReportsStationServiceCapture,
    ): ReportsStationServiceReceipt
}

@Serializable
internal data class ReportsStationServiceCapture(
    @SerialName("expected_branch_id") val branchId: String,
    @SerialName("expected_actor_user_id") val userId: String,
    @SerialName("expected_terminal_id") val terminalId: String?,
    @SerialName("expected_service_at") val previouslyServicedAt: String?,
)

@Serializable
internal data class ReportsStationServiceReceipt(
    @SerialName("branch_id") val branchId: String,
    @SerialName("station_id") val stationId: String,
    @SerialName("serviced_at") val servicedAt: String,
) {
    fun validate(request: ReportsStationHistoryRequest) {
        checkServiceScope(request, branchId, stationId)
        OffsetDateTime.parse(servicedAt)
    }
}

@Serializable
internal data class ReportsStationServiceWire(
    @SerialName("branch_id") val branchId: String,
    @SerialName("station_id") val stationId: String,
    @SerialName("can_record") val canRecord: Boolean,
    @SerialName("serviced_at") val servicedAt: String?,
    @SerialName("verified_play_ms") val verifiedPlayMs: Long,
    @SerialName("boundary_sessions") val boundarySessions: Int,
    @SerialName("unverified_branch_sessions") val unverifiedBranchSessions: Int,
) {
    fun validate(request: ReportsStationHistoryRequest): ReportsStationServiceWire {
        checkServiceScope(request, branchId, stationId)
        if (verifiedPlayMs < 0 || boundarySessions < 0 || unverifiedBranchSessions < 0 ||
            (servicedAt == null && (verifiedPlayMs != 0L || boundarySessions != 0 || unverifiedBranchSessions != 0))
        ) throw ReportsContractException("Equipment service could not be verified.")
        servicedAt?.let(OffsetDateTime::parse)
        return this
    }
}

private fun checkServiceScope(request: ReportsStationHistoryRequest, branchId: String, stationId: String) {
    if (branchId != request.report.lease.scope.branchId || stationId != request.stationId) {
        throw ReportsContractException("Equipment service belongs to a different station or branch.")
    }
}

internal data class ReportsStationServiceActions(
    val online: Boolean,
    val load: suspend (ReportsStationHistoryRequest) -> ReportsStationServiceWire,
    val record: suspend (ReportsStationHistoryRequest, String, String?) -> Unit,
)

@Composable
internal fun StationServicePanel(
    request: ReportsStationHistoryRequest,
    actions: ReportsStationServiceActions,
) {
    var result by remember { mutableStateOf<Result<ReportsStationServiceWire>?>(null) }
    var reload by remember { mutableIntStateOf(0) }
    var key by remember { mutableStateOf<String?>(null) }
    var saving by remember { mutableStateOf(false) }
    var saveError by remember { mutableStateOf<String?>(null) }
    val coroutineScope = rememberCoroutineScope()
    LaunchedEffect(reload) {
        result = try {
            Result.success(actions.load(request))
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (error: Exception) {
            Result.failure(error)
        }
    }
    val formatter = remember(request.report.timezone) {
        DateTimeFormatter.ofPattern("dd MMM yyyy, HH:mm").withZone(ZoneId.of(request.report.timezone))
    }
    Column(Modifier.testTag("station-service"), verticalArrangement = Arrangement.spacedBy(5.dp)) {
        Text("Equipment service", style = MaterialTheme.typography.titleSmall)
        val loaded = result
        if (loaded == null) Text("Loading equipment service…")
        else loaded.fold(onSuccess = { service ->
            val servicedAt = service.servicedAt
            if (servicedAt == null) Text("No service recorded.")
            else {
                Text("Last serviced ${formatter.format(OffsetDateTime.parse(servicedAt))}")
                Text("Verified completed play since service: ${stationPlayDuration(service.verifiedPlayMs)}")
                if (service.boundarySessions > 0) {
                    Text("${service.boundarySessions} session(s) spanning the service time excluded.")
                }
                if (service.unverifiedBranchSessions > 0) {
                    Text("${service.unverifiedBranchSessions} session(s) in this branch had unverified history.")
                }
            }
            if (service.canRecord) {
                val actionKey = key
                if (actionKey == null) {
                    TextButton(enabled = actions.online, onClick = {
                        key = "station-service:${UUID.randomUUID()}"
                    }) { Text("Record service") }
                    if (!actions.online) Text("Go online to record service.")
                } else {
                    Text("Record the current time as this station’s last service?")
                    saveError?.let { Text(it, color = MaterialTheme.colorScheme.error) }
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        TextButton(enabled = !saving, onClick = { key = null; saveError = null }) {
                            Text("Cancel")
                        }
                        TextButton(enabled = actions.online && !saving, onClick = {
                            saving = true
                            coroutineScope.launch {
                                try {
                                    actions.record(request, actionKey, servicedAt)
                                    key = null
                                    saveError = null
                                    result = null
                                    reload++
                                } catch (cancelled: CancellationException) {
                                    throw cancelled
                                } catch (error: Exception) {
                                    saveError = reportLoadError(error)
                                } finally {
                                    saving = false
                                }
                            }
                        }) { Text(if (saving) "Recording…" else "Confirm") }
                    }
                }
            }
        }, onFailure = {
            Text(reportLoadError(it))
            TextButton(enabled = actions.online, onClick = { result = null; reload++ }) { Text("Retry") }
        })
    }
}
