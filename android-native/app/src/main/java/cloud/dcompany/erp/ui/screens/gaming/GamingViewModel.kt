package cloud.dcompany.erp.ui.screens.gaming

import android.os.SystemClock
import android.util.Log
import androidx.room.withTransaction
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import cloud.dcompany.erp.DCompanyApp
import cloud.dcompany.erp.core.auth.GAMING_SHIFT_ACCESS_REQUIRED_MESSAGE
import cloud.dcompany.erp.core.auth.GamingAccess
import cloud.dcompany.erp.core.auth.CacheScopeLease
import cloud.dcompany.erp.core.auth.EffectivePermissions
import cloud.dcompany.erp.core.auth.ErpPermission
import cloud.dcompany.erp.core.auth.TerminalPurpose
import cloud.dcompany.erp.core.auth.ValidatedTerminalDisplay
import cloud.dcompany.erp.core.auth.VIEW_ONLY_MESSAGE
import cloud.dcompany.erp.core.auth.authorizeAction
import cloud.dcompany.erp.core.auth.commitIfCurrentOrNotifyStale
import cloud.dcompany.erp.core.alarm.GamingAlarmReconciler
import cloud.dcompany.erp.core.db.GamingSessionCacheEntity
import cloud.dcompany.erp.core.db.HeldOrderCacheEntity
import cloud.dcompany.erp.core.db.GamingSessionAddonActionState
import cloud.dcompany.erp.core.db.GamingSessionAddonActionType
import cloud.dcompany.erp.core.db.GamingSessionAddonCacheEntity
import cloud.dcompany.erp.core.db.GamingSessionParticipantCacheEntity
import cloud.dcompany.erp.core.db.GamingPackageCacheEntity
import cloud.dcompany.erp.core.db.GamingPackageExtensionState
import cloud.dcompany.erp.core.db.GamingLegacyResolution
import cloud.dcompany.erp.core.db.GamingLegacyResolutionAttemptState
import cloud.dcompany.erp.core.db.GamingCleanupWorkflowStatus
import cloud.dcompany.erp.core.db.GamingSessionState
import cloud.dcompany.erp.core.db.GamingSessionActionState
import cloud.dcompany.erp.core.db.GamingSessionActionType
import cloud.dcompany.erp.core.db.gamingCleanupWorkflowMessageOrNull
import cloud.dcompany.erp.core.db.GamingStationEntity
import cloud.dcompany.erp.core.db.LocalGamingSessionEntity
import cloud.dcompany.erp.core.db.LocalGamingSessionActionEntity
import cloud.dcompany.erp.core.db.LocalGamingPackageExtensionEntity
import cloud.dcompany.erp.core.db.LocalGamingSessionAddonActionEntity
import cloud.dcompany.erp.core.db.MenuCategoryEntity
import cloud.dcompany.erp.core.db.MenuItemEntity
import cloud.dcompany.erp.core.errors.RecoveryRisk
import cloud.dcompany.erp.core.errors.recoveryGuidance
import cloud.dcompany.erp.core.db.MenuModifierEntity
import cloud.dcompany.erp.core.db.MenuModifierGroupEntity
import cloud.dcompany.erp.core.db.MenuVariantEntity
import cloud.dcompany.erp.core.db.LocalModifierSelectionSnapshot
import cloud.dcompany.erp.core.db.encodeModifierSelections
import cloud.dcompany.erp.core.db.RecoveredLegacyServerDisposition
import cloud.dcompany.erp.core.db.ResolvedOpenShift
import cloud.dcompany.erp.core.db.ShiftState
import cloud.dcompany.erp.core.db.observeResolvedOpenShift
import cloud.dcompany.erp.core.db.isCorrectableGamingStopClockRejection
import cloud.dcompany.erp.core.net.ApiClient
import cloud.dcompany.erp.core.net.ApiException
import cloud.dcompany.erp.core.net.CheckoutClaimResult
import cloud.dcompany.erp.core.net.ErpApi
import cloud.dcompany.erp.core.net.ManualBackendOperation
import cloud.dcompany.erp.core.net.ManualBackendRequestAdmission
import cloud.dcompany.erp.core.net.Order
import cloud.dcompany.erp.core.net.OrderLine
import cloud.dcompany.erp.core.net.LoginRequest
import cloud.dcompany.erp.core.net.MeResponse
import cloud.dcompany.erp.core.net.asRupees
import cloud.dcompany.erp.core.net.outboxProvenanceHeaders
import cloud.dcompany.erp.core.checkout.CheckoutClaimWindow
import cloud.dcompany.erp.core.checkout.CheckoutClientInstancePolicy
import cloud.dcompany.erp.core.sync.ResourceRefreshResult
import cloud.dcompany.erp.core.sync.gamingActionRequestHash
import kotlinx.serialization.encodeToString
import cloud.dcompany.erp.ui.screens.CartModifierSelection
import cloud.dcompany.erp.ui.screens.configuredUnitPriceMinor
import cloud.dcompany.erp.ui.WorkspaceFeatureProfiles
import cloud.dcompany.erp.ui.screens.customers.Customer
import cloud.dcompany.erp.ui.screens.customers.CustomersApi
import cloud.dcompany.erp.ui.screens.customers.requireCustomerDirectorySnapshot
import cloud.dcompany.erp.core.db.CustomerDirectoryStateEntity
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.NonCancellable
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.distinctUntilChanged
import kotlinx.coroutines.flow.flowOn
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import java.time.Instant
import java.security.MessageDigest
import java.util.UUID
import java.util.concurrent.atomic.AtomicReference
import kotlinx.serialization.json.JsonNull

data class GamingUiState(
    /** True only after all scoped Room reference queries emitted their first projection. */
    val catalogueLoaded: Boolean = false,
    val stations: List<Station> = emptyList(),
    val packages: List<GamingPackage> = emptyList(),
    val sessions: List<GameSession> = emptyList(),
    /** Scoped Room projection; the server customer pull is currently capped at 500 rows. */
    val customers: List<GamingCustomerOption> = emptyList(),
    val busyStationId: String? = null,
    val error: String? = null,
    val notice: String? = null,
    /** A gaming pull has completed at least once on this device. */
    val everSynced: Boolean = false,
    /** The station/session pull currently owns the screen's refresh affordance. */
    val refreshing: Boolean = true,
    /** Recoverable read failure, kept separate from station-action errors. */
    val refreshError: String? = null,
    /** Same Room-derived id PosViewModel uses — null means no shift open. */
    val activeShiftId: String? = null,
    /** Gaming starts are backdated, so a locally queued shift is not sufficient authority yet. */
    val activeShiftServerConfirmed: Boolean = false,
    val activeShiftAllowsQueuedStart: Boolean = false,
    /** Effective ERP connectivity: validated network plus a reachable backend. */
    val online: Boolean = false,
    /** Durable paid extensions which still require confirmation or staff review. */
    val packageExtensionActions: List<PackageExtensionActionUi> = emptyList(),
    val addonCatalog: List<MenuItemEntity> = emptyList(),
    val addonVariants: List<MenuVariantEntity> = emptyList(),
    val addonModifierGroups: List<MenuModifierGroupEntity> = emptyList(),
    val addonModifiers: List<MenuModifierEntity> = emptyList(),
    /** Server receipts merged with durable local Add/Void overlays. */
    val sessionAddons: List<GamingSessionAddonUi> = emptyList(),
    val sessionAddonActions: List<SessionAddonActionUi> = emptyList(),
    val participantCache: List<GamingSessionParticipantCacheEntity> = emptyList(),
    val sessionActions: List<LocalGamingSessionActionEntity> = emptyList(),
    /** Retired locally, but the exact server acknowledgement has not landed yet. */
    val cleanupAcknowledgementsPending: List<GamingCleanupAcknowledgementUi> = emptyList(),
) {
    val initialLoading: Boolean
        get() = !everSynced && stations.isEmpty() && refreshing

    val initialLoadFailed: Boolean
        get() = !everSynced && stations.isEmpty() && !refreshing && !refreshError.isNullOrBlank()

    fun activeFor(stationId: String): GameSession? = sessions
        .asSequence()
        .filter { session ->
            session.stationId == stationId && (
                session.status in setOf("starting", "start_failed", "active", "paused", "stopping") ||
                    (session.status == "ended" && (session.orderId == null || session.localState == GamingSessionState.SEND_PENDING))
                )
        }
        // This selector is operational authority for occupancy, start and
        // transfer. Historical POS-linked review rows must never reserve a
        // station after their gameplay lifecycle ended.
        .minWithOrNull(
            compareBy<GameSession> { if (it.status == "ended") 1 else 0 }
                .thenByDescending(GameSession::startAt)
                .thenByDescending(GameSession::id),
        )

    /** Historical Owner review work, deliberately separate from station occupancy. */
    val posLinkedReviewSessions: List<GameSession>
        get() = sessions
            .asSequence()
            .filter { it.status == "ended" && !it.orderId.isNullOrBlank() && it.localState != GamingSessionState.SEND_PENDING }
            .sortedWith(compareByDescending(GameSession::startAt).thenByDescending(GameSession::id))
            .toList()

    val readyForPos: List<GameSession>
        get() = sessions.filter { session ->
            gamingCleanupWorkflowMessageOrNull(session.lastError) == null &&
                session.canSendToPos(hasActiveAddons(session))
        }

    val needsCancellation: List<GameSession>
        get() = sessions.filter {
            gamingCleanupWorkflowMessageOrNull(it.lastError) == null &&
                it.status == "ended" &&
                it.canCancelUnbilled() &&
                it.amountMinor == 0L
        }

    /** Start/Stop refusals remain station work; Send refusals already belong to the POS queue. */
    val rejectedSessionsForReview: List<GameSession>
        get() = sessions.filter {
            it.localState in setOf(
                GamingSessionState.START_REJECTED,
                GamingSessionState.STOP_REJECTED,
            )
        }

    fun packageExtensionFor(serverSessionId: String): PackageExtensionActionUi? =
        packageExtensionActions.firstOrNull { it.serverSessionId == serverSessionId }

    fun addonsFor(session: GameSession): List<GamingSessionAddonUi> = sessionAddons.filter {
        it.serverSessionId == session.id || it.localSessionId == session.id
    }

    fun hasActiveAddons(session: GameSession): Boolean = addonsFor(session).any {
        !it.voided && !it.isRejectedLocalAdd()
    }

    /**
     * Best locally available combined-bill snapshot before POS creates the
     * authoritative rounded order. Keeping this calculation next to the
     * add-on merge policy prevents payment surfaces from silently displaying
     * only the play charge while consumed items remain payable.
     */
    fun pendingBillSnapshotMinor(session: GameSession): Long =
        if (session.localState == GamingSessionState.SEND_PENDING && session.orderId != null) {
            // A confirmed handoff receipt already includes the item lines.
            session.amountMinor ?: 0L
        } else Math.addExact(
            session.amountMinor ?: 0L,
            gamingSessionAddonBillableTotalMinor(addonsFor(session)),
        )

    fun unresolvedAddonsFor(session: GameSession): List<SessionAddonActionUi> =
        sessionAddonActions.filter {
            it.serverSessionId == session.id || it.localSessionId == session.id
        }

    fun participantsFor(session: GameSession): List<GamingParticipantUi> =
        mergeGamingParticipants(session, participantCache, sessionActions, customers)

    fun cancellationBlockFor(
        session: GameSession,
        canOverrideVoidShift: Boolean,
        manualBackendAvailable: Boolean = ApiClient.isExactDebugLoopback(),
    ): String? = when {
        !online && !manualBackendAvailable ->
            "Connect to the ERP backend to record this audited Void. The session is kept here."
        !session.canCancelUnbilled() ->
            "Refresh Gaming before voiding. A saved Start, Stop or POS action must finish first."
        session.authority(activeShiftId) != GamingSessionAuthority.CURRENT_SHIFT &&
            !canOverrideVoidShift ->
            "Use the open shift and terminal that started this session."
        participantCache.any { it.gamingSessionId == session.id } && session.participantRevision <= 0 ->
            "Refresh Gaming to verify the stopped player settlement before Void."
        !session.hasReviewedParticipantVoidEvidence() ->
            "Refresh Gaming to verify the player billing evidence before Void."
        packageExtensionFor(session.id) != null ->
            "Resolve the saved paid extension before cancelling this session."
        unresolvedSequencedActionsFor(session).isNotEmpty() ->
            "Saved session actions must finish syncing or be reviewed before cancellation."
        unresolvedAddonsFor(session).isNotEmpty() ->
            "Resolve saved drink or snack actions before cancellation."
        else -> null
    }

    fun unresolvedSequencedActionsFor(session: GameSession): List<LocalGamingSessionActionEntity> {
        val localId = sessions.firstOrNull { it.id == session.id }?.id
        return sessionActions.filter {
            it.state !in setOf(GamingSessionActionState.CONFIRMED, GamingSessionActionState.DISCARDED) &&
                (it.serverSessionId == session.id || it.localSessionId == localId ||
                    it.sessionKey == session.id)
        }
    }
}

data class GamingParticipantUi(
    val reference: String,
    val participantIdentityId: String = reference,
    val identityResolved: Boolean = true,
    val customerId: String?,
    val name: String?,
    val phone: String?,
    val active: Boolean,
    val pending: Boolean,
    val lastError: String? = null,
    val joinedAtMillis: Long? = null,
    val joinedPlayElapsedMs: Long? = null,
    val leftAtMillis: Long? = null,
    val leftPlayElapsedMs: Long? = null,
)

internal fun gamingParticipantJoinIdentityError(
    customerId: String?,
    name: String?,
    phone: String?,
): String? {
    val hasSavedCustomer = !customerId.isNullOrBlank()
    val hasName = !name.isNullOrBlank()
    val hasPhone = !phone.isNullOrBlank()
    return when {
        hasSavedCustomer && (hasName || hasPhone) ->
            "Choose one saved customer, or enter a phone number, not both."
        else -> null
    }
}

internal fun mergeGamingParticipants(
    session: GameSession,
    cache: List<GamingSessionParticipantCacheEntity>,
    actions: List<LocalGamingSessionActionEntity>,
    customers: List<GamingCustomerOption>,
): List<GamingParticipantUi> {
    val customerById = customers.mapNotNull { it.customerId?.let { id -> id to it } }.toMap()
    val relevantActions = actions.filter {
        it.serverSessionId == session.id || it.sessionKey == session.id
    }.sortedBy(LocalGamingSessionActionEntity::sequence)
    val pendingLeaveByRef = relevantActions.filter {
        it.actionType == GamingSessionActionType.PARTICIPANT_LEAVE &&
            it.state in setOf(GamingSessionActionState.PENDING, GamingSessionActionState.AMBIGUOUS)
    }.mapNotNull { action ->
        action.participantReference?.let { reference ->
            resolvedGamingParticipantReference(reference, relevantActions) to action
        }
    }.toMap()
    val pendingLeaveRefs = pendingLeaveByRef.keys
    val rejectedLeaveByRef = relevantActions.filter {
        it.actionType == GamingSessionActionType.PARTICIPANT_LEAVE &&
            it.state == GamingSessionActionState.REJECTED
    }.associateBy { it.participantReference?.let { reference ->
        resolvedGamingParticipantReference(reference, relevantActions)
    } }
    val serverRows = cache.filter { it.gamingSessionId == session.id }.map { row ->
        val customer = customerById[row.customerId]
        val rejectedLeave = rejectedLeaveByRef[row.id]
        val pendingLeave = pendingLeaveByRef[row.id]
        GamingParticipantUi(
            reference = row.id,
            participantIdentityId = row.participantIdentityId,
            customerId = row.customerId,
            name = customer?.name ?: row.guestName,
            phone = customer?.phone,
            active = row.leftAtMillis == null && row.id !in pendingLeaveRefs,
            pending = row.id in pendingLeaveRefs || rejectedLeave != null,
            lastError = rejectedLeave?.lastError,
            joinedAtMillis = row.joinedAtMillis,
            joinedPlayElapsedMs = row.joinedPlayElapsedMs,
            leftAtMillis = row.leftAtMillis ?: pendingLeave?.occurredAtMillis,
            leftPlayElapsedMs = row.leftPlayElapsedMs ?: pendingLeave?.playElapsedMs,
        )
    }
    val pendingJoins = relevantActions.filter {
        it.actionType == GamingSessionActionType.PARTICIPANT_JOIN &&
            it.state !in setOf(GamingSessionActionState.CONFIRMED, GamingSessionActionState.DISCARDED)
    }.map { action ->
        val normalizedActionPhone = action.customerPhone?.filter(Char::isDigit)?.takeLast(10)
        val customer = action.customerId?.let(customerById::get) ?: normalizedActionPhone?.let { phone ->
            customers.filter { it.phone.filter(Char::isDigit).takeLast(10) == phone }.singleOrNull()
        }
        val pendingLeave = relevantActions.firstOrNull {
            it.actionType == GamingSessionActionType.PARTICIPANT_LEAVE &&
                it.participantReference?.let { reference ->
                    resolvedGamingParticipantReference(reference, relevantActions) ==
                        resolvedGamingParticipantReference(action.actionId, relevantActions)
                } == true &&
                it.state !in setOf(GamingSessionActionState.REJECTED, GamingSessionActionState.DISCARDED)
        }
        val resolvedIdentity = action.participantIdentityId ?: action.customerId ?: customer?.customerId
        GamingParticipantUi(
            reference = action.actionId,
            participantIdentityId = resolvedIdentity ?: action.actionId,
            identityResolved = resolvedIdentity != null,
            customerId = action.customerId ?: customer?.customerId,
            name = customer?.name ?: action.customerName,
            phone = customer?.phone ?: action.customerPhone,
            active = action.state != GamingSessionActionState.REJECTED &&
                session.status != "start_failed" &&
                resolvedGamingParticipantReference(action.actionId, relevantActions) !in pendingLeaveRefs,
            pending = true,
            lastError = action.lastError ?: if (session.status == "start_failed") {
                "Start needs review before friend attendance can sync."
            } else null,
            joinedAtMillis = action.occurredAtMillis,
            joinedPlayElapsedMs = action.playElapsedMs,
            leftAtMillis = pendingLeave?.occurredAtMillis,
            leftPlayElapsedMs = pendingLeave?.playElapsedMs,
        )
    }
    return serverRows + pendingJoins
}

/** A queued Leave keeps its immutable Join action ID after that Join receives a server ID. */
internal fun resolvedGamingParticipantReference(
    reference: String,
    actions: List<LocalGamingSessionActionEntity>,
): String = actions.firstOrNull {
    it.actionType == GamingSessionActionType.PARTICIPANT_JOIN && it.actionId == reference
}?.resultParticipantId ?: reference

internal fun hasSavedGamingParticipantLeave(
    reference: String,
    actions: List<LocalGamingSessionActionEntity>,
): Boolean {
    val resolved = resolvedGamingParticipantReference(reference, actions)
    return actions.any {
        it.actionType == GamingSessionActionType.PARTICIPANT_LEAVE &&
            it.state != GamingSessionActionState.DISCARDED &&
            it.participantReference?.let { saved ->
                resolvedGamingParticipantReference(saved, actions) == resolved
            } == true
    }
}

data class GamingCleanupAcknowledgementUi(
    val stationId: String,
    val detail: String,
)

data class GamingSessionAddonUi(
    val id: String,
    val serverAddonId: String? = null,
    val serverSessionId: String? = null,
    val localSessionId: String? = null,
    val clientLineId: String,
    val menuItemId: String,
    val menuItemName: String,
    val menuItemType: String,
    val variantId: String? = null,
    val modifierSelectionsJson: String = "[]",
    val qty: Int,
    val unitPriceMinor: Long,
    val lineTotalMinor: Long,
    val note: String? = null,
    val voided: Boolean = false,
    val voidReason: String? = null,
    val localState: String? = null,
    val localActionType: String? = null,
    val actionId: String? = null,
    val lastError: String? = null,
)

/**
 * A definitive Add rejection means the server did not accept this local item.
 * Keep the row for staff review, but never present it as part of the bill. A
 * rejected Void is deliberately different: its server item remains billable.
 */
internal fun GamingSessionAddonUi.isRejectedLocalAdd(): Boolean =
    serverAddonId == null &&
        localActionType == GamingSessionAddonActionType.ADD &&
        localState == GamingSessionAddonActionState.REJECTED

internal fun gamingSessionAddonBillableTotalMinor(addons: List<GamingSessionAddonUi>): Long =
    addons.asSequence()
        .filterNot(GamingSessionAddonUi::voided)
        .filterNot(GamingSessionAddonUi::isRejectedLocalAdd)
        .sumOf(GamingSessionAddonUi::lineTotalMinor)

data class SessionAddonActionUi(
    val actionId: String,
    val actionType: String,
    val serverSessionId: String?,
    val localSessionId: String?,
    val clientLineId: String,
    val state: String,
    val lastError: String?,
)

internal fun mergeGamingSessionAddons(
    cache: List<GamingSessionAddonCacheEntity>,
    actions: List<LocalGamingSessionAddonActionEntity>,
): List<GamingSessionAddonUi> {
    val unresolved = actions.filter {
        it.state !in setOf(
            GamingSessionAddonActionState.CONFIRMED,
            GamingSessionAddonActionState.DISCARDED,
        )
    }
    val cachedKeys = cache.map { it.gamingSessionId to it.clientLineId }.toSet()
    val serverRows = cache.map { row ->
        val action = unresolved
            .filter { it.serverSessionId == row.gamingSessionId && it.clientLineId == row.clientLineId }
            .maxByOrNull { if (it.actionType == GamingSessionAddonActionType.VOID) 1 else 0 }
        GamingSessionAddonUi(
            id = row.id,
            serverAddonId = row.id,
            serverSessionId = row.gamingSessionId,
            clientLineId = row.clientLineId,
            menuItemId = row.menuItemId,
            menuItemName = row.menuItemName,
            menuItemType = row.menuItemType,
            variantId = row.variantId,
            modifierSelectionsJson = row.modifiersJson,
            qty = row.qty,
            unitPriceMinor = row.unitPriceMinor,
            lineTotalMinor = row.lineTotalMinor,
            note = row.note,
            voided = row.voidedAtMillis != null,
            voidReason = row.voidReason,
            localState = action?.state,
            localActionType = action?.actionType,
            actionId = action?.actionId,
            lastError = action?.lastError,
        )
    }
    val localRows = unresolved
        .filter { it.actionType == GamingSessionAddonActionType.ADD }
        .filter { action ->
            action.serverSessionId?.let { it to action.clientLineId } !in cachedKeys
        }
        .map { add ->
            val void = unresolved.firstOrNull {
                it.actionType == GamingSessionAddonActionType.VOID &&
                    it.clientLineId == add.clientLineId &&
                    it.localSessionId == add.localSessionId &&
                    it.serverSessionId == add.serverSessionId
            }
            GamingSessionAddonUi(
                id = add.actionId,
                serverAddonId = add.serverAddonId,
                serverSessionId = add.serverSessionId,
                localSessionId = add.localSessionId,
                clientLineId = add.clientLineId,
                menuItemId = add.menuItemId,
                menuItemName = add.menuItemName,
                menuItemType = add.menuItemType,
                variantId = add.variantId,
                modifierSelectionsJson = add.modifierSelectionsJson,
                qty = add.qty,
                unitPriceMinor = add.expectedUnitPriceMinor,
                lineTotalMinor = add.expectedUnitPriceMinor * add.qty,
                note = add.note,
                voided = false,
                localState = void?.state ?: add.state,
                localActionType = void?.actionType ?: add.actionType,
                actionId = void?.actionId ?: add.actionId,
                lastError = void?.lastError ?: add.lastError,
            )
        }
    return (serverRows + localRows).sortedWith(
        compareBy<GamingSessionAddonUi> { it.serverSessionId ?: it.localSessionId.orEmpty() }
            .thenBy { it.menuItemName }
            .thenBy { it.clientLineId },
    )
}

data class PackageExtensionActionUi(
    val actionId: String,
    val serverSessionId: String,
    val shiftId: String? = null,
    val state: String,
    val lastError: String?,
)

internal fun GamingUiState.orphanedPackageExtensionActions(): List<PackageExtensionActionUi> {
    val renderedServerSessionIds = sessions.map(GameSession::id).toSet()
    return packageExtensionActions.filter { it.serverSessionId !in renderedServerSessionIds }
}

internal fun canResolveRejectedExtensionForShift(
    actionShiftId: String?,
    canWrite: Boolean,
): Boolean = canWrite && !actionShiftId.isNullOrBlank()

/**
 * A delegated legacy-recovery approval is valid only inside the already
 * active staff workspace. Global protected owners may have no branch on
 * `/auth/me`; a non-null approver branch must match exactly. The backend still
 * performs the final protected-owner and terminal-scoped authorization.
 */
internal fun legacyRecoveryApproverError(
    currentStaff: MeResponse,
    approver: MeResponse,
    terminal: ValidatedTerminalDisplay,
): String? {
    val originalBranchId = currentStaff.branchId?.trim()?.takeIf(String::isNotEmpty)
        ?: return "The current workspace has no verified branch. Keep the evidence and contact support."
    if (terminal.branchId != originalBranchId) {
        return "The current terminal no longer matches this workspace branch. No approval was recorded."
    }
    if (approver.companyId != currentStaff.companyId) {
        return "That protected account belongs to a different company. No approval was recorded."
    }
    val approverBranchId = approver.branchId?.trim()?.takeIf(String::isNotEmpty)
    if (approverBranchId != null && approverBranchId != originalBranchId) {
        return "That protected account belongs to a different branch. No approval was recorded."
    }
    val permissions = EffectivePermissions.from(approver)
    if (
        !approver.protectedAccess || !approver.auditAccess ||
        !permissions.has(ErpPermission.AdminAuditRead)
    ) {
        return "That account is not a protected owner with Audit Log access. No approval was recorded."
    }
    return null
}

internal fun legacyResolutionApproverMatches(
    capturedApproverUserId: String?,
    presentedApproverUserId: String,
): Boolean = !capturedApproverUserId.isNullOrBlank() &&
    capturedApproverUserId == presentedApproverUserId

internal fun legacyResolutionFailureState(failure: ApiException): String =
    if (
        failure.isBusinessRule ||
        failure.code in setOf(
            "gaming_legacy_server_session_not_found",
            "gaming_legacy_stop_owner_review_required",
        )
    ) {
        // BusinessRuleError is transaction-rolled-back and therefore proves
        // that this audit endpoint neither retained an idempotency reservation
        // nor wrote a receipt. The two dedicated recovery codes carry that
        // same route-level guarantee. The owner may correct the decision body.
        GamingLegacyResolutionAttemptState.REJECTED
    } else {
        // Transport/5xx, idempotency conflicts, auth changes, generic 4xx and
        // server-session conflicts do not prove the original owner's request
        // absent. Freeze the exact body and original approver.
        GamingLegacyResolutionAttemptState.AMBIGUOUS
    }

/**
 * A v27 start may retain the local shift UUID even though its network request
 * used the mapped server UUID. Never place a known-local UUID on the recovery
 * wire unless its open leg has a confirmed server mapping.
 */
internal fun resolvedLegacyCapturedServerShiftId(
    capturedShiftId: String?,
    localMappingFound: Boolean,
    mappedServerShiftId: String?,
): String? {
    val captured = capturedShiftId?.trim()?.takeIf(String::isNotEmpty) ?: return null
    val candidate = if (localMappingFound) {
        mappedServerShiftId?.trim()?.takeIf(String::isNotEmpty) ?: return null
    } else {
        captured
    }
    return runCatching { UUID.fromString(candidate).toString() }.getOrNull()
}

/**
 * Validate the protected-owner receipt before it is allowed to release the
 * local outbox blocker. The receipt's station is the immutable original
 * station; the nested session station may differ after a legitimate transfer.
 */
internal fun legacyResolutionReceiptError(
    body: LegacyGamingOutboxResolutionBody,
    receipt: LegacyGamingOutboxResolutionReceipt,
    expectedBranchId: String,
    expectedTerminalId: String,
): String? {
    if (
        (body.packageId == null && body.expectedRatePerHourMinor == null) ||
        (body.packageId != null && body.expectedRatePerHourMinor != null)
    ) {
        return "The retained billing discriminator is incomplete or contradictory."
    }
    if (
        receipt.receiptId <= 0L || receipt.localActionId != body.localActionId ||
        receipt.stationId != body.stationId || receipt.branchId != expectedBranchId ||
        receipt.terminalId != expectedTerminalId || receipt.packageId != body.packageId
    ) {
        return "The audit receipt does not match the retained action scope."
    }
    val server = receipt.serverSession
    if (receipt.resolution != GamingLegacyResolution.SERVER_SESSION_RECOVERED) {
        if (
            receipt.resolution != body.resolution ||
            receipt.referenceOrderId != body.referenceOrderId || server != null
        ) {
            return "The audit receipt does not match the retained owner decision."
        }
        return null
    }
    if (server == null) return "The recovered audit receipt omitted the authoritative session."
    if (body.shiftId.isNullOrBlank() || server.shiftId != body.shiftId) {
        return "The recovered session does not match the retained server shift."
    }
    if (server.id.isBlank() || server.stationId.isBlank()) {
        return "The recovered session identity is incomplete."
    }
    if (server.status !in setOf("active", "paused", "ended", "cancelled")) {
        return "The recovered session has an unsupported server state."
    }
    if (
        body.resolution == GamingLegacyResolution.CONFIRMED_NO_PLAY &&
        server.status in setOf("active", "paused")
    ) {
        // The backend must atomically cancel an eligible running session for
        // a no-play attestation, or reject the request. Accepting a still-
        // running row here could turn the owner's no-play decision into a
        // queued financial Stop after a malformed/stale response.
        return "The recovered session is still running and does not match the confirmed no-play decision."
    }
    if (body.packageId == null) {
        if (server.billingMode != "hourly" || server.packageId != null) {
            return "The recovered server row does not prove hourly billing."
        }
    } else {
        if (server.billingMode != "package") {
            return "The recovered server row does not prove package billing."
        }
        if (server.packageId != null && server.packageId != body.packageId) {
            return "The recovered server row belongs to a different package."
        }
    }
    if (!server.hasSafeRecoveredLegacyBillingEvidence()) {
        return "The recovered billing amount, rate, or immutable snapshots are incomplete."
    }
    if (body.referenceOrderId != null) {
        if (
            receipt.referenceOrderId != body.referenceOrderId ||
            server.orderId != body.referenceOrderId
        ) {
            return "The recovered session was not linked to the exact verified POS order."
        }
    } else if (receipt.referenceOrderId != null) {
        return "The recovered receipt unexpectedly linked a POS order."
    }
    return null
}

internal fun GameSession.hasSafeRecoveredLegacyBillingEvidence(): Boolean {
    if (billingMode == "hourly") {
        return packageId == null && ratePerHourMinor != null && ratePerHourMinor >= 0L &&
            packagePriceMinorSnapshot == null && packageDurationMinutesSnapshot == null &&
            packageVariantSnapshot == null && packageStationTypeSnapshot == null
    }
    if (billingMode != "package" || amountMinor == null || amountMinor < 0L) return false
    val allSnapshotsMissing = packagePriceMinorSnapshot == null &&
        packageDurationMinutesSnapshot == null && packageVariantSnapshot == null &&
        packageStationTypeSnapshot == null
    val allSnapshotsComplete = packagePriceMinorSnapshot != null && packagePriceMinorSnapshot >= 0L &&
        packageDurationMinutesSnapshot != null && packageDurationMinutesSnapshot > 0 &&
        !packageVariantSnapshot.isNullOrBlank() && !packageStationTypeSnapshot.isNullOrBlank()
    return allSnapshotsMissing || allSnapshotsComplete
}

internal fun recoveredLegacyServerDisposition(
    server: GameSession,
    originalCapturedStopAtMillis: Long?,
    retainedRatePerHourMinor: Long?,
    verifiedReferenceOrderId: String?,
): RecoveredLegacyServerDisposition {
    if (server.status == "cancelled") return RecoveredLegacyServerDisposition.RESOLVE_LOCAL
    if (
        server.billingMode == "hourly" &&
        retainedRatePerHourMinor != server.ratePerHourMinor
    ) return RecoveredLegacyServerDisposition.RETAIN_BILLING_REVIEW
    if (server.status !in setOf("active", "paused")) {
        return RecoveredLegacyServerDisposition.RESOLVE_LOCAL
    }
    val capturedStop = originalCapturedStopAtMillis
        ?: return RecoveredLegacyServerDisposition.RESOLVE_LOCAL
    val authoritativeStart = runCatching { Instant.parse(server.startAt).toEpochMilli() }
        .getOrNull() ?: return RecoveredLegacyServerDisposition.RETAIN_BILLING_REVIEW
    return when {
        server.billingMode == "package" ->
            RecoveredLegacyServerDisposition.RESTORE_CAPTURED_STOP
        server.billingMode == "hourly" && capturedStop >= authoritativeStart ->
            RecoveredLegacyServerDisposition.RESTORE_CAPTURED_STOP
        server.billingMode == "hourly" && verifiedReferenceOrderId != null &&
            server.orderId == verifiedReferenceOrderId ->
            RecoveredLegacyServerDisposition.RESTORE_CAPTURED_STOP
        else -> RecoveredLegacyServerDisposition.RETAIN_BILLING_REVIEW
    }
}

private const val LEGACY_RECOVERED_BILLING_REVIEW_ERROR =
    "The server Start was recovered, but the retained offline Stop cannot be replayed without changing the bill. " +
        "Ordinary Stop and Send to POS remain locked. Keep this owner audit receipt and contact support for audited billing resolution."

private data class LegacyRecoveryAuthority(
    val actorUserId: String,
    val api: GamingApi,
)

internal fun GameSession.requiresProtectedStartReview(): Boolean =
    localState == GamingSessionState.START_REJECTED && status == "start_failed"

internal fun GameSession.canResolveRejectedStart(): Boolean =
    localState == GamingSessionState.START_REJECTED && status == "start_failed"

internal fun GameSession.hasCapturedLegacyPlayEvidence(): Boolean =
    requiresProtectedStartReview() && endAt != null

internal fun legacyResolutionInputError(
    resolution: String,
    referenceOrderId: String?,
    reason: String,
): String? {
    val normalizedReason = reason.trim()
    if (normalizedReason.length !in 3..500) {
        return "Enter a resolution reason between 3 and 500 characters."
    }
    return when (resolution) {
        GamingLegacyResolution.MANUAL_BILL_RECORDED -> {
            val normalizedReference = referenceOrderId?.trim().orEmpty()
            if (runCatching { UUID.fromString(normalizedReference) }.isFailure) {
                "Enter the valid POS order ID that records the manual bill."
            } else {
                null
            }
        }
        GamingLegacyResolution.CONFIRMED_NO_PLAY -> if (referenceOrderId != null) {
            "Confirmed no play cannot be linked to a POS order."
        } else {
            null
        }
        GamingLegacyResolution.SERVER_SESSION_RECOVERED -> if (referenceOrderId != null) {
            "Recover accepted server start cannot be linked to a POS order."
        } else {
            null
        }
        else -> "Choose whether to recover an accepted Start, link a manual bill, or confirm no play."
    }
}

internal fun legacyResolutionRejectedMessage(failure: ApiException): String = when (failure.code) {
    "gaming_legacy_server_session_not_found" ->
        "The server found no exact accepted Start for this retained action. No audit receipt was created. Review the evidence, then choose a verified manual bill or confirm no play."
    "gaming_legacy_stop_owner_review_required" ->
        "The server found the accepted hourly Start, but its captured Stop predates the authoritative Start time. No audit receipt was created. Link the exact paid POS order or confirm no play."
    else ->
        "The server rejected this resolution: ${failure.message ?: "review the order reference and reason."} Review and submit a corrected decision."
}

internal fun legacyResolutionIdempotencyKey(localActionId: String): String =
    "gaming-legacy-outbox-resolution:$localActionId"

/** Lock transfer intent to the station shown on the employee's exact session snapshot. */
internal fun GameSession.transferBody(targetStationId: String): SessionTransferBody =
    SessionTransferBody(
        targetStationId = targetStationId,
        expectedSourceStationId = stationId,
    )

/** Only the server's ledger-checked outcome proves the immutable request did not charge. */
internal fun ApiException.provesPackageExtensionUncharged(): Boolean =
    !mustPreserveOutbox && code == "gaming_extension_not_applied"

internal fun packageExtensionFailureMessageForRecovery(failure: ApiException): String =
    failure.message ?: "The paid extension response could not be confirmed."

internal fun GameSession.canRequestStop(): Boolean =
    (
        status in setOf("active", "paused") ||
            (status == "starting" && localState == GamingSessionState.START_PENDING)
        ) && localState != GamingSessionState.START_REJECTED

internal data class GamingShiftSummary(val label: String, val detail: String)

internal fun gamingShiftSummary(
    shiftId: String?, confirmed: Boolean, online: Boolean, queuedStartAllowed: Boolean = false,
): GamingShiftSummary = when {
    shiftId == null -> GamingShiftSummary("Required", "Open shift to start")
    !confirmed && queuedStartAllowed -> GamingShiftSummary("Saved", "Offline play available")
    !confirmed -> GamingShiftSummary("Saved", if (online) "Waiting for shift sync" else "Reconnect to confirm shift")
    else -> GamingShiftSummary("Open", "Session starts enabled")
}

internal fun gamingStartShiftBlockMessage(
    activeShiftId: String?,
    activeShiftServerConfirmed: Boolean,
    queuedStartAllowed: Boolean = false,
): String? = when {
    activeShiftId == null ->
        "No shift is open. Open or refresh Shift before starting a session."
    !activeShiftServerConfirmed && !queuedStartAllowed ->
        "Shift is saved offline. Reconnect and let it confirm before starting Gaming."
    else -> null
}

/** A pending open is usable only with positively verified captured-time protocol support. */
internal fun allowsQueuedGamingStart(shift: ResolvedOpenShift?, terminal: ValidatedTerminalDisplay?): Boolean {
    val local = shift?.local ?: return false
    return terminal?.offlineShiftCaptureSupported == true && terminal.purpose == TerminalPurpose.HYBRID &&
        shift.server == null && shift.shiftId == local.localId && local.serverShiftId == null &&
        local.state == ShiftState.OPEN_PENDING && local.terminalId == terminal.terminalId &&
        local.branchId == terminal.branchId
}

internal enum class GamingPosRoute { LOCAL, CROSS_TERMINAL, BLOCKED }

/** Purpose is authoritative; neither a terminal count nor an editable name may route money. */
internal fun gamingPosRoute(terminalPurpose: String?): GamingPosRoute = when (terminalPurpose) {
    TerminalPurpose.CAFE_POS,
    TerminalPurpose.HYBRID,
    -> GamingPosRoute.LOCAL
    TerminalPurpose.GAMING -> GamingPosRoute.CROSS_TERMINAL
    else -> GamingPosRoute.BLOCKED
}

internal fun gamingStartTerminalBlockMessage(terminalPurpose: String?): String? = when (terminalPurpose) {
    TerminalPurpose.CAFE_POS ->
        "This tablet is set to POS only. Use Change terminal and select Gaming before starting a session."
    TerminalPurpose.GAMING,
    TerminalPurpose.HYBRID,
    -> null
    else ->
        "This tablet's terminal purpose is not recognised. Reconnect and ask an owner to verify Terminal settings."
}

data class PosTargetSelectionUi(
    val session: GameSession,
    val serverSessionId: String,
    val sourceTerminalId: String,
    val targets: List<PosTargetShift>,
)

data class SessionVoidReviewUi(
    val session: GameSession,
    val activeAddons: List<SessionAddon>,
    val eligibleTargets: List<PosTargetShift>,
    val scopeLease: CacheScopeLease,
)

data class LinkedGamingVoidReviewUi(
    val session: GameSession,
    val order: Order,
    val activeAddons: List<SessionAddon>,
    val claimToken: String,
    val confirmationWindow: CheckoutClaimWindow?,
    val scopeLease: CacheScopeLease,
)

internal data class SessionVoidAttempt(
    val session: GameSession,
    val addons: List<SessionAddon>,
    val retainedTargetShiftId: String?,
    val retainedTarget: PosTargetShift?,
    val body: SessionCancelBody,
    val idempotencyKey: String,
    val requestHash: String,
    val scopeLease: CacheScopeLease,
)

internal data class LinkedGamingVoidAttempt(
    val review: LinkedGamingVoidReviewUi,
    val body: GamingOrderVoidRequest,
    val idempotencyKey: String,
    val requestHash: String,
    val scopeLease: CacheScopeLease,
)

internal fun posTargetListError(
    targets: List<PosTargetShift>,
    sourceTerminalId: String,
): String? = when {
    targets.isEmpty() ->
        "No eligible receiving POS shift is open. Ask its cashier to open a shift, then retry. " +
            "This ended bill remains saved in Gaming."
    targets.any {
        it.shiftId.isBlank() || it.terminalId.isBlank() || it.terminalId == sourceTerminalId ||
            it.terminalName.isBlank() || it.openedByName.isBlank()
    } ->
        "The receiving till list could not be verified. This ended bill remains saved in Gaming; refresh and try again."
    targets.distinctBy(PosTargetShift::shiftId).size != targets.size ->
        "The receiving till list contained duplicate shifts. This ended bill remains saved in Gaming; refresh and try again."
    else -> null
}

internal fun retainedAddonTargetListError(targets: List<PosTargetShift>): String? = when {
    targets.isEmpty() -> "Choose an open Cafe POS or Hybrid shift for the retained item bill."
    targets.any {
        it.shiftId.isBlank() || it.terminalId.isBlank() || it.terminalName.isBlank() ||
            it.openedBy.isBlank() || it.openedByName.isBlank()
    } -> "The retained-bill shift list could not be verified. Refresh and try again."
    targets.distinctBy(PosTargetShift::shiftId).size != targets.size ->
        "The retained-bill shift list contained duplicate shifts. Refresh and try again."
    else -> null
}

internal fun GameSession.matchesVoidReviewSnapshot(reviewed: GameSession): Boolean =
    id == reviewed.id && stationId == reviewed.stationId && shiftId == reviewed.shiftId &&
        status == reviewed.status && orderId == reviewed.orderId &&
        participantRevision == reviewed.participantRevision && billingRevision == reviewed.billingRevision &&
        amountMinor == reviewed.amountMinor && billingMode == reviewed.billingMode &&
        packageId == reviewed.packageId && packagePriceMinorSnapshot == reviewed.packagePriceMinorSnapshot

internal fun GameSession.matchesCompletedSessionVoid(attempt: SessionVoidAttempt): Boolean =
    isConfirmedCancellation(attempt.session.id, attempt.session) &&
        cancelledBy == attempt.scopeLease.scope.userId &&
        cancellationReceiptId?.isNotBlank() == true &&
        cancellationIdempotencyKey == attempt.idempotencyKey &&
        cancellationRequestHash == attempt.requestHash &&
        ((attempt.addons.isEmpty() && retainedAddonOrderId == null) ||
            (attempt.addons.isNotEmpty() && !retainedAddonOrderId.isNullOrBlank()))

internal fun GameSession.matchesCompletedLinkedGamingVoid(attempt: LinkedGamingVoidAttempt): Boolean =
    id == attempt.review.session.id && stationId == attempt.review.session.stationId &&
        shiftId == attempt.review.session.shiftId && status == "cancelled" && orderId == null &&
        amountMinor == 0L && billableMinutes == 0 && cancelReason == attempt.body.reason &&
        cancelledBy == attempt.scopeLease.scope.userId && cancellationReceiptId?.isNotBlank() == true &&
        cancellationIdempotencyKey == attempt.idempotencyKey &&
        cancellationRequestHash == attempt.requestHash &&
        ((attempt.review.activeAddons.isEmpty() && retainedAddonOrderId == null) ||
            (attempt.review.activeAddons.isNotEmpty() &&
                retainedAddonOrderId == attempt.review.order.id))

internal fun voidActionLeaseError(
    reviewLease: CacheScopeLease,
    actionLease: CacheScopeLease,
): String? = when {
    reviewLease != actionLease ->
        "The workspace changed after this Void review was opened. Dismiss it and review again."
    actionLease.scope.branchId.isNullOrBlank() || actionLease.scope.terminalId.isNullOrBlank() ->
        "Select the reviewed branch and terminal before continuing this Void."
    else -> null
}

internal fun linkedGamingVoidReviewOrderError(order: Order, expectedOrderId: String): String? = when {
    order.id != expectedOrderId || order.status != "held" || order.type != "session" ||
        order.invoiceNo != null || order.invoiceIssuedAt != null || order.totalMinor <= 0L ||
        order.paidMinor != 0L || order.dueMinor != order.totalMinor ->
        "This bill is no longer an unpaid held Gaming order. Use the existing payment or refund flow."
    else -> null
}

internal fun addonLineCohortError(
    addons: List<SessionAddon>,
    lines: List<OrderLine>,
): String? {
    if (lines.size != addons.size ||
        lines.any { it.id.isNullOrBlank() || it.clientLineId.isNullOrBlank() } ||
        lines.mapNotNull { it.id }.distinct().size != lines.size ||
        lines.mapNotNull { it.clientLineId }.distinct().size != lines.size ||
        addons.map(SessionAddon::clientLineId).distinct().size != addons.size
    ) {
        return "The consumed-item line cohort was incomplete or duplicated."
    }
    val linesByClientId = lines.associateBy { requireNotNull(it.clientLineId) }
    if (addons.any { addon ->
            val line = linesByClientId[addon.clientLineId] ?: return@any true
            val derivedCess = runCatching {
                Math.subtractExact(
                    line.lineTotalMinor,
                    Math.addExact(
                        line.taxableValueMinor,
                        Math.addExact(
                            Math.addExact(line.cgstMinor, line.sgstMinor),
                            line.igstMinor,
                        ),
                    ),
                )
            }.getOrNull()
            line.menuItemId != addon.menuItemId || line.name != addon.menuItemName ||
                line.variantId != addon.variantId || !line.qty.isFinite() ||
                line.qty != addon.qty.toDouble() || line.unitPriceMinor != addon.unitPriceMinor ||
                line.lineTotalMinor != addon.lineTotalMinor || line.discountMinor != addon.discountMinor ||
                line.taxableValueMinor != addon.taxableValueMinor ||
                line.cgstMinor != addon.cgstMinor || line.sgstMinor != addon.sgstMinor ||
                line.igstMinor != addon.igstMinor || derivedCess != addon.cessMinor
        }
    ) {
        return "The consumed-item lines did not match the immutable reviewed snapshots."
    }
    return null
}

internal fun linkedGamingVoidReviewCohortError(
    order: Order,
    addons: List<SessionAddon>,
): String? {
    if (order.manualDiscountMinor != 0L || order.pointsRedeemedMinor != 0L ||
        order.pointsRedeemed != 0 || order.tipMinor != 0L
    ) {
        return "This Gaming bill contains financial adjustments that require manual review."
    }
    val addonIds = addons.map(SessionAddon::clientLineId).toSet()
    val addonLines = order.lines.filter { it.clientLineId in addonIds }
    addonLineCohortError(addons, addonLines)?.let { return it }
    val chargeLines = order.lines.filterNot { it.clientLineId in addonIds }
    if (chargeLines.size != 1 || chargeLines.single().id.isNullOrBlank() ||
        chargeLines.single().clientLineId != null
    ) {
        return "The reviewed POS bill did not contain exactly one Gaming charge."
    }
    return null
}

internal fun addonOrderTotalsError(
    addons: List<SessionAddon>,
    order: Order,
): String? {
    val totals = runCatching {
        val subtotal = addons.fold(0L) { total, addon ->
            Math.addExact(total, addon.taxableValueMinor)
        }
        val discount = addons.fold(0L) { total, addon ->
            Math.addExact(total, addon.discountMinor)
        }
        val tax = addons.fold(0L) { total, addon ->
            Math.addExact(
                total,
                Math.addExact(
                    Math.addExact(addon.cgstMinor, addon.sgstMinor),
                    Math.addExact(addon.igstMinor, addon.cessMinor),
                ),
            )
        }
        val inclusive = addons.fold(0L) { total, addon ->
            Math.addExact(total, addon.lineTotalMinor)
        }
        val rounded = Math.multiplyExact(Math.floorDiv(Math.addExact(inclusive, 50L), 100L), 100L)
        listOf(subtotal, discount, tax, Math.subtractExact(rounded, inclusive), rounded)
    }.getOrNull() ?: return "The retained consumed-item totals overflowed their financial bounds."
    return if (order.subtotalMinor != totals[0] || order.discountMinor != totals[1] ||
        order.taxMinor != totals[2] || order.roundOffMinor != totals[3] ||
        order.totalMinor != totals[4]
    ) {
        "The retained consumed-item bill totals did not match the immutable reviewed snapshots."
    } else {
        null
    }
}

internal fun linkedGamingVoidClaimError(
    order: Order,
    claim: CheckoutClaimResult,
    scopeLease: CacheScopeLease,
    confirmationWindow: CheckoutClaimWindow?,
    nowElapsedMillis: Long,
): String? {
    return when {
        confirmationWindow == null -> CheckoutClaimWindow.UNVERIFIED_TIME_MESSAGE
        !confirmationWindow.hasConfirmationWindow(claim.claimToken, nowElapsedMillis) ->
            "The checkout reservation expires too soon. Review the bill again."
        claim.orderId != order.id || claim.orderVersion != order.checkoutVersion ||
            claim.orderTotalMinor != order.totalMinor || claim.paidMinor != order.paidMinor ||
            claim.dueMinor != order.dueMinor || claim.terminalId != scopeLease.scope.terminalId ||
            claim.claimantUserId != scopeLease.scope.userId ->
            "The checkout reservation did not match this exact bill, employee, and terminal."
        else -> null
    }
}

/**
 * Prove that the add-on-only order is the exact immutable cohort reviewed before Void.
 * This intentionally sums only server-priced integer snapshots; it never consults the
 * current catalogue, performs floating-point money arithmetic, or guesses tax.
 */
internal fun retainedAddonOrderError(
    attempt: SessionVoidAttempt,
    cancelled: GameSession,
    retained: Order?,
): String? {
    if (!cancelled.matchesCompletedSessionVoid(attempt)) {
        return "The server returned an inconsistent Void receipt."
    }
    if (attempt.addons.isEmpty()) {
        return if (retained == null && cancelled.retainedAddonOrderId == null) null
        else "The server retained a POS bill for a session with no consumed items."
    }
    val target = attempt.retainedTarget
        ?: return "The retained-bill target was not bound to this Void attempt."
    if (attempt.retainedTargetShiftId != target.shiftId || target.terminalId.isBlank()) {
        return "The retained-bill shift or terminal did not match this Void attempt."
    }
    val order = retained ?: return "The server omitted the retained consumed-item bill."
    if (order.id != cancelled.retainedAddonOrderId || order.status != "held" ||
        order.type != "session" || order.paidMinor != 0L || order.dueMinor != order.totalMinor ||
        order.invoiceNo != null || order.invoiceIssuedAt != null || order.heldAt.isNullOrBlank()
    ) {
        return "The retained consumed-item bill had the wrong identity, state, or type."
    }
    if (order.totalMinor <= 0L || order.manualDiscountMinor != 0L ||
        order.pointsRedeemedMinor != 0L || order.pointsRedeemed != 0 || order.tipMinor != 0L
    ) {
        return "The retained consumed-item bill contained unsupported financial adjustments."
    }
    addonLineCohortError(attempt.addons, order.lines)?.let { return it }
    return addonOrderTotalsError(attempt.addons, order)
}

internal fun linkedRetainedOrderError(
    response: GamingOrderVoidRead,
    attempt: LinkedGamingVoidAttempt,
    retained: Order?,
): String? {
    if (response.retainedAddonCount == 0) {
        return if (retained == null && attempt.review.activeAddons.isEmpty()) null
        else "The server retained an unexpected consumed-item bill."
    }
    val order = retained ?: return "The server omitted the retained consumed-item bill."
    if (order.id != response.sourceOrderId || order.id != response.retainedOrderId ||
        order.status != "held" || order.type != "session" || order.invoiceNo != null ||
        order.invoiceIssuedAt != null || order.heldAt.isNullOrBlank() ||
        order.paidMinor != 0L || order.dueMinor != order.totalMinor ||
        order.totalMinor != response.retainedTotalMinor || order.lines.size != response.retainedAddonCount ||
        order.manualDiscountMinor != 0L || order.pointsRedeemedMinor != 0L ||
        order.pointsRedeemed != 0 || order.tipMinor != 0L
    ) {
        return "The retained POS bill did not match the Owner Void receipt."
    }
    addonLineCohortError(attempt.review.activeAddons, order.lines)?.let { return it }
    return addonOrderTotalsError(attempt.review.activeAddons, order)
}

internal fun linkedGamingVoidCanonicalError(
    session: GameSession,
    response: GamingOrderVoidRead,
    attempt: LinkedGamingVoidAttempt,
): String? = when {
    session.id != attempt.review.session.id || session.id != response.sessionId ||
        session.status != "cancelled" || session.orderId != null || session.amountMinor != 0L ||
        session.billableMinutes != 0 ->
        "The authoritative Gaming state did not match the Owner Void receipt."
    session.retainedAddonOrderId != response.retainedOrderId ||
        session.cancelReason != attempt.body.reason ->
        "The authoritative Gaming cancellation did not match the reviewed result."
    session.cancellationReceiptId != response.receiptId ||
        session.cancellationIdempotencyKey != attempt.idempotencyKey ||
        session.cancellationRequestHash != attempt.requestHash ->
        "The authoritative Gaming receipt belonged to a different Owner Void request."
    session.cancelledBy != attempt.scopeLease.scope.userId ->
        "The authoritative Gaming receipt belonged to a different employee."
    else -> null
}

internal fun gamingOrderVoidResponseError(
    response: GamingOrderVoidRead,
    attempt: LinkedGamingVoidAttempt,
): String? {
    voidActionLeaseError(attempt.review.scopeLease, attempt.scopeLease)?.let { return it }
    return when {
    response.receiptId.isBlank() -> "The server omitted the Owner Gaming Void receipt."
    response.sessionId != attempt.review.session.id || response.sourceOrderId != attempt.review.order.id ->
        "The Owner Gaming Void receipt identified different work."
    response.sessionStatus != "cancelled" || response.retainedTotalMinor < 0L ||
        response.retainedAddonCount < 0 -> "The Owner Gaming Void receipt contained an invalid final state."
    response.retainedAddonCount == 0 &&
        (response.retainedOrderId != null || response.retainedTotalMinor != 0L ||
            response.sourceOrderStatus != "void") ->
        "The empty Gaming bill was not closed by the server."
    response.retainedAddonCount > 0 &&
        (response.retainedOrderId != attempt.review.order.id || response.retainedTotalMinor <= 0L ||
            response.sourceOrderStatus != "held") ->
        "The consumed item bill was not retained on the reviewed order."
    else -> null
    }
}

internal fun canConfirmPosTargetSelection(
    selectedShiftId: String?,
    targets: List<PosTargetShift>,
): Boolean = !selectedShiftId.isNullOrBlank() && targets.any { it.shiftId == selectedShiftId }

internal fun posHandoffResponseError(
    session: GameSession,
    sourceTerminalId: String,
    target: PosTargetShift,
    result: SessionPosHandoffResult,
): String? = when {
    result.orderId.isBlank() || result.amountMinor < 0L ->
        "The server did not return a complete held-order receipt."
    session.shiftId.isNullOrBlank() || result.sourceShiftId != session.shiftId ->
        "The server receipt did not preserve the gaming session's source shift."
    result.sourceTerminalId != sourceTerminalId ->
        "The server receipt did not match this Gaming Area terminal."
    result.targetShiftId != target.shiftId || result.targetTerminalId != target.terminalId ->
        "The server receipt did not match the selected POS shift."
    else -> null
}

internal fun posTargetLoadFailureMessage(failure: ApiException): String = when {
    failure.status == null ->
        "Reconnect to load open POS shifts. This ended bill remains saved in Gaming."
    failure.status == 401 || failure.status == 403 ->
        "This account cannot choose a POS shift. Ask an owner to verify Gaming and POS access. " +
            "This ended bill remains saved in Gaming."
    else ->
        "Could not load POS shifts: ${failure.message ?: "refresh Gaming and try again."} " +
            "This ended bill remains saved in Gaming."
}

internal fun posHandoffFailureMessage(
    failure: ApiException,
    terminalName: String,
): String = if (failure.isAmbiguous) {
    "The response from $terminalName was lost. This bill remains visible in Gaming. " +
        "Retry the same shift; the server will return the linked order without creating a duplicate."
} else {
    "Could not send to $terminalName: ${failure.message ?: "the selected shift is no longer eligible."} " +
        "This ended bill remains saved in Gaming; reopen Send to POS to refresh the shift list."
}

internal fun calculateCapturedTimerEndsAtMillis(startedAtMillis: Long, timerMinutes: Int?): Long? {
    if (timerMinutes == null) return null
    return runCatching {
        Math.addExact(startedAtMillis, Math.multiplyExact(timerMinutes.toLong(), 60_000L))
    }.getOrNull()
}

internal fun gamingStartWorkspaceUnavailableMessage(stationName: String): String =
    "The verified workspace expired before $stationName could start. Sign in online again, " +
        "reopen Gaming, and retry. No session was started."

internal const val GAMING_STOP_WORKSPACE_UNAVAILABLE_MESSAGE =
    "The verified workspace expired before the stop could be saved. Sign in online again, " +
        "reopen Gaming, and retry. The session is still running and its time continues."

internal fun gamingWorkspaceUnavailableMessage(action: String, preservedState: String): String =
    "The verified workspace expired before $action. Sign in online again, reopen Gaming, " +
        "and review the station. $preservedState"

internal fun gamingServerResultWorkspaceUnavailableMessage(
    action: String,
    safeNextStep: String,
): String =
    "The verified workspace changed while the server was $action. Sign in online again, " +
        "reopen Gaming, and refresh before retrying. $safeNextStep"

internal fun GameSession.canSendToPos(hasActiveAddons: Boolean = false): Boolean =
    isUnbilledEnded() && amountMinor != null && (amountMinor > 0L || hasActiveAddons) &&
        localState !in setOf(GamingSessionState.SEND_PENDING, GamingSessionState.SENT)

internal fun GameSession.canCancelUnbilled(): Boolean =
    orderId == null && status in setOf("active", "paused", "ended") &&
        (status != "ended" || amountMinor != null) &&
        localState in setOf(null, GamingSessionState.START_SYNCED,
            GamingSessionState.ENDED_UNBILLED, GamingSessionState.SEND_REJECTED)

internal fun GameSession.matchesCancellationIdentity(expectedServerId: String, original: GameSession): Boolean =
    id == expectedServerId && stationId == original.stationId && shiftId == original.shiftId

internal fun GameSession.isConfirmedCancellation(expectedServerId: String, original: GameSession): Boolean =
    matchesCancellationIdentity(expectedServerId, original) && status == "cancelled" && orderId == null &&
        amountMinor == 0L && billableMinutes == 0 && !cancelReason.isNullOrBlank()

/** Confirmed server add-ons are retained as a payable POS bill by Void V2. */
internal fun sessionCancellationAddonBlockMessage(
    addons: List<GamingSessionAddonUi>,
): String? {
    val active = addons.filterNot { it.voided }
    if (active.isEmpty()) return null
    return when {
        active.any {
            it.localActionType == GamingSessionAddonActionType.VOID &&
                it.localState == GamingSessionAddonActionState.REJECTED
        } -> "An item void was refused. Tap Review on that item, then void it again before voiding the whole session."
        active.any {
            it.localActionType == GamingSessionAddonActionType.VOID &&
                it.localState in setOf(
                    GamingSessionAddonActionState.PENDING,
                    GamingSessionAddonActionState.AMBIGUOUS,
                )
        } -> "An item void is awaiting server confirmation. Keep this session here until Sync finishes."
        active.any {
            it.localActionType == GamingSessionAddonActionType.ADD &&
                it.localState == GamingSessionAddonActionState.REJECTED
        } -> "A saved item Add was refused. Tap Review on that item before voiding the whole session."
        active.any {
            it.localActionType == GamingSessionAddonActionType.ADD &&
                it.localState in setOf(
                    GamingSessionAddonActionState.PENDING,
                    GamingSessionAddonActionState.AMBIGUOUS,
                )
        } -> "Saved items are awaiting server confirmation. After Sync, reopen Void so confirmed items can be retained on the POS bill."
        else -> null
    }
}

/** Fail before durable capture if the customisation dialog became stale or was bypassed. */
internal fun gamingAddonSelectionError(
    item: MenuItemEntity,
    selectedVariant: MenuVariantEntity?,
    selections: List<CartModifierSelection>,
    currentVariants: List<MenuVariantEntity>,
    currentGroups: List<MenuModifierGroupEntity>,
    currentModifiers: List<MenuModifierEntity>,
): String? {
    val variantById = currentVariants.associateBy(MenuVariantEntity::id)
    if (selectedVariant != null) {
        val current = variantById[selectedVariant.id]
        if (current == null || current != selectedVariant || !current.isActive || current.menuItemId != item.id) {
            return "That item variant changed or is no longer available. Choose the item again."
        }
    }
    if (selections.map { it.modifier.id }.distinct().size != selections.size) {
        return "An item option was selected more than once. Review the customisation."
    }
    val groups = currentGroups.filter { it.menuItemId == item.id && it.isActive }
    if (groups.any { it.minSelect < 0 || it.maxSelect < it.minSelect }) {
        return "This item's option rules are invalid. Ask a manager to review the menu."
    }
    val groupById = groups.associateBy(MenuModifierGroupEntity::id)
    val modifierById = currentModifiers.associateBy(MenuModifierEntity::id)
    val selectedByGroup = mutableMapOf<String, Int>()
    selections.forEach { selection ->
        val current = modifierById[selection.modifier.id]
        val group = current?.modifierGroupId?.let(groupById::get)
        if (
            current == null || current != selection.modifier || !current.isActive ||
            current.menuItemId != item.id || group == null || group.menuItemId != item.id ||
            selection.qty !in 1..current.maxQuantity
        ) {
            return "One of the selected item options changed or is no longer available. Choose the item again."
        }
        selectedByGroup[group.id] = (selectedByGroup[group.id] ?: 0) + selection.qty
    }
    groups.forEach { group ->
        val count = selectedByGroup[group.id] ?: 0
        if (count !in group.minSelect..group.maxSelect) {
            return "${group.name} requires ${group.minSelect}–${group.maxSelect} selections. Review the item."
        }
    }
    return null
}

private fun GameSession.isUnbilledEnded(): Boolean = status == "ended" && orderId == null

internal fun GameSession.isPackageBilling(): Boolean =
    billingMode in setOf("package", "legacy_ambiguous") ||
        (billingMode == null && packageId != null)

internal fun GameSession.hasUnverifiedLegacyBillingMode(): Boolean =
    billingMode == "legacy_ambiguous"

internal fun GameSession.hasLockedPackageExtensionSnapshot(): Boolean =
    isPackageBilling() && timerMinutes != null && amountMinor != null &&
        packagePriceMinorSnapshot != null && packageDurationMinutesSnapshot != null &&
        !packageVariantSnapshot.isNullOrBlank() && !packageStationTypeSnapshot.isNullOrBlank()

internal enum class GamingSessionAuthority { CURRENT_SHIFT, OTHER_SHIFT, NO_OPEN_SHIFT, UNKNOWN }

internal fun GameSession.authority(activeShiftId: String?): GamingSessionAuthority = when {
    activeShiftId == null -> GamingSessionAuthority.NO_OPEN_SHIFT
    shiftId == null -> GamingSessionAuthority.UNKNOWN
    shiftId == activeShiftId -> GamingSessionAuthority.CURRENT_SHIFT
    else -> GamingSessionAuthority.OTHER_SHIFT
}

/**
 * Resolve the shift that may own a normal Stop capture.
 *
 * Older deployed servers omitted `SessionRead.shift_id`. That omission must
 * not strand an otherwise authoritative session, but it also must not turn a
 * cross-terminal card into writable work. The compatibility path is therefore
 * limited to a server-known session plus this tablet's server-confirmed open
 * shift; the backend still verifies the real session/shift/terminal before it
 * accepts the queued Stop. A known different shift always remains blocked.
 */
internal fun GameSession.resolvedStopShiftId(
    activeShiftId: String?,
    activeShiftServerConfirmed: Boolean,
    online: Boolean,
): String? = when (authority(activeShiftId)) {
    GamingSessionAuthority.CURRENT_SHIFT -> shiftId
    GamingSessionAuthority.UNKNOWN -> activeShiftId?.takeIf {
        online && activeShiftServerConfirmed && localState in setOf(
            null,
            GamingSessionState.START_SYNCED,
            GamingSessionState.STOP_REJECTED,
        )
    }
    GamingSessionAuthority.OTHER_SHIFT,
    GamingSessionAuthority.NO_OPEN_SHIFT,
    -> null
}

internal fun participantCancellationGuidance(status: String): String =
    if (status == "ended") "Void this stopped session here. No POS bill is required."
    else "Player joins are recorded. Void ends and settles this session atomically; no POS bill is required."

internal fun sessionVoidBody(
    session: GameSession,
    reason: String,
    retainedTargetShiftId: String? = null,
): SessionCancelBody =
    SessionCancelBody(
        reason = reason.trim().ifEmpty { null },
        expectedOrderId = JsonNull,
        retainedTargetShiftId = retainedTargetShiftId,
        expectedParticipantRevision = session.participantRevision.takeIf { it > 0 },
        expectedBillingRevision = session.billingRevision,
        expectedAmountMinor = session.amountMinor.takeIf {
            session.participantRevision > 0 &&
                (session.status == "ended" || session.billingMode == "package")
        },
    )

/** Compatibility helper retained for focused participant receipt tests. */
internal fun participantVoidBody(session: GameSession, reason: String): SessionCancelBody? =
    sessionVoidBody(session, reason).takeIf {
        session.status == "ended" && session.participantRevision > 0 && session.amountMinor != null
    }

internal fun participantVoidKey(serverSessionId: String): String = "gaming-session-void:$serverSessionId"

internal fun sessionVoidAttempt(
    review: SessionVoidReviewUi,
    reason: String,
    retainedTargetShiftId: String?,
    scopeLease: CacheScopeLease,
): SessionVoidAttempt {
    voidActionLeaseError(review.scopeLease, scopeLease)?.let { throw IllegalArgumentException(it) }
    require((review.activeAddons.isEmpty() && retainedTargetShiftId == null) ||
        (review.activeAddons.isNotEmpty() &&
            review.eligibleTargets.any { it.shiftId == retainedTargetShiftId })) {
        "The retained-bill target does not match this Void review."
    }
    val body = sessionVoidBody(review.session, reason, retainedTargetShiftId)
    val key = participantVoidKey(review.session.id)
    val retainedTarget = retainedTargetShiftId?.let { selectedId ->
        review.eligibleTargets.single { it.shiftId == selectedId }
    }
    return SessionVoidAttempt(
        session = review.session,
        addons = review.activeAddons,
        retainedTargetShiftId = retainedTargetShiftId,
        retainedTarget = retainedTarget,
        body = body,
        idempotencyKey = key,
        requestHash = gamingActionRequestHash(
            "POST",
            "/api/v1/gaming/sessions/${review.session.id}/cancel",
            key,
            ApiClient.json.encodeToString(body).toByteArray(Charsets.UTF_8),
        ),
        scopeLease = scopeLease,
    )
}

internal fun retainExactSessionVoidAttempt(
    owner: AtomicReference<SessionVoidAttempt?>,
    proposed: SessionVoidAttempt,
): SessionVoidAttempt {
    while (true) {
        val current = owner.get()
        if (current != null) {
            check(current.requestHash == proposed.requestHash) {
                "An exact Void attempt is already retained. Retry the same reason and retained-bill shift, or dismiss and reopen the review."
            }
            return current
        }
        if (owner.compareAndSet(null, proposed)) return proposed
    }
}

internal fun linkedGamingVoidAttempt(
    review: LinkedGamingVoidReviewUi,
    reason: String,
    scopeLease: CacheScopeLease,
): LinkedGamingVoidAttempt {
    voidActionLeaseError(review.scopeLease, scopeLease)?.let { throw IllegalArgumentException(it) }
    val body = GamingOrderVoidRequest(
        sessionId = review.session.id,
        reason = reason,
        expectedOrderStatus = "held",
        expectedCheckoutVersion = review.order.checkoutVersion,
        expectedOrderTotalMinor = review.order.totalMinor,
        expectedSessionStatus = "ended",
        expectedBillingRevision = review.session.billingRevision,
        expectedParticipantRevision = review.session.participantRevision,
        expectedAmountMinor = requireNotNull(review.session.amountMinor),
    )
    val encodedBody = ApiClient.json.encodeToString(body).toByteArray(Charsets.UTF_8)
    val bodyIdentity = MessageDigest.getInstance("SHA-256")
        .digest(encodedBody)
        .joinToString("") { byte -> (byte.toInt() and 0xff).toString(16).padStart(2, '0') }
        .take(24)
    val key = "pos-gaming-void:${review.order.id}:${review.session.id}:" +
        "v${review.order.checkoutVersion}:$bodyIdentity"
    return LinkedGamingVoidAttempt(
        review = review,
        body = body,
        idempotencyKey = key,
        requestHash = gamingActionRequestHash(
            "POST",
            "/api/v1/pos/orders/${review.order.id}/gaming-void",
            key,
            encodedBody,
        ),
        scopeLease = scopeLease,
    )
}

internal fun retainExactLinkedGamingVoidAttempt(
    owner: AtomicReference<LinkedGamingVoidAttempt?>,
    proposed: LinkedGamingVoidAttempt,
): LinkedGamingVoidAttempt {
    while (true) {
        val current = owner.get()
        if (current != null) {
            check(current.requestHash == proposed.requestHash) {
                "An exact Owner POS Void attempt is already retained. Retry the same reason, or dismiss and reopen the review."
            }
            return current
        }
        if (owner.compareAndSet(null, proposed)) return proposed
    }
}

/**
 * Execute the exact retained before-POS Void attempt. A canonical completed receipt is
 * checked before the pre-mutation snapshot so a committed write can recover after a lost
 * response or a later retained-order read failure without issuing a second POST.
 */
internal suspend fun executeSessionVoidAttempt(
    review: SessionVoidReviewUi,
    attempt: SessionVoidAttempt,
    currentLease: () -> CacheScopeLease?,
    loadSession: suspend (String) -> GameSession,
    loadAddons: suspend (String) -> List<SessionAddon>,
    loadTargets: suspend (String) -> List<PosTargetShift>,
    cancel: suspend (String, SessionCancelBody, String) -> GameSession,
    nowMillis: () -> Long = System::currentTimeMillis,
): GameSession {
    check(currentLease() == attempt.scopeLease) { "The workspace changed before Void." }
    val current = loadSession(review.session.id)
    check(currentLease() == attempt.scopeLease) { "The workspace changed while checking Void." }
    if (current.matchesCompletedSessionVoid(attempt)) return current
    check(current.matchesVoidReviewSnapshot(review.session)) {
        "The session changed. Refresh the Void review."
    }
    val addons = loadAddons(current.id).filter { it.voidedAt == null }
    check(addons == review.activeAddons) { "Consumed items changed. Refresh the Void review." }
    if (addons.isNotEmpty()) {
        val targets = loadTargets(current.id)
        check(targets == review.eligibleTargets && targets.any { it == attempt.retainedTarget }) {
            "The retained-bill shift changed. Refresh the Void review."
        }
    }
    if (attempt.body.reason.isNullOrBlank() && current.requiresVoidReason(nowMillis())) {
        throw IllegalStateException("This session reached 30 minutes. Enter a reason and review again.")
    }
    check(currentLease() == attempt.scopeLease) { "The workspace changed before Void dispatch." }
    val result = try {
        cancel(current.id, attempt.body, attempt.idempotencyKey)
    } catch (failure: ApiException) {
        if (!failure.isAmbiguous) throw failure
        val canonical = loadSession(current.id)
        if (canonical.matchesCompletedSessionVoid(attempt)) canonical else throw failure
    }
    check(result.matchesCompletedSessionVoid(attempt)) {
        "The server returned an inconsistent Void receipt."
    }
    return result
}

internal suspend fun loadVerifiedSessionVoidResult(
    attempt: SessionVoidAttempt,
    cancelled: GameSession,
    loadOrder: suspend (String) -> Order,
): Pair<GameSession, Order?> {
    val retained = cancelled.retainedAddonOrderId?.let { loadOrder(it) }
    retainedAddonOrderError(attempt, cancelled, retained)?.let { throw IllegalStateException(it) }
    return cancelled to retained
}

/**
 * Execute or replay the exact retained Owner POS Void attempt. An expired claim is accepted
 * only after the canonical session proves that this same actor/body/key already committed;
 * the original request is then replayed solely to retrieve the immutable server receipt.
 */
internal suspend fun executeLinkedGamingVoidAttempt(
    attempt: LinkedGamingVoidAttempt,
    currentLease: () -> CacheScopeLease?,
    loadSession: suspend (String) -> GameSession,
    hasPendingPayment: suspend (String) -> Boolean,
    postVoid: suspend (String, GamingOrderVoidRequest, String, String) -> GamingOrderVoidRead,
    nowElapsedMillis: () -> Long = SystemClock::elapsedRealtime,
): GamingOrderVoidRead {
    check(currentLease() == attempt.scopeLease) { "The workspace changed before Owner Void." }
    val canonical = loadSession(attempt.review.session.id)
    check(currentLease() == attempt.scopeLease) {
        "The workspace changed while checking the Owner Void receipt."
    }
    val durableReplay = canonical.matchesCompletedLinkedGamingVoid(attempt)
    if (!durableReplay) {
        check(canonical.matchesVoidReviewSnapshot(attempt.review.session)) {
            "The Gaming session changed. Refresh the Owner Void review."
        }
        check(attempt.review.confirmationWindow?.hasConfirmationWindow(
            attempt.review.claimToken,
            nowElapsedMillis(),
        ) == true) { "The checkout reservation expired. Open the Owner review again." }
        check(!hasPendingPayment(attempt.review.order.id)) {
            "A payment attempt now exists for this bill. Reconcile it in POS."
        }
    }
    check(currentLease() == attempt.scopeLease) { "The workspace changed before Owner Void dispatch." }
    val response = postVoid(
        attempt.review.order.id,
        attempt.body,
        attempt.idempotencyKey,
        attempt.review.claimToken,
    )
    gamingOrderVoidResponseError(response, attempt)?.let { throw IllegalStateException(it) }
    return response
}

internal suspend fun loadVerifiedLinkedGamingVoidResult(
    attempt: LinkedGamingVoidAttempt,
    response: GamingOrderVoidRead,
    loadSession: suspend (String) -> GameSession,
    loadOrder: suspend (String) -> Order,
): Pair<GameSession, Order?> {
    val session = loadSession(response.sessionId)
    linkedGamingVoidCanonicalError(session, response, attempt)?.let {
        throw IllegalStateException(it)
    }
    val retained = response.retainedOrderId?.let { orderId -> loadOrder(orderId) }
    linkedRetainedOrderError(response, attempt, retained)?.let { throw IllegalStateException(it) }
    return session to retained
}

internal suspend fun validateAcquiredGamingVoidClaim(
    order: Order,
    claim: CheckoutClaimResult,
    scopeLease: CacheScopeLease,
    requestStartedElapsedMillis: Long,
    nowElapsedMillis: Long,
    currentLease: () -> CacheScopeLease?,
    release: suspend (String, String) -> Unit,
): CheckoutClaimWindow {
    try {
        val window = CheckoutClaimWindow.from(claim, requestStartedElapsedMillis)
        linkedGamingVoidClaimError(order, claim, scopeLease, window, nowElapsedMillis)?.let {
            throw IllegalStateException(it)
        }
        return requireNotNull(window)
    } catch (failure: Throwable) {
        if (currentLease() == scopeLease) {
            withContext(NonCancellable) {
                runCatching { release(order.id, claim.claimToken) }
            }
        }
        throw failure
    }
}


/**
 * The legacy repair is best-effort startup hygiene; it must never prevent the
 * authoritative gaming pull from running. Cancellation is different: it means
 * the ViewModel is being disposed and must retain structured-concurrency
 * semantics instead of continuing work for a dead screen/session.
 */
internal suspend fun recoverGamingThenRefresh(
    recover: suspend () -> Unit,
    refresh: suspend () -> Unit,
    onRecoveryFailure: (Exception) -> Unit = {},
) {
    try {
        recover()
    } catch (cancelled: CancellationException) {
        throw cancelled
    } catch (failure: Exception) {
        onRecoveryFailure(failure)
    }
    refresh()
}

/**
 * Room-backed, offline-first — same shape as PosViewModel/ShiftViewModel.
 * Stations and sessions both read from Room, never the network directly.
 *
 * Sessions are the one resource so far that's simultaneously a shared,
 * cross-terminal read (any tablet can start a session at any station, so
 * this device needs to see what every other terminal is doing) and a local
 * write outbox (this device can safely queue the intent while offline). The two
 * live in separate tables — [GamingSessionCacheEntity] wholesale-replaced
 * from the server like the menu, [LocalGamingSessionEntity] for this
 * device's in-flight actions — and are merged at read time below, never
 * written into each other.
 */
class GamingViewModel : ViewModel() {

    private val appCtx = DCompanyApp.instance
    private val originalOperation = appCtx.handoverOperations.captureOriginal(appCtx.shiftCache.profile.value, appCtx.cacheIsolation.currentLease())
    private val operations = cloud.dcompany.erp.core.handover.CallerOperations(appCtx.handoverOperations, originalOperation)
    private val db = appCtx.db
    private val gamingApi = ApiClient.create<GamingApi>()
    private val manualAdmission = ManualBackendRequestAdmission(
        online = { appCtx.connectivity.online.value },
    )
    private val customersApi = ApiClient.create<CustomersApi>()
    /** Validated, persisted purpose is part of the same terminal authority as X-Terminal-Id. */
    val activeTerminal: StateFlow<ValidatedTerminalDisplay?> =
        appCtx.terminalStore.activeValidatedTerminal
    private val confirmedTerminalId = activeTerminal
        .map { it?.terminalId }
        .distinctUntilChanged()
    private val resolvedShift = db.shiftDao().observeResolvedOpenShift(confirmedTerminalId)

    private val busyStationId = MutableStateFlow<String?>(null)
    private val error = MutableStateFlow<String?>(null)
    private val notice = MutableStateFlow<String?>(null)
    private val refreshing = MutableStateFlow(true)
    private val refreshError = MutableStateFlow<String?>(null)
    private var customerSearchJob: Job? = null
    private var customerSearchGeneration = 0L
    private val customerLookupMutex = Mutex()
    private val _posTargetSelection = MutableStateFlow<PosTargetSelectionUi?>(null)
    val posTargetSelection: StateFlow<PosTargetSelectionUi?> = _posTargetSelection
    private val _sessionVoidReview = MutableStateFlow<SessionVoidReviewUi?>(null)
    val sessionVoidReview: StateFlow<SessionVoidReviewUi?> = _sessionVoidReview
    private val sessionVoidAttemptOwner = AtomicReference<SessionVoidAttempt?>(null)
    private val _linkedGamingVoidReview = MutableStateFlow<LinkedGamingVoidReviewUi?>(null)
    val linkedGamingVoidReview: StateFlow<LinkedGamingVoidReviewUi?> = _linkedGamingVoidReview
    private val linkedGamingVoidAttemptOwner = AtomicReference<LinkedGamingVoidAttempt?>(null)
    @Volatile private var access = GamingAccess()

    private data class ScreenState(
        val busyStationId: String?,
        val actionError: String?,
        val notice: String?,
        val refreshing: Boolean,
        val refreshError: String?,
    )

    private data class ReferenceState(
        val stations: List<GamingStationEntity>,
        val packages: List<GamingPackageCacheEntity>,
        val categories: List<MenuCategoryEntity>,
        val items: List<MenuItemEntity>,
        val variants: List<MenuVariantEntity>,
        val modifierGroups: List<MenuModifierGroupEntity>,
        val modifiers: List<MenuModifierEntity>,
        val customers: List<GamingCustomerOption>,
    )

    private data class AddonState(
        val packageExtensions: List<LocalGamingPackageExtensionEntity>,
        val cache: List<GamingSessionAddonCacheEntity>,
        val actions: List<LocalGamingSessionAddonActionEntity>,
        val participants: List<GamingSessionParticipantCacheEntity>,
        val sessionActions: List<LocalGamingSessionActionEntity>,
    )

    private data class AddonCatalogState(
        val categories: List<MenuCategoryEntity>,
        val items: List<MenuItemEntity>,
        val variants: List<MenuVariantEntity>,
        val modifierGroups: List<MenuModifierGroupEntity>,
        val modifiers: List<MenuModifierEntity>,
    )

    private val referenceState = combine(
        combine(db.gamingDao().observeStations(), db.gamingDao().observePackages(), ::Pair),
        combine(
            db.menuDao().observeCategories(),
            db.menuDao().observeItems(),
            db.menuDao().observeVariants(),
            db.menuDao().observeModifierGroups(),
            db.menuDao().observeModifiers(),
        ) { categories, items, variants, groups, modifiers ->
            AddonCatalogState(categories, items, variants, groups, modifiers)
        },
        combine(db.customerDao().observeCache(), db.customerDao().observeLocal(), ::Pair),
    ) { gaming, menu, customerRows ->
        ReferenceState(
            stations = gaming.first,
            packages = gaming.second,
            categories = menu.categories,
            items = menu.items,
            variants = menu.variants,
            modifierGroups = menu.modifierGroups,
            modifiers = menu.modifiers,
            customers = projectGamingCustomers(customerRows.first, customerRows.second),
        )
    }

    val state: StateFlow<GamingUiState> = combine(
        referenceState,
        db.gamingDao().observeSessionCache(),
        combine(
            db.gamingDao().observeActiveLocalSessions(),
            db.gamingDao().observeCleanupRetirementsAwaitingAcknowledgement(),
            ::Pair,
        ),
        (combine(
            combine(
                combine(busyStationId, error, notice) { busy, actionError, actionNotice ->
                    Triple(busy, actionError, actionNotice)
                },
                refreshing,
                refreshError,
                appCtx.sync.resourceRefreshErrors,
            ) { action, isRefreshing, localRefreshError, resourceErrors ->
                ScreenState(
                    busyStationId = action.first,
                    actionError = action.second,
                    notice = action.third,
                    refreshing = isRefreshing,
                    // A realtime refresh can fail after the initial/manual
                    // pull. Observe SyncEngine's resource-scoped feedback so
                    // a populated board never becomes silently stale.
                    refreshError = localRefreshError ?: resourceErrors["gaming"],
                )
            },
            resolvedShift,
            combine(
                db.gamingDao().observeUnresolvedPackageExtensions(),
                db.gamingDao().observeSessionAddonCache(),
                db.gamingDao().observeUnresolvedSessionAddonActions(),
                db.gamingDao().observeParticipantCache(),
                db.gamingDao().observeSessionActionsForBoard(),
            ) { packageExtensions, addonCache, addonActions, participants, sessionActions ->
                AddonState(packageExtensions, addonCache, addonActions, participants, sessionActions)
            },
        ) { actionState, currentShift, addons ->
            Triple(actionState, currentShift, addons)
        }),
        combine(db.syncMetaDao().observe("gaming"), appCtx.connectivity.online, activeTerminal, ::Triple),
    ) { references, cache, localState, ui, syncState ->
        val (local, cleanupAcknowledgementsPending) = localState
        val (actionState, currentShift, addons) = ui
        val (meta, online, terminal) = syncState
        val categoriesById = references.categories.associateBy { it.id }
        // Overlay an in-flight local stop/send on the older server cache row;
        // otherwise a successfully stopped session still renders "active"
        // and its ENDED_UNBILLED handoff disappears until another pull.
        val localByServerId = local.mapNotNull { row -> row.serverId?.let { it to row } }.toMap()
        val cacheSessions = cache.map { cached ->
            localByServerId[cached.id]?.toGameSession()?.let { overlay ->
                // The local command row intentionally predates the Code22 tier
                // column. Once the server receipt is in cache, retain that
                // immutable tier even while local stop/send state overlays the
                // rest of the row. This keeps extensions safe if the base
                // package is later retired from the mutable catalogue.
                overlay.copy(
                    packagePricingTierSnapshot = overlay.packagePricingTierSnapshot
                        ?: cached.packagePricingTierSnapshot,
                    pausedAt = cached.pausedAtMillis?.let { Instant.ofEpochMilli(it).toString() },
                    pausedDurationMs = cached.pausedDurationMs,
                    pauseVersion = cached.pauseVersion,
                    pauseAvailable = cached.pauseAvailable,
                    lastPauseTransitionAt = cached.lastPauseTransitionAtMillis
                        ?.let { Instant.ofEpochMilli(it).toString() },
                    participantRevision = cached.participantRevision,
                    billingRevision = cached.billingRevision,
                    effectivePackageId = cached.effectivePackageId,
                    effectivePackagePriceMinor = cached.effectivePackagePriceMinor,
                    effectivePackageDurationMinutes = cached.effectivePackageDurationMinutes,
                    effectivePackageVariant = cached.effectivePackageVariant,
                    effectivePackageStationType = cached.effectivePackageStationType,
                    effectivePackagePricingTier = cached.effectivePackagePricingTier,
                    retainedAddonOrderId = cached.retainedAddonOrderId,
                )
            } ?: cached.toGameSession()
        }
        val cachedServerIds = cache.map { it.id }.toSet()
        // A local row already visible via the cache (its action synced and a
        // pull landed) would otherwise show twice — only this device's still
        // -pending or not-yet-pulled sessions belong here on top of it.
        val localOnly = local
            .filter { it.serverId == null || it.serverId !in cachedServerIds }
            .map { it.toGameSession() }
        GamingUiState(
            catalogueLoaded = true,
            stations = references.stations.map { it.toStation() },
            packages = references.packages.map { it.toGamingPackage() },
            sessions = (cacheSessions + localOnly).map { session ->
                projectPendingGamingSessionActions(session, addons.sessionActions)
            },
            customers = references.customers,
            busyStationId = actionState.busyStationId,
            error = actionState.actionError,
            notice = actionState.notice,
            everSynced = meta != null,
            refreshing = actionState.refreshing,
            refreshError = actionState.refreshError,
            // Starting/operating a session is shared terminal work; opener
            // ownership gates only POS collection and shift close.
            activeShiftId = currentShift?.shiftId,
            activeShiftServerConfirmed = currentShift?.let { shift ->
                shift.server != null || shift.local?.serverShiftId != null
            } == true,
            activeShiftAllowsQueuedStart = allowsQueuedGamingStart(currentShift, terminal),
            online = online,
            packageExtensionActions = addons.packageExtensions.map {
                PackageExtensionActionUi(
                    actionId = it.actionId,
                    serverSessionId = it.serverSessionId,
                    shiftId = it.shiftId,
                    state = it.state,
                    lastError = it.lastError,
                )
            },
            addonCatalog = references.items.filter { item ->
                val category = categoriesById[item.categoryId]
                WorkspaceFeatureProfiles.Active.operationalCatalogPolicy.allows(
                    categoryName = category?.name,
                    itemType = item.type,
                    isAvailable = item.isAvailable,
                    isGamingCentreCatalog = category?.isGamingCentreCatalog,
                )
            },
            addonVariants = references.variants.filter { it.isActive },
            addonModifierGroups = references.modifierGroups.filter { it.isActive },
            addonModifiers = references.modifiers.filter { it.isActive },
            sessionAddons = mergeGamingSessionAddons(addons.cache, addons.actions),
            sessionAddonActions = addons.actions.map {
                SessionAddonActionUi(
                    actionId = it.actionId,
                    actionType = it.actionType,
                    serverSessionId = it.serverSessionId,
                    localSessionId = it.localSessionId,
                    clientLineId = it.clientLineId,
                    state = it.state,
                    lastError = it.lastError,
                )
            },
            participantCache = addons.participants,
            sessionActions = addons.sessionActions,
            cleanupAcknowledgementsPending = cleanupAcknowledgementsPending
                .filter { row ->
                    terminal != null && row.cleanupBranchId == terminal.branchId &&
                        row.cleanupTerminalId == terminal.terminalId
                }
                .map { row ->
                    GamingCleanupAcknowledgementUi(
                        stationId = row.stationId,
                        detail = gamingCleanupWorkflowMessageOrNull(row.lastError)
                            ?: GamingCleanupWorkflowStatus.ACKNOWLEDGEMENT_PENDING.persistedMessage,
                    )
                },
        )
    }
        // Room rows, local overlays and add-on catalogue policy are UI
        // projections. Keep their list mapping/indexing away from Main while
        // preserving the source flow's emission order before StateFlow sharing.
        .flowOn(Dispatchers.Default)
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), GamingUiState())

    init {
        val recoveryLease = appCtx.cacheIsolation.currentLease()
        operations.launch(viewModelScope, onRejected = { refreshing.value = false; refreshError.value = "Resolve the original till handover before refreshing Gaming." }) {
            recoverGamingThenRefresh(
                recover = {
                    // MIGRATION_16_17 handles normal upgrades. This idempotent
                    // call also repairs an imported backup that was already
                    // stamped with a newer Room version before the user can
                    // choose a recovery action.
                    if (recoveryLease != null) {
                        appCtx.cacheIsolation.commitIfCurrent(recoveryLease) {
                            db.gamingDao().recoverLegacyRejectedSessions()
                            db.gamingDao().quarantineUnverifiableLegacyPackageStarts()
                        }
                    }
                },
                refresh = ::refreshGaming,
                onRecoveryFailure = { failure ->
                    Log.w(
                        "GamingViewModel",
                        "Legacy gaming-session recovery failed; continuing with refresh",
                        failure,
                    )
                }
            )
        }
        // DCompanyApp is the single reactive alarm owner. It observes the
        // minimal Room session/station flows even when this feature has never
        // been opened. Collecting the full screen state here would keep every
        // Gaming projection active after navigation and duplicate that work.
    }

    fun load() {
        if (refreshing.value) return
        refreshing.value = true
        refreshError.value = null
        operations.launch(viewModelScope, onRejected = { refreshing.value = false; refreshError.value = "Resolve the original till handover before refreshing Gaming." }) { refreshGaming() }
    }

    fun refreshCustomersForStart() {
        operations.launch(viewModelScope, onRejected = { error.value = "Resolve the original till handover before continuing Gaming. Saved work is retained." }) {
            // Best effort: the scoped Room cache remains usable offline and the
            // dialog states the backend's current 500-row pull bound.
            customerLookupMutex.withLock { appCtx.sync.refresh("customers") }
        }
    }

    fun searchCustomersForStart(rawQuery: String) {
        customerSearchJob?.cancel()
        val generation = ++customerSearchGeneration
        val query = onlineGamingCustomerQuery(rawQuery, state.value.online) ?: return
        val workspaceMessage = gamingWorkspaceUnavailableMessage(
            action = "saved customers could be searched",
            preservedState = "No customer was selected or changed.",
        )
        val lease = scopeLeaseOrError(workspaceMessage) ?: return
        customerSearchJob = operations.launch(viewModelScope, onRejected = { error.value = "Resolve the original till handover before continuing Gaming. Saved work is retained." }) {
            delay(250)
            try {
                customerLookupMutex.withLock {
                    cloud.dcompany.erp.core.db.CustomerProjectionRefreshGate.mutex.withLock {
                    if (!isCurrentGamingCustomerSearch(generation, customerSearchGeneration)) return@withLock
                    if (!appCtx.cacheIsolation.commitIfCurrentOrNotifyStale(
                            lease = lease,
                            onStale = { error.value = workspaceMessage },
                            write = {},
                        )
                    ) return@withLock
                    val snapshot = customersApi.list(q = query, limit = 50)
                        .requireCustomerDirectorySnapshot(lease.scope.companyId)
                    if (!isCurrentGamingCustomerSearch(generation, customerSearchGeneration)) return@withLock
                    appCtx.cacheIsolation.commitIfCurrentOrNotifyStale(
                        lease = lease,
                        onStale = { error.value = workspaceMessage },
                    ) {
                        if (!isCurrentGamingCustomerSearch(generation, customerSearchGeneration)) {
                            return@commitIfCurrentOrNotifyStale
                        }
                        // A query subset augments the scoped offline cache. It must
                        // never wholesale-replace the first-page cache.
                        db.withTransaction {
                            db.customerDao().upsertCache(
                                snapshot.customers.map { it.toGamingCacheEntity() },
                            )
                            db.customerDao().upsertDirectoryState(
                                CustomerDirectoryStateEntity(
                                    snapshot.companyId,
                                    snapshot.deletionRevision,
                                ),
                            )
                        }
                    }
                    }
                }
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (failure: Exception) {
                Log.w("GamingViewModel", "Saved-customer search failed; retaining local cache", failure)
            }
        }
    }

    private suspend fun refreshGaming() {
        try {
            // Keep setup inside the protected region: requestSync can touch
            // storage/work scheduling, so a setup failure must still release
            // the screen's refresh state in finally.
            appCtx.sync.requestSync()
            refreshError.value = when (appCtx.sync.refresh("gaming")) {
                is ResourceRefreshResult.Refreshed,
                is ResourceRefreshResult.Failed,
                -> null // SyncEngine publishes/clears the shared resource error.
                is ResourceRefreshResult.Skipped ->
                    "Gaming stations are unavailable for this account. Ask a manager to check Gaming access."
            }
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (failure: Exception) {
            refreshError.value = recoveryGuidance(
                risk = RecoveryRisk.READ,
                failure = failure,
                subject = "gaming stations",
                localStatePreserved = state.value.stations.isNotEmpty(),
            ).message
        } finally {
            refreshing.value = false
        }
    }

    fun updateAccess(next: GamingAccess) {
        access = next
    }

    private fun requireWrite(): Boolean = authorizeAction(access.canManageSessions) {
        error.value = if (access.writeBlockedByMissingShiftRead) {
            GAMING_SHIFT_ACCESS_REQUIRED_MESSAGE
        } else {
            VIEW_ONLY_MESSAGE
        }
    }

    private fun requireIdle(): Boolean {
        if (busyStationId.value == null) return true
        error.value = "Another gaming action is still being saved. Wait for it to finish, then try again."
        return false
    }

    private fun scopeLeaseOrError(message: String): CacheScopeLease? {
        val lease = appCtx.cacheIsolation.currentLease()
        if (lease == null) error.value = message
        return lease
    }

    private fun requireNoPackageExtension(session: GameSession, action: String): Boolean {
        val extension = state.value.packageExtensionFor(session.id) ?: return true
        error.value = when (extension.state) {
            GamingPackageExtensionState.PENDING ->
                "A paid extension is saved and waiting for the server. Wait for confirmation before $action."
            GamingPackageExtensionState.AMBIGUOUS ->
                "A paid extension may already be charged. Keep this session unchanged while the app safely confirms the original request."
            GamingPackageExtensionState.REJECTED ->
                extension.lastError?.takeIf(String::isNotBlank)?.let {
                    "The saved paid extension was refused: $it Review and resolve that rejected attempt before $action."
                } ?: "The saved paid extension was refused. Review and resolve it before $action."
            else -> "This session has an unresolved paid extension. Wait for confirmation before $action."
        }
        return false
    }

    private fun requireNoSessionAddonActions(session: GameSession, action: String): Boolean {
        val unresolved = state.value.unresolvedAddonsFor(session)
        if (unresolved.isEmpty()) return true
        val rejected = unresolved.firstOrNull { it.state == GamingSessionAddonActionState.REJECTED }
        error.value = when {
            rejected != null ->
                "A saved Gaming item action was refused: ${rejected.lastError ?: "review it in this session."} " +
                    "Resolve the retained item before $action."
            unresolved.any { it.state == GamingSessionAddonActionState.AMBIGUOUS } ->
                "A Gaming item may already be saved or voided on the server. Wait for exact replay before $action."
            else ->
                "${unresolved.size} Gaming item action(s) are waiting for server confirmation. " +
                    "Keep the bill here until Sync finishes before $action."
        }
        return false
    }

    private fun requireNoSequencedSessionActions(session: GameSession, action: String): Boolean {
        val queued = state.value.unresolvedSequencedActionsFor(session)
        if (queued.isEmpty()) return true
        error.value = sequencedGamingActionBlockMessage(queued.size, action)
        return false
    }

    private fun requireNoRejectedSequencedAction(session: GameSession, action: String): Boolean {
        val rejected = state.value.unresolvedSequencedActionsFor(session)
            .firstOrNull { it.state == GamingSessionActionState.REJECTED } ?: return true
        error.value = rejected.lastError?.let { "$it Resolve the refused saved action before $action." }
            ?: "A saved session action was refused. Resolve it before $action."
        return false
    }

    private fun requireCurrentShiftSession(session: GameSession, action: String): Boolean {
        val message = when (session.authority(state.value.activeShiftId)) {
            GamingSessionAuthority.CURRENT_SHIFT -> return true
            GamingSessionAuthority.NO_OPEN_SHIFT ->
                "Open a shift before $action."
            GamingSessionAuthority.OTHER_SHIFT ->
                "This session belongs to another POS shift or terminal. Use the terminal that started it, " +
                    "or ask a protected owner to reconcile it after the session ends."
            GamingSessionAuthority.UNKNOWN ->
                "The session shift could not be verified. Refresh Gaming before $action."
        }
        error.value = message
        return false
    }

    fun start(
        station: Station,
        customerId: String?,
        name: String?,
        phone: String?,
        timerMinutes: Int?,
        packageId: String? = null,
        extraControllers: Int = 0,
        onCaptured: (String) -> Unit = {},
    ) {
        if (!requireWrite()) return
        if (!requireIdle()) return
        if (!station.isActive) {
            error.value = "${station.name} is disabled and cannot start a session. Ask a manager to enable it."
            return
        }
        if (state.value.activeFor(station.id) != null) {
            error.value = "This station already has a session to finish, send to POS, or cancel first."
            return
        }
        gamingStartTerminalBlockMessage(activeTerminal.value?.purpose)?.let { message ->
            error.value = message
            return
        }
        val currentState = state.value
        gamingStartShiftBlockMessage(
            activeShiftId = currentState.activeShiftId,
            activeShiftServerConfirmed = currentState.activeShiftServerConfirmed,
            queuedStartAllowed = currentState.activeShiftAllowsQueuedStart,
        )?.let { message ->
            error.value = message
            return
        }
        val shift = requireNotNull(currentState.activeShiftId)
        val selectedPackage = packageId?.let { id -> state.value.packages.firstOrNull { it.id == id } }
        if (requiresCanonicalGamingTariff(station.type) && selectedPackage == null) {
            error.value =
                "The exact fixed-price tariff has not synced for ${station.name}. Reconnect and refresh Gaming; no session was started."
            return
        }
        val packageStartError = newGamingPackageStartError(
            station = station,
            packageId = packageId,
            selectedPackage = selectedPackage,
        )
        if (packageStartError != null) {
            error.value = packageStartError
            return
        }
        val maximumExtraControllers = selectedPackage?.let {
            (it.maxPlayers - it.includedPlayers).coerceAtLeast(0)
        } ?: 0
        val controllerSelectionValid = extraControllers == 0 || (
            selectedPackage != null && station.type == "ps5" &&
                selectedPackage.variant == "dual" &&
                extraControllers in 1..maximumExtraControllers
            )
        if (!controllerSelectionValid) {
            error.value = if (selectedPackage == null) {
                "Choose a fixed-price PS5 package before selecting multiplayer controllers."
            } else {
                "This player count is not available for ${selectedPackage.name}. Choose Single, Two players, or a supported multiplayer count."
            }
            return
        }
        val capturedAtMillis = System.currentTimeMillis()
        val capturedTimerMinutes = selectedPackage?.durationMinutes ?: timerMinutes
        if (capturedTimerMinutes != null && capturedTimerMinutes !in 1..1_440) {
            error.value = "Booked gaming time must be between 1 minute and 24 hours."
            return
        }
        val capturedTimerEndsAtMillis = calculateCapturedTimerEndsAtMillis(
            startedAtMillis = capturedAtMillis,
            timerMinutes = capturedTimerMinutes,
        )
        if (capturedTimerMinutes != null && capturedTimerEndsAtMillis == null) {
            error.value = "This session timer is outside the supported range. Refresh Gaming and choose again."
            return
        }
        val capturedPackageTotalMinor = selectedPackage?.let { option ->
            runCatching {
                Math.addExact(
                    option.priceMinor,
                    extraControllerSurchargeMinor(extraControllers, option.durationMinutes),
                )
            }.getOrNull()
        }
        if (selectedPackage != null && capturedPackageTotalMinor == null) {
            error.value = "This package total is outside the supported range. Refresh Gaming and choose again."
            return
        }
        val scopeLease = appCtx.cacheIsolation.currentLease()
        if (scopeLease == null) {
            error.value = gamingStartWorkspaceUnavailableMessage(station.name)
            return
        }
        busyStationId.value = station.id
        error.value = null
        notice.value = null
        operations.launch(viewModelScope, onRejected = { if (busyStationId.value == station.id) busyStationId.value = null; error.value = "Resolve the original till handover before continuing Gaming. Saved work is retained." }) {
            try {
                val localSessionId = UUID.randomUUID().toString()
                var inserted = false
                var shiftCaptureError: String? = null
                val scopeStillCurrent = appCtx.cacheIsolation.commitIfCurrentOrNotifyStale(
                    lease = scopeLease,
                    onStale = { error.value = gamingStartWorkspaceUnavailableMessage(station.name) },
                ) {
                    db.withTransaction {
                        val directoryState = if (customerId == null && !phone.isNullOrBlank()) {
                            db.customerDao().directoryState(scopeLease.scope.companyId)
                        } else {
                            null
                        }
                        if (currentState.activeShiftAllowsQueuedStart) {
                            val pendingShift = db.shiftDao().byLocalId(shift)
                            if (pendingShift == null || pendingShift.state !in setOf(
                                    ShiftState.OPEN_PENDING, ShiftState.OPEN_SYNCED,
                                )
                            ) {
                                shiftCaptureError = "The saved shift changed before this session started. " +
                                    "Review Shift and try again; no play was saved."
                                return@withTransaction
                            }
                        }
                        if (customerId != null &&
                            db.customerDao().getCache(customerId) == null &&
                            db.customerDao().pendingLocalForServerId(customerId) == null
                        ) {
                            shiftCaptureError = "That saved customer is no longer available in this workspace. Search again; no play was saved."
                            return@withTransaction
                        }
                        inserted = db.gamingDao().insertStartIfStationAvailable(
                            LocalGamingSessionEntity(
                                localId = localSessionId,
                                stationId = station.id,
                                shiftId = shift,
                                customerId = customerId,
                                customerName = name?.trim()?.takeIf { it.isNotEmpty() },
                                customerPhone = phone?.trim()?.takeIf { it.isNotEmpty() },
                                customerDirectoryRevision = directoryState?.deletionRevision,
                                customerDirectoryCompanyId = directoryState?.companyId,
                                timerMinutes = capturedTimerMinutes,
                                ratePerHourMinor = station.ratePerHourMinor,
                                packageId = selectedPackage?.id,
                                packagePriceMinor = selectedPackage?.priceMinor,
                                packageDurationMinutes = selectedPackage?.durationMinutes,
                                packageVariant = selectedPackage?.variant,
                                billingMode = if (selectedPackage == null) "hourly" else "package",
                                packageStationTypeSnapshot = selectedPackage?.let { station.type },
                                packagePricingTierSnapshot = selectedPackage?.pricingTier,
                                extraControllers = extraControllers,
                                // Preserve the captured tap through the exact
                                // local-shift dependency; never rebase play time.
                                startedAtMillis = capturedAtMillis,
                                state = GamingSessionState.START_PENDING,
                                status = "starting",
                                timerEndsAtMillis = capturedTimerEndsAtMillis,
                                amountMinor = capturedPackageTotalMinor,
                            ),
                        )
                    }
                }
                if (!scopeStillCurrent) return@launch
                shiftCaptureError?.let { error.value = it; return@launch }
                if (!inserted) {
                    error.value =
                        "This station already has a saved session action. Finish or clear it before starting again."
                    return@launch
                }
                // The immutable local session now owns the submitted customer/retry facts.
                // No callback is issued for a rejected, duplicate or stale-scope capture.
                if (appCtx.cacheIsolation.currentLease() == scopeLease) onCaptured(localSessionId)
                appCtx.sync.requestSync()
            } catch (_: Exception) {
                error.value = "The session was not saved on this tablet. Check storage and try again."
            } finally {
                busyStationId.value = null
            }
        }
    }

    fun stop(session: GameSession) {
        if (!requireWrite()) {
            return
        }
        if (!session.canRequestStop()) {
            return
        }
        if (!requireIdle()) {
            return
        }
        if (!requireNoRejectedSequencedAction(session, "stopping this session")) return
        val currentState = state.value
        val resolvedStopShiftId = session.resolvedStopShiftId(
            activeShiftId = currentState.activeShiftId,
            activeShiftServerConfirmed = currentState.activeShiftServerConfirmed,
            online = currentState.online,
        )
        if (resolvedStopShiftId == null) {
            if (
                session.authority(currentState.activeShiftId) == GamingSessionAuthority.UNKNOWN &&
                currentState.activeShiftServerConfirmed &&
                !currentState.online
            ) {
                error.value =
                    "The session shift could not be verified while offline. Reconnect and refresh Gaming before stopping it."
                return
            }
            requireCurrentShiftSession(session, "stopping it")
            return
        }
        val scopeLease = appCtx.cacheIsolation.currentLease()
        if (scopeLease == null) {
            error.value = GAMING_STOP_WORKSPACE_UNAVAILABLE_MESSAGE
            return
        }
        // Capture exactly once at the employee's tap. If the network returns
        // ten minutes later, billing still ends at this timestamp.
        val stoppedAtMillis = System.currentTimeMillis()
        busyStationId.value = session.stationId
        error.value = null
        notice.value = null
        operations.launch(viewModelScope, onRejected = { if (busyStationId.value == session.stationId) busyStationId.value = null; error.value = "Resolve the original till handover before continuing Gaming. Saved work is retained." }) {
            try {
                var changed = true
                if (!appCtx.cacheIsolation.commitIfCurrentOrNotifyStale(
                        lease = scopeLease,
                        onStale = { error.value = GAMING_STOP_WORKSPACE_UNAVAILABLE_MESSAGE },
                    ) {
                        val dao = db.gamingDao()
                        val existing = dao.localSessionByEitherId(session.id)
                        if (existing != null) {
                            // Already an outbox row for this session (this device started
                            // it, possibly still unsynced) — just flag the stop.
                            db.withTransaction {
                                val projectedLocal = projectPendingGamingSessionActions(
                                    if (session.id == existing.localId) session
                                    else session.copy(id = existing.localId),
                                    dao.sessionActionsForKey(existing.localId),
                                )
                                val projected = existing.serverId?.takeIf { it != existing.localId }
                                    ?.let { serverId ->
                                        projectPendingGamingSessionActions(
                                            projectedLocal.copy(id = serverId),
                                            dao.sessionActionsForKey(serverId),
                                        )
                                    } ?: projectedLocal
                                changed = dao.requestSessionStop(
                                    existing.localId,
                                    stoppedAtMillis,
                                    resolvedStopShiftId,
                                    correctFutureClockRejection =
                                        isCorrectableGamingStopClockRejection(
                                            session.localState,
                                            session.lastError,
                                        ),
                                ) != 0
                                val stopActionId = "gaming-session-stop:${existing.localId}"
                                val prior = dao.sessionAction(stopActionId)
                                if (changed && prior == null) {
                                    dao.captureSessionAction(
                                        LocalGamingSessionActionEntity(
                                            actionId = stopActionId,
                                            sessionKey = existing.localId,
                                            actionType = GamingSessionActionType.STOP,
                                            ownerCompanyId = scopeLease.scope.companyId,
                                            ownerUserId = scopeLease.scope.userId,
                                            branchId = requireNotNull(scopeLease.scope.branchId),
                                            terminalId = requireNotNull(scopeLease.scope.terminalId),
                                            serverSessionId = existing.serverId,
                                            localSessionId = existing.localId,
                                            shiftId = resolvedStopShiftId,
                                            occurredAtMillis = stoppedAtMillis,
                                            expectedParticipantRevision = projected.participantRevision,
                                            expectedBillingRevision = projected.billingRevision,
                                        ),
                                    )
                                } else if (changed && prior?.state == GamingSessionActionState.REJECTED) {
                                    if (isCorrectableGamingStopClockRejection(session.localState, session.lastError)) {
                                        dao.recaptureRejectedStopAction(
                                            stopActionId,
                                            stoppedAtMillis,
                                            projected.participantRevision,
                                            projected.billingRevision,
                                        )
                                    } else {
                                        dao.retryRejectedSessionAction(stopActionId)
                                    }
                                }
                            }
                        } else {
                            // A session this device only ever saw via the cache (started
                            // on another terminal). serverId is already known, so
                            // pushGamingSessionOne skips straight to the stop leg.
                            val localId = UUID.randomUUID().toString()
                            db.withTransaction {
                                val latest = dao.sessionCacheById(session.id)?.toGameSession() ?: session
                                val projected = projectPendingGamingSessionActions(
                                    latest,
                                    dao.sessionActionsForKey(session.id),
                                )
                                dao.insertLocalSession(
                                    LocalGamingSessionEntity(
                                    localId = localId,
                                    serverId = session.id,
                                    stationId = session.stationId,
                                    startedAtMillis = runCatching { Instant.parse(session.startAt).toEpochMilli() }
                                        .getOrDefault(System.currentTimeMillis()),
                                    state = GamingSessionState.STOP_PENDING,
                                    status = "stopping",
                                    endAtMillis = stoppedAtMillis,
                                    timerMinutes = session.timerMinutes,
                                    timerEndsAtMillis = session.timerEndsAt?.let { value ->
                                        runCatching { Instant.parse(value).toEpochMilli() }.getOrNull()
                                    },
                                    billableMinutes = session.billableMinutes,
                                    amountMinor = session.amountMinor,
                                    // Legacy APIs may omit the response field.
                                    // The compatibility gate above allows this
                                    // fallback only for a server-known session
                                    // and server-confirmed current shift.
                                    shiftId = resolvedStopShiftId,
                                    customerName = session.customerName,
                                    customerPhone = session.customerPhone,
                                    ratePerHourMinor = session.ratePerHourMinor,
                                    packageId = session.packageId,
                                    packagePriceMinor = session.packagePriceMinorSnapshot,
                                    packageDurationMinutes = session.packageDurationMinutesSnapshot,
                                    packageVariant = session.packageVariantSnapshot,
                                    billingMode = session.billingMode,
                                    packageStationTypeSnapshot = session.packageStationTypeSnapshot,
                                    packagePricingTierSnapshot = session.packagePricingTierSnapshot,
                                    extraControllers = session.extraControllers,
                                    orderId = session.orderId,
                                    ),
                                )
                                dao.captureSessionAction(
                                    LocalGamingSessionActionEntity(
                                        actionId = "gaming-session-stop:$localId",
                                        // Share the server session's FIFO with earlier
                                        // Join/Leave actions captured before this Stop.
                                        sessionKey = session.id,
                                        actionType = GamingSessionActionType.STOP,
                                        ownerCompanyId = scopeLease.scope.companyId,
                                        ownerUserId = scopeLease.scope.userId,
                                        branchId = requireNotNull(scopeLease.scope.branchId),
                                        terminalId = requireNotNull(scopeLease.scope.terminalId),
                                        serverSessionId = session.id,
                                        localSessionId = localId,
                                        shiftId = resolvedStopShiftId,
                                        occurredAtMillis = stoppedAtMillis,
                                        expectedParticipantRevision = projected.participantRevision,
                                        expectedBillingRevision = projected.billingRevision,
                                    ),
                                )
                            }
                        }
                    }
                ) return@launch
                if (!changed) {
                    error.value = "This session already changed state. Refresh Gaming before stopping it again."
                    return@launch
                }
                appCtx.sync.requestSync()
            } catch (_: Exception) {
                error.value = "The stop request was not saved. The session is still running; try again."
            } finally {
                busyStationId.value = null
            }
        }
    }

    fun addSessionAddon(
        session: GameSession,
        item: MenuItemEntity,
        variant: MenuVariantEntity?,
        modifiers: List<CartModifierSelection>,
        note: String?,
        qty: Int = 1,
    ) {
        if (!requireWrite() || !requireIdle()) return
        if (
            session.orderId != null ||
            !(session.status in setOf("active", "paused") ||
                (session.status == "starting" && session.localState == GamingSessionState.START_PENDING))
        ) {
            error.value = "Items can only be added while this Gaming session is running."
            return
        }
        if (!requireCurrentShiftSession(session, "adding an item")) return
        val catalog = state.value
        val currentItem = catalog.addonCatalog.firstOrNull { it.id == item.id }
        if (
            currentItem == null || currentItem != item
        ) {
            error.value = "${item.name} is not available for session add-ons. Refresh the menu."
            return
        }
        if (qty !in 1..100) {
            error.value = "Choose an item quantity between 1 and 100."
            return
        }
        gamingAddonSelectionError(
            item = currentItem,
            selectedVariant = variant,
            selections = modifiers,
            currentVariants = catalog.addonVariants,
            currentGroups = catalog.addonModifierGroups,
            currentModifiers = catalog.addonModifiers,
        )?.let {
            error.value = it
            return
        }
        val unitPriceMinor = runCatching { configuredUnitPriceMinor(currentItem, variant, modifiers) }.getOrNull()
        if (unitPriceMinor == null || unitPriceMinor !in 0L..9_999_999_999L) {
            error.value = "This item price is outside the supported range. Refresh the menu."
            return
        }
        val normalizedNote = note?.trim()?.takeIf(String::isNotEmpty)
        if ((normalizedNote?.length ?: 0) > 500) {
            error.value = "Keep the item note within 500 characters."
            return
        }
        val workspaceMessage = gamingWorkspaceUnavailableMessage(
            action = "this item could be saved",
            preservedState = "No item was added to the Gaming bill.",
        )
        val scopeLease = scopeLeaseOrError(workspaceMessage) ?: return
        val scope = scopeLease.scope
        val branchId = scope.branchId
        if (branchId == null) {
            error.value = "This workspace has no verified branch. Reconnect before adding an item."
            return
        }
        val terminalId = scope.terminalId
        if (terminalId == null) {
            error.value = "This workspace has no verified terminal. Reconnect before adding an item."
            return
        }
        val actionId = UUID.randomUUID().toString()
        val clientLineId = UUID.randomUUID().toString()
        busyStationId.value = session.stationId
        error.value = null
        notice.value = null
        operations.launch(viewModelScope, onRejected = { if (busyStationId.value == session.stationId) busyStationId.value = null; error.value = "Resolve the original till handover before continuing Gaming. Saved work is retained." }) {
            try {
                var captured = false
                if (!appCtx.cacheIsolation.commitIfCurrentOrNotifyStale(
                        lease = scopeLease,
                        onStale = { error.value = workspaceMessage },
                    ) {
                        val dao = db.gamingDao()
                        val local = dao.localSessionByEitherId(session.id)
                        val shiftId = local?.shiftId ?: session.shiftId
                        if (!shiftId.isNullOrBlank()) {
                            captured = dao.captureSessionAddonAction(
                                LocalGamingSessionAddonActionEntity(
                                    actionId = actionId,
                                    actionType = GamingSessionAddonActionType.ADD,
                                    ownerCompanyId = scope.companyId,
                                    ownerUserId = scope.userId,
                                    branchId = branchId,
                                    terminalId = terminalId,
                                    localSessionId = local?.localId,
                                    serverSessionId = local?.serverId ?: session.id.takeIf { local == null },
                                    shiftId = shiftId,
                                    clientLineId = clientLineId,
                                    menuItemId = currentItem.id,
                                    menuItemName = currentItem.name,
                                    menuItemType = currentItem.type.lowercase(),
                                    variantId = variant?.id,
                                    modifierSelectionsJson = encodeModifierSelections(
                                        modifiers.map {
                                            LocalModifierSelectionSnapshot(
                                                modifierId = it.modifier.id,
                                                modifierGroupId = it.modifier.modifierGroupId,
                                                name = it.modifier.name,
                                                priceDeltaMinor = it.modifier.priceDeltaMinor,
                                                qty = it.qty,
                                            )
                                        },
                                    ),
                                    qty = qty,
                                    expectedUnitPriceMinor = unitPriceMinor,
                                    note = normalizedNote,
                                    createdAtMillis = System.currentTimeMillis(),
                                ),
                            )
                        }
                    }
                ) return@launch
                if (!captured) {
                    error.value = "The item was not queued because the session or shift changed. Refresh Gaming and try again."
                    return@launch
                }
                notice.value = "${currentItem.name} ×$qty saved. It will join this session's single POS bill after Sync."
                appCtx.sync.requestSync()
            } catch (failure: Exception) {
                error.value = failure.message?.takeIf { it.contains("already captured", ignoreCase = true) }
                    ?: "The item was not saved on this tablet. No bill line was queued; try again."
            } finally {
                busyStationId.value = null
            }
        }
    }

    fun voidSessionAddon(session: GameSession, addon: GamingSessionAddonUi, reason: String) {
        if (!requireWrite() || !requireIdle()) return
        if (
            session.orderId != null ||
            session.status !in setOf("starting", "active", "paused", "stopping", "ended") ||
            (session.status == "ended" && !session.isUnbilledEnded())
        ) {
            error.value = "This item can only be voided before the Gaming bill is sent to POS."
            return
        }
        if (!requireCurrentShiftSession(session, "voiding this item")) return
        if (addon.voided) {
            error.value = "This item is already voided. Its original line remains visible for audit."
            return
        }
        if (addon.localState == GamingSessionAddonActionState.REJECTED) {
            error.value = "Resolve the rejected saved item action before creating a void."
            return
        }
        val normalizedReason = reason.trim()
        if (normalizedReason.length !in 3..500) {
            error.value = "Enter a void reason between 3 and 500 characters."
            return
        }
        val workspaceMessage = gamingWorkspaceUnavailableMessage(
            action = "this item void could be saved",
            preservedState = "The item remains billable and no void was queued.",
        )
        val scopeLease = scopeLeaseOrError(workspaceMessage) ?: return
        val scope = scopeLease.scope
        val branchId = scope.branchId ?: run {
            error.value = "This workspace has no verified branch. Reconnect before voiding the item; it remains billable."
            return
        }
        val terminalId = scope.terminalId ?: run {
            error.value = "This workspace has no verified terminal. Reconnect before voiding the item; it remains billable."
            return
        }
        val actionId = UUID.randomUUID().toString()
        busyStationId.value = session.stationId
        error.value = null
        notice.value = null
        operations.launch(viewModelScope, onRejected = { if (busyStationId.value == session.stationId) busyStationId.value = null; error.value = "Resolve the original till handover before continuing Gaming. Saved work is retained." }) {
            try {
                var captured = false
                if (!appCtx.cacheIsolation.commitIfCurrentOrNotifyStale(
                        lease = scopeLease,
                        onStale = { error.value = workspaceMessage },
                    ) {
                        val dao = db.gamingDao()
                        val local = dao.localSessionByEitherId(session.id)
                        val shiftId = local?.shiftId ?: session.shiftId
                        if (!shiftId.isNullOrBlank()) {
                            captured = dao.captureSessionAddonAction(
                                LocalGamingSessionAddonActionEntity(
                                    actionId = actionId,
                                    actionType = GamingSessionAddonActionType.VOID,
                                    ownerCompanyId = scope.companyId,
                                    ownerUserId = scope.userId,
                                    branchId = branchId,
                                    terminalId = terminalId,
                                    localSessionId = local?.localId ?: addon.localSessionId,
                                    serverSessionId = local?.serverId ?: addon.serverSessionId,
                                    shiftId = shiftId,
                                    clientLineId = addon.clientLineId,
                                    serverAddonId = addon.serverAddonId,
                                    menuItemId = addon.menuItemId,
                                    menuItemName = addon.menuItemName,
                                    menuItemType = addon.menuItemType,
                                    variantId = addon.variantId,
                                    modifierSelectionsJson = addon.modifierSelectionsJson,
                                    qty = addon.qty,
                                    expectedUnitPriceMinor = addon.unitPriceMinor,
                                    note = addon.note,
                                    voidReason = normalizedReason,
                                    createdAtMillis = System.currentTimeMillis(),
                                ),
                            )
                        }
                    }
                ) return@launch
                if (!captured) {
                    error.value = "This item already has a saved void, or the session changed. Refresh Gaming."
                    return@launch
                }
                notice.value = "Void saved with its reason. The original item remains visible until Sync confirms it."
                appCtx.sync.requestSync()
            } catch (_: Exception) {
                error.value = "The item void was not saved. The item remains billable; try again."
            } finally {
                busyStationId.value = null
            }
        }
    }

    fun discardRejectedSessionAddonAction(actionId: String, reason: String) {
        if (!requireWrite() || !requireIdle()) return
        val normalizedReason = reason.trim()
        if (normalizedReason.length !in 3..500) {
            error.value = "Enter a review reason between 3 and 500 characters."
            return
        }
        val action = state.value.sessionAddonActions.firstOrNull { it.actionId == actionId }
        if (action?.state != GamingSessionAddonActionState.REJECTED) {
            error.value = "Only a definitively rejected Gaming item action can be dismissed."
            return
        }
        val workspaceMessage = gamingWorkspaceUnavailableMessage(
            action = "the rejected item review could be saved",
            preservedState = "The retained action was not removed or rewritten.",
        )
        val scopeLease = scopeLeaseOrError(workspaceMessage) ?: return
        val actionOwner = state.value.sessions.firstOrNull { session ->
            session.id == action.serverSessionId || session.id == action.localSessionId
        }?.stationId ?: "addon-review:$actionId"
        busyStationId.value = actionOwner
        error.value = null
        notice.value = null
        operations.launch(viewModelScope, onRejected = { if (busyStationId.value == actionOwner) busyStationId.value = null; error.value = "Resolve the original till handover before continuing Gaming. Saved work is retained." }) {
            try {
                val changed = appCtx.cacheIsolation.commitResultIfCurrent(scopeLease) {
                    db.gamingDao().discardRejectedSessionAddonAction(
                        actionId,
                        normalizedReason,
                        System.currentTimeMillis(),
                    )
                }
                if (
                    changed is cloud.dcompany.erp.core.auth.ScopedCommitResult.Committed &&
                    changed.value == 1
                ) {
                    notice.value = if (action.actionType == GamingSessionAddonActionType.VOID) {
                        "Rejected item Void acknowledged. The item remains billable; void it again if removal is still required."
                    } else {
                        "Rejected item Add acknowledged. The server did not add it, and no request was rewritten or replayed."
                    }
                    appCtx.sync.requestSync()
                } else if (changed is cloud.dcompany.erp.core.auth.ScopedCommitResult.Stale) {
                    error.value = workspaceMessage
                } else {
                    error.value =
                        "The rejected action changed state. Refresh Gaming before reviewing it again."
                }
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (_: Exception) {
                error.value =
                    "The rejected item review was not saved. Nothing was removed; try again."
            } finally {
                if (busyStationId.value == actionOwner) busyStationId.value = null
            }
        }
    }

    /**
     * Resolve a definitively rejected start without replaying an action that
     * may already have represented customer play. The exact owner decision is
     * persisted before the protected audit request leaves the tablet. If the
     * response is lost, the same body and local-action id are retried; the
     * station/shift remain blocked until an authoritative receipt is stored.
     */
    fun resolveLegacyPackageStart(
        session: GameSession,
        resolution: String,
        referenceOrderId: String?,
        reason: String,
        ownerEmail: String? = null,
        ownerPassword: String? = null,
    ) {
        if (!session.canResolveRejectedStart()) return
        val profile = appCtx.shiftCache.profile.value ?: run {
            error.value = "The signed-in staff identity is unavailable. Keep the evidence and sign in again with the same account."
            return
        }
        val currentIsProtectedApprover =
            access.canReconcileLegacySessions && profile.protectedAccess && profile.auditAccess
        if (!currentIsProtectedApprover && !access.canManageSessions) {
            error.value = "A gaming staff account must keep this workspace open while a protected owner approves the recovery."
            return
        }
        val normalizedOwnerEmail = ownerEmail?.trim()?.lowercase().orEmpty()
        val delegatedOwnerPassword = ownerPassword.orEmpty()
        if (
            !currentIsProtectedApprover &&
            (normalizedOwnerEmail.isBlank() || delegatedOwnerPassword.isBlank())
        ) {
            error.value = "Enter the protected owner's email and password to record this audited resolution."
            return
        }
        if (!requireIdle()) return
        if (!appCtx.connectivity.online.value) {
            error.value =
                "Reconnect before resolving this rejected gaming start. The station stays blocked until the audit receipt is confirmed."
            return
        }
        val normalizedReason = reason.trim()
        val normalizedReference = referenceOrderId?.trim()?.takeIf(String::isNotEmpty)
        legacyResolutionInputError(resolution, normalizedReference, normalizedReason)?.let { message ->
            error.value = message
            return
        }
        val workspaceMessage = gamingWorkspaceUnavailableMessage(
            action = "the audited rejected-start recovery could begin",
            preservedState = "No owner decision was sent and the retained evidence remains unchanged.",
        )
        val postRequestWorkspaceMessage = gamingServerResultWorkspaceUnavailableMessage(
            action = "processing the audited rejected-start recovery",
            safeNextStep = "The decision may already be recorded; keep the retained evidence and do not create a replacement decision.",
        )
        val scopeLease = scopeLeaseOrError(workspaceMessage) ?: return
        val activeTerminal = appCtx.terminalStore.activeValidatedTerminal.value ?: run {
            error.value = "This tablet has no verified terminal. The retained evidence was not changed."
            return
        }
        if (runCatching { UUID.fromString(session.id) }.isFailure) {
            error.value =
                "This legacy action has an invalid local reference and cannot be audited automatically. Contact support; the evidence was kept."
            return
        }

        busyStationId.value = session.stationId
        error.value = null
        notice.value = null
        operations.launch(viewModelScope, onRejected = { if (busyStationId.value == session.stationId) busyStationId.value = null; error.value = "Resolve the original till handover before continuing Gaming. Saved work is retained." }) {
            val authority = if (currentIsProtectedApprover) {
                LegacyRecoveryAuthority(profile.userId, gamingApi)
            } else {
                try {
                    // Bootstrap and owner clients are isolated from the staff
                    // TokenStore/AuthInterceptor. Neither token is installed,
                    // refreshed, cached, or allowed to change the Room lease.
                    val bootstrap = ApiClient.createEphemeralAuthorityApi<ErpApi>()
                    val pair = bootstrap.login(
                        LoginRequest(
                            email = normalizedOwnerEmail,
                            password = delegatedOwnerPassword,
                        ),
                    )
                    val ownerIdentityApi = ApiClient.createEphemeralAuthorityApi<ErpApi>(
                        accessToken = pair.accessToken,
                    )
                    val approver = ownerIdentityApi.me()
                    legacyRecoveryApproverError(profile, approver, activeTerminal)?.let { message ->
                        error.value = message
                        busyStationId.value = null
                        return@launch
                    }
                    LegacyRecoveryAuthority(
                        actorUserId = approver.userId,
                        api = ApiClient.createEphemeralAuthorityApi<GamingApi>(
                            accessToken = pair.accessToken,
                            terminalId = activeTerminal.terminalId,
                        ),
                    )
                } catch (cancelled: CancellationException) {
                    throw cancelled
                } catch (failure: ApiException) {
                    error.value = when (failure.status) {
                        401 -> "Protected-owner email or password is incorrect. The retained evidence was not changed."
                        429 -> "Too many owner approval attempts. Wait a moment; the retained evidence stays blocked."
                        else -> failure.message
                            ?: "The protected owner could not be verified. The retained evidence was not changed."
                    }
                    busyStationId.value = null
                    return@launch
                } catch (_: Exception) {
                    error.value =
                        "The protected owner could not be verified. Check the connection; the retained evidence was not changed."
                    busyStationId.value = null
                    return@launch
                }
            }
            var localActionId: String? = null
            try {
                var captured: LocalGamingSessionEntity? = null
                val captureCommitted = appCtx.cacheIsolation.commitIfCurrentOrNotifyStale(
                    lease = scopeLease,
                    onStale = { error.value = workspaceMessage },
                ) {
                    val dao = db.gamingDao()
                    val row = dao.localSessionByEitherId(session.id)
                    if (
                        row != null && row.serverId == null &&
                        row.state == GamingSessionState.START_REJECTED
                    ) {
                        localActionId = row.localId
                        val attemptState = row.legacyResolutionAttemptState
                        if (
                            attemptState == null ||
                            attemptState == GamingLegacyResolutionAttemptState.REJECTED
                        ) {
                            dao.captureLegacyPackageResolution(
                                localId = row.localId,
                                resolution = resolution,
                                reason = normalizedReason,
                                referenceOrderId = normalizedReference,
                                actorUserId = authority.actorUserId,
                                capturedAtMillis = System.currentTimeMillis(),
                            )
                        }
                        val capturedRow = dao.localSessionById(row.localId)
                        captured = capturedRow
                    }
                }
                if (!captureCommitted) {
                    return@launch
                }

                val action = captured
                if (
                    action == null ||
                    action.legacyResolutionAttemptState !in setOf(
                        GamingLegacyResolutionAttemptState.PENDING,
                        GamingLegacyResolutionAttemptState.AMBIGUOUS,
                    ) ||
                    action.legacyResolution == null || action.legacyResolutionReason == null
                ) {
                    error.value =
                        "This rejected-start resolution changed before it was saved. Refresh Gaming and review the retained evidence."
                    return@launch
                }
                if (
                    !legacyResolutionApproverMatches(
                        capturedApproverUserId = action.legacyResolvedByUserId,
                        presentedApproverUserId = authority.actorUserId,
                    )
                ) {
                    error.value = if (action.legacyResolvedByUserId.isNullOrBlank()) {
                        "This saved approval has no trustworthy owner identity. It was kept unchanged; contact support."
                    } else {
                        "Use the same protected owner who approved the first attempt. The exact request was kept and was not sent with this account."
                    }
                    return@launch
                }

                val actionId = action.localId
                localActionId = actionId
                val capturedShift = action.shiftId
                val localShift = capturedShift?.let { db.shiftDao().byLocalId(it) }
                val resolvedServerShiftId = resolvedLegacyCapturedServerShiftId(
                    capturedShiftId = capturedShift,
                    localMappingFound = localShift != null,
                    mappedServerShiftId = localShift?.serverShiftId,
                )
                if (resolvedServerShiftId == null) {
                    error.value =
                        "The retained gaming start has no confirmed server shift mapping. Its evidence and owner decision remain locked; contact support."
                    return@launch
                }
                val originalStartedAtMillis =
                    action.legacyOriginalCapturedStartAtMillis ?: action.startedAtMillis
                val originalStoppedAtMillis =
                    action.legacyOriginalCapturedStopAtMillis ?: action.endAtMillis
                if (action.packageId == null && action.ratePerHourMinor == null) {
                    error.value =
                        "The retained hourly Start has no trustworthy displayed rate. Its evidence and owner decision remain locked; contact support."
                    return@launch
                }
                val body = LegacyGamingOutboxResolutionBody(
                    localActionId = actionId,
                    stationId = action.stationId,
                    shiftId = resolvedServerShiftId,
                    capturedStartedAt = Instant.ofEpochMilli(originalStartedAtMillis).toString(),
                    capturedStoppedAt = originalStoppedAtMillis
                        ?.let { Instant.ofEpochMilli(it).toString() },
                    packageId = action.packageId,
                    expectedRatePerHourMinor = action.ratePerHourMinor
                        .takeIf { action.packageId == null },
                    resolution = action.legacyResolution,
                    referenceOrderId = action.legacyResolutionReferenceOrderId,
                    reason = action.legacyResolutionReason,
                )
                val receipt = authority.api.resolveLegacyOutbox(
                    body = body,
                    key = legacyResolutionIdempotencyKey(actionId),
                    provenance = outboxProvenanceHeaders(
                        action.legacyResolutionCapturedAtMillis,
                        actionId,
                    ),
                )
                val resolvedAtMillis = runCatching { Instant.parse(receipt.resolvedAt).toEpochMilli() }
                    .getOrNull()
                legacyResolutionReceiptError(
                    body = body,
                    receipt = receipt,
                    expectedBranchId = activeTerminal.branchId,
                    expectedTerminalId = activeTerminal.terminalId,
                )?.let { throw IllegalStateException(it) }
                if (resolvedAtMillis == null) {
                    throw IllegalStateException("Legacy resolution receipt had an invalid timestamp")
                }

                var committed = false
                val recovered = receipt.serverSession
                val authoritative = recovered?.toCacheEntity()
                val recoveredDisposition = recovered?.let {
                    recoveredLegacyServerDisposition(
                        server = it,
                        originalCapturedStopAtMillis = originalStoppedAtMillis,
                        retainedRatePerHourMinor = action.ratePerHourMinor,
                        verifiedReferenceOrderId = body.referenceOrderId,
                    )
                }
                val restoreCapturedStop = recoveredDisposition ==
                    RecoveredLegacyServerDisposition.RESTORE_CAPTURED_STOP
                val requestedBillingReview = recoveredDisposition ==
                    RecoveredLegacyServerDisposition.RETAIN_BILLING_REVIEW
                val scopeStillCurrent = appCtx.cacheIsolation.commitIfCurrentOrNotifyStale(
                    lease = scopeLease,
                    onStale = { error.value = postRequestWorkspaceMessage },
                ) {
                    committed = if (authoritative != null) {
                        db.gamingDao().confirmRecoveredLegacyServerSession(
                            localId = actionId,
                            capturedResolution = body.resolution,
                            reason = body.reason,
                            referenceOrderId = body.referenceOrderId,
                            actorUserId = authority.actorUserId,
                            receiptId = receipt.receiptId,
                            resolvedAtMillis = resolvedAtMillis,
                            authoritative = authoritative,
                            disposition = requireNotNull(recoveredDisposition),
                            billingReviewError = LEGACY_RECOVERED_BILLING_REVIEW_ERROR
                                .takeIf { requestedBillingReview },
                        )
                    } else {
                        db.gamingDao().confirmNoServerLegacyResolutionAndReconcileDependents(
                            localId = actionId,
                            resolution = body.resolution,
                            reason = body.reason,
                            referenceOrderId = body.referenceOrderId,
                            actorUserId = authority.actorUserId,
                            receiptId = receipt.receiptId,
                            resolvedAtMillis = resolvedAtMillis,
                        ) != 0
                    }
                }
                if (!scopeStillCurrent) return@launch
                if (!committed) {
                    throw IllegalStateException("Legacy resolution receipt could not be committed")
                }
                val retainedBillingReview = recovered != null &&
                    db.gamingDao().localSessionById(actionId)?.let {
                        it.state == GamingSessionState.START_REJECTED &&
                            it.legacyResolutionReceiptId == receipt.receiptId
                    } == true
                val retainedManualBillReview = recovered == null &&
                    body.resolution == GamingLegacyResolution.MANUAL_BILL_RECORDED &&
                    db.gamingDao().localSessionById(actionId)?.let {
                        it.state == GamingSessionState.START_REJECTED &&
                            it.legacyResolutionReceiptId == receipt.receiptId
                    } == true
                if (restoreCapturedStop) appCtx.sync.requestSync()
                GamingAlarmReconciler.reconcile(appCtx)
                notice.value = when {
                    recovered != null && retainedBillingReview && !requestedBillingReview ->
                        "The server Start was recovered, but its saved offline changes need audited billing review. Audit receipt ${receipt.receiptId} and the original actions are retained; ordinary Stop and POS handoff remain locked."
                    retainedManualBillReview ->
                        "The manual bill was recorded, but saved offline session changes still need audited billing review. Audit receipt ${receipt.receiptId} and the original actions are retained; this shift remains blocked."
                    recovered != null && retainedBillingReview ->
                        "The server Start was recovered, but its original offline Stop cannot be converted into a safe bill. Audit receipt ${receipt.receiptId} is retained; ordinary Stop and POS handoff remain locked for owner/support review."
                    recovered != null && restoreCapturedStop &&
                        originalStoppedAtMillis!! < authoritative!!.startAtMillis ->
                        "The server proved the original package Start. The earlier offline Stop remains in audit receipt ${receipt.receiptId}; replay was adjusted to the authoritative Start time and queued."
                    recovered != null && restoreCapturedStop ->
                        "The server proved the original package Start. Its captured Stop was restored with the same action ID and queued; audit receipt ${receipt.receiptId} was retained."
                    recovered?.orderId != null ->
                        "The server session was restored and is already linked to POS order ${recovered.orderId}. Audit receipt ${receipt.receiptId} was retained; no second handoff is needed."
                    recovered != null && recovered.status in setOf("active", "paused") ->
                        "The server proved and restored the original package session. It is still ${recovered.status}; Stop it normally when play finishes. Audit receipt ${receipt.receiptId} was retained."
                    recovered != null ->
                        "The authoritative ${recovered.status} package session was restored. Audit receipt ${receipt.receiptId} was retained."
                    body.resolution == GamingLegacyResolution.MANUAL_BILL_RECORDED ->
                        "Rejected gaming start resolved against the verified POS order. Audit receipt ${receipt.receiptId} was retained."
                    else ->
                        "No play confirmed for the rejected gaming start. Audit receipt ${receipt.receiptId} was retained."
                }
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (failure: ApiException) {
                val attemptState = legacyResolutionFailureState(failure)
                val failureStateCommitted = localActionId?.let { actionId ->
                    appCtx.cacheIsolation.commitIfCurrentOrNotifyStale(
                        lease = scopeLease,
                        onStale = { error.value = postRequestWorkspaceMessage },
                    ) {
                        db.gamingDao().markLegacyPackageResolutionAttempt(
                            actionId,
                            attemptState,
                            failure.message ?: "The server did not confirm this resolution.",
                        )
                    }
                } ?: true
                if (!failureStateCommitted) return@launch
                error.value = if (attemptState == GamingLegacyResolutionAttemptState.AMBIGUOUS) {
                    if (failure.code == "idempotency_conflict") {
                        "The saved approval belongs to the first protected owner. Use that same owner to retry; the exact decision remains locked."
                    } else {
                        "The audit response was not safely refused. The exact decision and approving owner are retained; use the same owner to retry."
                    }
                } else {
                    legacyResolutionRejectedMessage(failure)
                }
            } catch (_: Exception) {
                val failureStateCommitted = localActionId?.let { actionId ->
                    appCtx.cacheIsolation.commitIfCurrentOrNotifyStale(
                        lease = scopeLease,
                        onStale = { error.value = postRequestWorkspaceMessage },
                    ) {
                        db.gamingDao().markLegacyPackageResolutionAttempt(
                            actionId,
                            GamingLegacyResolutionAttemptState.AMBIGUOUS,
                            "The audit response could not be verified.",
                        )
                    }
                } ?: true
                if (!failureStateCommitted) return@launch
                error.value =
                    "The audit response could not be verified. The exact decision is retained and the station stays blocked; retry it when online."
            } finally {
                busyStationId.value = null
            }
        }
    }

    /**
     * Explicit second leg: stopping computes the bill; terminal purpose decides
     * whether the bill stays on this drawer or needs an explicit Cafe POS shift.
     */
    fun sendToPos(session: GameSession) {
        if (!requireWrite()) {
            return
        }
        if (!session.canSendToPos(state.value.hasActiveAddons(session))) {
            return
        }
        if (!requireIdle()) {
            return
        }
        if (!requireNoPackageExtension(session, "sending the bill to POS")) {
            return
        }
        if (!requireNoSessionAddonActions(session, "sending the bill to POS")) {
            return
        }
        if (!requireCurrentShiftSession(session, "sending it to POS")) {
            return
        }
        val terminal = activeTerminal.value ?: run {
            error.value =
                "This tablet has no verified terminal purpose. Reconnect and confirm its Terminal setting; " +
                    "the ended bill remains saved in Gaming."
            return
        }
        _posTargetSelection.value = null
        when (gamingPosRoute(terminal.purpose)) {
            GamingPosRoute.LOCAL -> queueLocalPosSend(session)
            GamingPosRoute.CROSS_TERMINAL -> prepareCrossTerminalPosSend(session, terminal)
            GamingPosRoute.BLOCKED -> {
                error.value =
                    "This tablet's terminal purpose is not recognised. Ask an owner to correct it in Settings. " +
                        "The ended bill remains saved in Gaming."
            }
        }
    }

    /** Preserve the established durable/offline outbox for Cafe POS and Hybrid terminals. */
    private fun queueLocalPosSend(session: GameSession) {
        val workspaceMessage = gamingWorkspaceUnavailableMessage(
            action = "the POS handoff could be queued",
            preservedState = "The ended bill remains saved in Gaming and was not sent.",
        )
        val scopeLease = scopeLeaseOrError(workspaceMessage) ?: return
        busyStationId.value = session.stationId
        error.value = null
        notice.value = null
        operations.launch(viewModelScope, onRejected = { if (busyStationId.value == session.stationId) busyStationId.value = null; error.value = "Resolve the original till handover before continuing Gaming. Saved work is retained." }) {
            try {
                var changed = true
                var alreadySent = false
                if (!appCtx.cacheIsolation.commitIfCurrentOrNotifyStale(
                        lease = scopeLease,
                        onStale = { error.value = workspaceMessage },
                    ) {
                        db.withTransaction {
                            val dao = db.gamingDao()
                            val existing = dao.localSessionByEitherId(session.id)
                            if (existing?.state == GamingSessionState.SEND_PENDING) {
                                // A repeated tap can reach us before the Room projection updates.
                                changed = true
                            } else if (!existing?.orderId.isNullOrBlank() ||
                                !dao.sessionCacheById(existing?.serverId ?: session.id)?.orderId.isNullOrBlank()
                            ) {
                                alreadySent = true
                            } else if (
                                dao.unresolvedSessionAddonActionCount(
                                    existing?.localId,
                                    existing?.serverId ?: session.id,
                                ) > 0
                            ) {
                                changed = false
                            } else if (existing != null) {
                                changed = dao.requestSessionSend(existing.localId) != 0
                            } else {
                                dao.insertLocalSession(
                                    LocalGamingSessionEntity(
                                        localId = UUID.randomUUID().toString(),
                                        serverId = session.id,
                                        stationId = session.stationId,
                                        customerName = session.customerName,
                                        customerPhone = session.customerPhone,
                                        startedAtMillis = runCatching { Instant.parse(session.startAt).toEpochMilli() }
                                            .getOrDefault(System.currentTimeMillis()),
                                        state = GamingSessionState.SEND_PENDING,
                                        status = session.status,
                                        endAtMillis = session.endAt?.let { value ->
                                            runCatching { Instant.parse(value).toEpochMilli() }.getOrNull()
                                        },
                                        billableMinutes = session.billableMinutes,
                                        amountMinor = session.amountMinor,
                                        shiftId = session.shiftId,
                                        ratePerHourMinor = session.ratePerHourMinor,
                                        packageId = session.packageId,
                                        packagePriceMinor = session.packagePriceMinorSnapshot,
                                        packageDurationMinutes = session.packageDurationMinutesSnapshot,
                                        packageVariant = session.packageVariantSnapshot,
                                        billingMode = session.billingMode,
                                        packageStationTypeSnapshot = session.packageStationTypeSnapshot,
                                        packagePricingTierSnapshot = session.packagePricingTierSnapshot,
                                        extraControllers = session.extraControllers,
                                    ),
                                )
                            }
                        }
                    }
                ) return@launch
                if (alreadySent) {
                    notice.value = "This Gaming bill was already sent to POS."
                    return@launch
                }
                if (!changed) {
                    error.value = "This session is not ready to send. Refresh Gaming and try again."
                    return@launch
                }
                notice.value = "Bill saved on this tablet for delivery to POS."
                try {
                    appCtx.sync.requestSync()
                } catch (cancelled: CancellationException) {
                    throw cancelled
                } catch (failure: Exception) {
                    Log.w("GamingViewModel", "Saved POS handoff awaits the next sync", failure)
                    notice.value = "Bill saved on this tablet. Use Sync to resume delivery to POS."
                }
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (_: Exception) {
                error.value = "The POS handoff was not saved on this tablet. Try Send to POS again."
            } finally {
                busyStationId.value = null
            }
        }
    }

    /** Gaming-only terminals must choose a live backend-eligible receiving shift. */
    private fun prepareCrossTerminalPosSend(
        session: GameSession,
        terminal: ValidatedTerminalDisplay,
    ) {
        if (!state.value.online) {
            error.value =
                "Reconnect to load open POS shifts. This ended bill remains saved in Gaming."
            return
        }
        val workspaceMessage = gamingWorkspaceUnavailableMessage(
            action = "open POS shifts could be loaded",
            preservedState = "No receiving shift was selected and the ended bill remains saved in Gaming.",
        )
        val postRequestWorkspaceMessage = gamingServerResultWorkspaceUnavailableMessage(
            action = "loading open POS shifts",
            safeNextStep = "No receiving shift was selected and the ended bill remains saved in Gaming.",
        )
        val scopeLease = scopeLeaseOrError(workspaceMessage) ?: return
        busyStationId.value = session.stationId
        error.value = null
        notice.value = null
        operations.launch(viewModelScope, onRejected = { if (busyStationId.value == session.stationId) busyStationId.value = null; error.value = "Resolve the original till handover before continuing Gaming. Saved work is retained." }) {
            try {
                val local = db.gamingDao().localSessionByEitherId(session.id)
                val serverSessionId = local?.serverId ?: session.id.takeIf { local == null }
                if (serverSessionId == null) {
                    error.value =
                        "This stopped session is still waiting for server confirmation. Keep it in Gaming, " +
                            "wait for Sync, then try Send to POS again."
                    return@launch
                }
                val targets = gamingApi.posTargetShifts(serverSessionId)
                posTargetListError(targets, terminal.terminalId)?.let { message ->
                    error.value = message
                    return@launch
                }
                if (!appCtx.cacheIsolation.commitIfCurrentOrNotifyStale(
                        lease = scopeLease,
                        onStale = { error.value = postRequestWorkspaceMessage },
                    ) {
                        _posTargetSelection.value = PosTargetSelectionUi(
                            session = session,
                            serverSessionId = serverSessionId,
                            sourceTerminalId = terminal.terminalId,
                            targets = targets.sortedWith(
                                compareBy(String.CASE_INSENSITIVE_ORDER, PosTargetShift::terminalName)
                                    .thenBy(PosTargetShift::openedAt)
                                    .thenBy(PosTargetShift::shiftId),
                            ),
                        )
                    }
                ) return@launch
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (failure: ApiException) {
                error.value = posTargetLoadFailureMessage(failure)
                // Another terminal may already have completed the same bill.
                // A refresh removes it only when the authoritative order link exists.
                if (failure.message?.contains("already sent", ignoreCase = true) == true) {
                    try {
                        appCtx.sync.refresh("gaming")
                    } catch (cancelled: CancellationException) {
                        throw cancelled
                    } catch (refreshFailure: Exception) {
                        Log.w(
                            "GamingViewModel",
                            "Could not refresh an already-linked Gaming handoff",
                            refreshFailure,
                        )
                    }
                }
            } catch (_: Exception) {
                error.value =
                    "Could not verify open POS shifts. This ended bill remains saved in Gaming; " +
                        "check the connection and try again."
            } finally {
                busyStationId.value = null
            }
        }
    }

    /**
     * Confirm exactly one target from the current picker. The ended row is not
     * moved to SEND_PENDING: only a validated server receipt hides it, so every
     * timeout/refusal remains visible and safely retryable.
     */
    fun handoffToPos(targetShiftId: String) {
        val selection = _posTargetSelection.value ?: return
        val target = selection.targets.firstOrNull { it.shiftId == targetShiftId } ?: run {
            error.value = "Choose one of the open POS shifts shown in this dialog."
            return
        }
        val session = selection.session
        if (!requireWrite()) return
        if (!session.canSendToPos(state.value.hasActiveAddons(session))) return
        if (!requireIdle()) return
        if (!requireNoPackageExtension(session, "sending the bill to POS")) return
        if (!requireNoSessionAddonActions(session, "sending the bill to POS")) return
        if (!requireCurrentShiftSession(session, "sending it to POS")) return
        val active = activeTerminal.value
        if (
            active == null || active.terminalId != selection.sourceTerminalId ||
            gamingPosRoute(active.purpose) != GamingPosRoute.CROSS_TERMINAL
        ) {
            _posTargetSelection.value = null
            error.value =
                "This tablet's verified terminal changed. The bill remains in Gaming; reopen Send to POS " +
                    "after confirming the correct Gaming Area terminal."
            return
        }
        if (!state.value.online) {
            error.value = "Reconnect before sending this bill to ${target.terminalName}. It remains saved in Gaming."
            return
        }
        val workspaceMessage = gamingWorkspaceUnavailableMessage(
            action = "the POS handoff could start",
            preservedState = "No handoff request was sent and the ended bill remains saved in Gaming.",
        )
        val postRequestWorkspaceMessage = gamingServerResultWorkspaceUnavailableMessage(
            action = "sending this bill to POS",
            safeNextStep = "It may already be linked; do not create another bill before reviewing Gaming and POS.",
        )
        val scopeLease = scopeLeaseOrError(workspaceMessage) ?: return
        busyStationId.value = session.stationId
        error.value = null
        notice.value = null
        operations.launch(viewModelScope, onRejected = { if (busyStationId.value == session.stationId) busyStationId.value = null; error.value = "Resolve the original till handover before continuing Gaming. Saved work is retained." }) {
            try {
                val result = gamingApi.handoffToPos(
                    id = selection.serverSessionId,
                    body = SessionPosHandoffBody(targetShiftId = target.shiftId),
                )
                posHandoffResponseError(
                    session = session,
                    sourceTerminalId = selection.sourceTerminalId,
                    target = target,
                    result = result,
                )?.let { mismatch ->
                    error.value =
                        "$mismatch The ended bill remains visible; refresh Gaming and contact support before retrying."
                    return@launch
                }
                val handoffCommitted = appCtx.cacheIsolation.commitIfCurrentOrNotifyStale(
                    lease = scopeLease,
                    onStale = { error.value = postRequestWorkspaceMessage },
                ) {
                    val dao = db.gamingDao()
                    db.withTransaction {
                        dao.localSessionByEitherId(session.id)?.let { local ->
                            dao.markSessionSent(local.localId, result.orderId, result.amountMinor)
                        }
                        dao.markCachedSessionSent(
                            selection.serverSessionId,
                            result.orderId,
                            result.amountMinor,
                        )
                    }
                    _posTargetSelection.value = null
                    GamingAlarmReconciler.reconcile(appCtx)
                }
                if (!handoffCommitted) {
                    return@launch
                }
                reconciled()
                notice.value = if (result.alreadyLinked) {
                    "This bill was already waiting at ${target.terminalName}; no duplicate order was created."
                } else {
                    "Bill sent to ${target.terminalName}. ${target.openedByName}'s open shift will receive it in POS."
                }
                try {
                    appCtx.sync.refresh("gaming")
                } catch (cancelled: CancellationException) {
                    throw cancelled
                } catch (refreshFailure: Exception) {
                    Log.w(
                        "GamingViewModel",
                        "Cross-terminal POS handoff committed; deferred Gaming refresh failed",
                        refreshFailure,
                    )
                }
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (failure: ApiException) {
                error.value = posHandoffFailureMessage(failure, target.terminalName)
                // Ambiguous responses keep the exact selected shift visible so
                // retry exercises backend natural idempotency. A definitive
                // refusal reloads eligibility on the next Send tap.
                if (!failure.isAmbiguous) _posTargetSelection.value = null
            } catch (_: Exception) {
                error.value =
                    "The result from ${target.terminalName} could not be verified. This bill remains visible " +
                        "in Gaming; retry this same shift when connected so no duplicate can be created."
            } finally {
                busyStationId.value = null
            }
        }
    }

    fun dismissPosTargetSelection() {
        if (busyStationId.value == null) _posTargetSelection.value = null
    }

    /** Reminder-only +time for non-package sessions; final billing stays elapsed-time based. */
    fun extendTimer(session: GameSession, additionalMinutes: Int = 30) {
        if (!requireNoSequencedSessionActions(session, "changing the timer")) return
        if (session.orderId != null) {
            error.value =
                "This session is already linked to a paid POS order. Stop it when play ends; do not add more billable time."
            return
        }
        if (session.isPackageBilling()) {
            error.value = "Package sessions must use a priced extension package."
            return
        }
        if (additionalMinutes <= 0) {
            error.value = "Extension time must be greater than zero."
            return
        }
        if ((session.timerMinutes ?: 0) >= 1_440) {
            error.value = "A gaming timer cannot exceed 24 hours."
            return
        }
        runDirectSessionMutation(
            session = session,
            action = "adding time",
            successMessage = "$additionalMinutes minutes added to this session.",
        ) {
            gamingApi.extendTimer(
                id = session.id,
                body = SessionTimerExtendBody(
                    expectedTimerMinutes = session.timerMinutes,
                    additionalMinutes = additionalMinutes,
                ),
                // Reusing the same snapshot/action tuple after response loss
                // returns the original idempotent response. Once the refreshed
                // timer changes, the next intentional +30 receives a new key.
                key = "gaming-timer:${session.id}:${session.timerMinutes ?: "open"}:+$additionalMinutes",
            )
        }
    }

    /** Paid extensions are captured durably; the immutable action UUID is their replay key. */
    fun extendWithPackage(session: GameSession, extension: GamingPackage) {
        if (session.orderId != null) {
            error.value =
                "This session is already linked to a paid POS order. Stop it when play ends; do not add another paid extension."
            return
        }
        val station = state.value.stations.firstOrNull { it.id == session.stationId }
        if (!session.hasLockedPackageExtensionSnapshot()) {
            error.value =
                "This legacy package session has no locked timer, total, variant, or station type. Refresh Gaming; if it stays missing, ask the protected owner to review billing."
            return
        }
        if (
            extension.kind != "extension" || station == null || extension.stationType != station.type ||
            extension.stationType != session.effectivePackageStationType ||
            extension.variant != session.effectivePackageVariant
        ) {
            error.value =
                "That paid extension does not match this session's locked package variant. Refresh Gaming and choose again."
            return
        }
        val expectedTimerMinutes = requireNotNull(session.timerMinutes)
        val expectedAmountMinor = requireNotNull(session.amountMinor)
        if (!requireWrite() || !requireIdle()) return
        if (session.status !in setOf("active", "paused")) {
            error.value = "This session is no longer running. Refresh Gaming before adding paid time."
            return
        }
        if (!requireCurrentShiftSession(session, "adding paid time")) return
        if (!requireNoRejectedSequencedAction(session, "adding paid time")) return
        if (!requireNoPackageExtension(session, "adding another paid extension")) return
        val workspaceMessage = gamingWorkspaceUnavailableMessage(
            action = "the paid extension could be queued",
            preservedState = "No extension charge was queued and the session timer was not changed.",
        )
        val scopeLease = scopeLeaseOrError(workspaceMessage) ?: return
        val actionId = UUID.randomUUID().toString()
        val totalMinor = extension.priceMinor + extraControllerExtensionSurchargeMinor(
            extraControllers = session.extraControllers,
            currentDurationMinutes = expectedTimerMinutes,
            extensionMinutes = extension.durationMinutes,
        )
        busyStationId.value = session.stationId
        error.value = null
        notice.value = null
        operations.launch(viewModelScope, onRejected = { if (busyStationId.value == session.stationId) busyStationId.value = null; error.value = "Resolve the original till handover before continuing Gaming. Saved work is retained." }) {
            try {
                var captured = false
                if (!appCtx.cacheIsolation.commitIfCurrentOrNotifyStale(
                        lease = scopeLease,
                        onStale = { error.value = workspaceMessage },
                    ) {
                        val dao = db.gamingDao()
                        val local = dao.localSessionByEitherId(session.id)
                        val serverSessionId = local?.serverId ?: session.id.takeIf { local == null }
                        if (serverSessionId != null) {
                            val createdAtMillis = System.currentTimeMillis()
                            val sessionKey = local?.localId ?: serverSessionId
                            captured = dao.captureSequencedPackageExtension(
                                extension = LocalGamingPackageExtensionEntity(
                                    actionId = actionId,
                                    serverSessionId = serverSessionId,
                                    localSessionId = local?.localId,
                                    shiftId = session.shiftId,
                                    packageId = extension.id,
                                    expectedPackagePriceMinor = extension.priceMinor,
                                    expectedPackageDurationMinutes = extension.durationMinutes,
                                    expectedPackageVariant = extension.variant,
                                    expectedSessionTimerMinutes = expectedTimerMinutes,
                                    expectedSessionAmountMinor = expectedAmountMinor,
                                    expectedBillingRevision = session.billingRevision,
                                    createdAtMillis = createdAtMillis,
                                ),
                                queueAction = LocalGamingSessionActionEntity(
                                    actionId = actionId,
                                    sessionKey = sessionKey,
                                    actionType = GamingSessionActionType.EXTEND,
                                    ownerCompanyId = scopeLease.scope.companyId,
                                    ownerUserId = scopeLease.scope.userId,
                                    branchId = requireNotNull(scopeLease.scope.branchId),
                                    terminalId = requireNotNull(scopeLease.scope.terminalId),
                                    serverSessionId = serverSessionId,
                                    localSessionId = local?.localId,
                                    shiftId = requireNotNull(session.shiftId),
                                    occurredAtMillis = createdAtMillis,
                                    expectedBillingRevision = session.billingRevision,
                                    packageId = extension.id,
                                    expectedPackagePriceMinor = extension.priceMinor,
                                    expectedPackageDurationMinutes = extension.durationMinutes,
                                    expectedPackageVariant = extension.variant,
                                    expectedSessionTimerMinutes = expectedTimerMinutes,
                                    expectedSessionAmountMinor = expectedAmountMinor,
                                ),
                            )
                        }
                    }
                ) return@launch
                if (!captured) {
                    error.value =
                        "This session already has an unresolved paid extension, or its start is not server-confirmed. Refresh Gaming before trying again."
                    return@launch
                }
                notice.value =
                    "${extension.name} (${totalMinor.asRupees()}) saved. Keep the session unchanged until the server confirms the charge."
                appCtx.sync.requestSync()
            } catch (_: Exception) {
                error.value = "The paid extension was not saved on this tablet. No charge was queued; try again."
            } finally {
                busyStationId.value = null
            }
        }
    }

    /** Capture the only supported repricing amendment without rewriting the original booking snapshot. */
    fun amendPackage(session: GameSession, target: GamingPackage) {
        if (!requireWrite() || !requireIdle()) return
        val station = state.value.stations.firstOrNull { it.id == session.stationId }
        val capturedAt = System.currentTimeMillis()
        val elapsed = sessionPlayElapsedMillis(session, capturedAt)
        val valid = station != null && stationFilterId(station.type) == "ps5" &&
            (session.status in setOf("active", "paused") ||
                session.isLocallyPendingPs5PackageStart()) &&
            session.orderId == null && session.pauseVersion != null && session.amountMinor != null &&
            session.billingRevision == 0 && session.participantRevision == 0 &&
            session.timerMinutes == 60 && session.packageDurationMinutesSnapshot == 60 &&
            session.packageVariantSnapshot in setOf("single", "dual") &&
            target.kind == "base" && target.stationType == station.type &&
            target.pricingTier == session.packagePricingTierSnapshot &&
            target.variant == session.packageVariantSnapshot && target.durationMinutes == 30 &&
            elapsed != null && elapsed < 1_800_000L
        if (!valid) {
            error.value = "This booking is no longer eligible for the 60-to-30 minute change. Refresh Gaming."
            return
        }
        if (!requireCurrentShiftSession(session, "changing the booking")) return
        if (state.value.unresolvedSequencedActionsFor(session).isNotEmpty()) {
            error.value = "Finish syncing this session's saved actions before changing its original booking."
            return
        }
        val scopeLease = scopeLeaseOrError(
            gamingWorkspaceUnavailableMessage(
                action = "the booking change could be saved",
                preservedState = "The original 60-minute booking remains unchanged.",
            ),
        ) ?: return
        val capturedElapsed = requireNotNull(elapsed)
        val actionId = UUID.randomUUID().toString()
        busyStationId.value = session.stationId
        error.value = null
        operations.launch(viewModelScope, onRejected = { if (busyStationId.value == session.stationId) busyStationId.value = null; error.value = "Resolve the original till handover before continuing Gaming. Saved work is retained." }) {
            try {
                var saved = false
                if (!appCtx.cacheIsolation.commitIfCurrentOrNotifyStale(scopeLease, onStale = {
                        error.value = "The workspace changed before the booking change was saved."
                    }) {
                        db.withTransaction {
                            val dao = db.gamingDao()
                            val local = dao.localSessionByEitherId(session.id)
                            val serverId = local?.serverId ?: session.id.takeIf {
                                local == null && session.localState == null
                            }
                            val pendingStart = local?.state == GamingSessionState.START_PENDING &&
                                local.serverId == null && local.status == "starting"
                            val sessionKey = local?.localId ?: serverId
                            val existing = sessionKey?.let { dao.sessionActionsForKey(it) }.orEmpty()
                            if ((pendingStart || serverId != null &&
                                    (local == null || local.state == GamingSessionState.START_SYNCED)) &&
                                existing.none { it.state !in setOf(
                                    GamingSessionActionState.CONFIRMED,
                                    GamingSessionActionState.DISCARDED,
                                ) }
                            ) {
                                dao.captureSessionAction(
                                LocalGamingSessionActionEntity(
                                    actionId = actionId,
                                    sessionKey = requireNotNull(sessionKey),
                                    actionType = GamingSessionActionType.AMEND,
                                    ownerCompanyId = scopeLease.scope.companyId,
                                    ownerUserId = scopeLease.scope.userId,
                                    branchId = requireNotNull(scopeLease.scope.branchId),
                                    terminalId = requireNotNull(scopeLease.scope.terminalId),
                                    serverSessionId = serverId,
                                    localSessionId = local?.localId,
                                    shiftId = requireNotNull(session.shiftId),
                                    occurredAtMillis = capturedAt,
                                    playElapsedMs = capturedElapsed,
                                    expectedPauseVersion = requireNotNull(session.pauseVersion),
                                    expectedParticipantRevision = session.participantRevision,
                                    expectedBillingRevision = session.billingRevision,
                                    packageId = target.id,
                                    expectedPackagePriceMinor = target.priceMinor,
                                    expectedPackageDurationMinutes = target.durationMinutes,
                                    expectedPackageVariant = target.variant,
                                    expectedSessionTimerMinutes = requireNotNull(session.timerMinutes),
                                    expectedSessionAmountMinor = requireNotNull(session.amountMinor),
                                ),
                                )
                                saved = true
                            }
                        }
                    }
                ) return@launch
                if (!saved) {
                    error.value = "The session changed or has another saved action. Refresh Gaming before changing its booking."
                    return@launch
                }
                notice.value = "30-minute ${gamingModeLabel(target.variant)} price saved for sync."
                appCtx.sync.requestSync()
            } catch (_: Exception) {
                error.value = "The booking change was not saved. The original 60-minute price remains active."
            } finally {
                busyStationId.value = null
            }
        }
    }

    fun joinParticipant(
        session: GameSession,
        customerId: String?,
        name: String?,
        phone: String?,
        participantIdentityId: String? = null,
    ) {
        if (!requireWrite() || !requireIdle()) return
        val station = state.value.stations.firstOrNull { it.id == session.stationId }
        if (station == null || stationFilterId(station.type) != "ps5" ||
            (session.status != "active" && !session.isLocallyPendingPs5PackageStart())
        ) {
            error.value = if (session.status == "paused") {
                "Resume the session before adding a friend."
            } else {
                "Friends can join only a running PS5 session."
            }
            return
        }
        if (!requireCurrentShiftSession(session, "adding a friend")) return
        if (!requireNoRejectedSequencedAction(session, "adding a friend")) return
        val normalizedName = name?.trim()?.takeIf(String::isNotEmpty)
        val normalizedPhone = phone?.trim()?.takeIf(String::isNotEmpty)
        gamingParticipantJoinIdentityError(customerId, normalizedName, normalizedPhone)?.let {
            error.value = it
            return
        }
        val currentParticipants = state.value.participantsFor(session)
        if (participantIdentityId != null && currentParticipants.any {
                it.participantIdentityId == participantIdentityId && !it.identityResolved
            }
        ) {
            error.value = "Wait for the original player join to sync before rejoining."
            return
        }
        val normalizedIdentityPhone = normalizedPhone?.filter(Char::isDigit)?.takeLast(10)
        if (currentParticipants.any { participant ->
                participant.active && (
                    customerId != null && participant.customerId == customerId ||
                        customerId == null && normalizedIdentityPhone != null &&
                        participant.phone?.filter(Char::isDigit)?.takeLast(10) == normalizedIdentityPhone
                    )
            }
        ) {
            error.value = "This customer is already playing in the session."
            return
        }
        val currentFriends = currentParticipants.count(GamingParticipantUi::active)
        if (!gamingLateJoinHasCapacity(session, currentFriends)) {
            error.value = "This PS5 session already has the maximum four players."
            return
        }
        captureParticipantAction(
            session = session,
            actionType = GamingSessionActionType.PARTICIPANT_JOIN,
            participantReference = null,
            participantIdentityId = participantIdentityId ?: customerId,
            customerId = customerId,
            customerName = normalizedName,
            customerPhone = normalizedPhone,
        )
    }

    fun leaveParticipant(session: GameSession, participantReference: String) {
        if (!requireWrite() || !requireIdle()) return
        if (session.status !in setOf("active", "paused") && !session.isLocallyPendingPs5PackageStart()) {
            error.value = "Friends can leave only while the session is running."
            return
        }
        if (!requireCurrentShiftSession(session, "removing a friend")) return
        if (!requireNoRejectedSequencedAction(session, "removing a friend")) return
        val participant = state.value.participantsFor(session).firstOrNull {
            it.reference == participantReference && it.active
        }
        if (participant == null) {
            error.value = "That friend already left or the roster changed. Refresh Gaming."
            return
        }
        captureParticipantAction(
            session = session,
            actionType = GamingSessionActionType.PARTICIPANT_LEAVE,
            participantReference = participantReference,
        )
    }

    private fun captureParticipantAction(
        session: GameSession,
        actionType: String,
        participantReference: String?,
        participantIdentityId: String? = null,
        customerId: String? = null,
        customerName: String? = null,
        customerPhone: String? = null,
    ) {
        val scopeLease = scopeLeaseOrError(
            gamingWorkspaceUnavailableMessage(
                action = "the friend attendance action could be saved",
                preservedState = "No friend attendance or charge was changed.",
            ),
        ) ?: return
        val capturedAt = System.currentTimeMillis()
        val playElapsed = sessionPlayElapsedMillis(session, capturedAt)
        if (playElapsed == null || session.pauseVersion == null) {
            error.value = "The authoritative play clock is unavailable. Refresh Gaming before changing friends."
            return
        }
        busyStationId.value = session.stationId
        error.value = null
        operations.launch(viewModelScope, onRejected = { if (busyStationId.value == session.stationId) busyStationId.value = null; error.value = "Resolve the original till handover before continuing Gaming. Saved work is retained." }) {
            try {
                var saved = false
                var captureError: String? = null
                if (!appCtx.cacheIsolation.commitIfCurrentOrNotifyStale(scopeLease, onStale = {
                        error.value = "The workspace changed before friend attendance was saved."
                    }) {
                        db.withTransaction {
                            val dao = db.gamingDao()
                            val local = dao.localSessionByEitherId(session.id)
                            val serverId = local?.serverId ?: session.id.takeIf {
                                local == null && session.localState == null
                            }
                            val pendingStart = local?.state == GamingSessionState.START_PENDING &&
                                local.serverId == null && local.status == "starting"
                            if (!pendingStart && (serverId == null ||
                                    local != null && local.state != GamingSessionState.START_SYNCED)
                            ) {
                                captureError = "This session's Start or Stop changed. Refresh Gaming before changing friends."
                                return@withTransaction
                            }
                            val sessionKey = local?.localId ?: requireNotNull(serverId)
                            val savedActions = dao.sessionActionsForKey(sessionKey)
                            if (savedActions.any { it.state == GamingSessionActionState.REJECTED ||
                                    it.actionType == GamingSessionActionType.STOP &&
                                        it.state != GamingSessionActionState.DISCARDED
                            }) {
                                captureError = "Resolve the earlier saved session action before changing friends."
                                return@withTransaction
                            }
                            if (actionType == GamingSessionActionType.PARTICIPANT_LEAVE &&
                                hasSavedGamingParticipantLeave(requireNotNull(participantReference), savedActions)
                            ) {
                                captureError = "This friend already has a saved Leave action."
                                return@withTransaction
                            }
                            if (customerId != null &&
                                db.customerDao().getCache(customerId) == null &&
                                db.customerDao().pendingLocalForServerId(customerId) == null
                            ) {
                                captureError = "That saved customer is no longer available. Search again."
                                return@withTransaction
                            }
                            val projected = projectPendingGamingSessionActions(
                                if (session.id == sessionKey) session else session.copy(id = sessionKey),
                                savedActions,
                            )
                            val directory = db.customerDao().directoryState(scopeLease.scope.companyId)
                            dao.captureSessionAction(
                                LocalGamingSessionActionEntity(
                                    actionId = UUID.randomUUID().toString(),
                                    sessionKey = sessionKey,
                                    actionType = actionType,
                                    ownerCompanyId = scopeLease.scope.companyId,
                                    ownerUserId = scopeLease.scope.userId,
                                    branchId = requireNotNull(scopeLease.scope.branchId),
                                    terminalId = requireNotNull(scopeLease.scope.terminalId),
                                    serverSessionId = serverId,
                                    localSessionId = local?.localId,
                                    shiftId = requireNotNull(session.shiftId),
                                    occurredAtMillis = capturedAt,
                                    playElapsedMs = playElapsed,
                                    expectedPauseVersion = requireNotNull(session.pauseVersion),
                                    expectedParticipantRevision = projected.participantRevision,
                                    expectedBillingRevision = projected.billingRevision,
                                    participantIdentityId = participantIdentityId ?: if (
                                        actionType == GamingSessionActionType.PARTICIPANT_JOIN &&
                                        customerPhone == null
                                    ) UUID.randomUUID().toString() else null,
                                    customerId = customerId,
                                    customerName = customerName,
                                    customerPhone = customerPhone,
                                    customerDirectoryRevision = directory?.deletionRevision,
                                    customerDirectoryCompanyId = directory?.companyId,
                                    participantReference = participantReference,
                                ),
                            )
                            saved = true
                        }
                    }
                ) return@launch
                if (!saved) {
                    error.value = captureError ?: "The friend change was not saved. Refresh Gaming and try again."
                    return@launch
                }
                notice.value = if (actionType == GamingSessionActionType.PARTICIPANT_JOIN) {
                    "Friend joined at this play-time. 30 per started hour will be added at Stop."
                } else {
                    "Friend leave time saved. Their controller charge stopped at this play-time."
                }
                appCtx.sync.requestSync()
            } catch (_: Exception) {
                error.value = "Friend attendance was not saved. Check storage and try again."
            } finally {
                busyStationId.value = null
            }
        }
    }

    fun discardRejectedSessionAction(session: GameSession, actionId: String) {
        if (!requireWrite() || !requireIdle()) return
        val actions = state.value.unresolvedSequencedActionsFor(session)
        val target = actions.firstOrNull { it.actionId == actionId }
        if (target == null || target.state != GamingSessionActionState.REJECTED ||
            target.actionType !in setOf(
                GamingSessionActionType.AMEND,
                GamingSessionActionType.PARTICIPANT_JOIN,
                GamingSessionActionType.PARTICIPANT_LEAVE,
            )
        ) {
            error.value = "That saved action cannot be removed here. Refresh Gaming and review it again."
            return
        }
        if (actions.any { it.sequence > target.sequence }) {
            error.value =
                "A later saved action depends on this refused action. Keep the session blocked and contact support."
            return
        }
        val lease = scopeLeaseOrError(
            gamingWorkspaceUnavailableMessage(
                action = "the refused action could be removed",
                preservedState = "The retained action is unchanged.",
            ),
        ) ?: return
        busyStationId.value = session.stationId
        error.value = null
        operations.launch(viewModelScope, onRejected = { if (busyStationId.value == session.stationId) busyStationId.value = null; error.value = "Resolve the original till handover before continuing Gaming. Saved work is retained." }) {
            try {
                var discarded = false
                if (!appCtx.cacheIsolation.commitIfCurrentOrNotifyStale(lease, onStale = {
                        error.value = "The workspace changed before the refused action was removed."
                    }) {
                        discarded = db.gamingDao().discardRejectedSessionAction(
                            actionId,
                            System.currentTimeMillis(),
                        ) == 1
                    }
                ) return@launch
                if (discarded) {
                    notice.value = "The refused action was removed. Server attendance and billing were not changed."
                } else {
                    error.value = "The saved action changed state. Refresh Gaming before trying again."
                }
            } finally {
                busyStationId.value = null
            }
        }
    }

    fun discardRejectedPackageExtension(actionId: String, reason: String) {
        if (!requireWrite() || !requireIdle()) return
        val action = state.value.packageExtensionActions.firstOrNull { it.actionId == actionId }
        if (action == null || action.state != GamingPackageExtensionState.REJECTED) {
            error.value = "This extension is not a definitively rejected attempt. It remains blocked for safe confirmation."
            return
        }
        if (
            !canResolveRejectedExtensionForShift(
                actionShiftId = action.shiftId,
                canWrite = access.canManageSessions,
            )
        ) {
            error.value =
                "This saved extension has no exact shift identity, so it cannot be replayed safely. Keep this tablet signed in and contact support; the retained transaction was not removed."
            return
        }
        val normalizedReason = reason.trim()
        if (normalizedReason.length !in 3..500) {
            error.value = "Enter a resolution reason between 3 and 500 characters."
            return
        }
        if (!appCtx.connectivity.online.value) {
            error.value =
                "Reconnect before resolving the rejected extension. The original charge must be replayed and verified first."
            return
        }
        val workspaceMessage = gamingWorkspaceUnavailableMessage(
            action = "the rejected extension review could begin",
            preservedState = "The original extension record remains blocked and unchanged.",
        )
        val postRequestWorkspaceMessage = gamingServerResultWorkspaceUnavailableMessage(
            action = "verifying the original paid extension",
            safeNextStep = "It may already be confirmed; do not discard or charge it again until Gaming is refreshed.",
        )
        val refusedWorkspaceMessage = gamingServerResultWorkspaceUnavailableMessage(
            action = "saving the verified rejected extension",
            safeNextStep = "The server proved no charge was added, but the retained blocker remains on this tablet.",
        )
        val scopeLease = scopeLeaseOrError(workspaceMessage) ?: return
        busyStationId.value = action.serverSessionId
        error.value = null
        notice.value = null
        operations.launch(viewModelScope, onRejected = { if (busyStationId.value == action.serverSessionId) busyStationId.value = null; error.value = "Resolve the original till handover before continuing Gaming. Saved work is retained." }) {
            try {
                var retainedSnapshot: LocalGamingPackageExtensionEntity? = null
                var retainedLedger: LocalGamingSessionActionEntity? = null
                val retainedSnapshotCommitted = appCtx.cacheIsolation.commitIfCurrentOrNotifyStale(
                    lease = scopeLease,
                    onStale = { error.value = workspaceMessage },
                ) {
                    retainedSnapshot = db.gamingDao().packageExtensionAction(actionId)
                    retainedLedger = db.gamingDao().sessionAction(actionId)
                }
                if (!retainedSnapshotCommitted) {
                    return@launch
                }
                val retained = retainedSnapshot
                val capturedAction = retainedLedger
                if (
                    retained == null || retained.state != GamingPackageExtensionState.REJECTED ||
                    retained.serverSessionId != action.serverSessionId || retained.shiftId != action.shiftId ||
                    capturedAction?.actionType != GamingSessionActionType.EXTEND ||
                    capturedAction.actionId != retained.actionId
                ) {
                    error.value = "The saved extension changed state and was kept. Refresh Gaming before continuing."
                    return@launch
                }

                try {
                    val replayed = gamingApi.extendWithPackage(
                        id = retained.serverSessionId,
                        body = retained.toPackageExtendBody(capturedAction.expectedBillingRevision),
                        key = retained.actionId,
                        provenance = outboxProvenanceHeaders(
                            retained.createdAtMillis,
                            retained.actionId,
                        ),
                    )
                    if (replayed.id != retained.serverSessionId || replayed.shiftId != retained.shiftId) {
                        throw IllegalStateException("Paid-extension replay returned a different session")
                    }
                    var confirmed = false
                    val confirmationCommitted = appCtx.cacheIsolation.commitIfCurrentOrNotifyStale(
                        lease = scopeLease,
                        onStale = { error.value = postRequestWorkspaceMessage },
                    ) {
                        db.withTransaction {
                            confirmed = db.gamingDao()
                                .markPackageExtensionConfirmed(retained.actionId) == 1
                            if (confirmed) {
                                db.gamingDao().markSessionActionConfirmed(
                                    retained.actionId,
                                    System.currentTimeMillis(),
                                )
                            }
                        }
                    }
                    if (!confirmationCommitted) {
                        return@launch
                    }
                    if (!confirmed) {
                        error.value =
                            "The original charge was confirmed, but this tablet could not store the receipt state. Do not discard it; refresh Gaming."
                        return@launch
                    }
                    notice.value =
                        "The original paid extension was confirmed by the server. It was not discarded or charged again."
                    try {
                        appCtx.sync.refresh("gaming")
                        GamingAlarmReconciler.reconcile(appCtx)
                    } catch (_: Exception) {
                        // Confirmation is already durable. The normal realtime
                        // or screen refresh can repair presentation later.
                    }
                } catch (failure: ApiException) {
                    if (failure.mustPreserveOutbox) {
                        val failureStateCommitted = appCtx.cacheIsolation.commitIfCurrentOrNotifyStale(
                            lease = scopeLease,
                            onStale = { error.value = postRequestWorkspaceMessage },
                        ) {
                            db.withTransaction {
                                val message = packageExtensionFailureMessageForRecovery(failure)
                                db.gamingDao().markPackageExtensionAmbiguous(retained.actionId, message)
                                db.gamingDao().markSessionActionAmbiguous(retained.actionId, message)
                            }
                        }
                        if (!failureStateCommitted) return@launch
                        error.value =
                            "The original charge may have committed. It is retained for exact replay and cannot be discarded."
                        return@launch
                    }
                    if (!failure.provesPackageExtensionUncharged()) {
                        error.value =
                            "The server did not provide safe proof that this charge was refused. Nothing was discarded: ${failure.message ?: "refresh your access and try again."}"
                        return@launch
                    }

                    val authoritative = try {
                        gamingApi.session(retained.serverSessionId)
                    } catch (lookupFailure: Exception) {
                        error.value =
                            "The original request was refused, but the exact server session could not be verified. The blocker was kept."
                        return@launch
                    }
                    if (
                        authoritative.id != retained.serverSessionId ||
                        authoritative.shiftId != retained.shiftId
                    ) {
                        error.value =
                            "The exact server session did not match this saved extension. The blocker was kept for manager review."
                        return@launch
                    }
                    var discarded = false
                    val discardCommitted = appCtx.cacheIsolation.commitIfCurrentOrNotifyStale(
                        lease = scopeLease,
                        onStale = { error.value = refusedWorkspaceMessage },
                    ) {
                        discarded = db.gamingDao().discardRejectedPackageExtension(
                            actionId = retained.actionId,
                            reason = normalizedReason,
                            resolvedAtMillis = System.currentTimeMillis(),
                        ) == 1
                    }
                    if (!discardCommitted) {
                        return@launch
                    }
                    if (!discarded) {
                        error.value =
                            "The verified rejected extension changed state and was kept. Refresh Gaming before continuing."
                        return@launch
                    }
                    notice.value =
                        "The server definitively refused the original extension. No charge was added; the resolution reason was retained."
                    try {
                        appCtx.sync.refresh("gaming")
                    } catch (_: Exception) {
                        // The retained terminal state is authoritative for the
                        // local blocker; a later refresh repairs the board.
                    }
                }
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (_: Exception) {
                val failureStateCommitted = appCtx.cacheIsolation.commitIfCurrentOrNotifyStale(
                    lease = scopeLease,
                    onStale = { error.value = postRequestWorkspaceMessage },
                ) {
                    db.gamingDao().markPackageExtensionAmbiguous(
                        actionId,
                        "The original extension replay ended without a verifiable response.",
                    )
                }
                if (!failureStateCommitted) return@launch
                error.value =
                    "The original charge could not be verified. It is retained for exact replay and cannot be discarded."
            } finally {
                busyStationId.value = null
            }
        }
    }

    fun pauseSession(session: GameSession, reason: String) = changePauseState(session, true, reason)

    fun resumeSession(session: GameSession) = changePauseState(session, false, "Continue session")

    private fun changePauseState(session: GameSession, pause: Boolean, reason: String) {
        if (!requireNoSequencedSessionActions(session, if (pause) "pausing" else "resuming")) return
        pauseActionError(session, pause, reason)?.let {
            error.value = it
            return
        }
        val expectedVersion = requireNotNull(session.pauseVersion)
        val operation = if (pause) "pause" else "resume"
        val actionId = UUID.randomUUID().toString()
        runDirectSessionMutation(
            session = session,
            action = if (pause) "pausing it" else "resuming it",
            successMessage = if (pause) {
                "Session paused on the server. Connected devices will receive the paused clock and alarm state."
            } else {
                "Session resumed. The server updated its remaining time without changing the package price."
            },
        ) {
            val body = SessionPauseBody(reason.trim(), expectedVersion)
            // Per-tap key avoids collisions between employees. The captured
            // expected version also refuses duplicate stale taps after a lost response.
            val key = "gaming-$operation:$actionId"
            if (pause) gamingApi.pause(session.id, body, key) else gamingApi.resume(session.id, body, key)
        }
    }

    fun transfer(session: GameSession, target: Station) {
        if (!requireNoSequencedSessionActions(session, "transferring the session")) return
        val source = state.value.stations.firstOrNull { it.id == session.stationId }
        if (
            source == null || !target.isActive || source.id == target.id || source.type != target.type ||
            state.value.activeFor(target.id) != null
        ) {
            error.value = "That station is not an available transfer target. Refresh Gaming and choose again."
            return
        }
        // A route tuple is not an action identity: A→B, B→A, then A→B is a
        // legitimate third transfer. Give every employee tap its own replay key.
        val actionId = UUID.randomUUID().toString()
        runDirectSessionMutation(
            session = session,
            action = "transferring it",
            successMessage = "Session transferred to ${target.name} without changing its locked price.",
        ) {
            gamingApi.transfer(
                id = session.id,
                body = session.transferBody(target.id),
                key = "gaming-transfer:$actionId",
            )
        }
    }

    fun repairMissingBilling(session: GameSession, amountMinor: Long, reason: String) {
        if (!access.canReconcileLegacySessions) {
            error.value = "Only the protected owner can repair a missing gaming bill."
            return
        }
        if (!requireIdle()) return
        if (!requireNoPackageExtension(session, "repairing billing")) return
        if (!requireNoSessionAddonActions(session, "repairing billing")) return
        if (session.status != "ended" || session.orderId != null || session.amountMinor != null) {
            error.value = "This session no longer has missing billing. Refresh Gaming before repairing it."
            return
        }
        if (amountMinor < 0L) {
            error.value = "The verified bill amount cannot be negative."
            return
        }
        val normalizedReason = reason.trim()
        if (normalizedReason.length !in 3..500) {
            error.value = "Enter a billing repair reason between 3 and 500 characters."
            return
        }
        if (!appCtx.connectivity.online.value) {
            error.value = "Billing repair needs an internet connection. Reconnect, verify the record, then try again."
            return
        }
        val workspaceMessage = gamingWorkspaceUnavailableMessage(
            action = "the billing repair could start",
            preservedState = "No repair request was sent and the missing bill remains unchanged.",
        )
        val postRequestWorkspaceMessage = gamingServerResultWorkspaceUnavailableMessage(
            action = "repairing the missing bill",
            safeNextStep = "The repair may already be recorded; do not enter another amount before refreshing Gaming.",
        )
        val scopeLease = scopeLeaseOrError(workspaceMessage) ?: return
        val actionId = UUID.randomUUID().toString()
        busyStationId.value = session.stationId
        error.value = null
        notice.value = null
        operations.launch(viewModelScope, onRejected = { if (busyStationId.value == session.stationId) busyStationId.value = null; error.value = "Resolve the original till handover before continuing Gaming. Saved work is retained." }) {
            try {
                val repaired = gamingApi.repairBilling(
                    id = session.id,
                    body = SessionBillingRepairBody(
                        expectedAmountMinor = JsonNull,
                        amountMinor = amountMinor,
                        reason = normalizedReason,
                    ),
                    key = "gaming-billing-repair:$actionId",
                )
                val scopeStillCurrent = appCtx.cacheIsolation.commitIfCurrentOrNotifyStale(
                    lease = scopeLease,
                    onStale = { error.value = postRequestWorkspaceMessage },
                ) {
                    val cache = repaired.toCacheEntity()
                    db.gamingDao().upsertAuthoritativeSession(cache)
                }
                if (scopeStillCurrent) {
                    reconciled()
                    notice.value = "Missing billing repaired to ${amountMinor.asRupees()}. Review it before sending to POS."
                }
            } catch (e: ApiException) {
                error.value = if (e.isAmbiguous) {
                    "The repair response was lost. Do not enter another amount; refresh Gaming to confirm the audited result."
                } else {
                    e.message ?: "The server refused this billing repair. Refresh and verify the session record."
                }
            } catch (_: Exception) {
                error.value = "Billing repair could not be confirmed. Do not retry until Gaming has been refreshed."
            } finally {
                busyStationId.value = null
            }
        }
    }

    private fun runDirectSessionMutation(
        session: GameSession,
        action: String,
        successMessage: String,
        request: suspend () -> GameSession,
    ) {
        if (!requireWrite() || !requireIdle()) return
        if (session.status !in setOf("active", "paused")) {
            error.value = "This session is no longer running. Refresh Gaming before $action."
            return
        }
        if (!requireNoPackageExtension(session, action)) return
        if (!requireCurrentShiftSession(session, action)) return
        if (!appCtx.connectivity.online.value) {
            error.value = "This change needs an internet connection to prevent conflicts with another tablet. Reconnect, then try again."
            return
        }
        val scopeLease = appCtx.cacheIsolation.currentLease() ?: run {
            error.value = "This account session changed. Sign in again before $action."
            return
        }
        busyStationId.value = session.stationId
        error.value = null
        notice.value = null
        operations.launch(viewModelScope, onRejected = { if (busyStationId.value == session.stationId) busyStationId.value = null; error.value = "Resolve the original till handover before continuing Gaming. Saved work is retained." }) {
            try {
                // Flow-backed button state normally closes this path as soon
                // as an action is captured. Recheck Room immediately before
                // the request so a rapid Pause/Resume/transfer tap cannot race
                // that emission and overtake older clock or billing evidence.
                val unresolved = db.gamingDao().unresolvedSessionActionCount(session.id)
                if (unresolved > 0) {
                    error.value = sequencedGamingActionBlockMessage(unresolved, action)
                    return@launch
                }
                val updated = request()
                if (
                    storeRunningResponse(
                        scopeLease = scopeLease,
                        updated = updated,
                        onStale = {
                            error.value = gamingServerResultWorkspaceUnavailableMessage(
                                action = action,
                                safeNextStep = "The change may already be complete; review the current station before acting again.",
                            )
                        },
                    )
                ) {
                    reconciled()
                    notice.value = successMessage
                }
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (e: ApiException) {
                val baseMessage = if (e.isAmbiguous) {
                    "The server response was lost, so this change is not confirmed. Refresh Gaming before trying again."
                } else {
                    e.message ?: "The server refused this gaming change. Refresh and try again."
                }
                error.value = if (e.status == 409) {
                    when (val refreshed = appCtx.sync.refresh("gaming")) {
                        is ResourceRefreshResult.Refreshed ->
                            "$baseMessage Gaming was refreshed; review the current station before acting again."
                        is ResourceRefreshResult.Failed ->
                            "$baseMessage The automatic refresh also failed: ${refreshed.userMessage}"
                        is ResourceRefreshResult.Skipped ->
                            "$baseMessage This account could not refresh Gaming automatically."
                    }
                } else {
                    baseMessage
                }
            } catch (_: Exception) {
                error.value = "This gaming change could not be confirmed. It may already be saved. Refresh Gaming and review the session before trying again."
            } finally {
                busyStationId.value = null
            }
        }
    }

    private suspend fun storeRunningResponse(
        scopeLease: CacheScopeLease,
        updated: GameSession,
        onStale: () -> Unit,
    ): Boolean = appCtx.cacheIsolation.commitIfCurrentOrNotifyStale(
        lease = scopeLease,
        onStale = onStale,
    ) {
        val cache = updated.toCacheEntity()
        db.withTransaction {
            db.gamingDao().upsertSessionCache(listOf(cache))
            db.gamingDao().updateRunningLocalSnapshot(
                serverId = updated.id,
                stationId = updated.stationId,
                shiftId = updated.shiftId,
                status = updated.status,
                timerMinutes = updated.timerMinutes,
                timerEndsAtMillis = cache.timerEndsAtMillis,
                amountMinor = updated.amountMinor,
                ratePerHourMinor = updated.ratePerHourMinor,
                packageId = updated.packageId,
                billingMode = updated.billingMode,
                packagePriceMinor = updated.packagePriceMinorSnapshot,
                packageDurationMinutes = updated.packageDurationMinutesSnapshot,
                packageVariant = updated.packageVariantSnapshot,
                packageStationTypeSnapshot = updated.packageStationTypeSnapshot,
                packagePricingTierSnapshot = updated.packagePricingTierSnapshot,
                extraControllers = updated.extraControllers,
            )
        }
        GamingAlarmReconciler.reconcile(appCtx)
    }

    fun reconcileToPos(session: GameSession, reason: String) {
        if (!access.canReconcileLegacySessions) {
            error.value = "Only a protected owner can reconcile a session from a closed shift."
            return
        }
        if (!session.canSendToPos(state.value.hasActiveAddons(session)) || !requireIdle()) return
        if (!requireNoPackageExtension(session, "reconciling the bill to POS")) return
        if (!requireNoSessionAddonActions(session, "reconciling the bill to POS")) return
        val targetShiftId = state.value.activeShiftId
        if (targetShiftId == null) {
            error.value = "Open the receiving POS shift before reconciling this session."
            return
        }
        val normalizedReason = reason.trim()
        if (normalizedReason.length !in 3..500) {
            error.value = "Enter a reconciliation reason between 3 and 500 characters."
            return
        }
        if (!appCtx.connectivity.online.value) {
            error.value = "Reconciliation needs an internet connection. Reconnect, then try again."
            return
        }
        val workspaceMessage = gamingWorkspaceUnavailableMessage(
            action = "the closed-shift POS reconciliation could start",
            preservedState = "No reconciliation request was sent and the ended bill remains in Gaming.",
        )
        val postRequestWorkspaceMessage = gamingServerResultWorkspaceUnavailableMessage(
            action = "reconciling this bill to POS",
            safeNextStep = "It may already be linked; do not create another bill before reviewing Gaming and POS.",
        )
        val scopeLease = scopeLeaseOrError(workspaceMessage) ?: return
        busyStationId.value = session.stationId
        error.value = null
        notice.value = null
        operations.launch(viewModelScope, onRejected = { if (busyStationId.value == session.stationId) busyStationId.value = null; error.value = "Resolve the original till handover before continuing Gaming. Saved work is retained." }) {
            try {
                val result = gamingApi.reconcileToPos(
                    session.id,
                    SessionReconcileBody(targetShiftId, normalizedReason),
                )
                if (appCtx.cacheIsolation.commitIfCurrentOrNotifyStale(
                        lease = scopeLease,
                        onStale = { error.value = postRequestWorkspaceMessage },
                    ) {
                        db.withTransaction {
                            db.gamingDao().localSessionByEitherId(session.id)?.let { local ->
                                db.gamingDao().markSessionSent(
                                    local.localId,
                                    result.orderId,
                                    result.amountMinor,
                                )
                            }
                            db.gamingDao().markCachedSessionSent(
                                session.id,
                                result.orderId,
                                result.amountMinor,
                            )
                        }
                    }
                ) {
                    reconciled()
                    notice.value = if (result.alreadyLinked) {
                        "This session was already reconciled and is available in POS."
                    } else {
                        "Session reconciled to the current shift and sent to POS."
                    }
                    appCtx.sync.requestSync()
                }
            } catch (e: ApiException) {
                error.value = if (e.isAmbiguous) {
                    "The reconciliation response was lost. Refresh Gaming and POS before retrying; the server will not create a duplicate."
                } else {
                    e.message ?: "The server refused this reconciliation."
                }
            } catch (_: Exception) {
                error.value = "Reconciliation could not be completed. Refresh Gaming and POS, then try again."
            } finally {
                busyStationId.value = null
            }
        }
    }

    fun prepareSessionVoid(session: GameSession) {
        if (!requireWrite() || !requireIdle()) return
        if (session.orderId != null) {
            prepareLinkedGamingVoid(session)
            return
        }
        if (!session.canCancelUnbilled()) {
            error.value = "Refresh Gaming before Void. The session is no longer in a cancellable state."
            return
        }
        state.value.cancellationBlockFor(
            session,
            access.canVoidUnlinkedSessionsAcrossShifts,
        )?.let { error.value = it; return }
        if (!requireNoSequencedSessionActions(session, "voiding the session")) return
        if (!requireNoPackageExtension(session, "voiding the session")) return
        if (!requireNoSessionAddonActions(session, "voiding the whole session")) return
        if (!manualAdmission.available()) {
            error.value = "Connect to the ERP backend before opening this audited Void review."
            return
        }
        val reviewLease = scopeLeaseOrError(
            "The workspace is unavailable. Sign in again before opening this Void review.",
        ) ?: return
        busyStationId.value = session.stationId
        error.value = null
        operations.launch(viewModelScope, onRejected = { if (busyStationId.value == session.stationId) busyStationId.value = null; error.value = "Resolve the original till handover before continuing Gaming. Saved work is retained." }) {
            try {
                val review = manualAdmission.execute(
                    operation = ManualBackendOperation.MANUAL_READ,
                    normal = { loadSessionVoidReview(gamingApi, session, reviewLease) },
                    direct = {
                        loadSessionVoidReview(
                            ApiClient.createManualDirectApi(GamingApi::class.java),
                            session,
                            reviewLease,
                        )
                    },
                )
                appCtx.cacheIsolation.commitIfCurrent(reviewLease) {
                    sessionVoidAttemptOwner.set(null)
                    _sessionVoidReview.value = review
                }
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (failure: Exception) {
                appCtx.cacheIsolation.commitIfCurrent(reviewLease) {
                    error.value = failure.message ?: "The server could not prepare this Void review."
                }
            } finally {
                appCtx.cacheIsolation.commitIfCurrent(reviewLease) {
                    if (busyStationId.value == session.stationId) busyStationId.value = null
                }
            }
        }
    }

    private suspend fun loadSessionVoidReview(
        api: GamingApi,
        original: GameSession,
        scopeLease: CacheScopeLease,
    ): SessionVoidReviewUi {
        val current = api.session(original.id)
        check(current.matchesCancellationIdentity(original.id, original) && current.canCancelUnbilled()) {
            "The session changed. Refresh Gaming before Void."
        }
        check(current.orderId == null) { "This session has reached POS. Use the Owner POS Void review." }
        val addons = api.sessionAddons(current.id).filter { it.voidedAt == null }
        val targets = if (addons.isEmpty()) emptyList() else api.voidRetentionTargets(current.id)
        retainedAddonTargetListError(targets)?.takeIf { addons.isNotEmpty() }?.let {
            throw IllegalStateException(it)
        }
        return SessionVoidReviewUi(current, addons, targets, scopeLease)
    }

    fun dismissSessionVoidReview() {
        _sessionVoidReview.value = null
        sessionVoidAttemptOwner.set(null)
    }

    fun confirmSessionVoid(
        review: SessionVoidReviewUi,
        reason: String,
        retainedTargetShiftId: String?,
        onRetainedOrderReady: (String) -> Unit = {},
    ) {
        if (!requireWrite() || !requireIdle()) return
        if (_sessionVoidReview.value !== review) {
            error.value = "This Void review is stale. Open it again from Gaming."
            return
        }
        val normalizedReason = reason.trim()
        if (normalizedReason.length > 500) {
            error.value = "Void reason must be 500 characters or fewer."
            return
        }
        if (normalizedReason.isEmpty() && review.session.requiresVoidReason(System.currentTimeMillis())) {
            error.value = "Enter a reason before voiding this session."
            return
        }
        val target = retainedTargetShiftId?.let { id ->
            review.eligibleTargets.singleOrNull { it.shiftId == id }
        }
        if (review.activeAddons.isNotEmpty() && target == null) {
            error.value = "Choose the exact open shift that will retain the consumed item bill."
            return
        }
        if (review.activeAddons.isEmpty() && retainedTargetShiftId != null) {
            error.value = "This session has no consumed items to retain on a POS shift."
            return
        }
        val confirmLease = appCtx.cacheIsolation.currentLease()
        val leaseError = if (confirmLease == null) {
            "The workspace is unavailable. Sign in again before confirming this Void."
        } else {
            voidActionLeaseError(review.scopeLease, confirmLease)
        }
        if (leaseError != null) {
            error.value = leaseError
            return
        }
        val proposedAttempt = runCatching {
            sessionVoidAttempt(review, normalizedReason, target?.shiftId, requireNotNull(confirmLease))
        }.getOrElse { failure ->
            error.value = failure.message ?: "This Void review is no longer valid."
            return
        }
        val attempt = runCatching {
            retainExactSessionVoidAttempt(sessionVoidAttemptOwner, proposedAttempt)
        }.getOrElse { failure ->
            error.value = failure.message
            return
        }
        busyStationId.value = review.session.stationId
        error.value = null
        operations.launch(viewModelScope, onRejected = { if (busyStationId.value == review.session.stationId) busyStationId.value = null; error.value = "Resolve the original till handover before continuing Gaming. Saved work is retained." }) {
            try {
                val cancelled = manualAdmission.execute(
                    operation = ManualBackendOperation.DIRECT_AUDITED_MUTATION,
                    normal = { executeSessionVoid(gamingApi, review, attempt) },
                    direct = {
                        executeSessionVoid(
                            ApiClient.createManualDirectApi(GamingApi::class.java),
                            review,
                            attempt,
                        )
                    },
                )
                check(appCtx.cacheIsolation.currentLease() == attempt.scopeLease) {
                    "The workspace changed after Void."
                }
                val (_, retainedOrder) = manualAdmission.execute(
                    operation = ManualBackendOperation.MANUAL_READ,
                    normal = {
                        loadVerifiedSessionVoidResult(attempt, cancelled, ApiClient.api::order)
                    },
                    direct = {
                        loadVerifiedSessionVoidResult(
                            attempt,
                            cancelled,
                            ApiClient.createManualDirectApi(ErpApi::class.java)::order,
                        )
                    },
                )
                appCtx.cacheIsolation.commitIfCurrentOrNotifyStale(attempt.scopeLease, onStale = {}) {
                        db.withTransaction {
                            db.gamingDao().upsertAuthoritativeSession(cancelled.toCacheEntity())
                            retainedOrder?.let { db.heldOrderDao().upsertAll(listOf(it.toHeldOrderCache())) }
                        }
                        GamingAlarmReconciler.reconcile(appCtx)
                        _sessionVoidReview.compareAndSet(review, null)
                        sessionVoidAttemptOwner.compareAndSet(attempt, null)
                        reconciled()
                        notice.value = if (retainedOrder == null) {
                            "Session voided. No POS bill was created."
                        } else {
                            "Session voided. Consumed items remain payable in POS for ${retainedOrder.totalMinor.asRupees()}."
                        }
                        retainedOrder?.id?.let(onRetainedOrderReady)
                }
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (failure: ApiException) {
                appCtx.cacheIsolation.commitIfCurrent(attempt.scopeLease) {
                    error.value = if (failure.isAmbiguous) {
                        "The Void result is uncertain. Keep this exact review open and retry only after refreshing the session."
                    } else {
                        "Void was refused: ${failure.message ?: "the reviewed session changed."}"
                    }
                }
            } catch (failure: Exception) {
                appCtx.cacheIsolation.commitIfCurrent(attempt.scopeLease) {
                    error.value = failure.message ?: "Void was not confirmed; the review and add-ons were preserved."
                }
            } finally {
                appCtx.cacheIsolation.commitIfCurrent(attempt.scopeLease) {
                    if (busyStationId.value == review.session.stationId) busyStationId.value = null
                }
            }
        }
    }

    private suspend fun executeSessionVoid(
        api: GamingApi,
        review: SessionVoidReviewUi,
        attempt: SessionVoidAttempt,
    ): GameSession = executeSessionVoidAttempt(
        review = review,
        attempt = attempt,
        currentLease = appCtx.cacheIsolation::currentLease,
        loadSession = api::session,
        loadAddons = api::sessionAddons,
        loadTargets = api::voidRetentionTargets,
        cancel = { id, body, key -> api.cancel(id, body, key) },
    )

    private fun prepareLinkedGamingVoid(session: GameSession) {
        if (!access.canVoidPosLinkedSessions) {
            error.value = "Only an Owner with Gaming write and POS void access can review a POS-linked Gaming Void."
            return
        }
        if (session.status != "ended" || session.amountMinor == null || session.orderId.isNullOrBlank()) {
            error.value = "Refresh Gaming before opening the Owner POS Void review."
            return
        }
        if (!manualAdmission.available()) {
            error.value = "Connect to the ERP backend before reserving this bill for review."
            return
        }
        val reviewLease = scopeLeaseOrError(
            "The workspace is unavailable. Sign in again before opening the Owner POS Void review.",
        ) ?: return
        busyStationId.value = session.stationId
        error.value = null
        operations.launch(viewModelScope, onRejected = { if (busyStationId.value == session.stationId) busyStationId.value = null; error.value = "Resolve the original till handover before continuing Gaming. Saved work is retained." }) {
            var claimToken: String? = null
            try {
                check(db.heldOrderDao().paymentForTarget(requireNotNull(session.orderId)) == null) {
                    "A payment attempt already exists for this bill. Reconcile it in POS instead of voiding."
                }
                val checkoutClient = CheckoutClientInstancePolicy.requireStable(
                    appCtx.updateTelemetry.installation.installationId(),
                )
                val review = manualAdmission.execute(
                    operation = ManualBackendOperation.DIRECT_AUDITED_MUTATION,
                    normal = {
                        loadLinkedGamingVoidReview(
                            gamingApi,
                            ApiClient.api,
                            session,
                            checkoutClient,
                            reviewLease,
                        )
                    },
                    direct = {
                        loadLinkedGamingVoidReview(
                            ApiClient.createManualDirectApi(GamingApi::class.java),
                            ApiClient.createManualDirectApi(ErpApi::class.java),
                            session,
                            checkoutClient,
                            reviewLease,
                        )
                    },
                )
                claimToken = review.claimToken
                appCtx.cacheIsolation.commitIfCurrent(reviewLease) {
                    linkedGamingVoidAttemptOwner.set(null)
                    _linkedGamingVoidReview.value = review
                    reconciled()
                }
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (failure: Exception) {
                if (appCtx.cacheIsolation.currentLease() == reviewLease) {
                    claimToken?.let { releaseGamingVoidClaimBestEffort(requireNotNull(session.orderId), it) }
                    appCtx.cacheIsolation.commitIfCurrent(reviewLease) {
                        error.value = failure.message ?: "The Owner POS Void review could not be prepared."
                    }
                }
            } finally {
                appCtx.cacheIsolation.commitIfCurrent(reviewLease) {
                    if (busyStationId.value == session.stationId) busyStationId.value = null
                }
            }
        }
    }

    private suspend fun loadLinkedGamingVoidReview(
        gaming: GamingApi,
        pos: ErpApi,
        original: GameSession,
        checkoutClient: String,
        scopeLease: CacheScopeLease,
    ): LinkedGamingVoidReviewUi {
        val current = gaming.session(original.id)
        val orderId = requireNotNull(current.orderId) { "This session is no longer linked to POS." }
        check(current.matchesCancellationIdentity(current.id, original) && current.status == "ended") {
            "The Gaming session changed. Refresh before Owner Void."
        }
        val order = pos.order(orderId)
        linkedGamingVoidReviewOrderError(order, orderId)?.let { throw IllegalStateException(it) }
        val addons = gaming.sessionAddons(current.id).filter { it.voidedAt == null }
        linkedGamingVoidReviewCohortError(order, addons)?.let { throw IllegalStateException(it) }
        val requestStarted = SystemClock.elapsedRealtime()
        val claim = pos.acquireCheckoutClaim(orderId, checkoutClient)
        val confirmationWindow = validateAcquiredGamingVoidClaim(
            order = order,
            claim = claim,
            scopeLease = scopeLease,
            requestStartedElapsedMillis = requestStarted,
            nowElapsedMillis = SystemClock.elapsedRealtime(),
            currentLease = appCtx.cacheIsolation::currentLease,
            release = { id, token -> pos.releaseCheckoutClaim(id, token) },
        )
        val originalBinding = requireNotNull(kotlinx.coroutines.currentCoroutineContext()[cloud.dcompany.erp.core.handover.OperationDispatchContext]?.binding)
        appCtx.idleCheckoutClaims.remember(originalBinding, order.id, claim.claimToken)
        return LinkedGamingVoidReviewUi(current, order, addons, claim.claimToken, confirmationWindow, scopeLease)
    }

    fun dismissLinkedGamingVoidReview() {
        val review = takeLinkedGamingVoidReview() ?: return
        linkedGamingVoidAttemptOwner.set(null)
        if (appCtx.cacheIsolation.currentLease() == review.scopeLease) {
            operations.launch(viewModelScope, onRejected = { error.value = "Resolve the original till handover before continuing Gaming. Saved work is retained." }) { releaseGamingVoidClaimBestEffort(review.order.id, review.claimToken) }
        }
    }

    private fun clearLinkedGamingVoidReview(review: LinkedGamingVoidReviewUi): Boolean {
        if (!_linkedGamingVoidReview.compareAndSet(review, null)) return false
        originalOperation?.let { appCtx.idleCheckoutClaims.markAbandoned(it.authority.scope, review.order.id, review.claimToken) }
        return true
    }

    private fun takeLinkedGamingVoidReview(): LinkedGamingVoidReviewUi? {
        while (true) {
            val review = _linkedGamingVoidReview.value ?: return null
            if (clearLinkedGamingVoidReview(review)) return review
        }
    }

    fun confirmLinkedGamingVoid(
        review: LinkedGamingVoidReviewUi,
        reason: String,
        onRetainedOrderReady: (String) -> Unit = {},
    ) {
        if (!requireWrite() || !access.canVoidPosLinkedSessions || !requireIdle()) return
        if (_linkedGamingVoidReview.value !== review) {
            error.value = "This Owner POS Void review is stale. Open it again."
            return
        }
        val normalized = reason.trim()
        if (normalized.isEmpty() || normalized.length > 500) {
            error.value = "Enter a Void reason of 500 characters or fewer."
            return
        }
        val confirmLease = appCtx.cacheIsolation.currentLease()
        val leaseError = if (confirmLease == null) {
            "The workspace is unavailable. Sign in again before confirming Owner Void."
        } else {
            voidActionLeaseError(review.scopeLease, confirmLease)
        }
        if (leaseError != null) {
            error.value = leaseError
            return
        }
        val proposedAttempt = runCatching {
            linkedGamingVoidAttempt(review, normalized, requireNotNull(confirmLease))
        }.getOrElse { failure ->
            error.value = failure.message ?: "The Owner POS Void review is incomplete."
            return
        }
        val attempt = runCatching {
            retainExactLinkedGamingVoidAttempt(linkedGamingVoidAttemptOwner, proposedAttempt)
        }.getOrElse { failure ->
            error.value = failure.message
            return
        }
        busyStationId.value = review.session.stationId
        error.value = null
        operations.launch(viewModelScope, onRejected = { if (busyStationId.value == review.session.stationId) busyStationId.value = null; error.value = "Resolve the original till handover before continuing Gaming. Saved work is retained." }) {
            try {
                val response = manualAdmission.execute(
                    operation = ManualBackendOperation.DIRECT_AUDITED_MUTATION,
                    normal = { executeLinkedGamingVoid(gamingApi, attempt) },
                    direct = {
                        executeLinkedGamingVoid(
                            ApiClient.createManualDirectApi(GamingApi::class.java),
                            attempt,
                        )
                    },
                )
                check(appCtx.cacheIsolation.currentLease() == attempt.scopeLease) {
                    "The workspace changed after Owner Void."
                }
                val (session, retainedOrder) = manualAdmission.execute(
                    operation = ManualBackendOperation.MANUAL_READ,
                    normal = { loadLinkedGamingVoidResult(gamingApi, ApiClient.api, response, attempt) },
                    direct = {
                        loadLinkedGamingVoidResult(
                            ApiClient.createManualDirectApi(GamingApi::class.java),
                            ApiClient.createManualDirectApi(ErpApi::class.java),
                            response,
                            attempt,
                        )
                    },
                )
                appCtx.cacheIsolation.commitIfCurrentOrNotifyStale(attempt.scopeLease, onStale = {}) {
                        db.withTransaction {
                            db.gamingDao().upsertAuthoritativeSession(session.toCacheEntity())
                            if (retainedOrder == null) db.heldOrderDao().deleteById(review.order.id)
                            else db.heldOrderDao().upsertAll(listOf(retainedOrder.toHeldOrderCache()))
                        }
                        GamingAlarmReconciler.reconcile(appCtx)
                        clearLinkedGamingVoidReview(review)
                        linkedGamingVoidAttemptOwner.compareAndSet(attempt, null)
                        reconciled()
                        notice.value = if (retainedOrder == null) {
                            "Gaming charge voided. The empty unpaid order is closed."
                        } else {
                            "Gaming charge voided. ${response.retainedAddonCount} consumed item" +
                                "${if (response.retainedAddonCount == 1) "" else "s"} remain payable " +
                                "on the same POS bill for ${response.retainedTotalMinor.asRupees()}."
                        }
                        retainedOrder?.id?.let(onRetainedOrderReady)
                }
            } catch (cancelled: CancellationException) {
                throw cancelled
            } catch (failure: ApiException) {
                appCtx.cacheIsolation.commitIfCurrent(attempt.scopeLease) {
                    error.value = if (failure.isAmbiguous) {
                        "The Owner Void result is uncertain. Keep this exact review open; retrying reuses the same audited request."
                    } else {
                        "Owner Void was refused: ${failure.message ?: "the reviewed bill changed."} Refresh or dismiss this review explicitly."
                    }
                }
            } catch (failure: Exception) {
                appCtx.cacheIsolation.commitIfCurrent(attempt.scopeLease) {
                    error.value = failure.message ?: "Owner Void was not confirmed; the exact review was preserved."
                }
            } finally {
                appCtx.cacheIsolation.commitIfCurrent(attempt.scopeLease) {
                    if (busyStationId.value == review.session.stationId) busyStationId.value = null
                }
            }
        }
    }

    private suspend fun executeLinkedGamingVoid(
        api: GamingApi,
        attempt: LinkedGamingVoidAttempt,
    ): GamingOrderVoidRead = executeLinkedGamingVoidAttempt(
        attempt = attempt,
        currentLease = appCtx.cacheIsolation::currentLease,
        loadSession = api::session,
        hasPendingPayment = { orderId -> db.heldOrderDao().paymentForTarget(orderId) != null },
        postVoid = api::voidLinkedOrder,
    )

    private suspend fun loadLinkedGamingVoidResult(
        gaming: GamingApi,
        pos: ErpApi,
        response: GamingOrderVoidRead,
        attempt: LinkedGamingVoidAttempt,
    ): Pair<GameSession, Order?> = loadVerifiedLinkedGamingVoidResult(
        attempt = attempt,
        response = response,
        loadSession = gaming::session,
        loadOrder = pos::order,
    )

    private suspend fun releaseGamingVoidClaimBestEffort(orderId: String, token: String) {
        originalOperation?.let { appCtx.idleCheckoutClaims.markAbandoned(it.authority.scope, orderId, token) }
        runCatching {
            manualAdmission.execute(
                operation = ManualBackendOperation.DIRECT_AUDITED_MUTATION,
                normal = { ApiClient.api.releaseCheckoutClaim(orderId, token) },
                direct = { ApiClient.createManualDirectApi(ErpApi::class.java).releaseCheckoutClaim(orderId, token) },
            )
            kotlinx.coroutines.currentCoroutineContext()[cloud.dcompany.erp.core.handover.OperationDispatchContext]?.binding?.let { original ->
                appCtx.idleCheckoutClaims.forgetExact(original.authority.scope, orderId, token)
            }
        }
    }

    fun dismissError() { error.value = null }
    /** A cancelled older snackbar must never clear a newer action result. */
    fun dismissNotice(expected: String) {
        notice.compareAndSet(expected, null)
    }
}

internal fun projectPendingGamingSessionActions(
    session: GameSession,
    actions: List<LocalGamingSessionActionEntity>,
): GameSession {
    if (session.status == "start_failed" && session.localState == GamingSessionState.START_REJECTED) {
        return session
    }
    var projected = session
    actions.asSequence()
        .filter {
            it.state in setOf(GamingSessionActionState.PENDING, GamingSessionActionState.AMBIGUOUS) &&
                (it.serverSessionId == session.id || it.sessionKey == session.id)
        }
        .sortedBy(LocalGamingSessionActionEntity::sequence)
        .forEach { action ->
            when (action.actionType) {
                GamingSessionActionType.AMEND -> {
                    val originalBase = projected.packagePriceMinorSnapshot ?: return@forEach
                    val targetPrice = action.expectedPackagePriceMinor ?: return@forEach
                    val targetMinutes = action.expectedPackageDurationMinutes ?: return@forEach
                    val timerEndsAt = if (projected.pausedAt != null) null else runCatching {
                        Instant.parse(projected.startAt)
                            .plusMillis(Math.addExact(
                                Math.multiplyExact(targetMinutes.toLong(), 60_000L),
                                projected.completedPauseMillis(),
                            ))
                            .toString()
                    }.getOrNull()
                    projected = projected.copy(
                        timerMinutes = targetMinutes,
                        timerEndsAt = timerEndsAt,
                        amountMinor = (action.expectedSessionAmountMinor ?: projected.amountMinor ?: 0L) -
                            originalBase + targetPrice,
                        billingRevision = (action.expectedBillingRevision ?: projected.billingRevision) + 1,
                        effectivePackageId = action.packageId,
                        effectivePackagePriceMinor = targetPrice,
                        effectivePackageDurationMinutes = targetMinutes,
                        effectivePackageVariant = action.expectedPackageVariant,
                        effectivePackageStationType = projected.packageStationTypeSnapshot,
                        effectivePackagePricingTier = projected.packagePricingTierSnapshot,
                    )
                }
                GamingSessionActionType.EXTEND -> projected = projected.copy(
                    timerMinutes = Math.addExact(
                        action.expectedSessionTimerMinutes ?: projected.timerMinutes ?: 0,
                        action.expectedPackageDurationMinutes ?: 0,
                    ),
                    amountMinor = Math.addExact(
                        action.expectedSessionAmountMinor ?: projected.amountMinor ?: 0L,
                        action.expectedPackagePriceMinor ?: 0L,
                    ),
                )
                GamingSessionActionType.PARTICIPANT_JOIN,
                GamingSessionActionType.PARTICIPANT_LEAVE,
                -> projected = projected.copy(
                    participantRevision = maxOf(
                        projected.participantRevision,
                        (action.expectedParticipantRevision ?: projected.participantRevision) + 1,
                    ),
                )
            }
        }
    return projected
}

internal fun GameSession.isLocallyPendingStart(): Boolean =
    status == "starting" && localState == GamingSessionState.START_PENDING

internal fun GameSession.isLocallyPendingPs5PackageStart(): Boolean =
    isLocallyPendingStart() && billingMode == "package" && pauseVersion == 0 &&
        packageStationTypeSnapshot == "ps5" && packagePricingTierSnapshot == "standard" &&
        packageVariantSnapshot in setOf("single", "dual") && hasLockedPackageExtensionSnapshot()

internal fun sequencedGamingActionBlockMessage(count: Int, action: String): String =
    "$count saved session action(s) must sync in order before $action. " +
        "This protects the captured play clock and billing revisions."

internal fun newGamingPackageStartError(
    station: Station,
    packageId: String?,
    selectedPackage: GamingPackage?,
): String? {
    if (packageId == null) return null
    if (
        selectedPackage == null || selectedPackage.kind != "base" ||
        selectedPackage.stationType != station.type || selectedPackage.code.isBlank() ||
        selectedPackage.pricingTier != "standard"
    ) {
        return "That package is no longer available for ${station.name}. Refresh Gaming and choose again."
    }
    return null
}

private fun GamingStationEntity.toStation() = Station(
    id = id,
    code = code,
    name = name,
    type = type,
    ratePerHourMinor = ratePerHourMinor,
    isActive = isActive,
)

private fun GamingPackageCacheEntity.toGamingPackage() = GamingPackage(
    id = id,
    code = code,
    stationType = stationType,
    pricingTier = pricingTier,
    variant = variant,
    includedPlayers = includedPlayers,
    maxPlayers = maxPlayers,
    kind = kind,
    name = name,
    durationMinutes = durationMinutes,
    priceMinor = priceMinor,
)

private fun Customer.toGamingCacheEntity() = cloud.dcompany.erp.core.db.CustomerCacheEntity(
    id = id,
    name = name,
    phone = phone,
    email = email,
    birthday = birthday,
    visitCount = visitCount,
    totalSpentMinor = totalSpentMinor,
    loyaltyPoints = loyaltyPoints,
    loyaltyProgramRevision = loyaltyProgramRevision,
    loyaltyPointValueMinor = loyaltyPointValueMinor,
    lifetimeGamingPointsEarned = lifetimeGamingPointsEarned,
    gamingRank = gamingRank,
    gamingRankFloor = gamingRankFloor,
    nextGamingRank = nextGamingRank,
    nextGamingRankFloor = nextGamingRankFloor,
    pointsToNextGamingRank = pointsToNextGamingRank,
    lastVisitAt = lastVisitAt,
    notes = notes,
)

internal fun GamingSessionCacheEntity.toGameSession() = GameSession(
    id = id,
    stationId = stationId,
    shiftId = shiftId,
    status = status,
    startAt = Instant.ofEpochMilli(startAtMillis).toString(),
    endAt = endAtMillis?.let { Instant.ofEpochMilli(it).toString() },
    timerMinutes = timerMinutes,
    timerEndsAt = timerEndsAtMillis?.let { Instant.ofEpochMilli(it).toString() },
    pausedAt = pausedAtMillis?.let { Instant.ofEpochMilli(it).toString() },
    pausedDurationMs = pausedDurationMs,
    pauseVersion = pauseVersion,
    pauseAvailable = pauseAvailable,
    lastPauseTransitionAt = lastPauseTransitionAtMillis?.let { Instant.ofEpochMilli(it).toString() },
    billableMinutes = billableMinutes,
    amountMinor = amountMinor,
    ratePerHourMinor = ratePerHourMinor,
    packageId = packageId,
    billingMode = billingMode,
    packagePriceMinorSnapshot = packagePriceMinorSnapshot,
    packageDurationMinutesSnapshot = packageDurationMinutesSnapshot,
    packageVariantSnapshot = packageVariantSnapshot,
    packageStationTypeSnapshot = packageStationTypeSnapshot,
    packagePricingTierSnapshot = packagePricingTierSnapshot,
    extraControllers = extraControllers,
    participantRevision = participantRevision,
    billingRevision = billingRevision,
    effectivePackageId = effectivePackageId,
    effectivePackagePriceMinor = effectivePackagePriceMinor,
    effectivePackageDurationMinutes = effectivePackageDurationMinutes,
    effectivePackageVariant = effectivePackageVariant,
    effectivePackageStationType = effectivePackageStationType,
    effectivePackagePricingTier = effectivePackagePricingTier,
    customerId = customerId,
    customerName = customerName,
    customerPhone = customerPhone,
    orderId = orderId,
    retainedAddonOrderId = retainedAddonOrderId,
    serverPlayElapsedMs = serverPlayElapsedMs,
    voidReasonRequired = voidReasonRequired,
)

/** Booked package players are immutable; late attendance fills the remaining places up to four. */
internal fun gamingBookedPlayerCount(session: GameSession): Int =
    (if ((session.effectivePackageVariant ?: session.packageVariantSnapshot) == "dual") 2 else 1) +
        session.extraControllers

internal fun gamingLateJoinHasCapacity(session: GameSession, activeLatePlayers: Int): Boolean {
    require(activeLatePlayers >= 0) { "Active late-player count cannot be negative" }
    return gamingBookedPlayerCount(session) + activeLatePlayers < 4
}

internal fun GameSession.toCacheEntity() = GamingSessionCacheEntity(
    id = id,
    stationId = stationId,
    shiftId = shiftId,
    status = status,
    startAtMillis = Instant.parse(startAt).toEpochMilli(),
    endAtMillis = endAt?.let { Instant.parse(it).toEpochMilli() },
    timerMinutes = timerMinutes,
    timerEndsAtMillis = timerEndsAt?.let { Instant.parse(it).toEpochMilli() },
    pausedAtMillis = pausedAt?.let { Instant.parse(it).toEpochMilli() },
    pausedDurationMs = completedPauseMillis(),
    pauseVersion = pauseVersion?.also { require(it >= 0) { "Invalid server pause version" } },
    pauseAvailable = pauseAvailable,
    lastPauseTransitionAtMillis = lastPauseTransitionAt?.let { Instant.parse(it).toEpochMilli() },
    billableMinutes = billableMinutes,
    amountMinor = amountMinor,
    ratePerHourMinor = ratePerHourMinor,
    packageId = packageId,
    billingMode = billingMode,
    packagePriceMinorSnapshot = packagePriceMinorSnapshot,
    packageDurationMinutesSnapshot = packageDurationMinutesSnapshot,
    packageVariantSnapshot = packageVariantSnapshot,
    packageStationTypeSnapshot = packageStationTypeSnapshot,
    packagePricingTierSnapshot = packagePricingTierSnapshot,
    extraControllers = extraControllers,
    participantRevision = participantRevision,
    billingRevision = billingRevision,
    effectivePackageId = effectivePackageId,
    effectivePackagePriceMinor = effectivePackagePriceMinor,
    effectivePackageDurationMinutes = effectivePackageDurationMinutes,
    effectivePackageVariant = effectivePackageVariant,
    effectivePackageStationType = effectivePackageStationType,
    effectivePackagePricingTier = effectivePackagePricingTier,
    customerId = customerId,
    customerName = customerName,
    customerPhone = customerPhone,
    orderId = orderId,
    retainedAddonOrderId = retainedAddonOrderId,
    serverPlayElapsedMs = serverPlayElapsedMs,
    voidReasonRequired = voidReasonRequired,
)

internal fun Order.toHeldOrderCache() = HeldOrderCacheEntity(
    id = id,
    invoiceNo = invoiceNo,
    type = type,
    sourceLabel = sourceLabel,
    totalMinor = totalMinor,
    paidMinor = paidMinor,
    itemsCount = lines.size,
    customerName = customerName,
    createdAt = createdAt.ifBlank { openedAt.orEmpty() },
    heldAt = heldAt,
    checkoutVersion = checkoutVersion,
)

internal fun LocalGamingSessionEntity.toGameSession() = GameSession(
    id = serverId ?: localId,
    stationId = stationId,
    shiftId = shiftId,
    status = status,
    startAt = Instant.ofEpochMilli(startedAtMillis).toString(),
    endAt = endAtMillis?.let { Instant.ofEpochMilli(it).toString() },
    timerMinutes = timerMinutes,
    timerEndsAt = timerEndsAtMillis?.let { Instant.ofEpochMilli(it).toString() },
    // A newly captured Start has not paused or changed either revision yet.
    // Only this verified local state may supply the server's version-zero baseline.
    pauseVersion = if (serverId == null && state == GamingSessionState.START_PENDING) 0 else null,
    billableMinutes = billableMinutes,
    amountMinor = amountMinor,
    ratePerHourMinor = ratePerHourMinor,
    packageId = packageId,
    billingMode = billingMode,
    packagePriceMinorSnapshot = packagePriceMinor,
    packageDurationMinutesSnapshot = packageDurationMinutes,
    packageVariantSnapshot = packageVariant,
    packageStationTypeSnapshot = packageStationTypeSnapshot,
    packagePricingTierSnapshot = packagePricingTierSnapshot,
    extraControllers = extraControllers,
    customerId = customerId,
    customerName = customerName,
    customerPhone = customerPhone,
    orderId = orderId,
    localState = state,
    lastError = lastError,
    legacyOriginalCapturedStartAt = legacyOriginalCapturedStartAtMillis
        ?.let { Instant.ofEpochMilli(it).toString() },
    legacyOriginalCapturedStopAt = legacyOriginalCapturedStopAtMillis
        ?.let { Instant.ofEpochMilli(it).toString() },
    legacyResolution = legacyResolution,
    legacyResolutionReason = legacyResolutionReason,
    legacyResolutionReferenceOrderId = legacyResolutionReferenceOrderId,
    legacyResolutionAttemptState = legacyResolutionAttemptState,
    legacyResolutionError = legacyResolutionError,
)
