package cloud.dcompany.erp.core.db

import androidx.room.Dao
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.Query
import androidx.room.Transaction
import kotlinx.coroutines.flow.Flow
import java.util.UUID

private const val RECOVERED_START_DEPENDENT_ACTION_REVIEW_ERROR =
    "The server Start was recovered, but saved offline session actions still need audited " +
        "billing review. The original actions are retained and will not replay automatically; contact support."
private const val MANUAL_BILL_DEPENDENT_ACTION_REVIEW_ERROR =
    "The manual bill receipt verifies the base session only. Saved offline session actions " +
        "still need audited billing review; do not close this shift until they are reconciled."

private fun recoveredStartDependentChronologyIsSafe(
    retained: LocalGamingSessionEntity,
    authoritative: GamingSessionCacheEntity,
    actions: List<LocalGamingSessionActionEntity>,
): Boolean {
    if (authoritative.status != "active" ||
        authoritative.startAtMillis != retained.startedAtMillis ||
        authoritative.pauseVersion != 0 ||
        authoritative.participantRevision != 0 || authoritative.billingRevision != 0
    ) return false
    var lastOccurredAt = authoritative.startAtMillis
    var participantRevision = 0
    var billingRevision = 0
    var stopSeen = false
    for (action in actions.sortedBy(LocalGamingSessionActionEntity::sequence)) {
        if (action.state == GamingSessionActionState.REJECTED) return false
        if (action.actionType == GamingSessionActionType.STOP) {
            if (stopSeen || action.occurredAtMillis < lastOccurredAt ||
                action.expectedParticipantRevision != participantRevision ||
                action.expectedBillingRevision != billingRevision
            ) return false
            stopSeen = true
            continue
        }
        if (stopSeen || action.expectedParticipantRevision != participantRevision ||
            action.expectedBillingRevision != billingRevision
        ) return false
        val elapsed = action.playElapsedMs ?: return false
        if (action.occurredAtMillis < lastOccurredAt ||
            elapsed != action.occurredAtMillis - authoritative.startAtMillis ||
            action.expectedPauseVersion != 0
        ) return false
        when (action.actionType) {
            GamingSessionActionType.AMEND -> billingRevision++
            GamingSessionActionType.PARTICIPANT_JOIN,
            GamingSessionActionType.PARTICIPANT_LEAVE -> participantRevision++
            else -> return false
        }
        lastOccurredAt = action.occurredAtMillis
    }
    return true
}

@Dao
interface GamingDao {

    // ---------------------------------------------------------------- stations
    // Disabled stations remain visible because they may still own an active or
    // unpaid session. Hiding them would hide a financial obligation as well.
    @Query("SELECT * FROM gaming_stations ORDER BY name")
    fun observeStations(): Flow<List<GamingStationEntity>>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertStations(stations: List<GamingStationEntity>)

    @Query("DELETE FROM gaming_stations WHERE id NOT IN (:keepIds)")
    suspend fun deleteStationsNotIn(keepIds: List<String>)

    @Transaction
    suspend fun replaceStations(stations: List<GamingStationEntity>) {
        upsertStations(stations)
        deleteStationsNotIn(stations.map { it.id }.ifEmpty { listOf("") })
    }

    // ------------------------------------------------------------- packages
    @Query("SELECT * FROM gaming_package_cache ORDER BY stationType, pricingTier, variant, durationMinutes")
    fun observePackages(): Flow<List<GamingPackageCacheEntity>>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertPackages(packages: List<GamingPackageCacheEntity>)

    @Query("DELETE FROM gaming_package_cache WHERE id NOT IN (:keepIds)")
    suspend fun deletePackagesNotIn(keepIds: List<String>)

    @Transaction
    suspend fun replacePackages(packages: List<GamingPackageCacheEntity>) {
        upsertPackages(packages)
        deletePackagesNotIn(packages.map { it.id }.ifEmpty { listOf("") })
    }

    // ------------------------------------------------------------ session cache
    @Query("SELECT * FROM gaming_session_cache ORDER BY startAtMillis DESC")
    fun observeSessionCache(): Flow<List<GamingSessionCacheEntity>>

    // Paused identities suppress any older local deadline on another device.
    @Query("SELECT * FROM gaming_session_cache WHERE status IN ('active', 'paused')")
    suspend fun activeSessionCacheForAlarms(): List<GamingSessionCacheEntity>

    @Query("SELECT * FROM gaming_session_cache WHERE id = :serverSessionId LIMIT 1")
    suspend fun sessionCacheById(serverSessionId: String): GamingSessionCacheEntity?

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertSessionCache(rows: List<GamingSessionCacheEntity>)

    @Query("DELETE FROM gaming_session_cache WHERE id NOT IN (:keepIds)")
    suspend fun deleteSessionCacheNotIn(keepIds: List<String>)

    /**
     * Wholesale-replaced like the menu cache — the server is authoritative
     * for every session on every terminal, this tablet never edits these
     * rows locally.
     */
    @Transaction
    suspend fun replaceSessionCache(rows: List<GamingSessionCacheEntity>) {
        upsertSessionCache(rows)
        reconcileLocalSessions(rows)
        deleteSessionCacheNotIn(rows.map { it.id }.ifEmpty { listOf("") })
    }

    @Query("SELECT * FROM gaming_session_participant_cache ORDER BY joinedAtMillis, id")
    fun observeParticipantCache(): Flow<List<GamingSessionParticipantCacheEntity>>

    @Query("SELECT COUNT(*) FROM gaming_session_participant_cache WHERE gamingSessionId = :sessionId")
    suspend fun participantEvidenceCount(sessionId: String): Int

    @Query("SELECT COUNT(*) FROM gaming_session_addon_cache WHERE gamingSessionId = :sessionId AND voidedAtMillis IS NULL")
    suspend fun activeSessionAddonCount(sessionId: String): Int

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertParticipantCache(rows: List<GamingSessionParticipantCacheEntity>)

    @Query("DELETE FROM gaming_session_participant_cache WHERE gamingSessionId = :serverSessionId")
    suspend fun deleteParticipantCacheForSession(serverSessionId: String)

    @Transaction
    suspend fun replaceParticipantCacheForSession(
        serverSessionId: String,
        rows: List<GamingSessionParticipantCacheEntity>,
    ) {
        require(rows.all { it.gamingSessionId == serverSessionId })
        deleteParticipantCacheForSession(serverSessionId)
        upsertParticipantCache(rows)
    }

    @Query(
        "UPDATE gaming_session_cache SET participantRevision = :participantRevision " +
            "WHERE id = :serverSessionId",
    )
    suspend fun updateCachedParticipantRevision(serverSessionId: String, participantRevision: Int): Int

    /** Applies one authoritative mutation response without replacing the full cache. */
    @Transaction
    suspend fun upsertAuthoritativeSession(row: GamingSessionCacheEntity) {
        upsertSessionCache(listOf(row))
        reconcileLocalSessions(listOf(row))
    }

    // -------------------------------------------------------- session add-ons

    @Query("SELECT * FROM gaming_session_addon_cache ORDER BY createdAtMillis, id")
    fun observeSessionAddonCache(): Flow<List<GamingSessionAddonCacheEntity>>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsertSessionAddonCache(rows: List<GamingSessionAddonCacheEntity>)

    @Query("DELETE FROM gaming_session_addon_cache WHERE id NOT IN (:keepIds)")
    suspend fun deleteSessionAddonCacheNotIn(keepIds: List<String>)

    /**
     * This is intentionally a bounded board projection, not add-on history:
     * SyncEngine supplies only grid-visible active/paused and ended-unbilled
     * session ledgers (one session per station). Durable local actions live in
     * their separate outbox table and therefore survive this wholesale refresh.
     */
    @Transaction
    suspend fun replaceSessionAddonCache(rows: List<GamingSessionAddonCacheEntity>) {
        upsertSessionAddonCache(rows)
        deleteSessionAddonCacheNotIn(rows.map { it.id }.ifEmpty { listOf("") })
    }

    @Query("SELECT * FROM gaming_session_addon_cache WHERE id = :id LIMIT 1")
    suspend fun sessionAddonCacheById(id: String): GamingSessionAddonCacheEntity?

    @Query(
        "SELECT * FROM gaming_session_addon_cache " +
            "WHERE gamingSessionId = :serverSessionId AND clientLineId = :clientLineId LIMIT 1",
    )
    suspend fun sessionAddonCacheByClientLine(
        serverSessionId: String,
        clientLineId: String,
    ): GamingSessionAddonCacheEntity?

    @Insert(onConflict = OnConflictStrategy.ABORT)
    suspend fun insertSessionAddonAction(action: LocalGamingSessionAddonActionEntity)

    @Query(
        "SELECT COUNT(*) FROM local_gaming_session_addon_actions " +
            "WHERE actionType = 'add' AND clientLineId = :clientLineId " +
            "AND ((:localSessionId IS NOT NULL AND localSessionId = :localSessionId) " +
            "OR (:serverSessionId IS NOT NULL AND serverSessionId = :serverSessionId))",
    )
    suspend fun addActionCountForLine(
        localSessionId: String?,
        serverSessionId: String?,
        clientLineId: String,
    ): Int

    @Query(
        "SELECT COUNT(*) FROM local_gaming_session_addon_actions " +
            "WHERE actionType = 'void' AND clientLineId = :clientLineId " +
            "AND state NOT IN ('confirmed', 'discarded') " +
            "AND ((:localSessionId IS NOT NULL AND localSessionId = :localSessionId) " +
            "OR (:serverSessionId IS NOT NULL AND serverSessionId = :serverSessionId))",
    )
    suspend fun unresolvedVoidActionCountForLine(
        localSessionId: String?,
        serverSessionId: String?,
        clientLineId: String,
    ): Int

    /** Capture the exact immutable command only while its complete owner scope is known. */
    @Transaction
    suspend fun captureSessionAddonAction(action: LocalGamingSessionAddonActionEntity): Boolean {
        require(action.state == GamingSessionAddonActionState.PENDING)
        require(runCatching { UUID.fromString(action.actionId) }.isSuccess)
        require(runCatching { UUID.fromString(action.clientLineId) }.isSuccess)
        require(action.ownerCompanyId.isNotBlank() && action.ownerUserId.isNotBlank())
        require(action.branchId.isNotBlank() && action.terminalId.isNotBlank())
        require(action.shiftId.isNotBlank())
        require(!action.localSessionId.isNullOrBlank() || !action.serverSessionId.isNullOrBlank())
        require(action.menuItemId.isNotBlank() && action.menuItemName.isNotBlank())
        require(action.menuItemType in setOf("food", "drink", "dessert"))
        require(action.qty in 1..100)
        require(action.expectedUnitPriceMinor in 0L..9_999_999_999L)
        require(action.createdAtMillis > 0L)
        require(action.lastError == null && action.resolvedAtMillis == null && action.resolutionReason == null)
        require(action.note == action.note?.trim()?.takeIf(String::isNotEmpty))
        val localSession = action.localSessionId?.let { localSessionById(it) }
        require(action.localSessionId == null || localSession != null) {
            "The local Gaming session no longer exists."
        }
        require(localSession == null || localSession.shiftId == action.shiftId) {
            "The Gaming item action no longer belongs to the session's captured shift."
        }
        require(
            localSession == null || action.serverSessionId == null ||
                localSession.serverId == action.serverSessionId,
        ) { "The Gaming item action no longer matches the confirmed server session." }
        when (action.actionType) {
            GamingSessionAddonActionType.ADD -> {
                require(action.serverAddonId == null)
                require(action.voidReason == null)
                require(
                    localSession == null || localSession.state in setOf(
                        GamingSessionState.START_PENDING,
                        GamingSessionState.START_SYNCED,
                    ),
                ) { "The Gaming session already captured Stop or POS handoff." }
                if (
                    addActionCountForLine(
                        action.localSessionId,
                        action.serverSessionId,
                        action.clientLineId,
                    ) > 0
                ) return false
            }
            GamingSessionAddonActionType.VOID -> {
                require(!action.voidReason.isNullOrBlank() && action.voidReason.length in 3..500)
                action.serverAddonId?.let { serverAddonId ->
                    val target = sessionAddonCacheById(serverAddonId)
                    require(
                        target != null && target.clientLineId == action.clientLineId &&
                            target.gamingSessionId == action.serverSessionId,
                    ) { "The selected Gaming item no longer matches this session." }
                }
                require(
                    localSession == null || localSession.state !in setOf(
                        GamingSessionState.SEND_PENDING,
                        GamingSessionState.SENT,
                        GamingSessionState.CANCELLED,
                    ),
                ) { "The Gaming session already captured POS handoff or cancellation." }
                if (
                    unresolvedVoidActionCountForLine(
                        action.localSessionId,
                        action.serverSessionId,
                        action.clientLineId,
                    ) > 0
                ) return false
            }
            else -> error("Unsupported Gaming add-on action type")
        }
        insertSessionAddonAction(action)
        return true
    }

    @Query("SELECT * FROM local_gaming_session_addon_actions WHERE actionId = :actionId LIMIT 1")
    suspend fun sessionAddonAction(actionId: String): LocalGamingSessionAddonActionEntity?

    @Query(
        "SELECT * FROM local_gaming_session_addon_actions " +
            "WHERE actionType = 'add' AND clientLineId = :clientLineId " +
            "AND ((:localSessionId IS NOT NULL AND localSessionId = :localSessionId) OR " +
            "(:serverSessionId IS NOT NULL AND serverSessionId = :serverSessionId)) " +
            "ORDER BY createdAtMillis LIMIT 1",
    )
    suspend fun sessionAddonAddActionForLine(
        localSessionId: String?,
        serverSessionId: String?,
        clientLineId: String,
    ): LocalGamingSessionAddonActionEntity?

    @Query(
        "SELECT * FROM local_gaming_session_addon_actions " +
            "WHERE ownerCompanyId = :companyId AND ownerUserId = :userId " +
            "AND branchId = :branchId AND terminalId = :terminalId " +
            "AND state IN ('pending', 'ambiguous') " +
            "ORDER BY createdAtMillis, CASE actionType WHEN 'add' THEN 0 ELSE 1 END, actionId",
    )
    suspend fun sessionAddonActionsForSync(
        companyId: String,
        userId: String,
        branchId: String,
        terminalId: String,
    ): List<LocalGamingSessionAddonActionEntity>

    @Query(
        "SELECT * FROM local_gaming_session_addon_actions " +
            "WHERE state NOT IN ('confirmed', 'discarded') ORDER BY createdAtMillis, actionId",
    )
    fun observeUnresolvedSessionAddonActions(): Flow<List<LocalGamingSessionAddonActionEntity>>

    @Query(
        "SELECT COUNT(*) FROM local_gaming_session_addon_actions " +
            "WHERE state NOT IN ('confirmed', 'discarded') AND " +
            "((:localSessionId IS NOT NULL AND localSessionId = :localSessionId) OR " +
            "(:serverSessionId IS NOT NULL AND serverSessionId = :serverSessionId))",
    )
    suspend fun unresolvedSessionAddonActionCount(
        localSessionId: String?,
        serverSessionId: String?,
    ): Int

    @Query(
        "SELECT COUNT(*) FROM local_gaming_session_addon_actions " +
            "WHERE actionType = 'add' AND state NOT IN ('confirmed', 'discarded') AND " +
            "((:localSessionId IS NOT NULL AND localSessionId = :localSessionId) OR " +
            "(:serverSessionId IS NOT NULL AND serverSessionId = :serverSessionId))",
    )
    suspend fun unresolvedSessionAddCount(
        localSessionId: String?,
        serverSessionId: String?,
    ): Int

    /** Start acceptance resolves only the missing dependency; the payload remains immutable. */
    @Query(
        "UPDATE local_gaming_session_addon_actions SET serverSessionId = :serverSessionId " +
            "WHERE localSessionId = :localSessionId AND serverSessionId IS NULL " +
            "AND state IN ('pending', 'ambiguous', 'rejected')",
    )
    suspend fun resolveSessionAddonServerId(localSessionId: String, serverSessionId: String): Int

    /** Resolve an offline Void's target only from its confirmed Add/server cache receipt. */
    @Query(
        "UPDATE local_gaming_session_addon_actions SET serverAddonId = :serverAddonId " +
            "WHERE actionId = :actionId AND actionType = 'void' AND serverAddonId IS NULL " +
            "AND state IN ('pending', 'ambiguous', 'rejected')",
    )
    suspend fun resolveSessionAddonVoidTarget(actionId: String, serverAddonId: String): Int

    @Query(
        "UPDATE local_gaming_session_addon_actions SET serverAddonId = :serverAddonId, " +
            "state = 'confirmed', lastError = NULL, resolvedAtMillis = :resolvedAtMillis " +
            "WHERE actionId = :actionId AND actionType = :actionType " +
            "AND state IN ('pending', 'ambiguous', 'rejected')",
    )
    suspend fun markSessionAddonActionConfirmed(
        actionId: String,
        actionType: String,
        serverAddonId: String,
        resolvedAtMillis: Long,
    ): Int

    @Query(
        "UPDATE local_gaming_session_addon_actions SET state = 'ambiguous', lastError = :error " +
            "WHERE actionId = :actionId AND state IN ('pending', 'ambiguous', 'rejected')",
    )
    suspend fun markSessionAddonActionAmbiguous(actionId: String, error: String): Int

    @Query(
        "UPDATE local_gaming_session_addon_actions SET state = 'rejected', lastError = :error " +
            "WHERE actionId = :actionId AND state IN ('pending', 'ambiguous')",
    )
    suspend fun markSessionAddonActionRejected(actionId: String, error: String): Int

    @Query(
        "UPDATE local_gaming_session_addon_actions SET state = 'discarded', " +
            "resolvedAtMillis = :resolvedAtMillis, resolutionReason = trim(:reason) " +
            "WHERE actionId = :actionId AND state = 'rejected' " +
            "AND :resolvedAtMillis > 0 AND length(trim(:reason)) BETWEEN 3 AND 500",
    )
    suspend fun discardRejectedSessionAddonAction(
        actionId: String,
        reason: String,
        resolvedAtMillis: Long,
    ): Int

    // --------------------------------------------------------- local sessions
    @Insert
    suspend fun insertLocalSession(session: LocalGamingSessionEntity)

    @Query(
        "SELECT COUNT(*) FROM local_gaming_sessions WHERE stationId = :stationId " +
        "AND state NOT IN ('sent', 'cancelled', 'legacy_resolved', 'cleanup_retired')",
    )
    suspend fun unresolvedLocalSessionCount(stationId: String): Int

    /** Prevents a rapid second Start from creating two local lifecycle rows. */
    @Transaction
    suspend fun insertStartIfStationAvailable(session: LocalGamingSessionEntity): Boolean {
        if (unresolvedLocalSessionCount(session.stationId) > 0) return false
        insertLocalSession(session)
        return true
    }

    @Query("SELECT * FROM local_gaming_sessions WHERE localId = :localId")
    suspend fun localSessionById(localId: String): LocalGamingSessionEntity?

    @Query(
        "UPDATE local_gaming_sessions SET startRequestHash = :requestHash, " +
            "cleanupEvidenceRevision = cleanupEvidenceRevision + 1 " +
            "WHERE localId = :localId AND startRequestHash IS NULL " +
            "AND :requestHash GLOB '[0-9a-f]*' AND length(:requestHash) = 64",
    )
    suspend fun captureStartRequestHash(localId: String, requestHash: String): Int

    @Query(
        "UPDATE local_gaming_sessions SET stopRequestHash = :requestHash, " +
            "cleanupEvidenceRevision = cleanupEvidenceRevision + 1 " +
            "WHERE localId = :localId AND stopRequestHash IS NULL " +
            "AND :requestHash GLOB '[0-9a-f]*' AND length(:requestHash) = 64",
    )
    suspend fun captureStopRequestHash(localId: String, requestHash: String): Int

    /**
     * A UI-facing session id is either this device's own `localId` (not yet
     * synced) or a real `serverId` (synced, or seen only via the cache
     * because another terminal started it) — the caller doesn't know which,
     * so this checks both.
     */
    @Query("SELECT * FROM local_gaming_sessions WHERE localId = :id OR serverId = :id LIMIT 1")
    suspend fun localSessionByEitherId(id: String): LocalGamingSessionEntity?

    @Query(
        "SELECT * FROM local_gaming_sessions WHERE state = 'cleanup_retired' " +
            "AND cleanupAcknowledgedAtMillis IS NULL",
    )
    suspend fun cleanupRetiredSessions(): List<LocalGamingSessionEntity>

    @Query(
        "SELECT * FROM local_gaming_sessions WHERE state = 'cleanup_retired' " +
            "AND cleanupAcknowledgedAtMillis IS NULL " +
            "ORDER BY cleanupRetiredAtMillis, localId",
    )
    fun observeCleanupRetirementsAwaitingAcknowledgement(): Flow<List<LocalGamingSessionEntity>>

    @Query(
        "UPDATE local_gaming_sessions SET cleanupAcknowledgedAtMillis = :acknowledgedAtMillis, " +
            "lastError = NULL " +
            "WHERE localId = :localId AND state = 'cleanup_retired' " +
            "AND cleanupReconciliationId = :reconciliationId " +
            "AND cleanupCandidateSha256 = :candidateSha256 " +
            "AND cleanupAcknowledgedAtMillis IS NULL AND :acknowledgedAtMillis > 0",
    )
    suspend fun markCleanupAcknowledgedCas(
        localId: String,
        reconciliationId: String,
        candidateSha256: String,
        acknowledgedAtMillis: Long,
    ): Int

    /**
     * Operator feedback for a still-current candidate. This intentionally
     * leaves cleanupEvidenceRevision unchanged so the candidate hash and the
     * owner's exact review identity remain stable across retries.
     */
    @Query(
        "UPDATE local_gaming_sessions SET lastError = :message " +
            "WHERE localId = :localId AND serverId = :serverSessionId " +
            "AND state = :expectedState AND orderId IS NULL " +
            "AND legacyResolution IS NULL AND legacyResolutionAttemptState IS NULL " +
            "AND cleanupReconciliationId IS NULL AND cleanupReceiptAuditId IS NULL " +
            "AND cleanupCandidateSha256 IS NULL AND cleanupRetiredAtMillis IS NULL " +
            "AND cleanupEvidenceRevision = :expectedEvidenceRevision " +
            "AND lastError IS NOT :message",
    )
    suspend fun noteCleanupWorkflowStatusCas(
        localId: String,
        serverSessionId: String,
        expectedState: String,
        expectedEvidenceRevision: Long,
        message: String,
    ): Int

    @Query(
        "UPDATE local_gaming_sessions SET lastError = :message " +
            "WHERE localId = :localId AND state = 'cleanup_retired' " +
            "AND cleanupReconciliationId = :reconciliationId " +
            "AND cleanupCandidateSha256 = :candidateSha256 " +
            "AND cleanupAcknowledgedAtMillis IS NULL AND lastError IS NOT :message",
    )
    suspend fun noteCleanupAcknowledgementPendingCas(
        localId: String,
        reconciliationId: String,
        candidateSha256: String,
        message: String,
    ): Int

    /** Local lifecycle overlays, including ended sessions still waiting for POS. */
    @Query("SELECT * FROM local_gaming_sessions WHERE state NOT IN ('sent', 'cancelled', 'legacy_resolved', 'cleanup_retired')")
    fun observeActiveLocalSessions(): Flow<List<LocalGamingSessionEntity>>

    /**
     * Includes pending/rejected stops as overlays because the server session
     * remains active and billable until stop is confirmed; the alarm policy
     * therefore keeps their existing deadline armed.
     */
    @Query("SELECT * FROM local_gaming_sessions WHERE state NOT IN ('sent', 'cancelled', 'legacy_resolved', 'cleanup_retired')")
    suspend fun localSessionOverlaysForAlarms(): List<LocalGamingSessionEntity>

    @Query(
        "SELECT * FROM local_gaming_sessions WHERE serverId IS NOT NULL " +
            "AND state NOT IN ('sent', 'cancelled', 'legacy_resolved', 'cleanup_retired')",
    )
    suspend fun localSessionsForServerReconciliation(): List<LocalGamingSessionEntity>

    @Query("DELETE FROM gaming_session_cache WHERE id = :serverSessionId")
    suspend fun deleteExactSessionCache(serverSessionId: String): Int

    @Query(
        "UPDATE local_gaming_sessions SET state = 'cleanup_retired', status = 'retired', " +
            "lastError = NULL, cleanupReconciliationId = :reconciliationId, " +
            "cleanupReceiptAuditId = :receiptAuditId, cleanupCandidateSha256 = :candidateSha256, " +
            "cleanupRetirementReason = :reason, cleanupRetiredAtMillis = :retiredAtMillis, " +
            "cleanupBranchId = :branchId, cleanupTerminalId = :terminalId, " +
            "cleanupEvidenceRevision = cleanupEvidenceRevision + 1 " +
            "WHERE localId = :localId AND serverId = :serverSessionId AND stationId = :stationId " +
            "AND state = :expectedState AND orderId IS NULL " +
            "AND legacyResolution IS NULL AND legacyResolutionAttemptState IS NULL " +
            "AND cleanupReconciliationId IS NULL AND cleanupReceiptAuditId IS NULL " +
            "AND cleanupCandidateSha256 IS NULL AND cleanupRetiredAtMillis IS NULL " +
            "AND cleanupEvidenceRevision = :expectedEvidenceRevision",
    )
    suspend fun retireExactCleanupCandidateCas(
        localId: String,
        serverSessionId: String,
        stationId: String,
        expectedState: String,
        reconciliationId: String,
        receiptAuditId: Long,
        candidateSha256: String,
        reason: String,
        retiredAtMillis: Long,
        branchId: String,
        terminalId: String,
        expectedEvidenceRevision: Long,
    ): Int

    /** Apply only an exact approved directive; retain the full local row as evidence. */
    @Transaction
    suspend fun applyCleanupRetirement(
        localId: String,
        serverSessionId: String,
        stationId: String,
        expectedState: String,
        reconciliationId: String,
        receiptAuditId: Long,
        candidateSha256: String,
        reason: String,
        retiredAtMillis: Long,
        branchId: String,
        terminalId: String,
        expectedEvidenceRevision: Long,
        expectedSnapshotSha256: String,
    ): Boolean {
        val existing = localSessionById(localId) ?: return false
        if (existing.state == GamingSessionState.CLEANUP_RETIRED) {
            return existing.serverId == serverSessionId &&
                existing.stationId == stationId &&
                existing.cleanupReconciliationId == reconciliationId &&
                existing.cleanupReceiptAuditId == receiptAuditId &&
                existing.cleanupCandidateSha256 == candidateSha256 &&
                existing.cleanupRetirementReason == reason &&
                existing.cleanupBranchId == branchId &&
                existing.cleanupTerminalId == terminalId
        }
        require(expectedState in setOf(
            GamingSessionState.STOP_PENDING,
            GamingSessionState.STOP_REJECTED,
            GamingSessionState.ENDED_UNBILLED,
            GamingSessionState.SEND_PENDING,
            GamingSessionState.SEND_REJECTED,
        ))
        require(candidateSha256.matches(Regex("^[0-9a-f]{64}$")))
        require(receiptAuditId > 0L && retiredAtMillis > 0L)
        require(reason.trim().length in 3..500 && reason == reason.trim())
        require(listOf(localId, serverSessionId, stationId, reconciliationId, branchId, terminalId)
            .all { runCatching { UUID.fromString(it) }.isSuccess })
        if (existing.orderId != null || existing.serverId != serverSessionId ||
            existing.stationId != stationId || existing.state != expectedState ||
            existing.legacyResolution != null || existing.legacyResolutionAttemptState != null
        ) return false
        val snapshot = existing.cleanupSnapshotOrNull() ?: return false
        if (snapshot.evidenceRevision != expectedEvidenceRevision ||
            gamingCleanupSnapshotSha256(snapshot) != expectedSnapshotSha256
        ) return false
        val children = unresolvedSessionAddonActionCount(localId, serverSessionId) +
            unresolvedPackageExtensionCount(serverSessionId)
        if (children != 0) return false
        val changed = retireExactCleanupCandidateCas(
            localId, serverSessionId, stationId, expectedState, reconciliationId,
            receiptAuditId, candidateSha256, reason, retiredAtMillis, branchId, terminalId,
            expectedEvidenceRevision,
        )
        if (changed != 1) return false
        deleteExactSessionCache(serverSessionId)
        return true
    }

    @Query(
        "UPDATE local_gaming_sessions SET state = :state, stationId = :stationId, " +
            "shiftId = COALESCE(:shiftId, shiftId), customerName = :customerName, " +
            "customerPhone = :customerPhone, timerMinutes = :timerMinutes, " +
            "startedAtMillis = :startedAtMillis, status = :status, endAtMillis = :endAtMillis, " +
            "timerEndsAtMillis = :timerEndsAtMillis, billableMinutes = :billableMinutes, " +
            "amountMinor = :amountMinor, ratePerHourMinor = :ratePerHourMinor, " +
            "packageId = :packageId, billingMode = :billingMode, " +
            "packagePriceMinor = :packagePriceMinor, " +
            "packageDurationMinutes = :packageDurationMinutes, packageVariant = :packageVariant, " +
            "packageStationTypeSnapshot = :packageStationTypeSnapshot, " +
            "packagePricingTierSnapshot = :packagePricingTierSnapshot, " +
            "extraControllers = :extraControllers, orderId = :orderId, " +
            "lastError = CASE WHEN :clearLastError THEN NULL ELSE lastError END, " +
            "cleanupEvidenceRevision = cleanupEvidenceRevision + 1 " +
            "WHERE localId = :localId",
    )
    suspend fun applyAuthoritativeSessionSnapshot(
        localId: String,
        state: String,
        stationId: String,
        shiftId: String?,
        customerName: String?,
        customerPhone: String?,
        timerMinutes: Int?,
        startedAtMillis: Long,
        status: String,
        endAtMillis: Long?,
        timerEndsAtMillis: Long?,
        billableMinutes: Int?,
        amountMinor: Long?,
        ratePerHourMinor: Long?,
        packageId: String?,
        billingMode: String?,
        packagePriceMinor: Long?,
        packageDurationMinutes: Int?,
        packageVariant: String?,
        packageStationTypeSnapshot: String?,
        packagePricingTierSnapshot: String?,
        extraControllers: Int,
        orderId: String?,
        clearLastError: Boolean,
    )

    /**
     * A stop/cancel/send completed on another terminal (or its response was
     * lost locally). Let that terminal server outcome replace the stale local
     * overlay so the station and its AlarmManager deadline recover together.
     */
    suspend fun reconcileLocalSessions(rows: List<GamingSessionCacheEntity>) {
        val localByServerId = localSessionsForServerReconciliation()
            .mapNotNull { local -> local.serverId?.let { it to local } }
            .toMap()
        rows.forEach { server ->
            val local = localByServerId[server.id] ?: return@forEach
            // A board read can see a committed link before the sender obtains its POS detail.
            // Let the outbox finish the two local projections together. A fresh session-only read
            // cannot establish what is payable on this terminal.
            if (local.state == GamingSessionState.SEND_PENDING &&
                (local.orderId != null || server.orderId != null)
            ) return@forEach
            val reconciliation = gamingServerReconciliation(
                local.state,
                server.status,
                server.orderId,
            )
            val state = when (reconciliation) {
                GamingServerReconciliation.NONE -> local.state
                GamingServerReconciliation.START_SYNCED -> GamingSessionState.START_SYNCED
                GamingServerReconciliation.ENDED_UNBILLED -> GamingSessionState.ENDED_UNBILLED
                GamingServerReconciliation.SENT -> GamingSessionState.SENT
                GamingServerReconciliation.CANCELLED -> GamingSessionState.CANCELLED
            }
            val retainedLegacyBillingReview =
                local.state == GamingSessionState.START_REJECTED &&
                    local.legacyResolutionAttemptState == GamingLegacyResolutionAttemptState.RESOLVED &&
                    local.legacyResolutionReceiptId != null
            // endAtMillis doubles as the captured stop command until that leg
            // is confirmed. An active server snapshot must refresh every
            // other field without erasing the exact offline tap timestamp.
            val resolvedEndAtMillis = if (retainedLegacyBillingReview) {
                local.endAtMillis
            } else if (
                reconciliation == GamingServerReconciliation.NONE &&
                local.state in setOf(
                    GamingSessionState.STOP_PENDING,
                    GamingSessionState.STOP_REJECTED,
                ) &&
                server.status in setOf("active", "paused")
            ) {
                local.endAtMillis
            } else {
                server.endAtMillis
            }
            applyAuthoritativeSessionSnapshot(
                localId = local.localId,
                state = state,
                stationId = server.stationId,
                shiftId = server.shiftId,
                customerName = server.customerName,
                customerPhone = server.customerPhone,
                timerMinutes = server.timerMinutes,
                startedAtMillis = server.startAtMillis,
                status = if (retainedLegacyBillingReview) local.status else server.status,
                endAtMillis = resolvedEndAtMillis,
                timerEndsAtMillis = server.timerEndsAtMillis,
                billableMinutes = server.billableMinutes,
                amountMinor = server.amountMinor,
                ratePerHourMinor = server.ratePerHourMinor,
                packageId = server.packageId,
                billingMode = server.billingMode,
                packagePriceMinor = server.packagePriceMinorSnapshot,
                packageDurationMinutes = server.packageDurationMinutesSnapshot,
                packageVariant = server.packageVariantSnapshot,
                packageStationTypeSnapshot = server.packageStationTypeSnapshot,
                packagePricingTierSnapshot = server.packagePricingTierSnapshot,
                extraControllers = server.extraControllers,
                orderId = server.orderId,
                clearLastError = reconciliation != GamingServerReconciliation.NONE,
            )
        }
    }

    @Query("SELECT * FROM gaming_stations")
    suspend fun stationsForAlarms(): List<GamingStationEntity>

    @Query("SELECT COUNT(*) FROM local_gaming_sessions WHERE state LIKE '%_rejected'")
    fun observeRejectedCount(): Flow<Int>

    /**
     * Runtime safety net for a restored/pre-release database already marked
     * as the current Room version. Normal upgrades are repaired by
     * MIGRATION_16_17; this keeps an imported backup from remaining stranded.
     */
    @Query(RECOVER_LEGACY_GAMING_REJECTIONS_SQL)
    suspend fun recoverLegacyRejectedSessions(): Int

    /** Runtime safety net for a current-version DB restored without tap-time package facts. */
    @Query(
        "UPDATE local_gaming_sessions SET state = 'start_rejected', status = 'start_failed', " +
            "legacyOriginalCapturedStartAtMillis = " +
            "COALESCE(legacyOriginalCapturedStartAtMillis, startedAtMillis), " +
            "legacyOriginalCapturedStopAtMillis = " +
            "COALESCE(legacyOriginalCapturedStopAtMillis, endAtMillis), " +
            "lastError = :reviewError WHERE serverId IS NULL AND packageId IS NOT NULL " +
            "AND (packagePriceMinor IS NULL OR packageDurationMinutes IS NULL OR packageVariant IS NULL) " +
            "AND state IN ('start_pending', 'stop_pending', 'start_rejected')",
    )
    suspend fun quarantineUnverifiableLegacyPackageStarts(
        reviewError: String = LEGACY_PACKAGE_START_REVIEW_ERROR,
    ): Int

    @Query(
        "SELECT * FROM local_gaming_sessions WHERE state IN ('start_pending', 'stop_pending', 'send_pending') " +
            "ORDER BY startedAtMillis ASC",
    )
    suspend fun pushableSessions(): List<LocalGamingSessionEntity>

    @Query(
        "UPDATE local_gaming_sessions SET serverId = :serverId, " +
            "status = CASE WHEN state = 'stop_pending' THEN 'stopping' ELSE :status END, " +
            "shiftId = COALESCE(:shiftId, shiftId), " +
            "startedAtMillis = :startedAtMillis, timerMinutes = :timerMinutes, " +
            "timerEndsAtMillis = :timerEndsAtMillis, amountMinor = :amountMinor, " +
            "ratePerHourMinor = :ratePerHourMinor, packageId = :packageId, billingMode = :billingMode, " +
            "packagePriceMinor = :packagePriceMinor, packageDurationMinutes = :packageDurationMinutes, " +
            "packageVariant = :packageVariant, packageStationTypeSnapshot = :packageStationTypeSnapshot, " +
            "packagePricingTierSnapshot = :packagePricingTierSnapshot, " +
            "extraControllers = :extraControllers, " +
            "state = CASE WHEN state = 'start_pending' THEN 'start_synced' ELSE state END, " +
            "lastError = NULL, cleanupEvidenceRevision = cleanupEvidenceRevision + 1 " +
            "WHERE localId = :localId",
    )
    suspend fun setSessionStarted(
        localId: String,
        serverId: String,
        status: String,
        shiftId: String?,
        startedAtMillis: Long,
        timerMinutes: Int?,
        timerEndsAtMillis: Long?,
        amountMinor: Long?,
        ratePerHourMinor: Long?,
        packageId: String?,
        billingMode: String?,
        packagePriceMinor: Long?,
        packageDurationMinutes: Int?,
        packageVariant: String?,
        packageStationTypeSnapshot: String?,
        packagePricingTierSnapshot: String?,
        extraControllers: Int,
    )

    /** Applies a direct online transfer/extension response to both read layers. */
    @Query(
        "UPDATE local_gaming_sessions SET stationId = :stationId, " +
            "shiftId = COALESCE(:shiftId, shiftId), status = :status, " +
            "timerMinutes = :timerMinutes, timerEndsAtMillis = :timerEndsAtMillis, " +
            "amountMinor = :amountMinor, ratePerHourMinor = :ratePerHourMinor, packageId = :packageId, " +
            "billingMode = :billingMode, packagePriceMinor = :packagePriceMinor, " +
            "packageDurationMinutes = :packageDurationMinutes, packageVariant = :packageVariant, " +
            "packageStationTypeSnapshot = :packageStationTypeSnapshot, " +
            "packagePricingTierSnapshot = :packagePricingTierSnapshot, " +
            "extraControllers = :extraControllers, lastError = NULL, " +
            "cleanupEvidenceRevision = cleanupEvidenceRevision + 1 WHERE serverId = :serverId " +
            "AND state = 'start_synced'",
    )
    suspend fun updateRunningLocalSnapshot(
        serverId: String,
        stationId: String,
        shiftId: String?,
        status: String,
        timerMinutes: Int?,
        timerEndsAtMillis: Long?,
        amountMinor: Long?,
        ratePerHourMinor: Long?,
        packageId: String?,
        billingMode: String?,
        packagePriceMinor: Long?,
        packageDurationMinutes: Int?,
        packageVariant: String?,
        packageStationTypeSnapshot: String?,
        packagePricingTierSnapshot: String?,
        extraControllers: Int,
    )

    @Query(
        "UPDATE local_gaming_sessions SET state = :toState, " +
            "cleanupEvidenceRevision = cleanupEvidenceRevision + 1 " +
            "WHERE localId = :localId AND state = :fromState",
    )
    suspend fun transitionSessionState(localId: String, fromState: String, toState: String)

    @Query(
        "UPDATE local_gaming_sessions SET state = 'stop_pending', status = 'stopping', " +
            "shiftId = COALESCE(shiftId, :resolvedShiftId), " +
            "legacyOriginalCapturedStopAtMillis = CASE " +
            "WHEN state = 'stop_rejected' AND :correctFutureClockRejection = 1 " +
            "AND lastError = 'Session stop time is in the future. Correct the tablet clock and try again.' " +
            "THEN COALESCE(legacyOriginalCapturedStopAtMillis, endAtMillis) " +
            "ELSE legacyOriginalCapturedStopAtMillis END, " +
            "endAtMillis = CASE " +
            "WHEN state = 'stop_rejected' AND :correctFutureClockRejection = 1 " +
            "AND lastError = 'Session stop time is in the future. Correct the tablet clock and try again.' " +
            "THEN :stoppedAtMillis " +
            "WHEN state = 'stop_rejected' THEN endAtMillis ELSE :stoppedAtMillis END, " +
            "lastError = NULL, cleanupEvidenceRevision = cleanupEvidenceRevision + 1 " +
            "WHERE localId = :localId AND state IN ('start_pending', 'start_synced', 'stop_rejected') " +
            "AND (state != 'stop_rejected' OR :correctFutureClockRejection = 0 " +
            "OR lastError != 'Session stop time is in the future. Correct the tablet clock and try again.' " +
            "OR (serverId IS NOT NULL AND shiftId IS NOT NULL AND shiftId = :resolvedShiftId))",
    )
    suspend fun requestSessionStop(
        localId: String,
        stoppedAtMillis: Long,
        resolvedShiftId: String?,
        correctFutureClockRejection: Boolean = false,
    ): Int

    @Query(
        "UPDATE local_gaming_sessions SET state = 'ended_unbilled', status = :status, " +
            "endAtMillis = :endAtMillis, billableMinutes = :billableMinutes, amountMinor = :amountMinor, " +
            "cleanupEvidenceRevision = cleanupEvidenceRevision + 1 " +
            "WHERE localId = :localId",
    )
    suspend fun markSessionStopped(
        localId: String,
        status: String,
        endAtMillis: Long?,
        billableMinutes: Int?,
        amountMinor: Long?,
    )

    @Query(
        "UPDATE local_gaming_sessions SET state = 'send_pending', lastError = NULL, " +
            "cleanupEvidenceRevision = cleanupEvidenceRevision + 1 " +
            "WHERE localId = :localId AND state IN ('ended_unbilled', 'send_rejected')",
    )
    suspend fun requestSessionSend(localId: String): Int

    @Query(
        "UPDATE local_gaming_sessions SET state = 'sent', orderId = :orderId, " +
            "amountMinor = :amountMinor, lastError = NULL WHERE localId = :localId",
    )
    suspend fun markSessionSent(localId: String, orderId: String, amountMinor: Long)

    /** Keep the confirmed server receipt durable until its POS detail is available to this till. */
    @Query(
        "UPDATE local_gaming_sessions SET orderId = :orderId, amountMinor = :amountMinor " +
            "WHERE localId = :localId AND state = 'send_pending' AND (orderId IS NULL OR orderId = :orderId)",
    )
    suspend fun retainPendingPosReceipt(localId: String, orderId: String, amountMinor: Long): Int

    /** Persist the confirmed POS handoff before any best-effort board refresh. */
    @Query(
        "UPDATE gaming_session_cache SET orderId = :orderId, amountMinor = :amountMinor " +
            "WHERE id = :serverId",
    )
    suspend fun markCachedSessionSent(serverId: String, orderId: String, amountMinor: Long)

    @Query(
        "UPDATE local_gaming_sessions SET state = :state, lastError = :error, " +
            "legacyOriginalCapturedStartAtMillis = CASE WHEN :state = 'start_rejected' " +
            "THEN COALESCE(legacyOriginalCapturedStartAtMillis, startedAtMillis) " +
            "ELSE legacyOriginalCapturedStartAtMillis END, " +
            "legacyOriginalCapturedStopAtMillis = CASE WHEN :state = 'start_rejected' " +
            "THEN COALESCE(legacyOriginalCapturedStopAtMillis, endAtMillis) " +
            "ELSE legacyOriginalCapturedStopAtMillis END, " +
            "status = CASE " +
            "WHEN :state = 'start_rejected' THEN 'start_failed' " +
            "WHEN :state = 'stop_rejected' THEN 'active' " +
            "ELSE status END, cleanupEvidenceRevision = cleanupEvidenceRevision + 1 " +
            "WHERE localId = :localId",
    )
    suspend fun markSessionRejected(localId: String, state: String, error: String)

    @Query(
        "UPDATE local_gaming_sessions SET lastError = :error, " +
            "cleanupEvidenceRevision = cleanupEvidenceRevision + 1 WHERE localId = :localId " +
            "AND state IN ('start_pending', 'stop_pending', 'send_pending') " +
            "AND lastError IS NOT :error",
    )
    suspend fun notePendingSessionError(localId: String, error: String): Int

    @Query(
        "UPDATE local_gaming_sessions SET lastError = :error, " +
            "cleanupEvidenceRevision = cleanupEvidenceRevision + 1 " +
            "WHERE localId = :localId AND state IN " +
            "('stop_pending', 'stop_rejected', 'ended_unbilled', 'send_pending', 'send_rejected') " +
            "AND lastError IS NOT :error",
    )
    suspend fun noteCleanupDiagnostic(localId: String, error: String): Int

    // -------------------------- rejected start evidence reconciliation

    /** Capture or replace only a definitively rejected protected-owner attempt. */
    @Query(
        "UPDATE local_gaming_sessions SET legacyResolution = :resolution, " +
            "legacyResolutionReason = trim(:reason), " +
            "legacyResolutionReferenceOrderId = :referenceOrderId, " +
            "legacyResolutionAttemptState = 'pending', legacyResolutionError = NULL, " +
            "legacyResolutionCapturedAtMillis = :capturedAtMillis, " +
            "legacyOriginalCapturedStartAtMillis = " +
            "COALESCE(legacyOriginalCapturedStartAtMillis, startedAtMillis), " +
            "legacyOriginalCapturedStopAtMillis = " +
            "COALESCE(legacyOriginalCapturedStopAtMillis, endAtMillis), " +
            "legacyResolvedAtMillis = NULL, legacyResolvedByUserId = :actorUserId, " +
            "legacyResolutionReceiptId = NULL " +
            "WHERE localId = :localId AND serverId IS NULL AND state = 'start_rejected' " +
            "AND (legacyResolutionAttemptState IS NULL OR legacyResolutionAttemptState = 'rejected') " +
            "AND :resolution IN " +
            "('manual_bill_recorded', 'confirmed_no_play', 'server_session_recovered') " +
            "AND length(trim(:reason)) BETWEEN 3 AND 500 " +
            "AND length(trim(:actorUserId)) > 0 AND :capturedAtMillis > 0 " +
            "AND ((:resolution = 'manual_bill_recorded' AND :referenceOrderId IS NOT NULL " +
            "AND length(trim(:referenceOrderId)) > 0) OR " +
            "(:resolution IN ('confirmed_no_play', 'server_session_recovered') " +
            "AND :referenceOrderId IS NULL))",
    )
    suspend fun captureLegacyPackageResolution(
        localId: String,
        resolution: String,
        reason: String,
        referenceOrderId: String?,
        actorUserId: String,
        capturedAtMillis: Long,
    ): Int

    @Query(
        "UPDATE local_gaming_sessions SET legacyResolutionAttemptState = :attemptState, " +
            "legacyResolutionError = :error WHERE localId = :localId " +
            "AND serverId IS NULL AND state = 'start_rejected' " +
            "AND legacyResolutionAttemptState IN ('pending', 'ambiguous')",
    )
    suspend fun markLegacyPackageResolutionAttempt(
        localId: String,
        attemptState: String,
        error: String,
    ): Int

    /**
     * The server audit receipt is authoritative. Every captured request field
     * participates in this CAS so a stale UI response cannot resolve a newer
     * human decision.
     */
    @Query(
        "UPDATE local_gaming_sessions SET state = 'legacy_resolved', status = 'resolved', " +
            "legacyResolutionAttemptState = 'resolved', legacyResolutionError = NULL, " +
            "legacyResolvedAtMillis = :resolvedAtMillis, " +
            "legacyResolutionReceiptId = :receiptId " +
            "WHERE localId = :localId AND serverId IS NULL AND state = 'start_rejected' " +
            "AND legacyResolution = :resolution AND legacyResolutionReason = :reason " +
            "AND legacyResolvedByUserId = :actorUserId " +
            "AND ((legacyResolutionReferenceOrderId IS NULL AND :referenceOrderId IS NULL) OR " +
            "legacyResolutionReferenceOrderId = :referenceOrderId) " +
            "AND legacyResolutionAttemptState IN ('pending', 'ambiguous') " +
            "AND legacyResolutionReceiptId IS NULL AND :receiptId > 0 AND :resolvedAtMillis > 0",
    )
    suspend fun confirmLegacyPackageResolution(
        localId: String,
        resolution: String,
        reason: String,
        referenceOrderId: String?,
        actorUserId: String,
        receiptId: Long,
        resolvedAtMillis: Long,
    ): Int

    @Query(
        "UPDATE local_gaming_sessions SET state = 'start_rejected', status = 'start_failed', " +
            "lastError = :reviewError, legacyResolutionError = :reviewError " +
            "WHERE localId = :localId AND state = 'legacy_resolved' " +
            "AND legacyResolution = 'manual_bill_recorded' AND legacyResolutionReceiptId = :receiptId",
    )
    suspend fun retainManualBillDependentReview(localId: String, receiptId: Long, reviewError: String): Int

    /**
     * No-play can retire captured commands after the audited receipt proves
     * there was no server session. A manual bill proves only the base charge;
     * any saved attendance or billing command remains a visible shift blocker
     * until independently reconciled. Keep all original rows as audit evidence.
     */
    @Transaction
    suspend fun confirmNoServerLegacyResolutionAndReconcileDependents(
        localId: String,
        resolution: String,
        reason: String,
        referenceOrderId: String?,
        actorUserId: String,
        receiptId: Long,
        resolvedAtMillis: Long,
    ): Int {
        require(resolution in setOf(
            GamingLegacyResolution.CONFIRMED_NO_PLAY,
            GamingLegacyResolution.MANUAL_BILL_RECORDED,
        ))
        val changed = confirmLegacyPackageResolution(
            localId, resolution, reason, referenceOrderId, actorUserId, receiptId, resolvedAtMillis,
        )
        if (changed == 1) {
            when (resolution) {
                GamingLegacyResolution.CONFIRMED_NO_PLAY ->
                    discardActionsForAuditedRejectedStart(localId, receiptId, resolvedAtMillis)
                GamingLegacyResolution.MANUAL_BILL_RECORDED -> if (sessionActionsForKey(localId).any {
                        it.state !in setOf(GamingSessionActionState.CONFIRMED, GamingSessionActionState.DISCARDED)
                    }) {
                    check(retainManualBillDependentReview(
                        localId, receiptId, MANUAL_BILL_DEPENDENT_ACTION_REVIEW_ERROR,
                    ) == 1)
                }
            }
        }
        return changed
    }

    /**
     * A response-lost Start can be proven by the server after migration has
     * quarantined the local row. If that row also captured Stop while the
     * server session remains active, advance the SAME local action so the
     * original `gaming-session-stop:{localId}` key replay once. A v27 server
     * start used receipt time, so its authoritative start can be later than
     * the locally captured Stop; only this proven package-recovery path clamps
     * replay to max(captured Stop, authoritative Start). The server receipt
     * retains the original captured Stop as audit evidence.
     */
    @Query(
        "UPDATE local_gaming_sessions SET serverId = :serverId, stationId = :stationId, " +
            "shiftId = :shiftId, customerPhone = :customerPhone, timerMinutes = :timerMinutes, " +
            "legacyOriginalCapturedStartAtMillis = " +
            "COALESCE(legacyOriginalCapturedStartAtMillis, startedAtMillis), " +
            "legacyOriginalCapturedStopAtMillis = " +
            "COALESCE(legacyOriginalCapturedStopAtMillis, endAtMillis), " +
            "startedAtMillis = :startedAtMillis, state = 'stop_pending', status = 'stopping', " +
            "endAtMillis = CASE WHEN endAtMillis < :startedAtMillis AND " +
            "(:billingMode = 'package' OR (:billingMode = 'hourly' " +
            "AND :referenceOrderId IS NOT NULL AND :orderId = :referenceOrderId)) " +
            "THEN :startedAtMillis ELSE endAtMillis END, " +
            "timerEndsAtMillis = :timerEndsAtMillis, billableMinutes = :billableMinutes, " +
            "amountMinor = :amountMinor, ratePerHourMinor = :ratePerHourMinor, " +
            // Preserve the original package identity if the catalogue row was
            // retired and the authoritative FK is now null. The cache row
            // still carries the exact server DTO independently.
            "packageId = COALESCE(:packageId, packageId), billingMode = :billingMode, " +
            "packagePriceMinor = :packagePriceMinor, " +
            "packageDurationMinutes = :packageDurationMinutes, packageVariant = :packageVariant, " +
            "packageStationTypeSnapshot = :packageStationTypeSnapshot, " +
            "extraControllers = :extraControllers, orderId = :orderId, lastError = NULL, " +
            "legacyResolutionAttemptState = 'resolved', legacyResolutionError = NULL, " +
            "legacyResolvedAtMillis = :resolvedAtMillis, legacyResolutionReceiptId = :receiptId " +
            "WHERE localId = :localId AND serverId IS NULL AND state = 'start_rejected' " +
            "AND endAtMillis IS NOT NULL AND :authoritativeStatus IN ('active', 'paused') " +
            "AND ((packageId IS NOT NULL AND :billingMode = 'package') OR " +
            "(packageId IS NULL AND :billingMode = 'hourly' AND :packageId IS NULL " +
            "AND :ratePerHourMinor IS NOT NULL AND ratePerHourMinor = :ratePerHourMinor " +
            "AND (endAtMillis >= :startedAtMillis OR " +
            "(:referenceOrderId IS NOT NULL AND :orderId = :referenceOrderId)))) " +
            "AND legacyResolution = :resolution AND legacyResolutionReason = :reason " +
            "AND legacyResolvedByUserId = :actorUserId " +
            "AND ((legacyResolutionReferenceOrderId IS NULL AND :referenceOrderId IS NULL) OR " +
            "legacyResolutionReferenceOrderId = :referenceOrderId) " +
            "AND legacyResolutionAttemptState IN ('pending', 'ambiguous') " +
            "AND legacyResolutionReceiptId IS NULL AND :receiptId > 0 AND :resolvedAtMillis > 0",
    )
    suspend fun adoptRecoveredLegacyStartForPendingStop(
        localId: String,
        resolution: String,
        reason: String,
        referenceOrderId: String?,
        actorUserId: String,
        receiptId: Long,
        resolvedAtMillis: Long,
        serverId: String,
        stationId: String,
        shiftId: String?,
        customerPhone: String?,
        timerMinutes: Int?,
        startedAtMillis: Long,
        authoritativeStatus: String,
        timerEndsAtMillis: Long?,
        billableMinutes: Int?,
        amountMinor: Long?,
        ratePerHourMinor: Long?,
        packageId: String?,
        billingMode: String?,
        packagePriceMinor: Long?,
        packageDurationMinutes: Int?,
        packageVariant: String?,
        packageStationTypeSnapshot: String?,
        extraControllers: Int,
        orderId: String?,
    ): Int

    /**
     * Persist a real recovery receipt and authoritative running snapshot while
     * deliberately keeping the local safety blocker. This is used when an old
     * hourly Stop predates the server receipt-time Start (or another billing
     * invariant is ambiguous): ordinary Stop/Send must remain unavailable.
     */
    @Query(
        "UPDATE local_gaming_sessions SET serverId = :serverId, stationId = :stationId, " +
            "shiftId = :shiftId, customerPhone = :customerPhone, timerMinutes = :timerMinutes, " +
            "legacyOriginalCapturedStartAtMillis = " +
            "COALESCE(legacyOriginalCapturedStartAtMillis, startedAtMillis), " +
            "legacyOriginalCapturedStopAtMillis = " +
            "COALESCE(legacyOriginalCapturedStopAtMillis, endAtMillis), " +
            "startedAtMillis = :startedAtMillis, state = 'start_rejected', status = 'start_failed', " +
            "timerEndsAtMillis = :timerEndsAtMillis, billableMinutes = :billableMinutes, " +
            "amountMinor = :amountMinor, ratePerHourMinor = :ratePerHourMinor, " +
            "packageId = COALESCE(:packageId, packageId), billingMode = :billingMode, " +
            "packagePriceMinor = :packagePriceMinor, " +
            "packageDurationMinutes = :packageDurationMinutes, packageVariant = :packageVariant, " +
            "packageStationTypeSnapshot = :packageStationTypeSnapshot, " +
            "extraControllers = :extraControllers, orderId = :orderId, lastError = :reviewError, " +
            "legacyResolutionAttemptState = 'resolved', legacyResolutionError = :reviewError, " +
            "legacyResolvedAtMillis = :resolvedAtMillis, legacyResolutionReceiptId = :receiptId " +
            "WHERE localId = :localId AND serverId IS NULL AND state = 'start_rejected' " +
            "AND legacyResolution = :resolution AND legacyResolutionReason = :reason " +
            "AND legacyResolvedByUserId = :actorUserId " +
            "AND ((legacyResolutionReferenceOrderId IS NULL AND :referenceOrderId IS NULL) OR " +
            "legacyResolutionReferenceOrderId = :referenceOrderId) " +
            "AND legacyResolutionAttemptState IN ('pending', 'ambiguous') " +
            "AND legacyResolutionReceiptId IS NULL AND :receiptId > 0 AND :resolvedAtMillis > 0",
    )
    suspend fun retainRecoveredLegacyBillingReview(
        localId: String,
        resolution: String,
        reason: String,
        referenceOrderId: String?,
        actorUserId: String,
        receiptId: Long,
        resolvedAtMillis: Long,
        reviewError: String,
        serverId: String,
        stationId: String,
        shiftId: String?,
        customerPhone: String?,
        timerMinutes: Int?,
        startedAtMillis: Long,
        timerEndsAtMillis: Long?,
        billableMinutes: Int?,
        amountMinor: Long?,
        ratePerHourMinor: Long?,
        packageId: String?,
        billingMode: String?,
        packagePriceMinor: Long?,
        packageDurationMinutes: Int?,
        packageVariant: String?,
        packageStationTypeSnapshot: String?,
        extraControllers: Int,
        orderId: String?,
    ): Int

    /**
     * Store the owner receipt and authoritative shared-board row together. A
     * crash can therefore expose neither a cleared blocker without its server
     * session nor a recovered server session while the local proof remains in
     * an indeterminate state.
     */
    @Transaction
    suspend fun confirmRecoveredLegacyServerSession(
        localId: String,
        capturedResolution: String,
        reason: String,
        referenceOrderId: String?,
        actorUserId: String,
        receiptId: Long,
        resolvedAtMillis: Long,
        authoritative: GamingSessionCacheEntity,
        disposition: RecoveredLegacyServerDisposition,
        billingReviewError: String? = null,
    ): Boolean {
        if (!authoritative.hasSafeRecoveredLegacyBillingEvidence()) return false
        if (authoritative.status !in setOf("active", "paused", "ended", "cancelled")) return false
        val retained = localSessionById(localId) ?: return false
        // A recovered server Start can still owe the original offline
        // amendment/attendance/Stop. Its captured timestamps may predate the
        // server's recovered start time, so do not replay or discard them
        // automatically. Keep the audited session and shift visibly blocked.
        val unresolvedActions = sessionActionsForKey(localId).filter {
            it.state !in setOf(GamingSessionActionState.CONFIRMED, GamingSessionActionState.DISCARDED)
        }
        val dependentActionsNeedReview = when (disposition) {
            RecoveredLegacyServerDisposition.RESOLVE_LOCAL -> unresolvedActions.isNotEmpty()
            RecoveredLegacyServerDisposition.RESTORE_CAPTURED_STOP ->
                unresolvedActions.any { it.actionType != GamingSessionActionType.STOP } &&
                    !recoveredStartDependentChronologyIsSafe(retained, authoritative, unresolvedActions)
            RecoveredLegacyServerDisposition.RETAIN_BILLING_REVIEW -> false
        }
        val effectiveDisposition = if (dependentActionsNeedReview) {
            RecoveredLegacyServerDisposition.RETAIN_BILLING_REVIEW
        } else {
            disposition
        }
        if (
            authoritative.billingMode == "hourly" &&
            retained.ratePerHourMinor != authoritative.ratePerHourMinor &&
            effectiveDisposition != RecoveredLegacyServerDisposition.RETAIN_BILLING_REVIEW
        ) return false
        if (
            effectiveDisposition == RecoveredLegacyServerDisposition.RESTORE_CAPTURED_STOP &&
            authoritative.status !in setOf("active", "paused")
        ) return false
        if (
            effectiveDisposition == RecoveredLegacyServerDisposition.RESTORE_CAPTURED_STOP &&
            retained.endAtMillis == null
        ) return false
        if (
            effectiveDisposition == RecoveredLegacyServerDisposition.RESTORE_CAPTURED_STOP &&
            authoritative.billingMode == "hourly" &&
            requireNotNull(retained.endAtMillis) < authoritative.startAtMillis &&
            (referenceOrderId == null || authoritative.orderId != referenceOrderId)
        ) return false
        if (
            effectiveDisposition == RecoveredLegacyServerDisposition.RESOLVE_LOCAL &&
            authoritative.status in setOf("active", "paused") && retained.endAtMillis != null
        ) return false
        val changed = when (effectiveDisposition) {
            RecoveredLegacyServerDisposition.RESTORE_CAPTURED_STOP ->
                adoptRecoveredLegacyStartForPendingStop(
                localId = localId,
                resolution = capturedResolution,
                reason = reason,
                referenceOrderId = referenceOrderId,
                actorUserId = actorUserId,
                receiptId = receiptId,
                resolvedAtMillis = resolvedAtMillis,
                serverId = authoritative.id,
                stationId = authoritative.stationId,
                shiftId = authoritative.shiftId,
                customerPhone = authoritative.customerPhone,
                timerMinutes = authoritative.timerMinutes,
                startedAtMillis = authoritative.startAtMillis,
                authoritativeStatus = authoritative.status,
                timerEndsAtMillis = authoritative.timerEndsAtMillis,
                billableMinutes = authoritative.billableMinutes,
                amountMinor = authoritative.amountMinor,
                ratePerHourMinor = authoritative.ratePerHourMinor,
                packageId = authoritative.packageId,
                billingMode = authoritative.billingMode,
                packagePriceMinor = authoritative.packagePriceMinorSnapshot,
                packageDurationMinutes = authoritative.packageDurationMinutesSnapshot,
                packageVariant = authoritative.packageVariantSnapshot,
                packageStationTypeSnapshot = authoritative.packageStationTypeSnapshot,
                extraControllers = authoritative.extraControllers,
                orderId = authoritative.orderId,
            )
            RecoveredLegacyServerDisposition.RETAIN_BILLING_REVIEW -> {
                retainRecoveredLegacyBillingReview(
                    localId = localId,
                    resolution = capturedResolution,
                    reason = reason,
                    referenceOrderId = referenceOrderId,
                    actorUserId = actorUserId,
                    receiptId = receiptId,
                    resolvedAtMillis = resolvedAtMillis,
                    reviewError = if (dependentActionsNeedReview) {
                        RECOVERED_START_DEPENDENT_ACTION_REVIEW_ERROR
                    } else {
                        billingReviewError?.trim()?.takeIf(String::isNotEmpty) ?: return false
                    },
                    serverId = authoritative.id,
                    stationId = authoritative.stationId,
                    shiftId = authoritative.shiftId,
                    customerPhone = authoritative.customerPhone,
                    timerMinutes = authoritative.timerMinutes,
                    startedAtMillis = authoritative.startAtMillis,
                    timerEndsAtMillis = authoritative.timerEndsAtMillis,
                    billableMinutes = authoritative.billableMinutes,
                    amountMinor = authoritative.amountMinor,
                    ratePerHourMinor = authoritative.ratePerHourMinor,
                    packageId = authoritative.packageId,
                    billingMode = authoritative.billingMode,
                    packagePriceMinor = authoritative.packagePriceMinorSnapshot,
                    packageDurationMinutes = authoritative.packageDurationMinutesSnapshot,
                    packageVariant = authoritative.packageVariantSnapshot,
                    packageStationTypeSnapshot = authoritative.packageStationTypeSnapshot,
                    extraControllers = authoritative.extraControllers,
                    orderId = authoritative.orderId,
                )
            }
            RecoveredLegacyServerDisposition.RESOLVE_LOCAL -> {
                confirmLegacyPackageResolution(
                    localId = localId,
                    resolution = capturedResolution,
                    reason = reason,
                    referenceOrderId = referenceOrderId,
                    actorUserId = actorUserId,
                    receiptId = receiptId,
                    resolvedAtMillis = resolvedAtMillis,
                )
            }
        }
        if (changed != 1) return false
        if (effectiveDisposition == RecoveredLegacyServerDisposition.RESTORE_CAPTURED_STOP) {
            resolveSessionActionServerId(localId, authoritative.id)
        }
        upsertSessionCache(listOf(authoritative))
        return true
    }

    // ---------------------------------------------- paid package extensions

    @Insert(onConflict = OnConflictStrategy.ABORT)
    suspend fun insertPackageExtensionAction(action: LocalGamingPackageExtensionEntity)

    @Query(
        "SELECT COUNT(*) FROM local_gaming_package_extensions " +
            "WHERE serverSessionId = :serverSessionId AND state NOT IN ('confirmed', 'discarded')",
    )
    suspend fun unresolvedPackageExtensionCount(serverSessionId: String): Int

    /**
     * Captures exactly one unresolved financial extension per server session.
     * The immutable UUID is never upserted, so an accidental key collision
     * cannot rewrite the amount/package snapshot of an earlier request.
     */
    @Transaction
    suspend fun capturePackageExtension(action: LocalGamingPackageExtensionEntity): Boolean {
        require(action.state == GamingPackageExtensionState.PENDING)
        require(runCatching { UUID.fromString(action.actionId) }.isSuccess)
        require(action.serverSessionId.isNotBlank())
        require(!action.shiftId.isNullOrBlank())
        require(action.packageId.isNotBlank())
        require(action.expectedPackagePriceMinor > 0L)
        require(action.expectedPackageDurationMinutes > 0)
        require(action.expectedPackageVariant.isNotBlank())
        require(action.expectedSessionTimerMinutes >= 0)
        require(action.expectedSessionAmountMinor >= 0L)
        require(action.createdAtMillis > 0L)
        require(action.lastError == null)
        require(action.resolvedAtMillis == null)
        require(action.resolutionReason == null)
        if (unresolvedPackageExtensionCount(action.serverSessionId) > 0) return false
        insertPackageExtensionAction(action)
        return true
    }

    @Insert(onConflict = OnConflictStrategy.ABORT)
    suspend fun insertSessionAction(action: LocalGamingSessionActionEntity)

    @Query("SELECT COALESCE(MAX(sequence), 0) FROM local_gaming_session_actions WHERE sessionKey = :sessionKey")
    suspend fun maxSessionActionSequence(sessionKey: String): Long

    @Query(
        "SELECT * FROM local_gaming_session_actions WHERE sessionKey = :sessionKey " +
            "ORDER BY sequence, actionId",
    )
    suspend fun sessionActionsForKey(sessionKey: String): List<LocalGamingSessionActionEntity>

    @Transaction
    suspend fun captureSessionAction(action: LocalGamingSessionActionEntity): LocalGamingSessionActionEntity {
        require(action.sequence == 0L)
        require(action.actionType in setOf(
            GamingSessionActionType.EXTEND,
            GamingSessionActionType.AMEND,
            GamingSessionActionType.PARTICIPANT_JOIN,
            GamingSessionActionType.PARTICIPANT_LEAVE,
            GamingSessionActionType.STOP,
        ))
        require(action.sessionKey.isNotBlank() && action.shiftId.isNotBlank())
        require(action.ownerCompanyId.isNotBlank() && action.ownerUserId.isNotBlank())
        require(action.branchId.isNotBlank() && action.terminalId.isNotBlank())
        require(action.occurredAtMillis > 0L)
        require(action.state == GamingSessionActionState.PENDING && action.lastError == null)
        val sequenced = action.copy(sequence = maxSessionActionSequence(action.sessionKey) + 1L)
        insertSessionAction(sequenced)
        return sequenced
    }

    @Transaction
    suspend fun captureSequencedPackageExtension(
        extension: LocalGamingPackageExtensionEntity,
        queueAction: LocalGamingSessionActionEntity,
    ): Boolean {
        if (!capturePackageExtension(extension)) return false
        captureSessionAction(queueAction)
        return true
    }

    @Query(
        "SELECT * FROM local_gaming_session_actions WHERE state NOT IN ('confirmed','discarded') " +
            "ORDER BY sessionKey, sequence, actionId",
    )
    suspend fun sessionActionsForSync(): List<LocalGamingSessionActionEntity>

    @Query(
        "SELECT COUNT(*) FROM local_gaming_session_actions " +
            "WHERE state NOT IN ('confirmed','discarded') AND (" +
            "serverSessionId = :sessionId OR localSessionId = :sessionId OR sessionKey = :sessionId)",
    )
    suspend fun unresolvedSessionActionCount(sessionId: String): Int

    @Query(
        "SELECT * FROM local_gaming_session_actions WHERE state NOT IN ('confirmed','discarded') " +
            "ORDER BY sessionKey, sequence, actionId",
    )
    fun observeUnresolvedSessionActions(): Flow<List<LocalGamingSessionActionEntity>>

    /** Keep a confirmed Join's ID mapping visible only until its dependent Leave resolves. */
    @Query(
        "SELECT a.* FROM local_gaming_session_actions a WHERE " +
            "a.state NOT IN ('confirmed','discarded') OR " +
            "(a.actionType = 'participant_join' AND a.state = 'confirmed' AND EXISTS (" +
            "SELECT 1 FROM local_gaming_session_actions leave_action WHERE " +
            "leave_action.actionType = 'participant_leave' AND " +
            "leave_action.participantReference = a.actionId AND " +
            "leave_action.state NOT IN ('confirmed','discarded'))) " +
            "ORDER BY a.sessionKey, a.sequence, a.actionId",
    )
    fun observeSessionActionsForBoard(): Flow<List<LocalGamingSessionActionEntity>>

    @Query("SELECT * FROM local_gaming_session_actions WHERE actionId = :actionId LIMIT 1")
    suspend fun sessionAction(actionId: String): LocalGamingSessionActionEntity?

    @Query(
        "UPDATE local_gaming_session_actions SET serverSessionId = :serverSessionId " +
            "WHERE localSessionId = :localSessionId AND serverSessionId IS NULL " +
            "AND state NOT IN ('confirmed','discarded')",
    )
    suspend fun resolveSessionActionServerId(localSessionId: String, serverSessionId: String): Int

    @Query(
        "UPDATE local_gaming_session_actions SET resultParticipantId = :participantId " +
            "WHERE actionId = :actionId AND actionType = 'participant_join' " +
            "AND state IN ('pending','ambiguous')",
    )
    suspend fun setJoinedParticipantId(actionId: String, participantId: String): Int

    @Query(
        "UPDATE local_gaming_session_actions SET state = 'confirmed', lastError = NULL, " +
            "resolvedAtMillis = :resolvedAtMillis, resultParticipantId = COALESCE(:participantId, resultParticipantId) " +
            "WHERE actionId = :actionId AND state IN ('pending','ambiguous')",
    )
    suspend fun markSessionActionConfirmed(
        actionId: String,
        resolvedAtMillis: Long,
        participantId: String? = null,
    ): Int

    @Query(
        "UPDATE local_gaming_session_actions SET state = 'ambiguous', lastError = :error " +
            "WHERE actionId = :actionId AND state IN ('pending','ambiguous')",
    )
    suspend fun markSessionActionAmbiguous(actionId: String, error: String): Int

    @Query(
        "UPDATE local_gaming_session_actions SET state = 'rejected', lastError = :error " +
            "WHERE actionId = :actionId AND state IN ('pending','ambiguous')",
    )
    suspend fun markSessionActionRejected(actionId: String, error: String): Int

    @Query(
        "UPDATE local_gaming_session_actions SET state = 'pending', lastError = NULL " +
            "WHERE actionId = :actionId AND state = 'rejected'",
    )
    suspend fun retryRejectedSessionAction(actionId: String): Int

    @Query(
        "UPDATE local_gaming_session_actions SET state = 'pending', lastError = NULL, " +
            "occurredAtMillis = :occurredAtMillis, expectedParticipantRevision = :participantRevision, " +
            "expectedBillingRevision = :billingRevision " +
            "WHERE actionId = :actionId AND actionType = 'stop' AND state = 'rejected'",
    )
    suspend fun recaptureRejectedStopAction(
        actionId: String,
        occurredAtMillis: Long,
        participantRevision: Int,
        billingRevision: Int,
    ): Int

    @Query(
        "UPDATE local_gaming_session_actions SET state = 'discarded', resolvedAtMillis = :resolvedAtMillis " +
            "WHERE actionId = :actionId AND state = 'rejected'",
    )
    suspend fun discardRejectedSessionAction(actionId: String, resolvedAtMillis: Long): Int

    @Query(
        "UPDATE local_gaming_session_actions SET state = 'discarded', " +
            "resolvedAtMillis = :resolvedAtMillis, " +
            "lastError = CASE WHEN lastError IS NULL OR trim(lastError) = '' " +
            "THEN 'Retired by rejected-Start audit receipt #' || :receiptId " +
            "ELSE lastError || ' | Retired by rejected-Start audit receipt #' || :receiptId END " +
            "WHERE serverSessionId IS NULL AND (localSessionId = :localId OR sessionKey = :localId) " +
            "AND state NOT IN ('confirmed', 'discarded') AND :receiptId > 0 AND :resolvedAtMillis > 0",
    )
    suspend fun discardActionsForAuditedRejectedStart(
        localId: String,
        receiptId: Long,
        resolvedAtMillis: Long,
    ): Int

    @Query("SELECT * FROM local_gaming_package_extensions WHERE actionId = :actionId LIMIT 1")
    suspend fun packageExtensionAction(actionId: String): LocalGamingPackageExtensionEntity?

    /** Ambiguous requests replay with their original action UUID/idempotency key. */
    @Query(
        "SELECT * FROM local_gaming_package_extensions " +
            "WHERE state IN ('pending', 'ambiguous') ORDER BY createdAtMillis ASC, actionId ASC",
    )
    suspend fun packageExtensionsForSync(): List<LocalGamingPackageExtensionEntity>

    @Query(
        "SELECT * FROM local_gaming_package_extensions " +
            "WHERE state NOT IN ('confirmed', 'discarded') " +
            "ORDER BY createdAtMillis ASC, actionId ASC",
    )
    fun observeUnresolvedPackageExtensions(): Flow<List<LocalGamingPackageExtensionEntity>>

    @Query(
        "UPDATE local_gaming_package_extensions SET state = 'ambiguous', lastError = :error " +
            "WHERE actionId = :actionId AND state IN ('pending', 'ambiguous', 'rejected')",
    )
    suspend fun markPackageExtensionAmbiguous(actionId: String, error: String): Int

    @Query(
        "UPDATE local_gaming_package_extensions SET state = 'confirmed', lastError = NULL " +
            "WHERE actionId = :actionId AND state IN ('pending', 'ambiguous', 'rejected')",
    )
    suspend fun markPackageExtensionConfirmed(actionId: String): Int

    @Query(
        "UPDATE local_gaming_package_extensions SET state = 'rejected', lastError = :error " +
            "WHERE actionId = :actionId AND state IN ('pending', 'ambiguous')",
    )
    suspend fun markPackageExtensionRejected(actionId: String, error: String): Int

    @Query(
        "UPDATE local_gaming_package_extensions SET state = 'discarded', " +
            "resolvedAtMillis = :resolvedAtMillis, resolutionReason = trim(:reason) " +
            "WHERE actionId = :actionId AND state = 'rejected' " +
            "AND :resolvedAtMillis > 0 AND length(trim(:reason)) BETWEEN 3 AND 500",
    )
    suspend fun markRejectedPackageExtensionDiscarded(
        actionId: String,
        reason: String,
        resolvedAtMillis: Long,
    ): Int

    /**
     * Retains deterministic-refusal evidence after a deliberate staff
     * acknowledgement. Pending/ambiguous money writes cannot pass the CAS.
     */
    @Transaction
    suspend fun discardRejectedPackageExtension(
        actionId: String,
        reason: String,
        resolvedAtMillis: Long,
    ): Int {
        val normalizedReason = reason.trim()
        require(normalizedReason.length in 3..500)
        require(resolvedAtMillis > 0L)
        val changed = markRejectedPackageExtensionDiscarded(
            actionId = actionId,
            reason = normalizedReason,
            resolvedAtMillis = resolvedAtMillis,
        )
        if (changed == 1) discardRejectedSessionAction(actionId, resolvedAtMillis)
        return changed
    }
}

/**
 * A quarantined pre-v28 package Start may only adopt a server row whose
 * locked amount and package discriminator are complete enough to stop/send
 * safely. A retired package legitimately has all four catalogue snapshots
 * absent; a partially populated snapshot is corruption and remains blocked.
 */
internal fun GamingSessionCacheEntity.hasSafeRecoveredLegacyBillingEvidence(): Boolean {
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
