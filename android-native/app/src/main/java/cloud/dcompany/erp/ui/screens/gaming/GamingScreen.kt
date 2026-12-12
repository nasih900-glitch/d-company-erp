package cloud.dcompany.erp.ui.screens.gaming

import android.content.res.Configuration
import cloud.dcompany.erp.core.auth.ShiftAccess
import cloud.dcompany.erp.ui.ReviewLayoutController
import cloud.dcompany.erp.ui.rememberTouchExplorationEnabled
import cloud.dcompany.erp.ui.screens.shift.InlineShiftOpeningWorkspace
import cloud.dcompany.erp.ui.screens.shift.ShiftBlockerActions

import cloud.dcompany.erp.ui.theme.operationalDanger
import cloud.dcompany.erp.ui.theme.operationalDangerContainer
import cloud.dcompany.erp.ui.theme.operationalGood
import cloud.dcompany.erp.ui.theme.operationalGoodContainer
import cloud.dcompany.erp.ui.theme.operationalInformation
import cloud.dcompany.erp.ui.theme.operationalInformationContainer
import cloud.dcompany.erp.ui.theme.operationalWarning
import cloud.dcompany.erp.ui.theme.operationalWarningContainer

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.clickable
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.text.BasicText
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.ScrollState
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxScope
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.absoluteOffset
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.ime
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.layout.wrapContentHeight
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.relocation.BringIntoViewRequester
import androidx.compose.foundation.relocation.bringIntoViewRequester
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.foundation.lazy.grid.rememberLazyGridState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.Send
import androidx.compose.material.icons.filled.Air
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Block
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material.icons.filled.ChevronLeft
import androidx.compose.material.icons.filled.ChevronRight
import androidx.compose.material.icons.filled.CloudOff
import androidx.compose.material.icons.filled.CloudUpload
import androidx.compose.material.icons.filled.DirectionsCar
import androidx.compose.material.icons.filled.Error
import androidx.compose.material.icons.filled.ExpandLess
import androidx.compose.material.icons.filled.ExpandMore
import androidx.compose.material.icons.filled.HourglassTop
import androidx.compose.material.icons.filled.LiveTv
import androidx.compose.material.icons.filled.PauseCircle
import androidx.compose.material.icons.filled.Payments
import androidx.compose.material.icons.filled.People
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.filled.RestaurantMenu
import androidx.compose.material.icons.filled.Schedule
import androidx.compose.material.icons.filled.SportsEsports
import androidx.compose.material.icons.filled.StopCircle
import androidx.compose.material.icons.filled.SwapHoriz
import androidx.compose.material.icons.filled.Visibility
import androidx.compose.material.icons.filled.Warning
import cloud.dcompany.erp.ui.components.LiquidAlertDialog as AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.FilterChip
import androidx.compose.material3.FilterChipDefaults
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.SnackbarDuration
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.MutableIntState
import androidx.compose.runtime.MutableState
import androidx.compose.runtime.SideEffect
import androidx.compose.runtime.State
import androidx.compose.runtime.derivedStateOf
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.mapSaver
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.saveable.listSaver
import androidx.compose.runtime.setValue
import androidx.compose.runtime.structuralEqualityPolicy
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.withFrameNanos
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.LocalLayoutDirection
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.platform.LocalSoftwareKeyboardController
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.drawWithCache
import androidx.compose.ui.graphics.BlendMode
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.CompositingStrategy
import androidx.compose.ui.graphics.RectangleShape
import androidx.compose.ui.graphics.Shape
import androidx.compose.ui.graphics.Shadow
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.luminance
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.focus.onFocusChanged
import androidx.compose.ui.layout.LocalPinnableContainer
import androidx.compose.ui.layout.onGloballyPositioned
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.layout.layout
import androidx.compose.ui.layout.Layout
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.selected
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.paneTitle
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.DpSize
import androidx.compose.ui.unit.constrainWidth
import androidx.compose.ui.unit.Constraints
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.IntRect
import androidx.compose.ui.unit.IntSize
import androidx.compose.ui.unit.sp
import kotlin.math.cos
import kotlin.math.sin
import androidx.compose.ui.window.DialogProperties
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import androidx.compose.ui.window.Dialog
import kotlinx.coroutines.launch
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.lifecycle.repeatOnLifecycle
import cloud.dcompany.erp.core.auth.GAMING_SHIFT_ACCESS_REQUIRED_MESSAGE
import cloud.dcompany.erp.core.auth.GamingAccess
import cloud.dcompany.erp.core.auth.VIEW_ONLY_MESSAGE
import cloud.dcompany.erp.core.auth.TerminalPurpose
import cloud.dcompany.erp.core.db.GamingLegacyResolution
import cloud.dcompany.erp.core.db.GamingLegacyResolutionAttemptState
import cloud.dcompany.erp.core.db.GamingPackageExtensionState
import cloud.dcompany.erp.core.db.GamingCleanupWorkflowStatus
import cloud.dcompany.erp.core.db.GamingSessionAddonActionState
import cloud.dcompany.erp.core.db.GamingSessionAddonActionType
import cloud.dcompany.erp.core.db.GamingSessionActionState
import cloud.dcompany.erp.core.db.GamingSessionActionType
import cloud.dcompany.erp.core.db.LocalGamingSessionActionEntity
import cloud.dcompany.erp.core.db.MenuItemEntity
import cloud.dcompany.erp.core.db.GamingSessionState
import cloud.dcompany.erp.core.db.LEGACY_PACKAGE_START_REVIEW_ERROR
import cloud.dcompany.erp.core.db.gamingCleanupWorkflowMessageOrNull
import cloud.dcompany.erp.core.money.parseRupeesToMinor
import cloud.dcompany.erp.core.net.asRupees
import cloud.dcompany.erp.ui.components.ActionIntent
import cloud.dcompany.erp.ui.components.CompactStatCard
import cloud.dcompany.erp.ui.components.DesignedEmptyState
import cloud.dcompany.erp.ui.components.ErpButton
import cloud.dcompany.erp.ui.components.MetricCard
import cloud.dcompany.erp.ui.components.NumericValue
import cloud.dcompany.erp.ui.components.OperationalBanner
import cloud.dcompany.erp.ui.components.OperationalStatusBadge
import cloud.dcompany.erp.ui.components.SectionCard
import cloud.dcompany.erp.ui.components.SectionCardSurfaceMode
import cloud.dcompany.erp.ui.components.TouchMoneyEntry
import cloud.dcompany.erp.ui.components.UiTone
import cloud.dcompany.erp.ui.components.ViewOnlyNotice
import cloud.dcompany.erp.ui.components.VOID_REASON_COMPACT_EDITOR_HEIGHT
import cloud.dcompany.erp.ui.components.VOID_REASON_OTHER_ID
import cloud.dcompany.erp.ui.components.VoidReasonInput
import cloud.dcompany.erp.ui.components.resolvedVoidReason
import cloud.dcompany.erp.ui.screens.ProductConfigurationDialog
import cloud.dcompany.erp.ui.screens.CartModifierSelection
import cloud.dcompany.erp.ui.screens.configuredUnitPriceMinor
import cloud.dcompany.erp.ui.screens.businessClockTime
import cloud.dcompany.erp.ui.theme.Brand
import cloud.dcompany.erp.ui.theme.Radius
import cloud.dcompany.erp.ui.theme.Spacing
import cloud.dcompany.erp.ui.theme.LocalWorkspaceGlassScene
import cloud.dcompany.erp.ui.theme.LocalWorkspaceReviewFinish
import cloud.dcompany.erp.ui.theme.WorkspaceGlassRole
import cloud.dcompany.erp.ui.theme.WorkspacePanelShape
import cloud.dcompany.erp.ui.theme.WorkspaceGlassRoleStyle
import cloud.dcompany.erp.ui.theme.workspaceGlass
import cloud.dcompany.erp.ui.theme.workspaceGlassRoleStyle
import cloud.dcompany.erp.ui.theme.WorkspaceInteractionFeedback
import cloud.dcompany.erp.ui.remote.RemoteSensitiveContent
import java.time.Instant
import java.util.Locale
import kotlinx.coroutines.delay
import kotlinx.coroutines.isActive

internal enum class StationVisualState {
    Available,
    Disabled,
    Starting,
    StartFailed,
    Active,
    Overtime,
    Paused,
    Stopping,
    StopFailed,
    PaymentDue,
    PosLinked,
    SendPending,
    SendRejected,
    CancellationRequired,
    BillingMissing,
    Unavailable,
}

private val GamingTableShape = RoundedCornerShape(4.dp)
private val GamingExpansionShape = WorkspacePanelShape

@Composable
private fun Modifier.gamingGlass(role: WorkspaceGlassRole, shape: Shape): Modifier = workspaceGlass(
    scene = LocalWorkspaceGlassScene.current,
    role = role,
    day = MaterialTheme.colorScheme.background.luminance() > 0.5f,
    shape = shape,
)

/** Dialog roots opt into the same static workspace scene without capturing application content. */
@Composable
private fun Modifier.gamingModalGlass(shape: Shape): Modifier = workspaceGlass(
    scene = LocalWorkspaceGlassScene.current,
    role = WorkspaceGlassRole.MODAL,
    day = MaterialTheme.colorScheme.background.luminance() > 0.5f,
    shape = shape,
    allowWindowProjection = true,
)

@Composable
private fun gamingGlassStyle(role: WorkspaceGlassRole): WorkspaceGlassRoleStyle =
    workspaceGlassRoleStyle(
        role = role,
        day = MaterialTheme.colorScheme.background.luminance() > 0.5f,
    )

@Composable
private fun GamingGlassContent(
    role: WorkspaceGlassRole,
    content: @Composable () -> Unit,
) {
    val style = gamingGlassStyle(role)
    val typography = MaterialTheme.typography
    val shapes = MaterialTheme.shapes
    MaterialTheme(
        colorScheme = MaterialTheme.colorScheme.copy(
            onSurface = style.primaryContent,
            onSurfaceVariant = style.secondaryContent,
            onPrimaryContainer = style.iconContent,
        ),
        typography = typography,
        shapes = shapes,
    ) { WorkspaceInteractionFeedback(content) }
}

@Composable
private fun GamingSelectedWorkspaceLayer(
    role: WorkspaceGlassRole,
    tag: String,
    continuous: Boolean = false,
    content: @Composable () -> Unit,
) {
    GamingGlassContent(role) {
        Column(
            modifier = Modifier.fillMaxWidth()
                .then(
                    if (continuous) {
                        Modifier.padding(horizontal = Spacing.xs, vertical = Spacing.sm)
                    } else {
                        Modifier.gamingGlass(role, Radius.shapeSm).padding(Spacing.sm)
                    },
                )
                .testTag(tag),
            verticalArrangement = Arrangement.spacedBy(Spacing.sm),
        ) {
            content()
        }
    }
}

internal fun gamingStationGlassRole(selected: Boolean): WorkspaceGlassRole =
    if (selected) WorkspaceGlassRole.SELECTED_OUTLINE else WorkspaceGlassRole.PANEL

internal data class StationPresentation(
    val state: StationVisualState,
    val statusLabel: String,
    val tone: UiTone,
    val statusIcon: ImageVector,
)

internal data class GamingStationRowProjection(
    val presentation: StationPresentation,
    val timerValue: String,
    val pricingValue: String,
)

internal data class GamingActionFinish(
    val container: Color,
    val content: Color,
)

internal fun gamingActionFinish(intent: ActionIntent, day: Boolean): GamingActionFinish? = when (intent) {
    ActionIntent.Primary -> if (day) {
        GamingActionFinish(Color(0xFF8A6100), Color.White)
    } else {
        GamingActionFinish(Color(0xFFFFD84D), Color(0xFF171104))
    }
    ActionIntent.Destructive -> GamingActionFinish(Color(0xFFB4232D), Color.White)
    else -> null
}

internal data class StationFilter(val id: String, val label: String)

private val GAMING_INLINE_EDITOR_STATES = setOf(
    StationVisualState.Starting,
    StationVisualState.Active,
    StationVisualState.Overtime,
    StationVisualState.Paused,
    StationVisualState.StopFailed,
)

private val GAMING_PINNED_SESSION_ACTION_STATES = setOf(
    StationVisualState.Starting,
    StationVisualState.Active,
    StationVisualState.Overtime,
    StationVisualState.Paused,
    StationVisualState.StopFailed,
)

private val GAMING_ACTIVE_PACKAGE_SUBTOTAL_STATES = setOf(
    StationVisualState.Starting,
    StationVisualState.Active,
    StationVisualState.Overtime,
    StationVisualState.Paused,
    StationVisualState.Stopping,
    StationVisualState.StopFailed,
)

internal fun gamingInlineEditorAvailable(state: StationVisualState?): Boolean =
    state in GAMING_INLINE_EDITOR_STATES

internal fun gamingInlineStopVisible(
    state: StationVisualState?,
    canRequestStop: Boolean,
): Boolean = canRequestStop && gamingInlineEditorAvailable(state)

private val GamingPrimaryActionSupportHeight = 36.dp

/**
 * Reserves the same space below Start/Stop in every selected-station state.
 * Guidance may occupy it, but opening an inline editor or gaining pause
 * capability must not move the primary action under the operator's finger.
 */
@Composable
private fun GamingPrimaryActionSupportArea(
    content: (@Composable () -> Unit)? = null,
) {
    Box(
        Modifier.fillMaxWidth().height(GamingPrimaryActionSupportHeight),
        contentAlignment = Alignment.TopStart,
    ) {
        content?.invoke()
    }
}

private data class StopRequest(val station: Station, val session: GameSession)
private data class PackageExtensionRequest(
    val session: GameSession,
    val extensions: List<GamingPackage>,
)

internal data class PackageExtensionReview(
    val station: Station,
    val session: GameSession,
    val extension: GamingPackage,
)

private data class InlinePackageExtensionPreview(
    val station: Station,
    val session: GameSession,
    val extensions: List<GamingPackage>,
    val selectedPackageId: String,
) {
    fun review(): PackageExtensionReview? = extensions.firstOrNull {
        it.id == selectedPackageId
    }?.let { PackageExtensionReview(station, session, it) }
}

private data class PackageExtensionDiscardRequest(
    val action: PackageExtensionActionUi,
)

private data class AddonConfigurationRequest(
    val session: GameSession,
    val item: MenuItemEntity,
    val qty: Int = 1,
)

internal data class AddonReviewRequest(
    val session: GameSession,
    val stationName: String,
    val item: MenuItemEntity,
    val variant: cloud.dcompany.erp.core.db.MenuVariantEntity?,
    val modifiers: List<CartModifierSelection>,
    val note: String?,
    val qty: Int,
)

private data class AddonVoidRequest(
    val session: GameSession,
    val addon: GamingSessionAddonUi,
)

private data class ParticipantJoinReview(
    val customerId: String?,
    val name: String?,
    val phone: String?,
    val participantIdentityId: String? = null,
)

/**
 * Keeps fixed AlertDialog title/footer actions outside system navigation on
 * compact landscape windows while allowing the operational form body to
 * scroll. Taller windows retain the original, intentionally dense 440dp cap.
 */
internal fun gamingDialogBodyMaxHeight(screenHeightDp: Int) =
    (screenHeightDp.dp * 0.55f).coerceAtMost(440.dp)

/**
 * Android dialog/IME inset dispatch varies by OEM and can cover or displace a
 * footer even on a tall tablet. The compact no-add-on custom-reason branch
 * therefore keeps its recovery and confirmation actions inside a bounded
 * body. Full operational forms, including retained add-ons and their target
 * picker, keep the standard scrollable dialog height.
 */
internal fun useCompactVoidCustomLayout(selectedReasonId: String?) =
    selectedReasonId == VOID_REASON_OTHER_ID

internal fun voidDialogBodyMaxHeight(
    screenHeightDp: Int,
    compactCustomLayout: Boolean,
) = if (compactCustomLayout) {
    VOID_REASON_COMPACT_EDITOR_HEIGHT.coerceAtMost(gamingDialogBodyMaxHeight(screenHeightDp))
} else {
    gamingDialogBodyMaxHeight(screenHeightDp)
}

/**
 * The command workspace needs enough room for a useful station floor and a
 * persistent action panel at the same time. Smaller landscape tablets retain
 * the proven single-board card flow instead of squeezing two unusable panes
 * beside one another.
 */
internal fun useGamingCommandWorkspace(widthDp: Int, heightDp: Int): Boolean =
    widthDp >= 980 && heightDp >= 600

// A process-only namespace prevents restoring drafts from an earlier app process.
// Neither the profile nor the lease is written to SavedState; Compose saves only
// the existing non-customer selections under this authority's composition key.
private val gamingDraftProcessNonce = java.util.UUID.randomUUID().toString()

internal data class GamingDraftAuthority(
    val lease: cloud.dcompany.erp.core.auth.CacheScopeLease,
    val profile: cloud.dcompany.erp.core.net.MeResponse,
    val processNonce: String = gamingDraftProcessNonce,
)

internal fun gamingDraftAuthority(
    profile: cloud.dcompany.erp.core.net.MeResponse,
    lease: cloud.dcompany.erp.core.auth.CacheScopeLease?,
    validatedTerminalId: String?,
): GamingDraftAuthority? {
    val scope = lease?.scope ?: return null
    val terminalId = validatedTerminalId?.trim()?.takeIf(String::isNotEmpty) ?: return null
    if (scope.userId != profile.userId.trim() || scope.companyId != profile.companyId.trim() ||
        scope.branchId != profile.branchId?.trim()?.takeIf(String::isNotEmpty) ||
        scope.terminalId != terminalId
    ) return null
    return GamingDraftAuthority(lease, profile)
}

private val LocalGamingDraftAuthority =
    androidx.compose.runtime.staticCompositionLocalOf<GamingDraftAuthority?> { null }

/** Recreating an Activity must not change the authority of the same live workspace. */
@Composable
internal fun GamingDraftScope(authority: GamingDraftAuthority?, content: @Composable () -> Unit) {
    if (authority == null) {
        Text("Verifying Gaming workspace. Draft actions are unavailable.")
        return
    }
    androidx.compose.runtime.key(authority) {
        androidx.compose.runtime.CompositionLocalProvider(LocalGamingDraftAuthority provides authority) {
            content()
        }
    }
}

internal fun resolveGamingFilterId(
    filterIds: List<String>, currentFilterId: String, catalogueLoaded: Boolean,
): String = if (!catalogueLoaded || currentFilterId in filterIds) currentFilterId else "all"

/** Keeps selection deterministic across filtering and station refreshes. */
internal fun resolveGamingCommandStationId(
    visibleStationIds: List<String>,
    currentStationId: String?,
    catalogueLoaded: Boolean = true,
): String? = if (!catalogueLoaded) currentStationId else
    currentStationId?.takeIf(visibleStationIds::contains) ?: visibleStationIds.firstOrNull()

/**
 * Compose 1.7 uses ADJUST_NOTHING for Dialog windows on Android 12+. The
 * default `decorFitsSystemWindows = true` therefore consumes the IME inset
 * before `Modifier.imePadding()` can see it. Opting the full-width dialog
 * window into edge-to-edge makes its root inset modifiers authoritative.
 */
internal val gamingImeAwareDialogProperties = DialogProperties(
    usePlatformDefaultWidth = false,
    decorFitsSystemWindows = false,
)

internal fun legacyRecoveryVisibleBounds(
    visibleFrame: IntRect,
    rootOriginX: Int,
    rootOriginY: Int,
    rootWidth: Int,
    rootHeight: Int,
): IntRect? {
    if (rootWidth <= 0 || rootHeight <= 0) return null
    val left = (visibleFrame.left - rootOriginX).coerceAtLeast(0)
    val top = (visibleFrame.top - rootOriginY).coerceAtLeast(0)
    val right = (visibleFrame.right - rootOriginX).coerceAtMost(rootWidth)
    val bottom = (visibleFrame.bottom - rootOriginY).coerceAtMost(rootHeight)
    return IntRect(left, top, right, bottom).takeIf { it.width > 0 && it.height > 0 }
}

internal class LegacyRecoveryBoundsState {
    var visibleBounds by mutableStateOf<IntRect?>(null)
        private set

    /** Refresh geometry without blocking the frame that lets Compose and the IME advance. */
    fun refreshBeforeDraw(sampledBounds: IntRect?): Boolean {
        if (visibleBounds != sampledBounds) visibleBounds = sampledBounds
        return true
    }
}

@Composable
internal fun GamingScreen(
    access: GamingAccess = GamingAccess(),
    shiftAccess: ShiftAccess = ShiftAccess(),
    focusSessionId: String? = null,
    focusStationId: String? = null,
    onDismissFocus: () -> Unit = {},
    onOpenRetainedOrder: (String) -> Unit = {},
    vm: GamingViewModel = viewModel(),
    reviewLayout: ReviewLayoutController? = null,
) {
    val state by vm.state.collectAsStateWithLifecycle()
    val activeTerminal by vm.activeTerminal.collectAsStateWithLifecycle()
    val posTargetSelection by vm.posTargetSelection.collectAsStateWithLifecycle()
    val sessionVoidReview by vm.sessionVoidReview.collectAsStateWithLifecycle()
    val linkedGamingVoidReview by vm.linkedGamingVoidReview.collectAsStateWithLifecycle()
    val noticeHostState = remember { SnackbarHostState() }
    SideEffect { vm.updateAccess(access) }

    LaunchedEffect(state.notice) {
        val message = state.notice ?: return@LaunchedEffect
        try {
            noticeHostState.currentSnackbarData?.dismiss()
            noticeHostState.showSnackbar(
                message = message,
                actionLabel = "Dismiss",
                duration = SnackbarDuration.Short,
            )
        } finally {
            // Navigation cancels this effect. Consume only the message this
            // effect owned so it cannot replay later or erase a newer result.
            vm.dismissNotice(message)
        }
    }

    // One lifecycle-aware clock drives every visible active station. This
    // avoids one coroutine per card and stops all timer wakeups while the app
    // is backgrounded, while the backend remains authoritative for billing.
    val lifecycleOwner = LocalLifecycleOwner.current
    val wallClock = remember { mutableLongStateOf(System.currentTimeMillis()) }
    val hasTickingSession = hasTickingGamingSession(state.sessions) ||
        sessionVoidReview?.session?.status == "active"
    LaunchedEffect(lifecycleOwner, hasTickingSession) {
        if (!hasTickingSession) return@LaunchedEffect
        lifecycleOwner.repeatOnLifecycle(Lifecycle.State.RESUMED) {
            while (isActive) {
                wallClock.longValue = System.currentTimeMillis()
                delay(1_000)
            }
        }
    }

    var selectedFilter by rememberSaveable { mutableStateOf("all") }
    var starting by remember { mutableStateOf<Station?>(null) }
    var stopping by remember { mutableStateOf<StopRequest?>(null) }
    var sending by remember { mutableStateOf<GameSession?>(null) }
    var transferring by remember { mutableStateOf<GameSession?>(null) }
    var pausing by remember { mutableStateOf<GameSession?>(null) }
    var extendingPackage by remember { mutableStateOf<PackageExtensionRequest?>(null) }
    var reconciling by remember { mutableStateOf<GameSession?>(null) }
    var repairingBilling by remember { mutableStateOf<GameSession?>(null) }
    var resolvingLegacyStart by remember { mutableStateOf<GameSession?>(null) }
    var discardingPackageExtension by remember { mutableStateOf<PackageExtensionDiscardRequest?>(null) }
    var choosingAddonFor by remember { mutableStateOf<GameSession?>(null) }
    var configuringAddon by remember { mutableStateOf<AddonConfigurationRequest?>(null) }
    var reviewingAddon by remember { mutableStateOf<AddonReviewRequest?>(null) }
    var voidingAddon by remember { mutableStateOf<AddonVoidRequest?>(null) }
    var reviewingRejectedAddon by remember { mutableStateOf<SessionAddonActionUi?>(null) }
    var managingParticipants by remember { mutableStateOf<GameSession?>(null) }
    var paymentQueueOpen by rememberSaveable { mutableStateOf(false) }
    var cancellationQueueOpen by rememberSaveable { mutableStateOf(false) }
    var attentionCenterOpen by rememberSaveable { mutableStateOf(false) }
    var selectedCommandStationId by rememberSaveable { mutableStateOf(focusStationId) }
    var commandDetailOpen by rememberSaveable { mutableStateOf(focusStationId != null) }

    LaunchedEffect(paymentQueueOpen, state.readyForPos) {
        if (paymentQueueOpen && state.readyForPos.isEmpty()) paymentQueueOpen = false
    }
    LaunchedEffect(cancellationQueueOpen, state.needsCancellation) {
        if (cancellationQueueOpen && state.needsCancellation.isEmpty()) cancellationQueueOpen = false
    }

    val filters = remember(state.stations) { stationFilters(state.stations) }
    LaunchedEffect(filters, selectedFilter, state.catalogueLoaded) {
        selectedFilter = resolveGamingFilterId(filters.map(StationFilter::id), selectedFilter, state.catalogueLoaded)
    }
    val stationOrder = reviewLayout?.state?.stationOrder.orEmpty()
    val orderedStations = remember(state.stations, stationOrder) {
        if (stationOrder.isEmpty()) {
            state.stations
        } else {
            val stationsById = state.stations.associateBy(Station::id)
            (stationOrder.mapNotNull(stationsById::get) + state.stations).distinctBy(Station::id)
        }
    }
    val visibleStations = remember(orderedStations, selectedFilter) {
        orderedStations.filter { selectedFilter == "all" || stationFilterId(it.type) == selectedFilter }
    }
    val moveStation: ((String, String) -> Unit)? = reviewLayout?.let { layout ->
        { from, to ->
            layout.moveStation(orderedStations.map(Station::id), visibleStations.map(Station::id), from, to)
        }
    }
    val touchExplorationEnabled = rememberTouchExplorationEnabled()
    val canEditLayout = reviewLayout?.state?.locked == false && !touchExplorationEnabled
    LaunchedEffect(visibleStations, selectedCommandStationId, state.catalogueLoaded, commandDetailOpen) {
        if (selectedCommandStationId != null || commandDetailOpen) {
            selectedCommandStationId = resolveGamingCommandStationId(
                visibleStationIds = visibleStations.map(Station::id),
                currentStationId = selectedCommandStationId,
                catalogueLoaded = state.catalogueLoaded,
            )
        }
    }
    val focusedStationAvailable = focusStationId != null && state.stations.any { it.id == focusStationId }
    LaunchedEffect(focusStationId, focusSessionId, focusedStationAvailable) {
        if (focusedStationAvailable) {
            // Repeated catalogue refreshes must not reopen a station the cashier collapsed.
            selectedFilter = "all"
            selectedCommandStationId = focusStationId
            commandDetailOpen = true
        }
    }
    val orphanedExtensionActions = state.orphanedPackageExtensionActions()
    // Read-only viewers cannot start a session. Setup guidance therefore
    // belongs only beside the write controls it can actually unblock.
    val startTerminalBlockMessage = if (access.canManageSessions) {
        gamingStartTerminalBlockMessage(activeTerminal?.purpose)
    } else {
        null
    }
    val posLinkedReviewSessions = if (access.canVoidPosLinkedSessions) {
        state.posLinkedReviewSessions
    } else {
        emptyList()
    }
    val gridState = rememberLazyGridState()
    val floorOrder = remember(orderedStations) { orderedStations.map(Station::id) }
    var floorVisible by rememberSaveable { mutableStateOf(true) }
    var frontStationId by rememberSaveable { mutableStateOf<String?>(null) }
    var compactScrollTarget by rememberSaveable { mutableStateOf<String?>(null) }
    LaunchedEffect(focusSessionId, focusStationId) {
        if (focusSessionId != null && focusStationId != null) floorVisible = false
    }
    val showCompactFloor = reviewLayout != null && floorVisible
    val gridHeaderCount = 3 + // alarm, metrics, filters
        (if (!access.canManageSessions) 1 else 0) +
        (if (startTerminalBlockMessage != null) 1 else 0) +
        (if (state.cleanupAcknowledgementsPending.isNotEmpty()) 1 else 0) +
        (if (focusSessionId != null && focusStationId != null) 1 else 0) +
        (if (state.refreshError != null) 1 else 0) +
        orphanedExtensionActions.size +
        (if (posLinkedReviewSessions.isNotEmpty()) 1 else 0) +
        (if (state.needsCancellation.isNotEmpty()) 1 else 0) +
        (if (state.readyForPos.isNotEmpty()) 1 else 0)
    val compactHeaderCount = gridHeaderCount + if (reviewLayout != null && visibleStations.isNotEmpty()) 1 else 0
    LaunchedEffect(compactScrollTarget, showCompactFloor, visibleStations, compactHeaderCount) {
        val target = compactScrollTarget ?: return@LaunchedEffect
        val index = visibleStations.indexOfFirst { it.id == target }
        if (!showCompactFloor && index >= 0) gridState.scrollToItem(compactHeaderCount + index)
        compactScrollTarget = null
    }
    val focusIndex = focusStationId?.let { id -> visibleStations.indexOfFirst { it.id == id } }
        ?.takeIf { it >= 0 }
    LaunchedEffect(focusStationId, focusIndex, compactHeaderCount) {
        if (focusIndex != null) gridState.animateScrollToItem(compactHeaderCount + focusIndex)
    }
    val commandAttentionCount = gamingCommandAttentionCount(
        canManageSessions = access.canManageSessions,
        terminalBlocked = startTerminalBlockMessage != null,
        focusRequested = focusSessionId != null && focusStationId != null,
        hasRefreshError = state.refreshError != null,
        orphanedExtensionCount = orphanedExtensionActions.size,
        rejectedSessionCount = state.rejectedSessionsForReview.size,
        posLinkedReviewCount = posLinkedReviewSessions.size,
        needsCancellation = state.needsCancellation.isNotEmpty(),
        awaitingPayment = state.readyForPos.isNotEmpty(),
        busy = state.busyStationId != null,
    )
    LaunchedEffect(commandAttentionCount) {
        if (commandAttentionCount == 0) attentionCenterOpen = false
    }

    Box(Modifier.fillMaxSize()) {
        if (!state.catalogueLoaded || (state.stations.isEmpty() && orphanedExtensionActions.isEmpty() &&
            state.cleanupAcknowledgementsPending.isEmpty())
        ) {
            GamingEmptyState(state = state, onRefresh = vm::load)
        } else {
            BoxWithConstraints(Modifier.fillMaxSize()) {
            if (maxWidth >= 700.dp) {
                GamingCommandWorkspace(
                    state = state,
                    viewportSize = DpSize(maxWidth, maxHeight),
                    access = access,
                    shiftAccess = shiftAccess,
                    filters = filters,
                    selectedFilter = selectedFilter,
                    visibleStations = visibleStations,
                    selectedStationId = selectedCommandStationId,
                    showDetail = commandDetailOpen,
                    focusStationId = focusStationId,
                    focusRequested = focusSessionId != null && focusStationId != null,
                    startTerminalBlockMessage = startTerminalBlockMessage,
                    wallClock = wallClock,
                    attentionCount = commandAttentionCount,
                    onSelectFilter = { selectedFilter = it },
                    onSelectStation = {
                        selectedCommandStationId = it
                        commandDetailOpen = true
                    },
                    onBackToBoard = { commandDetailOpen = false },
                    onOpenAttention = { attentionCenterOpen = true },
                    onRefresh = vm::load,
                    onStart = {
                        vm.refreshCustomersForStart()
                        starting = it
                    },
                    onConfirmStart = { station, customerId, name, phone, minutes, packageId, extraControllers, captured ->
                        vm.start(station, customerId, name, phone, minutes, packageId, extraControllers, captured)
                    },
                    onPrepareStart = vm::refreshCustomersForStart,
                    onSearchCustomer = vm::searchCustomersForStart,
                    onStop = { station, session -> stopping = StopRequest(station, session) },
                    onSend = { sending = it },
                    onCancelUnbilled = vm::prepareSessionVoid,
                    onExtendTimer = vm::extendTimer,
                    onExtendPackage = { session, extensions ->
                        extendingPackage = PackageExtensionRequest(session, extensions)
                    },
                    onConfirmExtension = { review ->
                        val currentState = vm.state.value
                        val reviewError = packageExtensionReviewError(review, currentState, access)
                        if (reviewError != null) {
                            reviewError
                        } else {
                            val currentSession = currentState.sessions.first { it.id == review.session.id }
                            val currentExtension = currentState.packages.first { it.id == review.extension.id }
                            vm.extendWithPackage(currentSession, currentExtension)
                            null
                        }
                    },
                    onTransfer = { transferring = it },
                    onPauseResume = { if (it.status == "paused") vm.resumeSession(it) else pausing = it },
                    onReconcile = { reconciling = it },
                    onRepairBilling = { repairingBilling = it },
                    onResolveLegacyStart = { resolvingLegacyStart = it },
                    onDiscardPackageExtension = { action ->
                        discardingPackageExtension = PackageExtensionDiscardRequest(action)
                    },
                    onAddItems = { choosingAddonFor = it },
                    onQuickAddItem = { session, item, qty ->
                        vm.addSessionAddon(
                            session = session,
                            item = item,
                            variant = null,
                            modifiers = emptyList(),
                            note = null,
                            qty = qty,
                        )
                    },
                    onConfigureItem = { session, item ->
                        configuringAddon = AddonConfigurationRequest(session, item)
                    },
                    onVoidAddon = { session, addon ->
                        voidingAddon = AddonVoidRequest(session, addon)
                    },
                    onReviewRejectedAddon = { actionId ->
                        reviewingRejectedAddon = state.sessionAddonActions.firstOrNull {
                            it.actionId == actionId
                        }
                    },
                    onManageParticipants = {
                        vm.refreshCustomersForStart()
                    },
                    onJoinParticipant = { session, customerId, name, phone, identityId ->
                        vm.joinParticipant(session, customerId, name, phone, identityId)
                    },
                    onLeaveParticipant = vm::leaveParticipant,
                    reviewLayout = reviewLayout,
                    onReviewStationMoved = moveStation,
                    layoutGesturesEnabled = !touchExplorationEnabled,
                    floorOrder = floorOrder,
                    floorVisible = floorVisible,
                    onToggleFloor = { floorVisible = !floorVisible },
                    frontStationId = frontStationId,
                    onBringStationForward = { frontStationId = it },
                )
                return@BoxWithConstraints
            }
            // One scroll owner keeps the station board reachable even when compact
            // landscape windows stack permissions, alarms, sync warnings and
            // payment queues above it. Nested vertical scroll containers are
            // deliberately avoided.
            LazyVerticalGrid(
                state = gridState,
                columns = GridCells.Adaptive(minSize = 232.dp),
                contentPadding = PaddingValues(
                    start = Spacing.lgPlus,
                    top = Spacing.lg,
                    end = Spacing.lgPlus,
                    bottom = Spacing.lg,
                ),
                horizontalArrangement = Arrangement.spacedBy(Spacing.md),
                verticalArrangement = Arrangement.spacedBy(Spacing.md),
                modifier = Modifier.fillMaxSize(),
            ) {
            if (!access.canManageSessions) {
                item(span = { androidx.compose.foundation.lazy.grid.GridItemSpan(maxLineSpan) }) {
                    ViewOnlyNotice(
                        if (access.writeBlockedByMissingShiftRead) {
                            GAMING_SHIFT_ACCESS_REQUIRED_MESSAGE
                        } else {
                            VIEW_ONLY_MESSAGE
                        },
                    )
                }
            }
            startTerminalBlockMessage?.let { message ->
                item(span = { androidx.compose.foundation.lazy.grid.GridItemSpan(maxLineSpan) }) {
                    OperationalBanner(
                        title = if (activeTerminal?.purpose == TerminalPurpose.CAFE_POS) {
                            "Gaming starts are disabled on a POS-only till"
                        } else {
                            "Terminal purpose needs verification"
                        },
                        detail = message,
                        tone = UiTone.Warning,
                        icon = Icons.Filled.Warning,
                    )
                }
            }
            item(span = { androidx.compose.foundation.lazy.grid.GridItemSpan(maxLineSpan) }) {
                GamingAlarmPermissionCard()
            }

            if (state.cleanupAcknowledgementsPending.isNotEmpty()) {
                item(span = { androidx.compose.foundation.lazy.grid.GridItemSpan(maxLineSpan) }) {
                    GamingCleanupAcknowledgementBanner(state, vm::load)
                }
            }

            if (focusSessionId != null && focusStationId != null) {
                item(span = { androidx.compose.foundation.lazy.grid.GridItemSpan(maxLineSpan) }) {
                    GamingNotificationFocusBanner(
                        sessionStillActive = state.sessions.any {
                            it.id == focusSessionId && it.stationId == focusStationId &&
                                it.status in setOf("starting", "active", "paused", "stopping")
                        },
                        stationName = state.stations.firstOrNull { it.id == focusStationId }?.name,
                        onDismiss = onDismissFocus,
                    )
                }
            }

            state.refreshError?.let { message ->
                item(span = { androidx.compose.foundation.lazy.grid.GridItemSpan(maxLineSpan) }) {
                    OperationalBanner(
                        title = "Gaming board may be out of date",
                        detail = message,
                        tone = UiTone.Warning,
                        icon = Icons.Filled.CloudOff,
                    ) {
                        ErpButton(
                            text = if (state.refreshing) "Refreshing…" else "Retry",
                            onClick = vm::load,
                            intent = ActionIntent.Secondary,
                            enabled = !state.refreshing,
                            busy = state.refreshing,
                            leadingIcon = Icons.Filled.Refresh,
                        )
                    }
                }
            }

            orphanedExtensionActions.forEach { action ->
                item(
                    key = "orphan-extension-${action.actionId}",
                    span = { androidx.compose.foundation.lazy.grid.GridItemSpan(maxLineSpan) },
                ) {
                    OrphanPackageExtensionBanner(
                        action = action,
                        activeShiftId = state.activeShiftId,
                        canWrite = access.canManageSessions,
                        busy = state.busyStationId != null,
                        onReview = {
                            discardingPackageExtension = PackageExtensionDiscardRequest(action)
                        },
                    )
                }
            }

            item(span = { androidx.compose.foundation.lazy.grid.GridItemSpan(maxLineSpan) }) {
                GamingMetrics(state)
            }

            if (posLinkedReviewSessions.isNotEmpty()) {
                item(span = { androidx.compose.foundation.lazy.grid.GridItemSpan(maxLineSpan) }) {
                    LinkedPosReviewSummaryBanner(
                        count = posLinkedReviewSessions.size,
                        onOpen = { attentionCenterOpen = true },
                    )
                }
            }

            if (state.needsCancellation.isNotEmpty()) {
                item(span = { androidx.compose.foundation.lazy.grid.GridItemSpan(maxLineSpan) }) {
                    OperationalBanner(
                        title = "${state.needsCancellation.size} stopped ${sessionWord(state.needsCancellation.size)} need resolution",
                        detail = "Zero-value sessions cannot become POS bills. Review and cancel each with a reason.",
                        tone = UiTone.Danger,
                        icon = Icons.Filled.Error,
                    ) {
                        ErpButton(
                            text = "Review",
                            onClick = { cancellationQueueOpen = true },
                            intent = ActionIntent.Destructive,
                            enabled = access.canManageSessions && state.busyStationId == null,
                        )
                    }
                }
            }

            if (state.readyForPos.isNotEmpty()) {
                val total = state.readyForPos.sumOf(state::pendingBillSnapshotMinor)
                item(span = { androidx.compose.foundation.lazy.grid.GridItemSpan(maxLineSpan) }) {
                    OperationalBanner(
                        title = "${state.readyForPos.size} ${sessionWord(state.readyForPos.size)} awaiting payment",
                        detail = "Estimated ${total.asRupees()} combined · POS confirms each final total",
                        tone = UiTone.Warning,
                        icon = Icons.Filled.Payments,
                    ) {
                        ErpButton(
                            text = "Review & send",
                            onClick = { paymentQueueOpen = true },
                            // The warning badge and border already communicate the
                            // queue state. Keep the one action staff should take as
                            // the sole brand-primary control in this panel.
                            intent = ActionIntent.Primary,
                            enabled = access.canManageSessions && state.busyStationId == null &&
                                state.readyForPos.any { session ->
                                    session.authority(state.activeShiftId) == GamingSessionAuthority.CURRENT_SHIFT ||
                                        (access.canReconcileLegacySessions && state.activeShiftId != null)
                                },
                        )
                    }
                }
            }

            item(span = { androidx.compose.foundation.lazy.grid.GridItemSpan(maxLineSpan) }) {
                GamingFilterRow(
                    filters = filters,
                    stations = state.stations,
                    selected = selectedFilter,
                    onSelect = { selectedFilter = it },
                )
            }

            if (reviewLayout != null && visibleStations.isNotEmpty()) {
                item(key = "floor-controls", span = { androidx.compose.foundation.lazy.grid.GridItemSpan(maxLineSpan) }) {
                    GamingFloorControls(
                        floorVisible = showCompactFloor,
                        onToggleView = { floorVisible = !floorVisible },
                        layout = reviewLayout, stations = visibleStations, onBringForward = { frontStationId = it },
                    )
                }
            }
            if (showCompactFloor && reviewLayout != null && visibleStations.isNotEmpty()) {
                item(key = "station-floor", span = { androidx.compose.foundation.lazy.grid.GridItemSpan(maxLineSpan) }) {
                    GamingStationFloor(
                        state, floorOrder, visibleStations, reviewLayout, wallClock, focusStationId,
                        frontStationId, { frontStationId = it },
                        onSelect = { id ->
                            floorVisible = false
                            compactScrollTarget = id
                        },
                        gesturesEnabled = !touchExplorationEnabled,
                    )
                }
            } else if (visibleStations.isEmpty()) {
                item(span = { androidx.compose.foundation.lazy.grid.GridItemSpan(maxLineSpan) }) {
                    SectionCard(
                        title = "Station workspace",
                        subtitle = "The selected station type has no configured resources.",
                    ) {
                        DesignedEmptyState(
                            title = "No stations in this filter",
                            body = "Choose All or another station type to return to the operational board.",
                            icon = Icons.Filled.SportsEsports,
                        )
                    }
                }
            } else {
                items(visibleStations, key = { it.id }) { station ->
                    val stationSession = state.activeFor(station.id)
                    val reorder = if (canEditLayout && moveStation != null) {
                        Modifier.gamingReviewStationReorder(verticalOnly = false) { distance ->
                            val items = gridState.layoutInfo.visibleItemsInfo
                                .filter { item -> visibleStations.any { it.id == item.key } }
                            val source = items.find { it.key == station.id } ?: return@gamingReviewStationReorder
                            val dropCenter = Offset(
                                source.offset.x + source.size.width / 2f,
                                source.offset.y + source.size.height / 2f,
                            ) + distance
                            val target = items.minByOrNull { item ->
                                (dropCenter - Offset(
                                    item.offset.x + item.size.width / 2f,
                                    item.offset.y + item.size.height / 2f,
                                )).getDistanceSquared()
                            }?.key as? String
                            if (target != null) moveStation(station.id, target)
                        }
                    } else Modifier
                    GamingStationCard(
                        station = station,
                        session = stationSession,
                        packageExtensionAction = stationSession?.let { state.packageExtensionFor(it.id) },
                        sessionAddons = stationSession?.let(state::addonsFor).orEmpty(),
                        cancellationBlockMessage = stationSession?.let {
                            state.cancellationBlockFor(
                                it,
                                access.canVoidUnlinkedSessionsAcrossShifts,
                            )
                        },
                        wallClock = wallClock,
                        actionInProgress = state.busyStationId != null,
                        busyHere = state.busyStationId == station.id,
                        focused = station.id == focusStationId,
                        canWrite = access.canManageSessions,
                        canReconcileLegacy = access.canReconcileLegacySessions,
                        canVoidUnlinkedAcrossShifts = access.canVoidUnlinkedSessionsAcrossShifts,
                        canVoidPosLinked = access.canVoidPosLinkedSessions,
                        activeShiftId = state.activeShiftId,
                        activeShiftServerConfirmed = state.activeShiftServerConfirmed,
                        activeShiftAllowsQueuedStart = state.activeShiftAllowsQueuedStart,
                        startTerminalBlockMessage = startTerminalBlockMessage,
                        online = state.online,
                        packages = state.packages,
                        hasTransferTarget = state.stations.any { candidate ->
                            candidate.id != station.id && candidate.type == station.type &&
                                candidate.isActive && state.activeFor(candidate.id) == null
                        },
                        onStart = {
                            vm.refreshCustomersForStart()
                            starting = station
                        },
                        onStop = { session -> stopping = StopRequest(station, session) },
                        onSend = { sending = it },
                        onCancelUnbilled = vm::prepareSessionVoid,
                        onExtendTimer = { vm.extendTimer(it) },
                        onExtendPackage = { session, extensions ->
                            extendingPackage = PackageExtensionRequest(session, extensions)
                        },
                        onTransfer = { transferring = it },
                        onPauseResume = { if (it.status == "paused") vm.resumeSession(it) else pausing = it },
                        onReconcile = { reconciling = it },
                        onRepairBilling = { repairingBilling = it },
                        onResolveLegacyStart = { resolvingLegacyStart = it },
                        onDiscardPackageExtension = { action ->
                            discardingPackageExtension = PackageExtensionDiscardRequest(action)
                        },
                        onAddItems = { choosingAddonFor = it },
                        onVoidAddon = { session, addon ->
                            voidingAddon = AddonVoidRequest(session, addon)
                        },
                        onReviewRejectedAddon = { actionId ->
                            reviewingRejectedAddon = state.sessionAddonActions.firstOrNull {
                                it.actionId == actionId
                            }
                        },
                        modifier = reorder,
                    onManageParticipants = {
                        android.util.Log.d("Code304Trial", "manage-click-grid")
                        vm.refreshCustomersForStart()
                        managingParticipants = it
                    },
                    )
                }
            }
            }
        }
        }
        Column(
            modifier = Modifier.align(Alignment.BottomCenter)
                .padding(horizontal = Spacing.lg, vertical = Spacing.md),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(Spacing.sm),
        ) {
            state.busyStationId?.let { stationId ->
                GamingSavingOverlay(
                    stationName = state.stations.firstOrNull { it.id == stationId }?.name
                        ?: "Gaming station",
                )
            }
            SnackbarHost(hostState = noticeHostState)
        }
    }

    managingParticipants?.let { selected ->
        android.util.Log.d("Code304Trial", "manage-dialog-compose")
        val current = state.sessions.firstOrNull { it.id == selected.id } ?: selected
        val target30 = state.packages.firstOrNull { candidate ->
            candidate.kind == "base" && candidate.stationType == current.packageStationTypeSnapshot &&
                candidate.pricingTier == current.packagePricingTierSnapshot &&
                candidate.variant == current.packageVariantSnapshot && candidate.durationMinutes == 30
        }
        GamingParticipantsDialog(
            session = current,
            participants = state.participantsFor(current),
            rejectedAction = state.unresolvedSequencedActionsFor(current)
                .firstOrNull { it.state == GamingSessionActionState.REJECTED },
            customers = state.customers,
            online = state.online,
            amendTarget = target30,
            onSearchCustomer = vm::searchCustomersForStart,
            onJoin = { customerId, name, phone, identityId ->
                vm.joinParticipant(current, customerId, name, phone, identityId)
            },
            onLeave = { reference -> vm.leaveParticipant(current, reference) },
            onAmend = { target -> vm.amendPackage(current, target) },
            onDiscardRejected = { actionId -> vm.discardRejectedSessionAction(current, actionId) },
            onDismiss = { managingParticipants = null },
        )
    }

    if (attentionCenterOpen) {
        RemoteSensitiveContent(
            enabled = state.rejectedSessionsForReview.isNotEmpty() ||
                state.needsCancellation.isNotEmpty() || state.readyForPos.isNotEmpty() ||
                posLinkedReviewSessions.isNotEmpty(),
        ) {
            GamingCommandAttentionDialog(
                state = state,
                access = access,
                activeTerminalPurpose = activeTerminal?.purpose,
                startTerminalBlockMessage = startTerminalBlockMessage,
                focusSessionId = focusSessionId,
                focusStationId = focusStationId,
                orphanedExtensionActions = orphanedExtensionActions,
                onDismiss = { attentionCenterOpen = false },
                onDismissFocus = onDismissFocus,
                onRefresh = vm::load,
                onReviewOrphan = { action ->
                    attentionCenterOpen = false
                    discardingPackageExtension = PackageExtensionDiscardRequest(action)
                },
                onReviewRejectedSession = { session ->
                    val stationId = rejectedSessionReviewStationId(
                        session = session,
                        stationIds = state.stations.map(Station::id),
                    )
                    if (stationId != null) {
                        attentionCenterOpen = false
                        selectedFilter = "all"
                        selectedCommandStationId = stationId
                        commandDetailOpen = true
                    }
                },
                onReviewCancellations = {
                    attentionCenterOpen = false
                    cancellationQueueOpen = true
                },
                onReviewPosLinked = { session ->
                    attentionCenterOpen = false
                    vm.prepareSessionVoid(session)
                },
                onReviewPayments = {
                    attentionCenterOpen = false
                    paymentQueueOpen = true
                },
            )
        }
    }

    starting?.takeIf { access.canManageSessions }?.let { station ->
        var inlineShiftOpen by rememberSaveable(station.id) { mutableStateOf(false) }
        val shiftBlocksStart = state.activeShiftId == null ||
            (!state.activeShiftServerConfirmed && !state.activeShiftAllowsQueuedStart)
        RemoteSensitiveContent {
            StartSessionDialog(
                station = station,
                packages = state.packages.filter { it.stationType == station.type && it.kind == "base" },
                customers = state.customers,
                online = state.online,
                startEnabled = !shiftBlocksStart && startTerminalBlockMessage == null,
                startBlockMessage = if (shiftBlocksStart) "Open and confirm this till's shift before starting Gaming." else startTerminalBlockMessage,
                blockerActions = {
                    if (!inlineShiftOpen && shiftBlocksStart) ShiftBlockerActions(shiftAccess.canOpen && startTerminalBlockMessage == null,
                        state.activeShiftId == null, { inlineShiftOpen = true }, vm::load)
                },
                blockerContent = {
                    if (inlineShiftOpen) InlineShiftOpeningWorkspace(shiftAccess, onReturn = { inlineShiftOpen = false })
                },
                onSearchCustomer = vm::searchCustomersForStart,
                onDismiss = { starting = null },
                onConfirm = { customerId, name, phone, minutes, packageId, extraControllers ->
                    starting = null
                    vm.start(station, customerId, name, phone, minutes, packageId, extraControllers)
                },
            )
        }
    }

    choosingAddonFor?.takeIf { access.canManageSessions }?.let { session ->
        GamingAddonPickerDialog(
            items = state.addonCatalog,
            onDismiss = { choosingAddonFor = null },
            onSelect = { item ->
                choosingAddonFor = null
                configuringAddon = AddonConfigurationRequest(session, item)
            },
        )
    }

    configuringAddon?.takeIf { access.canManageSessions }?.let { request ->
        RemoteSensitiveContent {
            ProductConfigurationDialog(
                item = request.item,
                variants = state.addonVariants.filter { it.menuItemId == request.item.id },
                modifierGroups = state.addonModifierGroups.filter { it.menuItemId == request.item.id },
                modifiers = state.addonModifiers.filter { it.menuItemId == request.item.id },
                onDismiss = { configuringAddon = null },
                onAdd = { variant, modifiers, note ->
                    configuringAddon = null
                    reviewingAddon = AddonReviewRequest(
                        session = request.session,
                        stationName = state.stations.firstOrNull { it.id == request.session.stationId }?.name
                            ?: "Gaming station",
                        item = request.item,
                        variant = variant,
                        modifiers = modifiers,
                        note = note,
                        qty = request.qty,
                    )
                },
            )
        }
    }

    reviewingAddon?.takeIf { access.canManageSessions }?.let { request ->
        GamingAddonReviewDialog(
            request = request,
            onDismiss = { reviewingAddon = null },
            onConfirm = {
                reviewingAddon = null
                vm.addSessionAddon(
                    session = request.session,
                    item = request.item,
                    variant = request.variant,
                    modifiers = request.modifiers,
                    note = request.note,
                    qty = request.qty,
                )
            },
        )
    }

    voidingAddon?.takeIf { access.canManageSessions }?.let { request ->
        RemoteSensitiveContent {
        GamingAddonReasonDialog(
            title = "Void ${request.addon.menuItemName}?",
            detail = "The original line remains visible for audit. It will be excluded from the POS bill only after the server confirms this reason.",
            confirmLabel = "Void item",
            onDismiss = { voidingAddon = null },
            onConfirm = { reason ->
                voidingAddon = null
                vm.voidSessionAddon(request.session, request.addon, reason)
            },
        )
        }
    }

    reviewingRejectedAddon?.takeIf { access.canManageSessions }?.let { action ->
        val isVoid = action.actionType == GamingSessionAddonActionType.VOID
        RemoteSensitiveContent {
        GamingAddonReasonDialog(
            title = if (isVoid) "Review refused item void" else "Review refused item Add",
            detail = buildString {
                append(action.lastError ?: "The server definitively refused this saved action.")
                if (isVoid) {
                    append(" Acknowledging does not void the item; it remains billable. Retry Void afterwards if it should still be removed.")
                } else {
                    append(" The server did not add this item. Acknowledging releases the rejected local attempt without replaying it.")
                }
            },
            confirmLabel = if (isVoid) "Keep item & acknowledge" else "Acknowledge refusal",
            onDismiss = { reviewingRejectedAddon = null },
            onConfirm = { reason ->
                reviewingRejectedAddon = null
                vm.discardRejectedSessionAddonAction(action.actionId, reason)
            },
        )
        }
    }

    stopping?.takeIf { access.canManageSessions }?.let { request ->
        StopSessionDialog(
            request = request,
            onDismiss = { stopping = null },
            onConfirm = {
                stopping = null
                vm.stop(request.session)
            },
        )
    }

    sending?.takeIf { access.canManageSessions }?.let { session ->
        val stationName = state.stations.firstOrNull { it.id == session.stationId }?.name
            ?: "Gaming session"
        val pendingBillSnapshotMinor = state.pendingBillSnapshotMinor(session)
        RemoteSensitiveContent {
            AlertDialog(
                containerColor = MaterialTheme.colorScheme.surfaceContainerHigh,
                shape = Radius.shapeLg,
                onDismissRequest = { sending = null },
                title = { Text("Send to POS?") },
                text = {
                    Text(
                        "$stationName · ${session.billableMinutes ?: 0} minutes · " +
                            "estimated combined bill ${pendingBillSnapshotMinor.asRupees()}. " +
                            "POS will confirm the final total and receive a separate unpaid order " +
                            "for the cashier to review and collect. " +
                            if (activeTerminal?.purpose == TerminalPurpose.GAMING) {
                                "You will choose the receiving POS shift next."
                            } else {
                                "It will stay on the current open shift."
                            },
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                },
                confirmButton = {
                    ErpButton(
                        text = "Send to POS",
                        onClick = { sending = null; vm.sendToPos(session) },
                        leadingIcon = Icons.AutoMirrored.Filled.Send,
                    )
                },
                dismissButton = { TextButton(onClick = { sending = null }) { Text("Not yet") } },
            )
        }
    }

    posTargetSelection?.takeIf { access.canManageSessions }?.let { selection ->
        RemoteSensitiveContent {
            PosTargetShiftDialog(
                selection = selection,
                stationName = state.stations.firstOrNull { it.id == selection.session.stationId }?.name
                    ?: "Gaming session",
                pendingBillSnapshotMinor = state.pendingBillSnapshotMinor(selection.session),
                busy = state.busyStationId == selection.session.stationId,
                onDismiss = vm::dismissPosTargetSelection,
                onConfirm = vm::handoffToPos,
            )
        }
    }

    sessionVoidReview?.takeIf { access.canManageSessions }?.let { review ->
        val stationName = state.stations.firstOrNull { it.id == review.session.stationId }?.name
            ?: "Gaming session"
        RemoteSensitiveContent {
            SessionVoidReviewDialog(
                session = review.session,
                stationName = stationName,
                wallClock = wallClock,
                activeAddons = review.activeAddons,
                eligibleTargets = review.eligibleTargets,
                onDismiss = vm::dismissSessionVoidReview,
                onConfirm = { reason, target ->
                    vm.confirmSessionVoid(review, reason, target, onOpenRetainedOrder)
                },
            )
        }
    }

    linkedGamingVoidReview?.takeIf { access.canVoidPosLinkedSessions }?.let { review ->
        val stationName = state.stations.firstOrNull { it.id == review.session.stationId }?.name
            ?: "Gaming session"
        RemoteSensitiveContent {
            CancelUnbilledSessionDialog(
                stationName = stationName,
                amountMinor = review.session.amountMinor ?: 0L,
                activeSession = false,
                reasonRequired = true,
                postPosOwnerReview = true,
                onDismiss = vm::dismissLinkedGamingVoidReview,
                onConfirm = { reason ->
                    vm.confirmLinkedGamingVoid(review, reason, onOpenRetainedOrder)
                },
            )
        }
    }

    pausing?.takeIf { access.canManageSessions }?.let { session ->
        RemoteSensitiveContent(enabled = true) {
            PauseSessionDialog(
                onDismiss = { pausing = null },
                onPause = { reason ->
                    pausing = null
                    vm.pauseSession(session, reason)
                },
            )
        }
    }

    transferring?.takeIf { access.canManageSessions }?.let { session ->
        val source = state.stations.firstOrNull { it.id == session.stationId }
        val targets = state.stations.filter { candidate ->
            source != null && candidate.id != source.id && candidate.type == source.type &&
                candidate.isActive && state.activeFor(candidate.id) == null
        }
        TransferSessionDialog(
            sourceName = source?.name ?: "Gaming station",
            targets = targets,
            packages = state.packages,
            onDismiss = { transferring = null },
            onSelect = { target ->
                transferring = null
                vm.transfer(session, target)
            },
        )
    }

    extendingPackage?.takeIf { access.canManageSessions }?.let { request ->
        RemoteSensitiveContent {
            PackageExtensionDialog(
                extensions = request.extensions,
                extraControllers = request.session.extraControllers,
                currentDurationMinutes = request.session.timerMinutes ?: 0,
                onDismiss = { extendingPackage = null },
                onSelect = { extension ->
                    extendingPackage = null
                    vm.extendWithPackage(request.session, extension)
                },
            )
        }
    }

    reconciling?.takeIf { access.canReconcileLegacySessions }?.let { session ->
        RemoteSensitiveContent {
        ReconcileSessionDialog(
            stationName = state.stations.firstOrNull { it.id == session.stationId }?.name
                ?: "Gaming session",
            pendingBillSnapshotMinor = state.pendingBillSnapshotMinor(session),
            onDismiss = { reconciling = null },
            onConfirm = { reason ->
                reconciling = null
                vm.reconcileToPos(session, reason)
            },
        )
        }
    }

    repairingBilling?.takeIf { access.canReconcileLegacySessions }?.let { session ->
        RemoteSensitiveContent {
        RepairSessionBillingDialog(
            stationName = state.stations.firstOrNull { it.id == session.stationId }?.name
                ?: "Gaming session",
            onDismiss = { repairingBilling = null },
            onConfirm = { amountMinor, reason ->
                repairingBilling = null
                vm.repairMissingBilling(session, amountMinor, reason)
            },
        )
        }
    }

    resolvingLegacyStart?.let { session ->
        RemoteSensitiveContent {
        LegacyPackageResolutionDialog(
            session = session,
            stationName = state.stations.firstOrNull { it.id == session.stationId }?.name
                ?: "Gaming station",
            requiresOwnerStepUp = !access.canReconcileLegacySessions,
            onDismiss = { resolvingLegacyStart = null },
            onConfirm = { resolution, referenceOrderId, reason, ownerEmail, ownerPassword ->
                resolvingLegacyStart = null
                vm.resolveLegacyPackageStart(
                    session = session,
                    resolution = resolution,
                    referenceOrderId = referenceOrderId,
                    reason = reason,
                    ownerEmail = ownerEmail,
                    ownerPassword = ownerPassword,
                )
            },
        )
        }
    }

    discardingPackageExtension?.takeIf { access.canManageSessions }?.let { request ->
        RemoteSensitiveContent {
            DiscardRejectedExtensionDialog(
                errorDetail = request.action.lastError,
                onDismiss = { discardingPackageExtension = null },
                onConfirm = { reason ->
                    discardingPackageExtension = null
                    vm.discardRejectedPackageExtension(
                        request.action.actionId,
                        reason,
                    )
                },
            )
        }
    }

    if (paymentQueueOpen) {
        RemoteSensitiveContent {
            GamingQueueDialog(
                title = "Sessions awaiting payment",
                detail = "Send sessions individually so each remains a separate, traceable POS order.",
                sessions = state.readyForPos,
                stations = state.stations,
                activeShiftId = state.activeShiftId,
                pendingBillSnapshotMinor = state::pendingBillSnapshotMinor,
                actionLabel = { session ->
                    when {
                        session.authority(state.activeShiftId) == GamingSessionAuthority.CURRENT_SHIFT -> "Send"
                        access.canReconcileLegacySessions && state.activeShiftId != null -> "Reconcile closed shift"
                        else -> "Unavailable"
                    }
                },
                actionEnabled = { session ->
                    state.unresolvedAddonsFor(session).isEmpty() &&
                        (
                            session.authority(state.activeShiftId) == GamingSessionAuthority.CURRENT_SHIFT ||
                                (access.canReconcileLegacySessions && state.activeShiftId != null)
                        )
                },
                actionDisabledReason = { session ->
                    if (state.unresolvedAddonsFor(session).isNotEmpty()) {
                        "Saved Gaming item actions must finish syncing or be reviewed before POS handoff."
                    } else {
                        sessionAuthorityMessage(session, state.activeShiftId)
                            ?: "Open the session's shift on its recorded terminal before POS handoff."
                    }
                },
                actionIntent = ActionIntent.Primary,
                busyStationId = state.busyStationId,
                onDismiss = { paymentQueueOpen = false },
                onSelect = {
                    paymentQueueOpen = false
                    if (it.authority(state.activeShiftId) == GamingSessionAuthority.CURRENT_SHIFT) {
                        sending = it
                    } else {
                        reconciling = it
                    }
                },
            )
        }
    }

    if (cancellationQueueOpen) {
        RemoteSensitiveContent {
            GamingQueueDialog(
                title = "Sessions requiring cancellation",
                detail = "A reason is required and recorded in the audit trail.",
                sessions = state.needsCancellation,
                stations = state.stations,
                activeShiftId = state.activeShiftId,
                pendingBillSnapshotMinor = { it.amountMinor ?: 0L },
                actionLabel = { "Review" },
                actionEnabled = { session ->
                    state.unresolvedAddonsFor(session).isEmpty() &&
                        (
                            session.authority(state.activeShiftId) == GamingSessionAuthority.CURRENT_SHIFT ||
                                access.canReconcileLegacySessions
                        )
                },
                actionDisabledReason = { session ->
                    if (state.unresolvedAddonsFor(session).isNotEmpty()) {
                            "Saved Gaming item actions must finish syncing or be reviewed before session cancellation."
                        } else {
                            null
                        }
                },
                actionIntent = ActionIntent.Destructive,
                busyStationId = state.busyStationId,
                onDismiss = { cancellationQueueOpen = false },
                onSelect = {
                    cancellationQueueOpen = false
                    vm.prepareSessionVoid(it)
                },
            )
        }
    }

    state.error?.let { message ->
        AlertDialog(
            containerColor = MaterialTheme.colorScheme.surfaceContainerHigh,
            shape = Radius.shapeLg,
            onDismissRequest = vm::dismissError,
            confirmButton = { TextButton(onClick = vm::dismissError) { Text("OK") } },
            title = { Text("Gaming action not completed") },
            text = { Text(message, color = MaterialTheme.colorScheme.onSurfaceVariant) },
        )
    }
}

@Composable
private fun PosTargetShiftDialog(
    selection: PosTargetSelectionUi,
    stationName: String,
    pendingBillSnapshotMinor: Long,
    busy: Boolean,
    onDismiss: () -> Unit,
    onConfirm: (String) -> Unit,
) {
    var selectedShiftId by remember(selection.serverSessionId, selection.targets) {
        mutableStateOf<String?>(null)
    }
    val selectedTarget = selection.targets.firstOrNull { it.shiftId == selectedShiftId }
    AlertDialog(
        containerColor = MaterialTheme.colorScheme.surfaceContainerHigh,
        shape = Radius.shapeLg,
        onDismissRequest = { if (!busy) onDismiss() },
        title = { Text("Choose the receiving POS shift") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(Spacing.md)) {
                Text(
                    "$stationName · estimated combined bill ${pendingBillSnapshotMinor.asRupees()}. " +
                        "POS confirms the final total. " +
                        "The Gaming shift keeps the session history; the selected POS shift " +
                        "receives the unpaid order.",
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    style = MaterialTheme.typography.bodyMedium,
                )
                LazyColumn(
                    modifier = Modifier.fillMaxWidth().heightIn(max = 320.dp),
                    verticalArrangement = Arrangement.spacedBy(Spacing.sm),
                ) {
                    items(selection.targets, key = PosTargetShift::shiftId) { target ->
                        val selected = target.shiftId == selectedShiftId
                        OutlinedButton(
                            onClick = { selectedShiftId = target.shiftId },
                            enabled = !busy,
                            colors = ButtonDefaults.outlinedButtonColors(
                                contentColor = if (selected) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurface,
                            ),
                            contentPadding = PaddingValues(Spacing.md),
                            modifier = Modifier.fillMaxWidth().heightIn(min = 64.dp),
                        ) {
                            Row(
                                Modifier.fillMaxWidth(),
                                horizontalArrangement = Arrangement.spacedBy(Spacing.sm),
                                verticalAlignment = Alignment.CenterVertically,
                            ) {
                                Column(
                                    Modifier.weight(1f),
                                    verticalArrangement = Arrangement.spacedBy(4.dp),
                                ) {
                                    Text(
                                        target.terminalName,
                                        style = MaterialTheme.typography.titleSmall,
                                        fontWeight = FontWeight.SemiBold,
                                        maxLines = 1,
                                        overflow = TextOverflow.Ellipsis,
                                    )
                                    Text(
                                        posTargetShiftSupportingText(target),
                                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                                        style = MaterialTheme.typography.labelSmall,
                                        maxLines = 2,
                                        overflow = TextOverflow.Ellipsis,
                                    )
                                }
                                if (selected) {
                                    Icon(
                                        Icons.Filled.CheckCircle,
                                        contentDescription = "Selected receiving shift",
                                        tint = MaterialTheme.colorScheme.operationalGood,
                                    )
                                }
                            }
                        }
                    }
                }
                Text(
                    "If the receiving POS shift is not listed, keep the bill pending and ask its cashier to open a shift.",
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    style = MaterialTheme.typography.labelSmall,
                )
            }
        },
        confirmButton = {
            ErpButton(
                text = selectedTarget?.let { "Send to ${it.terminalName}" } ?: "Choose a shift",
                onClick = { selectedShiftId?.let(onConfirm) },
                enabled = !busy && canConfirmPosTargetSelection(
                    selectedShiftId,
                    selection.targets,
                ),
                busy = busy,
                leadingIcon = Icons.AutoMirrored.Filled.Send,
            )
        },
        dismissButton = {
            TextButton(onClick = onDismiss, enabled = !busy) { Text("Keep pending") }
        },
    )
}

internal fun posTargetShiftSupportingText(target: PosTargetShift): String {
    val openedAt = target.openedAt.businessClockTime()
    return buildString {
        append("Opened by ${target.openedByName}")
        append(" at $openedAt")
    }
}

@Composable
private fun GamingEmptyState(state: GamingUiState, onRefresh: () -> Unit) {
    Column(
        Modifier.fillMaxSize().padding(horizontal = Spacing.lgPlus, vertical = Spacing.lg),
        verticalArrangement = Arrangement.spacedBy(Spacing.md),
    ) {
        SectionCard(
            title = "Gaming station workspace",
            subtitle = "Configured stations and live sessions will appear here after synchronisation.",
            icon = Icons.Filled.SportsEsports,
            modifier = Modifier.weight(1f),
        ) {
            if (state.initialLoading) {
                Box(Modifier.fillMaxWidth().heightIn(min = 240.dp), Alignment.Center) {
                    Column(horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(Spacing.md)) {
                        CircularProgressIndicator(color = MaterialTheme.colorScheme.primary, modifier = Modifier.size(30.dp))
                        Text("Waiting for the first station sync", color = MaterialTheme.colorScheme.onSurface, style = MaterialTheme.typography.titleLarge)
                        Text("The board will populate as soon as the ERP responds.", color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                }
            } else if (state.initialLoadFailed) {
                DesignedEmptyState(
                    title = "Could not load gaming stations",
                    body = state.refreshError
                        ?: "This tablet has no saved station data yet. Check the connection and try again.",
                    icon = Icons.Filled.CloudOff,
                    primaryLabel = "Retry",
                    onPrimary = onRefresh,
                )
            } else {
                DesignedEmptyState(
                    title = "No gaming stations configured",
                    body = state.refreshError ?: if (state.refreshing) {
                        "Checking the ERP for configured stations. Saved data remains available."
                    } else {
                        "Add stations in ERP settings, then refresh this operational board."
                    },
                    icon = Icons.Filled.SportsEsports,
                    primaryLabel = if (state.refreshing) "Refreshing…" else "Refresh",
                    onPrimary = onRefresh,
                    primaryEnabled = !state.refreshing,
                    primaryBusy = state.refreshing,
                    primaryIcon = Icons.Filled.Refresh,
                )
            }
        }
    }
}

@Composable
private fun GamingMetrics(state: GamingUiState) {
    val active = operationalActiveGamingSessionCount(state.sessions)
    val hasPendingStart = state.sessions.any {
        it.status == "starting" && it.localState == GamingSessionState.START_PENDING
    }
    val available = state.stations.count { it.isActive && state.activeFor(it.id) == null }
    val disabled = state.stations.count { !it.isActive }
    val awaitingTotal = state.readyForPos.sumOf(state::pendingBillSnapshotMinor)
    val cards: List<@Composable (Modifier) -> Unit> = listOf(
        { modifier ->
            MetricCard(
                title = "Total stations",
                value = state.stations.size.toString(),
                detail = if (disabled == 0) "All configured" else "$disabled disabled",
                icon = Icons.Filled.SportsEsports,
                tone = UiTone.Brand,
                modifier = modifier,
            )
        },
        { modifier ->
            MetricCard(
                title = "Active sessions",
                value = active.toString(),
                detail = if (hasPendingStart) "Running or saved locally" else "Running now",
                icon = Icons.Filled.PlayArrow,
                tone = UiTone.Success,
                modifier = modifier,
            )
        },
        { modifier ->
            MetricCard(
                title = "Available",
                value = available.toString(),
                detail = "Ready to use",
                icon = Icons.Filled.CheckCircle,
                tone = UiTone.Information,
                modifier = modifier,
            )
        },
        { modifier ->
            MetricCard(
                title = "Awaiting payment",
                value = state.readyForPos.size.toString(),
                detail = "Est. ${awaitingTotal.asRupees()} combined",
                icon = Icons.Filled.Payments,
                tone = if (state.readyForPos.isEmpty()) UiTone.Neutral else UiTone.Warning,
                modifier = modifier,
            )
        },
        { modifier ->
            MetricCard(
                title = "POS shift",
                value = gamingShiftSummary(state.activeShiftId, state.activeShiftServerConfirmed, state.online, state.activeShiftAllowsQueuedStart).label,
                detail = gamingShiftSummary(state.activeShiftId, state.activeShiftServerConfirmed, state.online, state.activeShiftAllowsQueuedStart).detail,
                icon = Icons.Filled.Schedule,
                tone = if (state.activeShiftId == null || !state.activeShiftServerConfirmed) UiTone.Warning else UiTone.Success,
                modifier = modifier,
            )
        },
    )

    BoxWithConstraints(Modifier.fillMaxWidth()) {
        if (maxWidth >= 880.dp) {
            Row(
                Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(Spacing.md),
            ) {
                cards.forEach { card -> card(Modifier.weight(1f)) }
            }
        } else {
            Column(
                Modifier.fillMaxWidth().heightIn(max = 460.dp).verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(Spacing.sm),
            ) {
                cards.chunked(3).forEach { rowCards ->
                    Row(
                        Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(Spacing.sm),
                    ) {
                        rowCards.forEach { card -> card(Modifier.weight(1f)) }
                        repeat(3 - rowCards.size) { Spacer(Modifier.weight(1f)) }
                    }
                }
            }
        }
    }
}

internal fun gamingCommandAttentionCount(
    canManageSessions: Boolean,
    terminalBlocked: Boolean,
    focusRequested: Boolean,
    hasRefreshError: Boolean,
    orphanedExtensionCount: Int,
    rejectedSessionCount: Int,
    posLinkedReviewCount: Int,
    needsCancellation: Boolean,
    awaitingPayment: Boolean,
    // Saving is deliberately local progress on the affected station/button.
    // Keep it out of this count so a save cannot insert or remove global UI.
    @Suppress("UNUSED_PARAMETER")
    busy: Boolean,
): Int =
    listOf(
        !canManageSessions,
        terminalBlocked,
        focusRequested,
        hasRefreshError,
        needsCancellation,
        awaitingPayment,
    ).count { it } + orphanedExtensionCount + rejectedSessionCount + posLinkedReviewCount

internal fun rejectedSessionReviewStationId(
    session: GameSession,
    stationIds: List<String>,
): String? = session.stationId.takeIf {
    session.localState in setOf(
        GamingSessionState.START_REJECTED,
        GamingSessionState.STOP_REJECTED,
    ) && it in stationIds
}

internal fun gamingSessionHasStopped(session: GameSession): Boolean =
    session.status in setOf("ended", "stopped", "completed") || session.endAt != null

internal fun gamingSessionTimingDetail(session: GameSession, playedMillis: Long): String {
    val bookedMillis = session.timerMinutes?.takeIf { it > 0 }?.times(60_000L)
        ?: return "Open-ended session"
    if (gamingSessionHasStopped(session)) return "Booked ${formatElapsed(bookedMillis)}"
    val remainingMillis = bookedMillis - playedMillis
    return if (remainingMillis <= 0L) "+${formatElapsed(-remainingMillis)} overtime"
    else "${formatElapsed(remainingMillis)} remaining"
}

@Composable
private fun GamingPermanentSessionDial(
    session: GameSession?,
    wallClock: State<Long>,
    choices: List<GamingDurationChoice>,
    selectedPackageId: String?,
    onSelect: (String) -> Unit,
    dialSize: Dp,
    gestureContextKey: Any,
    tariffUnavailable: Boolean,
) {
    // The one-second clock is owned by the permanent dial child. Keeping the
    // read below this composition boundary prevents the station workspace,
    // editors and fixed action footer from recomposing every second.
    val ticking = session?.status in setOf("active", "starting")
    val frozenNow = remember(session?.id, session?.status) { System.currentTimeMillis() }
    val dialNow = if (ticking) wallClock.value else frozenNow
    val sessionReadout = session?.let { current ->
        val playedMillis = sessionPlayElapsedMillis(current, dialNow)
        when {
            current.status == "start_failed" -> GamingDurationDialReadout(
                primary = "--:--:--",
                label = "START FAILED",
                detail = "Review saved start",
            )
            playedMillis == null -> GamingDurationDialReadout(
                primary = "--:--:--",
                label = "TIME UNAVAILABLE",
                detail = "Review session timing",
            )
            else -> {
                GamingDurationDialReadout(
                    primary = formatElapsed(playedMillis),
                    label = when {
                        current.status == "paused" -> "PAUSED"
                        current.status == "stopping" -> "STOPPING"
                        gamingSessionHasStopped(current) -> "PLAYED"
                        current.status == "starting" -> "STARTING"
                        else -> "ELAPSED TIME"
                    },
                    detail = gamingSessionTimingDetail(current, playedMillis),
                )
            }
        }
    }
    val remainingFraction = session?.takeUnless(::gamingSessionHasStopped)?.let { current ->
        val bookedMillis = current.timerMinutes?.takeIf { it > 0 }?.times(60_000L) ?: return@let null
        val playedMillis = sessionPlayElapsedMillis(current, dialNow) ?: return@let null
        gamingDurationRemainingFraction(bookedMillis, playedMillis)
    }
    GamingDurationDial(
        choices = choices,
        selectedPackageId = selectedPackageId,
        onSelect = onSelect,
        dialSize = dialSize,
        showChoiceChips = false,
        gestureContextKey = gestureContextKey,
        readout = sessionReadout ?: if (tariffUnavailable) {
            GamingDurationDialReadout(
                primary = "--",
                label = "TARIFF UNAVAILABLE",
                detail = "Refresh Gaming",
            )
        } else null,
        remainingFraction = remainingFraction,
    )
}

internal fun gamingDurationRemainingFraction(bookedMillis: Long, playedMillis: Long): Float? {
    if (bookedMillis <= 0L || playedMillis < 0L) return null
    return ((bookedMillis - playedMillis).coerceAtLeast(0L).toFloat() / bookedMillis.toFloat())
        .coerceIn(0f, 1f)
}

@Composable
internal fun GamingCommandWorkspace(
    state: GamingUiState,
    access: GamingAccess,
    filters: List<StationFilter>,
    selectedFilter: String,
    visibleStations: List<Station>,
    selectedStationId: String?,
    showDetail: Boolean,
    focusStationId: String?,
    focusRequested: Boolean,
    startTerminalBlockMessage: String?,
    wallClock: State<Long>,
    attentionCount: Int,
    onSelectFilter: (String) -> Unit,
    onSelectStation: (String) -> Unit,
    onBackToBoard: () -> Unit,
    onOpenAttention: () -> Unit,
    onRefresh: () -> Unit,
    onStart: (Station) -> Unit,
    onConfirmStart: (Station, String?, String?, String?, Int?, String?, Int, (String) -> Unit) -> Unit,
    onPrepareStart: () -> Unit = {},
    onSearchCustomer: (String) -> Unit = {},
    onStop: (Station, GameSession) -> Unit,
    onSend: (GameSession) -> Unit,
    onCancelUnbilled: (GameSession) -> Unit,
    onExtendTimer: (GameSession) -> Unit,
    onExtendPackage: (GameSession, List<GamingPackage>) -> Unit,
    onTransfer: (GameSession) -> Unit,
    onPauseResume: (GameSession) -> Unit,
    onReconcile: (GameSession) -> Unit,
    onRepairBilling: (GameSession) -> Unit,
    onResolveLegacyStart: (GameSession) -> Unit,
    onDiscardPackageExtension: (PackageExtensionActionUi) -> Unit,
    onAddItems: (GameSession) -> Unit,
    onQuickAddItem: (GameSession, MenuItemEntity, Int) -> Unit = { _, _, _ -> },
    onConfigureItem: (GameSession, MenuItemEntity) -> Unit = { _, _ -> },
    onVoidAddon: (GameSession, GamingSessionAddonUi) -> Unit,
    onReviewRejectedAddon: (String) -> Unit,
    onManageParticipants: (GameSession) -> Unit,
    onJoinParticipant: (GameSession, String?, String?, String?, String?) -> Unit = { _, _, _, _, _ -> },
    onLeaveParticipant: (GameSession, String) -> Unit = { _, _ -> },
    onConfirmExtension: ((PackageExtensionReview) -> String?)? = null,
    shiftAccess: ShiftAccess = ShiftAccess(),
    inlineShiftContent: @Composable (ShiftAccess, MutableState<String>, () -> Unit) -> Unit =
        { shift, openingFloatDraft, onReturn ->
            InlineShiftOpeningWorkspace(shift, onReturn = onReturn, openingFloatDraft = openingFloatDraft)
        },
    reviewLayout: ReviewLayoutController? = null,
    onReviewStationMoved: ((stationId: String, targetId: String) -> Unit)? = null,
    layoutGesturesEnabled: Boolean = true,
    showAlarmPermissionNotice: Boolean = true,
    floorOrder: List<String>? = null,
    floorVisible: Boolean = false,
    onToggleFloor: () -> Unit = {},
    frontStationId: String? = null,
    onBringStationForward: (String) -> Unit = {},
    viewportSize: DpSize? = null,
) {
    var tableWasMounted by rememberSaveable { mutableStateOf(false) }
    var requestedRevealStationId by remember { mutableStateOf<String?>(null) }
    var scrollChromeForShortEditor by remember { mutableStateOf(false) }
    val selectStationFromBoard: (String) -> Unit = { stationId ->
        requestedRevealStationId = stationId
        onSelectStation(stationId)
    }
    val selectedStation = visibleStations.firstOrNull { it.id == selectedStationId }
        ?: visibleStations.firstOrNull()
    val expandedStationId = selectedStation?.id?.takeIf { showDetail }
    LaunchedEffect(expandedStationId) {
        if (expandedStationId == null) {
            scrollChromeForShortEditor = false
            requestedRevealStationId = null
        }
    }
    val configuration = LocalConfiguration.current
    val reviewPanelKey = if (reviewLayout != null && expandedStationId != null) {
        val orientation = if (configuration.orientation == Configuration.ORIENTATION_LANDSCAPE) {
            "landscape"
        } else {
            "portrait"
        }
        "$orientation:$expandedStationId"
    } else null
    if (reviewLayout != null) {
        DisposableEffect(reviewLayout, reviewPanelKey) {
            reviewLayout.activePanelKey = reviewPanelKey
            onDispose {
                if (reviewLayout.activePanelKey == reviewPanelKey) reviewLayout.activePanelKey = null
            }
        }
    }
    GamingWorkspaceViewport(viewportSize) { workspaceSize ->
        GamingAmbientBackdrop()
        val density = LocalDensity.current
        val layoutPolicy = gamingWorkspaceLayoutPolicy(
            availableWidth = workspaceSize.width,
            availableHeight = workspaceSize.height,
            fontScale = density.fontScale,
            focalArtworkAvailable = selectedStation?.type?.let(::gamingStationArtworkSpec) != null,
        )
        val noticeRailMaxHeight = minOf(144.dp, workspaceSize.height * 0.19f)
        val imeBottom = WindowInsets.ime.getBottom(density)
        val imeVisible = imeBottom > 0
        val scrollBoardChromeForIme = imeVisible && visibleStations.isNotEmpty()
        val scrollBoardChromeForSelection = expandedStationId != null && scrollChromeForShortEditor
        val scrollBoardChrome = scrollBoardChromeForIme || scrollBoardChromeForSelection
        val canShowFloor = reviewLayout != null && floorOrder != null && !showDetail &&
            !scrollBoardChromeForIme && visibleStations.isNotEmpty()
        val showingFloor = canShowFloor && floorVisible
        var normalChromeHeightPx by remember(
            configuration.screenWidthDp, configuration.orientation, density.density, density.fontScale, showingFloor,
        ) { mutableStateOf<Int?>(null) }
        // During keyboard entry, notices and filters remain reachable in the board's
        // scroll owner instead of consuming the editor's fixed vertical budget.
        val boardChrome: @Composable () -> Unit = {
            Column(
                Modifier.fillMaxWidth().then(
                    if (showingFloor) Modifier else Modifier.onSizeChanged { size ->
                        if (!imeVisible) normalChromeHeightPx = size.height
                    },
                ),
                verticalArrangement = Arrangement.spacedBy(Spacing.sm),
            ) {
                // Several simultaneous operational warnings retain one bounded rail. When
                // cleanup is absent, the permission card applies that same bound only after its
                // authoritative ready-state check, so ready emits no empty spacing child.
                if (state.cleanupAcknowledgementsPending.isNotEmpty()) {
                    Column(
                        Modifier.fillMaxWidth()
                            .heightIn(max = noticeRailMaxHeight)
                            .verticalScroll(rememberScrollState())
                            .testTag("gaming-notice-rail"),
                        verticalArrangement = Arrangement.spacedBy(Spacing.sm),
                    ) {
                        if (showAlarmPermissionNotice) GamingAlarmPermissionCard(wide = layoutPolicy.wide)
                        GamingCleanupAcknowledgementBanner(state, onRefresh)
                    }
                } else if (showAlarmPermissionNotice) {
                    GamingAlarmPermissionCard(
                        wide = layoutPolicy.wide,
                        modifier = Modifier.fillMaxWidth()
                            .heightIn(max = noticeRailMaxHeight)
                            .verticalScroll(rememberScrollState()),
                    )
                }
                val attentionAction: (@Composable () -> Unit)? = if (attentionCount > 0) {
                    {
                        GamingCommandAttentionBar(
                            state = state, access = access,
                            terminalBlocked = startTerminalBlockMessage != null,
                            focusRequested = focusRequested,
                            orphanedExtensionCount = state.orphanedPackageExtensionActions().size,
                            attentionCount = attentionCount, onOpen = onOpenAttention,
                            onRefresh = onRefresh, compact = true,
                            modifier = Modifier.width(300.dp),
                        )
                    }
                } else null
                GamingBoardHeadline(
                    state = state,
                    onRefresh = onRefresh,
                    attentionAction = attentionAction,
                    headlineHeight = layoutPolicy.headlineHeight,
                    stackSummary = !layoutPolicy.wide,
                )
                GamingFilterRow(
                    filters = filters, stations = state.stations,
                    selected = selectedFilter, onSelect = onSelectFilter,
                )
            }
        }
        Column(
            Modifier.fillMaxSize().padding(
                start = Spacing.lgPlus, top = layoutPolicy.contentVerticalPadding,
                end = Spacing.lgPlus, bottom = layoutPolicy.contentVerticalPadding,
            ),
            verticalArrangement = Arrangement.spacedBy(Spacing.sm),
        ) {
            if (!scrollBoardChrome) boardChrome()
            if (canShowFloor && reviewLayout != null) {
                GamingFloorControls(
                    floorVisible, onToggleFloor, reviewLayout, visibleStations, onBringStationForward,
                )
            }
            if (canShowFloor && floorVisible && reviewLayout != null && floorOrder != null) {
                GamingStationFloor(
                    state, floorOrder, visibleStations, reviewLayout, wallClock, focusStationId,
                    frontStationId, onBringStationForward, selectStationFromBoard, layoutGesturesEnabled,
                    modifier = Modifier.fillMaxWidth().weight(1f), scrollViewport = true,
                )
            } else if (visibleStations.isEmpty()) {
                DesignedEmptyState(
                    title = "No stations in this filter",
                    body = "Choose All or another station type to return to the board.",
                    icon = Icons.Filled.SportsEsports,
                )
            }
            val wantsTable = !showingFloor && visibleStations.isNotEmpty()
            if (wantsTable || tableWasMounted) {
                SideEffect { tableWasMounted = true }
                GamingCommandTableOwner(
                    renderTable = wantsTable,
                    selectedStation = selectedStation,
                    expandedStationId = expandedStationId,
                    reviewPanelKey = reviewPanelKey,
                    configuration = configuration,
                    workspaceSize = workspaceSize,
                    layoutPolicy = layoutPolicy,
                    imeVisible = imeVisible,
                    scrollBoardChromeForIme = scrollBoardChromeForIme,
                    scrollBoardChromeForSelection = scrollBoardChromeForSelection,
                    requestedRevealStationId = requestedRevealStationId,
                    onRequestShortEditor = { scrollChromeForShortEditor = true },
                    onRevealConsumed = { if (requestedRevealStationId == it) requestedRevealStationId = null },
                    normalChromeHeightPx = normalChromeHeightPx,
                    boardChrome = boardChrome,
                    state = state,
                    access = access,
                    visibleStations = visibleStations,
                    selectedStationId = selectedStationId,
                    focusStationId = focusStationId,
                    startTerminalBlockMessage = startTerminalBlockMessage,
                    wallClock = wallClock,
                    onSelectStation = selectStationFromBoard,
                    onBackToBoard = onBackToBoard,
                    onRefresh = onRefresh,
                    onStart = onStart,
                    onConfirmStart = onConfirmStart,
                    onPrepareStart = onPrepareStart,
                    onSearchCustomer = onSearchCustomer,
                    onStop = onStop,
                    onSend = onSend,
                    onCancelUnbilled = onCancelUnbilled,
                    onExtendTimer = onExtendTimer,
                    onExtendPackage = onExtendPackage,
                    onTransfer = onTransfer,
                    onPauseResume = onPauseResume,
                    onReconcile = onReconcile,
                    onRepairBilling = onRepairBilling,
                    onResolveLegacyStart = onResolveLegacyStart,
                    onDiscardPackageExtension = onDiscardPackageExtension,
                    onAddItems = onAddItems,
                    onQuickAddItem = onQuickAddItem,
                    onConfigureItem = onConfigureItem,
                    onVoidAddon = onVoidAddon,
                    onReviewRejectedAddon = onReviewRejectedAddon,
                    onManageParticipants = onManageParticipants,
                    onJoinParticipant = onJoinParticipant,
                    onLeaveParticipant = onLeaveParticipant,
                    onConfirmExtension = onConfirmExtension,
                    shiftAccess = shiftAccess,
                    inlineShiftContent = inlineShiftContent,
                    reviewLayout = reviewLayout,
                    onReviewStationMoved = onReviewStationMoved,
                    layoutGesturesEnabled = layoutGesturesEnabled,
                )
            }
        }
    }
}

/** The table is deferred until requested, then retains the existing draft and effect lifetime. */
@OptIn(ExperimentalFoundationApi::class)
@Composable
private fun ColumnScope.GamingCommandTableOwner(
    renderTable: Boolean,
    selectedStation: Station?,
    expandedStationId: String?,
    reviewPanelKey: String?,
    configuration: Configuration,
    workspaceSize: DpSize,
    layoutPolicy: GamingWorkspaceLayoutPolicy,
    imeVisible: Boolean,
    scrollBoardChromeForIme: Boolean,
    scrollBoardChromeForSelection: Boolean,
    requestedRevealStationId: String?,
    onRequestShortEditor: (String) -> Unit,
    onRevealConsumed: (String) -> Unit,
    normalChromeHeightPx: Int?,
    boardChrome: @Composable () -> Unit,
    state: GamingUiState,
    access: GamingAccess,
    visibleStations: List<Station>,
    selectedStationId: String?,
    focusStationId: String?,
    startTerminalBlockMessage: String?,
    wallClock: State<Long>,
    onSelectStation: (String) -> Unit,
    onBackToBoard: () -> Unit,
    onRefresh: () -> Unit,
    onStart: (Station) -> Unit,
    onConfirmStart: (Station, String?, String?, String?, Int?, String?, Int, (String) -> Unit) -> Unit,
    onPrepareStart: () -> Unit,
    onSearchCustomer: (String) -> Unit,
    onStop: (Station, GameSession) -> Unit,
    onSend: (GameSession) -> Unit,
    onCancelUnbilled: (GameSession) -> Unit,
    onExtendTimer: (GameSession) -> Unit,
    onExtendPackage: (GameSession, List<GamingPackage>) -> Unit,
    onTransfer: (GameSession) -> Unit,
    onPauseResume: (GameSession) -> Unit,
    onReconcile: (GameSession) -> Unit,
    onRepairBilling: (GameSession) -> Unit,
    onResolveLegacyStart: (GameSession) -> Unit,
    onDiscardPackageExtension: (PackageExtensionActionUi) -> Unit,
    onAddItems: (GameSession) -> Unit,
    onQuickAddItem: (GameSession, MenuItemEntity, Int) -> Unit,
    onConfigureItem: (GameSession, MenuItemEntity) -> Unit,
    onVoidAddon: (GameSession, GamingSessionAddonUi) -> Unit,
    onReviewRejectedAddon: (String) -> Unit,
    onManageParticipants: (GameSession) -> Unit,
    onJoinParticipant: (GameSession, String?, String?, String?, String?) -> Unit,
    onLeaveParticipant: (GameSession, String) -> Unit,
    onConfirmExtension: ((PackageExtensionReview) -> String?)?,
    shiftAccess: ShiftAccess,
    inlineShiftContent: @Composable (ShiftAccess, MutableState<String>, () -> Unit) -> Unit,
    reviewLayout: ReviewLayoutController?,
    onReviewStationMoved: ((stationId: String, targetId: String) -> Unit)?,
    layoutGesturesEnabled: Boolean,
) {
    val reviewPanel = reviewPanelKey?.let { reviewLayout?.state?.panels?.get(it) }
    val paneTucked = reviewPanel?.tucked == true
    val paneDropped = reviewPanel?.xFraction != null && reviewPanel.yFraction != null
    val canEditReviewLayout = reviewLayout?.state?.locked == false && layoutGesturesEnabled
    // These owners stay composed after the table's first visit, including while the floor is shown.
    val compactListState = rememberLazyListState()
    val selectedStationIndex = visibleStations.indexOfFirst { it.id == selectedStation?.id }
    val selectedSession = selectedStation?.let { state.activeFor(it.id) }
    val stationStartSelections = rememberGamingStationStartSelections(
        state.stations, state.packages,
        requestedStationIds = expandedStationId?.let(::setOf).orEmpty(),
    )
    var extensionPreview by remember { mutableStateOf<InlinePackageExtensionPreview?>(null) }
    var extensionReviewError by remember { mutableStateOf<String?>(null) }
    var extensionConfirming by remember { mutableStateOf(false) }
    var customerCacheRequested by remember { mutableStateOf(false) }
    var inlineShiftOpen by rememberSaveable(selectedStationId) { mutableStateOf(false) }
    // Resizing can dispose the expanded lazy item while the same opening attempt is active.
    val openingFloatDraft = remember(
        expandedStationId, selectedSession?.id, inlineShiftOpen, state.activeShiftId,
        access.canManageSessions, shiftAccess.canOpen, startTerminalBlockMessage,
    ) { mutableStateOf("") }
    var inlinePanel by rememberSaveable(selectedStationId) { mutableStateOf<String?>(null) }
    LaunchedEffect(expandedStationId != null && selectedSession == null, access.canManageSessions) {
        if (expandedStationId != null && selectedSession == null &&
            access.canManageSessions && !customerCacheRequested
        ) {
            customerCacheRequested = true
            onPrepareStart()
        }
    }
    val startBlockMessage = when {
        !access.canManageSessions -> if (access.writeBlockedByMissingShiftRead) {
            GAMING_SHIFT_ACCESS_REQUIRED_MESSAGE
        } else VIEW_ONLY_MESSAGE
        selectedStation?.isActive != true -> "This station is unavailable."
        state.busyStationId != null -> "Another station action is saving. Wait for it to finish."
        startTerminalBlockMessage != null -> startTerminalBlockMessage
        state.activeShiftId == null -> "Open a POS shift before starting a session."
        !state.activeShiftServerConfirmed && !state.activeShiftAllowsQueuedStart ->
            "Waiting for the open shift to sync before starting."
        else -> null
    }
    LaunchedEffect(selectedStation?.id, selectedSession?.id) {
        val preview = extensionPreview ?: return@LaunchedEffect
        if (preview.station.id != selectedStation?.id || preview.session.id != selectedSession?.id) {
            extensionPreview = null
            extensionReviewError = "The selected station or session changed. Reopen Extend to review current details."
            extensionConfirming = false
        }
    }
    LaunchedEffect(extensionPreview, state, access) {
        val preview = extensionPreview ?: return@LaunchedEffect
        val review = preview.review() ?: return@LaunchedEffect
        val currentSession = state.sessions.firstOrNull { it.id == review.session.id }
        val terminalChange = currentSession == null || currentSession.status !in setOf("active", "paused") ||
            currentSession.orderId != null
        val operationalBlock = currentSession != null && (
            gamingCleanupWorkflowMessageOrNull(currentSession.lastError) != null ||
                state.packageExtensionFor(currentSession.id) != null ||
                state.unresolvedSequencedActionsFor(currentSession).any {
                    it.state == GamingSessionActionState.REJECTED
                }
            )
        val error = packageExtensionReviewError(review, state, access)
        if (terminalChange || operationalBlock) {
            extensionPreview = null
            extensionReviewError = error
            extensionConfirming = false
        } else {
            extensionReviewError = error
        }
    }
    val openPackageExtension: (GameSession, List<GamingPackage>) -> Unit = { session, extensions ->
        if (onConfirmExtension == null) {
            onExtendPackage(session, extensions)
        } else {
            val station = state.stations.firstOrNull { it.id == session.stationId }
            val first = extensions.firstOrNull()
            if (station != null && first != null) {
                val preview = InlinePackageExtensionPreview(
                    station = station,
                    session = session,
                    extensions = extensions,
                    selectedPackageId = first.id,
                )
                extensionPreview = preview
                extensionReviewError = preview.review()?.let {
                    packageExtensionReviewError(it, state, access)
                }
                extensionConfirming = false
            }
        }
    }

    val selectedExpansionView = remember(selectedStation?.id) { BringIntoViewRequester() }
    val relocateSelectedWorkspace = remember(selectedExpansionView) {
        suspend { selectedExpansionView.bringIntoView() }
    }
    val controlPane: @Composable (Modifier, Boolean, Dp, IntSize, Dp, Dp) -> Unit = {
        paneModifier, compactBlockedStartControls, inlineDialSize, boardViewportSize, expansionHeight, stableExpansionHeight ->
        val selectedHeroPresentation = selectedSession?.let { current ->
            stationPresentation(
                station = selectedStation ?: return@let null,
                session = current,
                // Active and overtime both use the hero action. A stable value
                // avoids making the whole control pane a per-second reader.
                nowMillis = 0L,
                hasActiveAddons = state.addonsFor(current).any {
                    !it.voided && !it.isRejectedLocalAdd()
                },
            )
        }
        val selectedHeroState = selectedHeroPresentation?.state
        when {
            selectedStation == null -> DesignedEmptyState(
                title = "Select a station", body = "Choose a station on the board.",
                icon = Icons.Filled.SportsEsports, modifier = paneModifier,
            )
            else -> androidx.compose.runtime.key(selectedStation.id) {
                LaunchedEffect(selectedSession?.id, selectedHeroState) {
                    if (inlinePanel != null && !gamingInlineEditorAvailable(selectedHeroState)) {
                        inlinePanel = null
                    }
                }
                val stationPackages = state.packages.filter {
                    it.stationType == selectedStation.type && it.kind == "base"
                }
                val startSelection = stationStartSelections.getValue(selectedStation.id)
                val durationChoices = gamingDurationChoices(selectedStation, stationPackages, startSelection)
                LaunchedEffect(selectedSession?.id, selectedSession?.effectivePackageId, selectedSession?.packageId) {
                    val bookedVariant = selectedSession?.effectivePackageVariant
                        ?: selectedSession?.packageVariantSnapshot
                    if (bookedVariant != null) startSelection.selectedVariant.value = bookedVariant
                    if (bookedVariant == "dual") {
                        startSelection.playerCount.intValue = (2 + (selectedSession?.extraControllers ?: 0))
                            .coerceAtMost(4)
                    } else if (bookedVariant == "single") {
                        startSelection.playerCount.intValue = 1
                    }
                    val bookedPackageId = selectedSession?.effectivePackageId ?: selectedSession?.packageId
                    if (bookedPackageId != null) startSelection.selectedPackageId.value = bookedPackageId
                }
                val density = LocalDensity.current
                val paneWidth = with(density) { boardViewportSize.width.toDp() }
                val paneContentWidth = with(density) {
                    (boardViewportSize.width - 2 * Spacing.md.roundToPx()).coerceAtLeast(0).toDp()
                }
                val stackedLayout = paneWidth < 640.dp * density.fontScale.coerceAtLeast(1f)
                // The IME clips the viewport without changing the selected station's layout.
                val fixedTabletWorkspace =
                    !stackedLayout && paneWidth >= 720.dp && stableExpansionHeight >= 208.dp
                val paneVerticalPadding = if (fixedTabletWorkspace) 6.dp else Spacing.sm
                Column(
                paneModifier.then(
                    if (fixedTabletWorkspace) Modifier else Modifier.verticalScroll(
                        remember(selectedStation.id, selectedSession?.id) { ScrollState(0) },
                    ),
                ).padding(
                    horizontal = Spacing.md,
                    // The 208dp short-wide expansion reserves the unchanged
                    // 196dp dial plus six physical dp above and below.
                    vertical = paneVerticalPadding,
                ),
                // Match the draft editor's fixed header-to-instrument gap so a
                // state update never makes the permanent ring jump vertically.
                verticalArrangement = Arrangement.spacedBy(Spacing.sm),
            ) {
                // The pane already knows its width. Keep its body composed through height changes.
                Box(
                    Modifier.fillMaxWidth()
                        .then(if (fixedTabletWorkspace) Modifier.weight(1f) else Modifier)
                        .align(Alignment.CenterHorizontally),
                ) {
                val selectedWorkspaceGeometry = gamingSelectedWorkspaceGeometry(
                    availableWidth = paneContentWidth,
                    preferredDialSize = inlineDialSize,
                    artworkAvailable = gamingStationArtworkSpec(selectedStation.type) != null,
                    wide = fixedTabletWorkspace,
                )
                val instrument: @Composable (Modifier) -> Unit = { instrumentModifier ->
                Box(
                    instrumentModifier.testTag("gaming-ring-host"),
                    contentAlignment = Alignment.TopCenter,
                ) {
                    val availableDialHeight = if (fixedTabletWorkspace) with(density) {
                        (stableExpansionHeight.roundToPx() - 2 * paneVerticalPadding.roundToPx())
                            .coerceAtLeast(0).toDp()
                    } else Dp.Infinity
                    val measuredDialSize = gamingMeasuredInlineDialSize(
                        preferred = inlineDialSize,
                        maxWidth = paneContentWidth,
                        maxHeight = availableDialHeight,
                    )
                    if (requiresCanonicalGamingTariff(selectedStation.type)) {
                        val fixedChoices = durationChoices.ifEmpty {
                            listOf(
                                GamingDurationChoice(
                                    packageId = selectedSession?.effectivePackageId
                                        ?: selectedSession?.packageId ?: "${selectedStation.id}:unavailable",
                                    minutes = selectedSession?.timerMinutes ?: 0,
                                    totalMinor = selectedSession?.amountMinor ?: 0L,
                                ),
                            )
                        }
                        GamingPermanentSessionDial(
                            session = selectedSession,
                            wallClock = wallClock,
                            choices = fixedChoices,
                            selectedPackageId = startSelection.selectedPackageId.value,
                            onSelect = { startSelection.selectedPackageId.value = it },
                            dialSize = measuredDialSize,
                            gestureContextKey = selectedStation.id,
                            tariffUnavailable = durationChoices.isEmpty(),
                        )
                        if (selectedSession == null && !stackedLayout && !selectedWorkspaceGeometry.fourZone) {
                            durationChoices.firstOrNull {
                                it.packageId == startSelection.selectedPackageId.value
                            }?.let { selectedDuration ->
                                Box(
                                    Modifier.fillMaxSize(),
                                    contentAlignment = Alignment.BottomCenter,
                                ) {
                                    ExpectedSessionFinishPreview(selectedDuration.minutes)
                                }
                            }
                        }
                    } else if (selectedSession != null) {
                        GamingStationHero(
                            station = selectedStation,
                            session = selectedSession,
                            sessionAddons = state.addonsFor(selectedSession),
                            wallClock = wallClock,
                            stopActionEnabled = gamingSessionActionsEnabled(
                                canWrite = access.canManageSessions,
                                actionInProgress = state.busyStationId != null,
                                lastError = selectedSession.lastError,
                            ) && selectedSession.resolvedStopShiftId(
                                activeShiftId = state.activeShiftId,
                                activeShiftServerConfirmed = state.activeShiftServerConfirmed,
                                online = state.online,
                            ) != null,
                            stopBusy = state.busyStationId == selectedStation.id,
                            onStop = { onStop(selectedStation, it) },
                            ringOnly = true,
                        )
                    } else {
                        GamingStationArtwork(selectedStation.type, Modifier.size(180.dp))
                    }
                }
                }
                val compactMeasuredStartControls = fixedTabletWorkspace &&
                    requiresCanonicalGamingTariff(selectedStation.type) &&
                    density.fontScale <= 1.15f && stableExpansionHeight <= 320.dp
                val details: @Composable (Modifier) -> Unit = { detailModifier ->
                Column(
                    detailModifier
                        .then(if (fixedTabletWorkspace) Modifier.fillMaxHeight() else Modifier)
                        .testTag("gaming-detail-viewport"),
                ) {
                if (!selectedWorkspaceGeometry.fourZone) {
                    Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
                        Text(
                            selectedStation.name,
                            color = MaterialTheme.colorScheme.onSurface,
                            style = MaterialTheme.typography.titleMedium,
                            fontWeight = FontWeight.Bold,
                        )
                        if (!(compactMeasuredStartControls && selectedSession == null && selectedStation.isActive)) {
                            Text(
                                if (selectedSession == null) {
                                    "Available · select a published duration"
                                } else {
                                    selectedHeroPresentation?.statusLabel
                                        ?: selectedSession.status.replaceFirstChar(Char::titlecase)
                                },
                                modifier = Modifier.testTag("gaming-selected-status"),
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                                style = MaterialTheme.typography.labelMedium,
                            )
                        }
                        if (stackedLayout && selectedSession == null) {
                            durationChoices.firstOrNull {
                                it.packageId == startSelection.selectedPackageId.value
                            }?.let { ExpectedSessionFinishPreview(it.minutes) }
                        }
                        selectedSession?.let { current ->
                            RemoteSensitiveContent {
                                Column(verticalArrangement = Arrangement.spacedBy(1.dp)) {
                                    Text(
                                        "Customer",
                                        modifier = Modifier.testTag("gaming-selected-customer-context-label"),
                                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                                        style = MaterialTheme.typography.labelSmall,
                                        fontWeight = FontWeight.Normal,
                                    )
                                    Text(
                                        gamingSelectedSessionIdentityLabel(
                                            session = current,
                                            participants = state.participantsFor(current),
                                        ),
                                        modifier = Modifier.fillMaxWidth()
                                            .testTag("gaming-selected-identity"),
                                        color = MaterialTheme.colorScheme.onSurface,
                                        style = MaterialTheme.typography.labelMedium,
                                        fontWeight = FontWeight.Medium,
                                        maxLines = 2,
                                        overflow = TextOverflow.Ellipsis,
                                    )
                                }
                            }
                        }
                    }
                }
                val extensionReviewOpen =
                    extensionPreview?.station?.id == selectedStation.id &&
                        extensionPreview?.session?.id == selectedSession?.id
                val detailContentKey = when {
                    extensionReviewOpen -> "extension"
                    selectedSession == null -> "start"
                    inlinePanel == "players" -> "players"
                    inlinePanel == "drinks" -> "drinks"
                    else -> "session"
                }
                val pinStartPrimaryAction = fixedTabletWorkspace &&
                    detailContentKey == "start" && selectedStation.isActive
                val pinStopPrimaryAction = selectedWorkspaceGeometry.fourZone &&
                    detailContentKey == "session" && selectedSession != null &&
                    state.packageExtensionFor(selectedSession.id) == null &&
                    selectedHeroState != null &&
                    gamingInlineStopVisible(selectedHeroState, selectedSession.canRequestStop())
                // The wide detail column has one natural-flow scroll owner.
                // Content that fits has zero scroll range; long localized
                // summaries, editor bodies and their actions remain reachable
                // without guessing their height. Preserve its position through
                // ticks/draft recomposition, but reveal the top when a
                // different editor opens. Compact keeps its existing whole-pane
                // owner so the dial never gains a competing nested gesture.
                val detailScrollState = remember(
                    selectedStation.id,
                    detailContentKey,
                ) { ScrollState(0) }
                Column(
                    Modifier.fillMaxWidth()
                        .then(if (fixedTabletWorkspace) Modifier.weight(1f) else Modifier)
                        .then(
                            if (fixedTabletWorkspace && !pinStartPrimaryAction &&
                                !pinStopPrimaryAction
                            ) {
                                Modifier.verticalScroll(detailScrollState)
                            } else {
                                Modifier
                            },
                        )
                        .testTag("gaming-detail-scroll-owner"),
                    verticalArrangement = Arrangement.spacedBy(Spacing.sm),
                ) {
                if (selectedSession == null && selectedStation.isActive) {
                    RemoteSensitiveContent {
                        StartSessionEditor(
                            station = selectedStation,
                            packages = stationPackages,
                            customers = state.customers,
                            online = state.online,
                            onSearchCustomer = onSearchCustomer,
                            onDismiss = onBackToBoard,
                            onConfirm = { customerId, name, phone, minutes, packageId, extraControllers ->
                                if (startBlockMessage == null) {
                                    onConfirmStart(
                                        selectedStation, customerId, name, phone, minutes,
                                        packageId, extraControllers, startSelection.customerCaptureReceipt(),
                                    )
                                }
                            },
                            embedded = true,
                            startEnabled = startBlockMessage == null,
                            startBlockMessage = startBlockMessage,
                            blockerActions = {
                                if (!inlineShiftOpen && startBlockMessage != null && access.canManageSessions) {
                                    ShiftBlockerActions(
                                        canOpen = shiftAccess.canOpen && startTerminalBlockMessage == null,
                                        missingShift = state.activeShiftId == null,
                                        onOpen = { inlineShiftOpen = true }, onSync = onRefresh,
                                    )
                                }
                            },
                            blockerContent = {
                                if (inlineShiftOpen) {
                                    inlineShiftContent(shiftAccess, openingFloatDraft) { inlineShiftOpen = false }
                                }
                            },
                            showInlineBlocker = inlineShiftOpen,
                            selectionState = startSelection,
                            externallyHostedDial = true,
                            pinActions = pinStartPrimaryAction,
                            compactEmbeddedControls = compactBlockedStartControls || compactMeasuredStartControls,
                            workspaceRelocation = relocateSelectedWorkspace,
                            workspaceViewportSize = boardViewportSize,
                            workspaceExpansionHeight = expansionHeight,
                            modifier = if (pinStartPrimaryAction) Modifier.fillMaxSize()
                                else Modifier.fillMaxWidth(),
                        )
                    }
                } else {
                val visibleExtensionPreview = extensionPreview?.takeIf {
                    it.station.id == selectedStation.id && it.session.id == selectedSession?.id
                }
                visibleExtensionPreview?.let { preview ->
                    RemoteSensitiveContent {
                        PackageExtensionInlineReview(
                            preview = preview,
                            error = extensionReviewError,
                            confirming = extensionConfirming,
                            pinActions = false,
                            onSelect = { packageId ->
                                extensionPreview = preview.copy(selectedPackageId = packageId)
                                extensionReviewError = preview.extensions.firstOrNull {
                                    it.id == packageId
                                }?.let { extension ->
                                    packageExtensionReviewError(
                                        PackageExtensionReview(preview.station, preview.session, extension),
                                        state,
                                        access,
                                    )
                                }
                            },
                            onConfirm = {
                                val review = preview.review()
                                if (review != null && extensionReviewError == null && !extensionConfirming) {
                                    extensionConfirming = true
                                    val error = onConfirmExtension?.invoke(review)
                                    if (error == null) {
                                        extensionPreview = null
                                        extensionReviewError = null
                                    } else {
                                        extensionReviewError = error
                                        extensionConfirming = false
                                    }
                                }
                            },
                            onCancel = {
                                extensionPreview = null
                                extensionReviewError = null
                                extensionConfirming = false
                            },
                        )
                    }
                }
                if (extensionPreview == null) extensionReviewError?.let { error ->
                    Text(
                        error,
                        color = MaterialTheme.colorScheme.operationalDanger,
                        style = MaterialTheme.typography.labelMedium,
                        modifier = Modifier.testTag("gaming-extension-review-error"),
                    )
                }
                when {
                    visibleExtensionPreview != null -> Unit
                    inlinePanel == "players" -> if (selectedSession != null) {
                        GamingInlineParticipantEditor(
                            session = selectedSession,
                            participants = state.participantsFor(selectedSession),
                            customers = state.customers,
                            wallClock = wallClock,
                            busy = state.busyStationId != null,
                            onJoin = { customerId, name, phone, identityId ->
                                onJoinParticipant(selectedSession, customerId, name, phone, identityId)
                            },
                            onLeave = { reference -> onLeaveParticipant(selectedSession, reference) },
                            onClose = { inlinePanel = null },
                            modifier = Modifier.fillMaxWidth(),
                            pinConfirmAction = false,
                            transparentSurface = true,
                        )
                    }
                    inlinePanel == "drinks" -> if (selectedSession != null) {
                        GamingInlineDrinkEditor(
                            session = selectedSession,
                            items = state.addonCatalog,
                            configurableItemIds = remember(
                                state.addonVariants,
                                state.addonModifierGroups,
                            ) {
                                (state.addonVariants.map { it.menuItemId } +
                                    state.addonModifierGroups.map { it.menuItemId }).toSet()
                            },
                            busy = state.busyStationId != null,
                            onConfirm = { item, qty -> onQuickAddItem(selectedSession, item, qty) },
                            onConfigure = { item -> onConfigureItem(selectedSession, item) },
                            onClose = { inlinePanel = null },
                            modifier = Modifier.fillMaxWidth(),
                            pinActions = false,
                            transparentSurface = true,
                        )
                    }
                    else -> {
                        // The existing card continues to own authority,
                        // recovery, billing and all active/payment actions in
                        // this side pane. A routine inline editor temporarily
                        // replaces it so the form starts beside the ring,
                        // rather than below the viewport.
                        androidx.compose.runtime.CompositionLocalProvider(
                            LocalGamingCompactSelectedTools provides (
                                selectedWorkspaceGeometry.fourZone && fixedTabletWorkspace &&
                                    density.fontScale <= 1.15f && stableExpansionHeight <= 320.dp
                            ),
                        ) {
                        GamingStationCard(
        station = selectedStation,
        session = selectedSession,
        packageExtensionAction = selectedSession?.let {
            state.packageExtensionFor(it.id)
        },
        sessionAddons = selectedSession?.let(state::addonsFor).orEmpty(),
        cancellationBlockMessage = selectedSession?.let {
            state.cancellationBlockFor(
                it,
                access.canVoidUnlinkedSessionsAcrossShifts,
            )
        },
        wallClock = wallClock,
        actionInProgress = state.busyStationId != null,
        busyHere = state.busyStationId == selectedStation.id,
        focused = selectedStation.id == focusStationId,
        canWrite = access.canManageSessions,
        canReconcileLegacy = access.canReconcileLegacySessions,
        canVoidUnlinkedAcrossShifts = access.canVoidUnlinkedSessionsAcrossShifts,
        canVoidPosLinked = access.canVoidPosLinkedSessions,
        activeShiftId = state.activeShiftId,
        activeShiftServerConfirmed = state.activeShiftServerConfirmed,
        activeShiftAllowsQueuedStart = state.activeShiftAllowsQueuedStart,
        startTerminalBlockMessage = startTerminalBlockMessage,
        online = state.online,
        packages = state.packages,
        hasTransferTarget = state.stations.any { candidate ->
            candidate.id != selectedStation.id &&
                candidate.type == selectedStation.type &&
                candidate.isActive && state.activeFor(candidate.id) == null
        },
        onStart = { onStart(selectedStation) },
        onStop = { onStop(selectedStation, it) },
        onSend = onSend,
        onCancelUnbilled = onCancelUnbilled,
        onExtendTimer = onExtendTimer,
        onExtendPackage = openPackageExtension,
        onTransfer = onTransfer,
        onPauseResume = onPauseResume,
        onReconcile = onReconcile,
        onRepairBilling = onRepairBilling,
        onResolveLegacyStart = onResolveLegacyStart,
        onDiscardPackageExtension = onDiscardPackageExtension,
        onAddItems = {
            inlinePanel = if (inlinePanel == "drinks") null else "drinks"
        },
        onVoidAddon = onVoidAddon,
        onReviewRejectedAddon = onReviewRejectedAddon,
        onManageParticipants = {
            inlinePanel = if (inlinePanel == "players") null else "players"
            onManageParticipants(it)
        },
        compactDetail = true,
        transparentSurface = true,
        // The compact detail pane owns all live actions when the hero is a
        // ring-only instrument. Keep Stop visible in the same workspace.
        showActiveStopAction = !pinStopPrimaryAction,
        pinActiveSessionActions = false,
        pinPrimaryStopAction = pinStopPrimaryAction,
        showSelectedWorkspaceHierarchy = true,
        modifier = Modifier.fillMaxWidth(),
    )
                        }
                    }
                }
                if (
                    inlinePanel != null && selectedSession != null && selectedHeroState != null &&
                    gamingInlineStopVisible(selectedHeroState, selectedSession.canRequestStop())
                ) {
                    val canStopFromInlineEditor = selectedSession.resolvedStopShiftId(
                        activeShiftId = state.activeShiftId,
                        activeShiftServerConfirmed = state.activeShiftServerConfirmed,
                        online = state.online,
                    ) != null
                    HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
                    Column(Modifier.fillMaxWidth()) {
                        GamingStopSessionAction(
                            session = selectedSession,
                            presentationState = selectedHeroState,
                            enabled = gamingSessionActionsEnabled(
                                canWrite = access.canManageSessions,
                                actionInProgress = state.busyStationId != null,
                                lastError = selectedSession.lastError,
                            ) && canStopFromInlineEditor,
                            busy = state.busyStationId == selectedStation.id,
                            onStop = { onStop(selectedStation, it) },
                            modifier = Modifier.fillMaxWidth(),
                        )
                        GamingPrimaryActionSupportArea()
                    }
                }
                }
                }
                }
                }
                if (stackedLayout) {
                    Column(verticalArrangement = Arrangement.spacedBy(Spacing.sm)) {
                        instrument(Modifier.fillMaxWidth())
                        details(Modifier.fillMaxWidth())
                    }
                } else {
                    Row(
                        Modifier.fillMaxSize(),
                        horizontalArrangement = Arrangement.spacedBy(Spacing.lg),
                        verticalAlignment = Alignment.Top,
                    ) {
                        if (selectedWorkspaceGeometry.showArtwork) {
                            BoxWithConstraints(
                                Modifier.width(selectedWorkspaceGeometry.artworkWidth)
                                    .fillMaxHeight()
                                    .testTag("gaming-focal-art-zone"),
                                contentAlignment = Alignment.Center,
                            ) {
                                gamingFittedStationArtworkSize(
                                    type = selectedStation.type,
                                    maxWidth = maxWidth,
                                    maxHeight = maxHeight,
                                )?.let { artworkSize ->
                                    GamingStationArtwork(
                                        type = selectedStation.type,
                                        modifier = Modifier.size(artworkSize)
                                            .testTag("gaming-focal-art-${selectedStation.id}"),
                                    )
                                }
                            }
                        }
                        if (selectedWorkspaceGeometry.fourZone) {
                            Column(
                                Modifier.width(selectedWorkspaceGeometry.identityWidth)
                                    .fillMaxHeight()
                                    .testTag("gaming-selected-identity-zone"),
                                verticalArrangement = Arrangement.spacedBy(Spacing.xs),
                            ) {
                                Text(
                                    if (selectedSession == null) "START SESSION" else "SESSION STATUS",
                                    color = MaterialTheme.colorScheme.onPrimaryContainer,
                                    style = MaterialTheme.typography.labelSmall,
                                    fontWeight = FontWeight.Medium,
                                )
                                Text(
                                    selectedStation.name,
                                    color = MaterialTheme.colorScheme.onSurface,
                                    style = MaterialTheme.typography.titleMedium,
                                    fontWeight = FontWeight.Bold,
                                    maxLines = 2,
                                    overflow = TextOverflow.Ellipsis,
                                )
                                Text(
                                    if (selectedSession == null) {
                                        "Available · select a published duration"
                                    } else {
                                        selectedHeroPresentation?.statusLabel
                                            ?: selectedSession.status.replaceFirstChar(Char::titlecase)
                                    },
                                    modifier = Modifier.testTag("gaming-selected-status"),
                                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                                    style = MaterialTheme.typography.labelMedium,
                                    maxLines = 2,
                                    overflow = TextOverflow.Ellipsis,
                                )
                                selectedSession?.let { current ->
                                    RemoteSensitiveContent {
                                        Column(verticalArrangement = Arrangement.spacedBy(1.dp)) {
                                            Text(
                                                "Customer",
                                                modifier = Modifier.testTag("gaming-selected-customer-context-label"),
                                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                                                style = MaterialTheme.typography.labelSmall,
                                                fontWeight = FontWeight.Normal,
                                            )
                                            Text(
                                                gamingSelectedSessionIdentityLabel(
                                                    session = current,
                                                    participants = state.participantsFor(current),
                                                ),
                                                modifier = Modifier.fillMaxWidth()
                                                    .testTag("gaming-selected-identity"),
                                                color = MaterialTheme.colorScheme.onSurface,
                                                style = MaterialTheme.typography.labelMedium,
                                                fontWeight = FontWeight.Medium,
                                                maxLines = 2,
                                                overflow = TextOverflow.Ellipsis,
                                            )
                                        }
                                    }
                                }
                                if (selectedSession == null) {
                                    durationChoices.firstOrNull {
                                        it.packageId == startSelection.selectedPackageId.value
                                    }?.let { selectedDuration ->
                                        ExpectedSessionFinishPreview(selectedDuration.minutes)
                                    }
                                }
                            }
                        }
                        instrument(
                            if (selectedWorkspaceGeometry.showArtwork) {
                                Modifier.width(selectedWorkspaceGeometry.dialSlotWidth)
                            } else if (fixedTabletWorkspace && requiresCanonicalGamingTariff(selectedStation.type)) {
                                Modifier.width(selectedWorkspaceGeometry.dialSlotWidth + Spacing.sm)
                            } else {
                                Modifier.weight(0.62f)
                            },
                        )
                        details(
                            if (selectedWorkspaceGeometry.showArtwork) {
                                Modifier.weight(1f).widthIn(min = selectedWorkspaceGeometry.detailMinimumWidth)
                            } else if (fixedTabletWorkspace && requiresCanonicalGamingTariff(selectedStation.type)) {
                                Modifier.weight(1f)
                            } else {
                                Modifier.weight(0.38f)
                            },
                        )
                    }
                }
                }
            } }
        }
    }

    if (!renderTable) return
    val density = LocalDensity.current
    val rowHeight = layoutPolicy.rowHeight
    val compactHeight = workspaceSize.height < 700.dp
    val workspaceHeight = workspaceSize.height
    val compactStatusColumnWidth = rememberGamingCompactStatusColumnWidth()
    // The station table and its one selected expansion share one
    // scroll owner. Selection never replaces the board, so nearby
    // stations remain visible and operational state changes do not
    // recreate the station-keyed control/dial subtree.
    val reviewPlacement = if (reviewLayout != null && reviewPanelKey != null) {
        remember(reviewLayout, reviewPanelKey) {
            GamingReviewPanelPlacement(reviewLayout, reviewPanelKey)
        }
    } else null
    val measureReviewViewport = if (reviewPlacement != null) {
        Modifier.onGloballyPositioned { reviewPlacement.viewport = it }
    } else Modifier
    BoxWithConstraints(
        Modifier.fillMaxWidth().weight(1f)
            .testTag("gaming-board-and-controls")
            .then(measureReviewViewport),
    ) {
    // The inner constraints can briefly retain the reclaimed IME viewport
    // after dismissal. Derive the normal budget from the outer viewport and
    // measured normal chrome so that transient space cannot grow the dial.
    val normalBoardViewportHeight = if (scrollBoardChromeForSelection && !imeVisible) maxHeight else normalChromeHeightPx?.let { chromeHeight ->
        (workspaceHeight - layoutPolicy.contentVerticalPadding * 2 -
            with(density) { chromeHeight.toDp() } - Spacing.sm).coerceAtLeast(0.dp)
    } ?: maxHeight
    val measuredInlineExpansionHeight = gamingInlineExpansionHeight(
        boardViewportHeight = normalBoardViewportHeight,
        rowHeight = rowHeight,
        selectedIndex = selectedStationIndex,
        rowCount = visibleStations.size,
        minimum = layoutPolicy.expansionMinimum,
        maximum = layoutPolicy.expansionMaximum,
    )
    val stableInlineExpansionHeight = rememberGamingStableInlineExpansionHeight(
        selectedStationId = selectedStation?.id,
        screenWidthDp = configuration.screenWidthDp,
        screenHeightDp = configuration.screenHeightDp,
        orientation = configuration.orientation,
        fontScale = density.fontScale,
        measuredHeight = measuredInlineExpansionHeight,
        allowGrowth = !imeVisible,
    )
    val tableHeaderHeight = if (rowHeight > 72.dp) 40.dp else 30.dp
    // The sticky header still covers the top of the viewport when
    // a row becomes the scroll target. Keep the selected row below it.
    val selectedRowScrollOffset = -with(density) {
        tableHeaderHeight.roundToPx() + 1.dp.roundToPx()
    }
    val inlineExpansionHeight = if (imeVisible) {
        minOf(stableInlineExpansionHeight, (maxHeight - tableHeaderHeight - Spacing.lg - 1.dp).coerceAtLeast(0.dp))
    } else stableInlineExpansionHeight
    val inlineDialSize = gamingInlineDialSize(
        screenHeightDp = configuration.screenHeightDp,
        // Preserve the dial's preferred size and mounted state while the
        // editor receives the keyboard-constrained viewport.
        expansionHeight = stableInlineExpansionHeight,
    )
    // Resolve indices from the same keyed item order after selection recomposes.
    // The IME chrome, sticky header and an earlier expansion all occupy lazy items.
    val scrollBoardChrome = scrollBoardChromeForIme || scrollBoardChromeForSelection
    val stationRowIndices by rememberUpdatedState(buildMap<String, Int> {
        var itemIndex = if (scrollBoardChrome) 2 else 1
        visibleStations.forEach { station ->
            put(station.id, itemIndex++)
            if (station.id == expandedStationId && !paneTucked) itemIndex++
        }
    })
    val boardViewportSize = IntSize(constraints.maxWidth, constraints.maxHeight)
    val inlineShiftExpansionIndex = if (imeVisible && inlineShiftOpen && !paneTucked && !paneDropped &&
        selectedSession == null && selectedStation?.isActive == true
    ) stationRowIndices[expandedStationId]?.plus(1) else null
    if (inlineShiftExpansionIndex != null) {
        LaunchedEffect(inlineShiftExpansionIndex, boardViewportSize.height, scrollBoardChromeForIme) {
            // Re-anchor the form below the sticky header when keyboard chrome joins the list.
            withFrameNanos { }
            compactListState.scrollToItem(inlineShiftExpansionIndex, scrollOffset = selectedRowScrollOffset)
        }
    }
    if (reviewPanelKey != null && expandedStationId != null) {
        var paneWasAway by remember(reviewLayout, reviewPanelKey) { mutableStateOf(false) }
        val paneAway = paneDropped || paneTucked
        LaunchedEffect(reviewLayout, reviewPanelKey, paneAway) {
            val returning = paneWasAway && !paneAway
            paneWasAway = paneAway
            if (returning) {
                withFrameNanos { }
                stationRowIndices[expandedStationId]?.let { index ->
                    compactListState.animateScrollToItem(index, scrollOffset = selectedRowScrollOffset)
                }
            }
        }
    }
    // Padding rounds each side independently before the table content is measured.
    val showHeaderOptions = with(density) {
        (boardViewportSize.width - 2 * Spacing.sm.roundToPx()).toDp() >= 900.dp
    }
    val showRowPricing = with(density) {
        (boardViewportSize.width - 2 * Spacing.xs.roundToPx()).toDp() >= 900.dp
    }
    LaunchedEffect(requestedRevealStationId, boardViewportSize, scrollBoardChromeForSelection, imeVisible) {
        val stationId = requestedRevealStationId ?: return@LaunchedEffect
        if (stationId != expandedStationId || paneDropped || paneTucked || imeVisible) {
            onRevealConsumed(stationId)
            return@LaunchedEffect
        }
        if (!scrollBoardChromeForSelection && maxHeight < tableHeaderHeight + rowHeight + inlineExpansionHeight) {
            onRequestShortEditor(stationId)
            return@LaunchedEffect
        }
        withFrameNanos { }
        stationRowIndices[stationId]?.let { rowIndex ->
            val includeSelectedRow = maxHeight >= tableHeaderHeight + rowHeight + inlineExpansionHeight
            compactListState.scrollToItem(
                if (includeSelectedRow) rowIndex else rowIndex + 1,
                scrollOffset = selectedRowScrollOffset,
            )
        }
        onRevealConsumed(stationId)
    }
    fun selectRow(stationId: String) {
        onSelectStation(stationId)
    }
    val stationSwipe = if (reviewLayout != null && layoutGesturesEnabled) {
        Modifier.gamingReviewStationSwipe { direction ->
            visibleStations.getOrNull(selectedStationIndex + direction)?.let { selectRow(it.id) }
        }
    } else Modifier
    val paneContent: @Composable () -> Unit = {
        GamingGlassContent(WorkspaceGlassRole.PANEL) {
            controlPane(
                Modifier.fillMaxSize()
                    .clip(GamingExpansionShape)
                    .gamingGlass(WorkspaceGlassRole.PANEL, GamingExpansionShape)
                    .testTag("gaming-control-pane"),
                compactHeight && startBlockMessage != null,
                inlineDialSize,
                boardViewportSize,
                inlineExpansionHeight,
                stableInlineExpansionHeight,
            )
        }
    }
    LazyColumn(
        modifier = Modifier.fillMaxSize().then(stationSwipe).testTag("gaming-station-board"),
        state = compactListState,
        verticalArrangement = Arrangement.spacedBy(1.dp),
        contentPadding = PaddingValues(bottom = Spacing.lg),
    ) {
        if (scrollBoardChrome) {
            item(key = "keyboard-scrollable-board-chrome") {
                boardChrome()
            }
        }
        stickyHeader(key = "station-table-header") {
            GamingStationTableHeader(
                rowHeight = rowHeight,
                compactStatusColumnWidth = compactStatusColumnWidth,
                showOptional = showHeaderOptions,
            )
        }
        visibleStations.forEach { station ->
            item(key = "station-row-${station.id}") {
                val move = if (canEditReviewLayout && onReviewStationMoved != null) {
                    Modifier.gamingReviewStationReorder { distance ->
                        val prefix = "station-row-"
                        val rows = compactListState.layoutInfo.visibleItemsInfo.filter {
                            (it.key as? String)?.startsWith(prefix) == true
                        }
                        val from = rows.find { it.key == prefix + station.id }
                        if (from != null) {
                            val dropCenter = from.offset + from.size / 2f + distance.y
                            val target = rows.minByOrNull {
                                kotlin.math.abs(it.offset + it.size / 2f - dropCenter)
                            }
                            if (target != null && target != from) {
                                onReviewStationMoved(station.id, (target.key as String).removePrefix(prefix))
                            }
                        }
                    }
                } else Modifier
                val session = state.activeFor(station.id)
                val selectStationRow = { selectRow(station.id) }
                val directEnd = session?.status in setOf("active", "paused")
                val directEndEnabled = directEnd && session != null &&
                    gamingSessionActionsEnabled(
                        canWrite = access.canManageSessions,
                        actionInProgress = state.busyStationId != null,
                        lastError = session.lastError,
                    ) && session.resolvedStopShiftId(
                        activeShiftId = state.activeShiftId,
                        activeShiftServerConfirmed = state.activeShiftServerConfirmed,
                        online = state.online,
                    ) != null
                val primaryLabel = when {
                    directEnd -> "End"
                    session == null && station.isActive && access.canManageSessions -> "Start"
                    else -> "Open"
                }
                GamingStationTableRow(
                    modifier = move,
                    station = station,
                    session = session,
                    sessionAddons = session?.let(state::addonsFor).orEmpty(),
                    packages = state.packages,
                    wallClock = wallClock,
                    selected = station.id == selectedStation?.id,
                    expanded = station.id == expandedStationId,
                    focused = station.id == focusStationId,
                    combinedBillSnapshotMinor = session?.let(state::pendingBillSnapshotMinor),
                    playerCount = session?.let {
                        gamingStationRowPlayerCount(it, state.participantsFor(it))
                    },
                    primaryLabel = primaryLabel,
                    primaryEnabled = if (directEnd) directEndEnabled else true,
                    primaryIntent = if (directEnd) ActionIntent.Destructive
                        else if (primaryLabel == "Start") ActionIntent.Primary
                        else ActionIntent.Secondary,
                    rowHeight = rowHeight,
                    compactStatusColumnWidth = compactStatusColumnWidth,
                    showPricing = showRowPricing,
                    onSelect = selectStationRow,
                    onToggleDetails = if (station.id == expandedStationId) onBackToBoard else selectStationRow,
                    onPrimaryAction = {
                        if (directEnd && session != null) onStop(station, session)
                        else selectStationRow()
                    },
                )
            }
            if (station.id == expandedStationId && !paneTucked) {
                item(key = "station-controls-${station.id}") {
                    if (inlineShiftOpen && selectedSession == null && station.isActive && !paneDropped) {
                        // Keep the dial mounted if the IME clips the inline opening form.
                        val pinnableItem = LocalPinnableContainer.current
                        DisposableEffect(pinnableItem) {
                            val pin = pinnableItem?.pin()
                            onDispose { pin?.release() }
                        }
                    }
                    val measureInlineSlot = if (reviewPlacement != null) {
                        Modifier.onGloballyPositioned { reviewPlacement.inlineSlot = it }
                    } else Modifier
                    Box(
                        Modifier.fillMaxWidth().height(inlineExpansionHeight)
                            .bringIntoViewRequester(selectedExpansionView)
                            .testTag("gaming-inline-expansion-${station.id}")
                            .then(measureInlineSlot),
                    ) {
                        if (reviewPlacement == null) {
                            paneContent()
                        } else if (!paneDropped) {
                            val panelMotion = if (canEditReviewLayout) {
                                Modifier.gamingReviewPanelMotion(reviewPlacement)
                            } else Modifier
                            Box(Modifier.fillMaxSize().then(panelMotion)) {
                                paneContent()
                            }
                        }
                    }
                }
            }
        }
    }
    if (paneDropped && !paneTucked && reviewPlacement != null) {
        val paneHeightPx = with(density) { inlineExpansionHeight.roundToPx() }
        val panelMotion = if (canEditReviewLayout) {
            Modifier.gamingReviewPanelMotion(reviewPlacement)
        } else Modifier
        // The overlay starts after release. The LazyColumn keeps the inline slot,
        // and the pane's station draft is owned by the workspace across both hosts.
        Box(
            Modifier.absoluteOffset { reviewPlacement.offset(boardViewportSize, paneHeightPx) }
                .fillMaxWidth().height(inlineExpansionHeight)
                .then(stationSwipe)
                .testTag("gaming-dropped-panel")
                .then(panelMotion),
        ) {
            paneContent()
        }
    }
    if (paneTucked && reviewLayout != null && reviewPanelKey != null && selectedStation != null) {
        ErpButton(
            text = "Restore ${selectedStation.name}",
            modifier = Modifier.align(Alignment.CenterEnd).testTag("gaming-restore-panel"),
            intent = ActionIntent.Secondary,
            onClick = { reviewLayout.restoreTuckedPanel(reviewPanelKey) },
        )
    }
    }
}

/** Production already owns these exact bounds; standalone callers measure their own viewport. */
@Composable
private fun GamingWorkspaceViewport(
    viewportSize: DpSize?,
    content: @Composable BoxScope.(DpSize) -> Unit,
) {
    if (viewportSize == null) {
        BoxWithConstraints(Modifier.fillMaxSize()) {
            content(DpSize(maxWidth, maxHeight))
        }
    } else {
        Box(Modifier.fillMaxSize()) {
            content(viewportSize)
        }
    }
}

/** Static ambient light keeps the board legible and does not schedule idle redraws. */
@Composable
private fun GamingAmbientBackdrop() {
    Box(Modifier.fillMaxSize())
}

internal fun gamingStationRowHeight(availableHeightDp: Int, rowCount: Int): Int =
    if (rowCount <= 0) 60 else ((availableHeightDp - (rowCount - 1) * 2) / rowCount).coerceIn(60, 100)

internal data class GamingWorkspaceLayoutPolicy(
    val wide: Boolean,
    val shortWide: Boolean,
    val headlineHeight: Dp,
    val rowHeight: Dp,
    val expansionMinimum: Dp,
    val expansionMaximum: Dp,
    val contentVerticalPadding: Dp,
)

/** Uses the measured Gaming body, not the device screen, so shell insets cannot select the wrong tier. */
internal fun gamingWorkspaceLayoutPolicy(
    availableWidth: Dp,
    availableHeight: Dp,
    fontScale: Float,
    focalArtworkAvailable: Boolean = true,
): GamingWorkspaceLayoutPolicy {
    val wide = availableWidth >= 900.dp
    // The 208dp instrument workspace omits the legacy header and is valid only
    // when the same measured width can admit all four selected-workspace zones.
    // A merely "wide" short viewport (for example 960x480) must keep the
    // header-bearing 240dp fallback rather than silently collapsing it.
    val fourZoneFits = gamingSelectedWorkspaceGeometry(
        availableWidth = (availableWidth - Spacing.lgPlus * 2 - Spacing.md * 2).coerceAtLeast(0.dp),
        preferredDialSize = 196.dp,
        artworkAvailable = focalArtworkAvailable,
        wide = wide,
    ).fourZone
    val shortWide = fourZoneFits && availableHeight <= 560.dp && fontScale <= 1.15f
    return GamingWorkspaceLayoutPolicy(
        wide = wide,
        shortWide = shortWide,
        headlineHeight = when {
            shortWide -> 52.dp
            wide -> 64.dp
            availableHeight < 700.dp -> 96.dp
            else -> 88.dp
        },
        rowHeight = when {
            fontScale > 1.15f -> 84.dp
            wide -> 52.dp
            else -> 72.dp
        },
        expansionMinimum = if (shortWide) 208.dp else if (fontScale > 1.15f) 520.dp else 240.dp,
        expansionMaximum = if (shortWide) 208.dp else if (fontScale > 1.15f) 520.dp else 320.dp,
        // A ready short-wide board needs header + one neighbouring row +
        // selected row + the exact 208dp instrument workspace on first paint.
        // Removing only the outer top/bottom inset recovers that budget; the
        // degraded notice remains reachable in the same column and can scroll.
        contentVerticalPadding = if (shortWide) 0.dp else Spacing.sm,
    )
}

@Composable
internal fun rememberGamingStableInlineExpansionHeight(
    selectedStationId: String?,
    screenWidthDp: Int,
    screenHeightDp: Int,
    orientation: Int,
    fontScale: Float,
    measuredHeight: Dp,
    allowGrowth: Boolean = true,
): Dp {
    val maximum = remember(
        selectedStationId,
        screenWidthDp,
        screenHeightDp,
        orientation,
        fontScale,
    ) { mutableStateOf(measuredHeight) }
    // Reclaimed keyboard space is temporary and must not change the normal layout.
    val stableHeight = if (allowGrowth) maxOf(measuredHeight, maximum.value) else maximum.value
    // Record every successfully committed growth. The strict guard permits at most
    // one follow-up composition for a newly observed maximum, then becomes false.
    SideEffect {
        if (allowGrowth && measuredHeight > maximum.value) maximum.value = measuredHeight
    }
    return stableHeight
}

internal fun gamingInlineExpansionHeight(
    boardViewportHeight: Dp,
    rowHeight: Dp,
    selectedIndex: Int,
    rowCount: Int,
    minimum: Dp = if (rowHeight > 72.dp) 520.dp else 240.dp,
    maximum: Dp = if (rowHeight > 72.dp) 520.dp else 320.dp,
): Dp {
    val precedingOrHeader = if (selectedIndex > 0) rowHeight else 36.dp
    val followingOrPreceding = when {
        selectedIndex in 0 until rowCount - 1 -> rowHeight
        selectedIndex > 0 -> rowHeight
        else -> 0.dp
    }
    val reserved = precedingOrHeader + rowHeight + followingOrPreceding + 8.dp
    return (boardViewportHeight - reserved).coerceIn(minimum, maximum)
}

internal fun gamingStationTableRowHeight(fontScale: Float): Dp =
    if (fontScale > 1.15f) 84.dp else 72.dp

private val GamingCompactStatusLabels = listOf(
    "Available",
    "Disabled",
    "Owner review",
    "Start failed",
    "Pending sync",
    "Billing missing",
    "Needs review",
    "Sending",
    "Send failed",
    "Payment due",
    "Stopping",
    "Stop failed",
    "Paused",
    "Overtime",
    "Active",
    "Unavailable",
)

/** Uses the badge's real type style and every production status label, then adds its fixed icon/padding chrome. */
@Composable
private fun rememberGamingCompactStatusColumnWidth(): Dp {
    val textMeasurer = rememberTextMeasurer(cacheSize = GamingCompactStatusLabels.size)
    val density = LocalDensity.current
    val layoutDirection = LocalLayoutDirection.current
    val localeTags = LocalConfiguration.current.locales.toLanguageTags()
    val textStyle = MaterialTheme.typography.labelSmall.copy(fontWeight = FontWeight.Bold)
    // TextMeasurer identity also changes with its current font-family resolver.
    return remember(
        textMeasurer,
        textStyle,
        density.density,
        density.fontScale,
        layoutDirection,
        localeTags,
    ) {
        val widestTextPx = GamingCompactStatusLabels.maxOf { label ->
            textMeasurer.measure(
                text = label.uppercase(),
                style = textStyle,
                maxLines = 1,
                softWrap = false,
            ).size.width
        }
        // OperationalStatusBadge: 8dp padding on each side, 9dp icon and 6dp gap.
        with(density) { widestTextPx.toDp() } + 31.dp + 1.dp
    }
}

internal fun gamingInlineDialSize(screenHeightDp: Int, expansionHeight: Dp? = null): Dp {
    val preferred = if (screenHeightDp < 600) 232.dp else 260.dp
    val available = expansionHeight?.minus(72.dp)?.coerceAtLeast(196.dp) ?: preferred
    return minOf(preferred, available)
}

internal data class GamingSelectedWorkspaceGeometry(
    val fourZone: Boolean,
    val artworkWidth: Dp,
    val identityWidth: Dp,
    val dialSlotWidth: Dp,
    val detailMinimumWidth: Dp,
) {
    val showArtwork: Boolean get() = fourZone
}

/**
 * Adds the approved focal-art zone only when the existing dial and a usable
 * detail column still fit. The dial is never reduced to make room for art.
 */
internal fun gamingSelectedWorkspaceGeometry(
    availableWidth: Dp,
    preferredDialSize: Dp,
    artworkAvailable: Boolean,
    wide: Boolean,
): GamingSelectedWorkspaceGeometry {
    val dialSlotWidth = maxOf(preferredDialSize, 196.dp)
    val detailMinimumWidth = 320.dp
    val identityWidth = 200.dp
    // The four stable zones use the approved 16dp gutters. Keep this budget
    // aligned with the actual Row spacing so the admission calculation cannot
    // claim pixels that layout consumes between zones.
    val gapBudget = Spacing.lg * 3
    val minimumArtworkWidth = 200.dp
    val maximumArtworkWidth = 225.dp
    val availableArtworkWidth = availableWidth - identityWidth - dialSlotWidth -
        detailMinimumWidth - gapBudget
    val fourZone = wide && artworkAvailable && availableArtworkWidth >= minimumArtworkWidth
    return GamingSelectedWorkspaceGeometry(
        fourZone = fourZone,
        artworkWidth = if (fourZone) {
            availableArtworkWidth.coerceAtMost(maximumArtworkWidth)
        } else {
            0.dp
        },
        identityWidth = if (fourZone) identityWidth else 0.dp,
        dialSlotWidth = dialSlotWidth,
        detailMinimumWidth = detailMinimumWidth,
    )
}

internal fun gamingMeasuredInlineDialSize(
    preferred: Dp,
    maxWidth: Dp,
    maxHeight: Dp,
): Dp = minOf(preferred, maxWidth, maxHeight)

internal fun gamingStationRowPlayerCount(
    session: GameSession,
    participants: List<GamingParticipantUi>,
): Int {
    val bookedPlayers = when (session.effectivePackageVariant ?: session.packageVariantSnapshot) {
        "single" -> 1
        "dual" -> 2 + session.extraControllers.coerceAtLeast(0)
        else -> 1
    }
    val presentPlayers = 1 + participants.count(GamingParticipantUi::active)
    return maxOf(bookedPlayers, presentPlayers)
}

/** Name-only identity for the visible selected workspace; phone and notes stay out of this summary. */
internal fun gamingSelectedSessionIdentityLabel(
    session: GameSession,
    participants: List<GamingParticipantUi>,
): String {
    val customerName = session.customerName?.trim()?.takeIf(String::isNotEmpty)
    val playerCount = gamingStationRowPlayerCount(session, participants)
    val players = "$playerCount ${if (playerCount == 1) "player" else "players"}"
    return listOfNotNull(customerName, players).joinToString(" · ")
}

@Composable
private fun GamingStationTableHeader(
    rowHeight: Dp,
    compactStatusColumnWidth: Dp,
    showOptional: Boolean,
) {
    val glass = gamingGlassStyle(WorkspaceGlassRole.PANEL)
    val headerStyle = MaterialTheme.typography.labelSmall
    Row(
        Modifier.fillMaxWidth().height(if (rowHeight > 72.dp) 40.dp else 30.dp)
            .clip(GamingTableShape)
            .gamingGlass(WorkspaceGlassRole.PANEL, GamingTableShape)
            .testTag("gaming-station-table-header")
            .padding(horizontal = Spacing.sm),
        horizontalArrangement = Arrangement.spacedBy(if (showOptional) Spacing.sm else Spacing.xs),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Spacer(Modifier.width(48.dp))
        Text(
            "Station / type",
            Modifier.weight(if (showOptional) 0.28f else 0.58f),
            color = glass.secondaryContent,
            style = headerStyle,
            fontWeight = FontWeight.Normal,
        )
        Text(
            "Status",
            if (showOptional) Modifier.weight(0.20f) else Modifier.width(compactStatusColumnWidth),
            color = glass.secondaryContent,
            style = headerStyle,
            fontWeight = FontWeight.Normal,
        )
        Text(
            "Duration",
            Modifier.weight(if (showOptional) 0.27f else 0.42f),
            color = glass.secondaryContent,
            style = headerStyle,
            fontWeight = FontWeight.Normal,
        )
        if (showOptional) {
            Text(
                "Rate / package",
                Modifier.weight(0.25f),
                color = glass.secondaryContent,
                style = headerStyle,
                fontWeight = FontWeight.Normal,
            )
            Text(
                "Players",
                Modifier.width(54.dp),
                color = glass.secondaryContent,
                style = headerStyle,
                fontWeight = FontWeight.Normal,
            )
        }
        Text(
            "Action",
            Modifier.width(84.dp),
            color = glass.secondaryContent,
            style = headerStyle,
            fontWeight = FontWeight.Normal,
        )
    }
}

@Composable
private fun GamingStationTableRow(
    station: Station,
    session: GameSession?,
    sessionAddons: List<GamingSessionAddonUi>,
    packages: List<GamingPackage>,
    wallClock: State<Long>,
    selected: Boolean,
    expanded: Boolean,
    focused: Boolean,
    combinedBillSnapshotMinor: Long?,
    playerCount: Int?,
    primaryLabel: String,
    primaryEnabled: Boolean,
    primaryIntent: ActionIntent,
    rowHeight: Dp,
    compactStatusColumnWidth: Dp,
    showPricing: Boolean,
    onSelect: () -> Unit,
    onToggleDetails: () -> Unit,
    onPrimaryAction: () -> Unit,
    modifier: Modifier = Modifier,
) {
    val shouldTick = session?.status == "active" ||
        (session?.status == "starting" && session.localState == GamingSessionState.START_PENDING)
    val frozenMillis = remember(session?.id, session?.status) { System.currentTimeMillis() }
    val hasActiveAddons = sessionAddons.any { !it.voided && !it.isRejectedLocalAdd() }
    val row = remember(
        station, session, packages, hasActiveAddons, combinedBillSnapshotMinor,
        wallClock, shouldTick, frozenMillis,
    ) {
        derivedStateOf(structuralEqualityPolicy()) {
            gamingStationRowProjection(
                station = station,
                session = session,
                packages = packages,
                hasActiveAddons = hasActiveAddons,
                combinedBillSnapshotMinor = combinedBillSnapshotMinor,
                nowMillis = if (shouldTick) wallClock.value else frozenMillis,
            )
        }
    }
    // Timers update within the label; the row and its controls only need to
    // recompose for a status change or a different price.
    val presentation by remember(row) {
        derivedStateOf(structuralEqualityPolicy()) { row.value.presentation }
    }
    val pricingValue by remember(row) {
        derivedStateOf(structuralEqualityPolicy()) { row.value.pricingValue }
    }
    val stationNameWeight = if (LocalWorkspaceReviewFinish.current) FontWeight.SemiBold else FontWeight.Medium
    val accent = statusColor(presentation.tone)
    val glassRole = gamingStationGlassRole(selected)
    val glass = gamingGlassStyle(glassRole)
    val actionFinish = gamingActionFinish(
        intent = primaryIntent,
        day = MaterialTheme.colorScheme.background.luminance() > 0.5f,
    )
    Row(
        modifier.fillMaxWidth().height(rowHeight)
            .clip(GamingTableShape)
            .gamingGlass(glassRole, GamingTableShape)
            .then(
                if (focused) Modifier.border(2.dp, glass.iconContent, GamingTableShape)
                else Modifier,
            )
            .clickable(role = Role.Button, onClick = onSelect)
            .testTag("gaming-station-${station.id}")
            .semantics {
                this.selected = selected
                contentDescription = "${station.name}. ${presentation.statusLabel}. " +
                    "${row.value.timerValue}. $pricingValue. Select station"
            }
            .padding(
                horizontal = Spacing.xs,
                vertical = if (rowHeight <= 52.dp) 0.dp else Spacing.xs,
            ),
        horizontalArrangement = Arrangement.spacedBy(if (showPricing) Spacing.sm else Spacing.xs),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Box(
            Modifier.size(48.dp).clip(Radius.shapeSm)
                .background(MaterialTheme.colorScheme.surfaceContainerLow)
                .padding(4.dp).alpha(0.68f),
            contentAlignment = Alignment.Center,
        ) {
            GamingStationArtwork(station.type, Modifier.fillMaxSize())
        }
        Column(Modifier.weight(if (showPricing) 0.28f else 0.58f)) {
            Text(
                station.name,
                color = glass.primaryContent,
                style = MaterialTheme.typography.labelLarge,
                fontWeight = stationNameWeight,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
            )
            Text(
                stationTypeLabel(station.type),
                color = glass.secondaryContent,
                style = MaterialTheme.typography.labelSmall,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
            )
        }
        Box(
            (if (showPricing) Modifier.weight(0.20f) else Modifier.width(compactStatusColumnWidth))
                .testTag("gaming-station-status-${station.id}"),
        ) {
            OperationalStatusBadge(
                label = presentation.statusLabel,
                tone = presentation.tone,
                icon = presentation.statusIcon,
            )
        }
        Box(
            Modifier.weight(if (showPricing) 0.27f else 0.42f)
                .testTag("gaming-station-timer-${station.id}"),
        ) {
            RemoteSensitiveContent {
                Text(
                    row.value.timerValue,
                    color = accent,
                    style = MaterialTheme.typography.labelMedium,
                    fontWeight = FontWeight.Medium,
                    maxLines = 2,
                    overflow = TextOverflow.Ellipsis,
                )
            }
        }
        if (showPricing) {
            Text(
                pricingValue,
                modifier = Modifier.weight(0.25f),
                color = if (pricingValue.contains("unavailable") || pricingValue.contains("not synced")) {
                    MaterialTheme.colorScheme.operationalWarning
                } else {
                    glass.secondaryContent
                },
                style = MaterialTheme.typography.labelSmall,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis,
            )
            Text(
                playerCount?.toString() ?: "—",
                modifier = Modifier.width(54.dp),
                color = glass.primaryContent,
                style = MaterialTheme.typography.labelMedium,
                maxLines = 1,
            )
        }
        ErpButton(
            text = primaryLabel,
            onClick = onPrimaryAction,
            intent = primaryIntent,
            enabled = primaryEnabled,
            contentPadding = PaddingValues(horizontal = Spacing.sm),
            containerColor = actionFinish?.container,
            contentColor = actionFinish?.content,
            modifier = Modifier.width(84.dp).heightIn(min = 48.dp)
                .testTag("gaming-station-action-${station.id}"),
        )
        IconButton(
            onClick = onToggleDetails,
            modifier = Modifier.size(48.dp).testTag("gaming-station-details-${station.id}"),
        ) {
            Icon(
                if (expanded) Icons.Filled.ExpandLess else Icons.Filled.ExpandMore,
                contentDescription = if (expanded) "Collapse ${station.name} details" else "Expand ${station.name} details",
                tint = if (expanded) glass.iconContent else glass.secondaryContent,
            )
        }
    }
}

internal fun gamingStationRowProjection(
    station: Station,
    session: GameSession?,
    packages: List<GamingPackage>,
    hasActiveAddons: Boolean,
    combinedBillSnapshotMinor: Long?,
    nowMillis: Long,
): GamingStationRowProjection {
    val availablePricing = if (session == null) {
        availableStationPricingDescription(station, packages)
    } else {
        null
    }
    val missingRequiredTariff = session == null &&
        isRequiredCanonicalGamingTariffMissing(station, packages)
    val basePresentation = stationPresentation(station, session, nowMillis, hasActiveAddons)
    val presentation = if (missingRequiredTariff) {
        basePresentation.copy(
            statusLabel = "Sync rates",
            tone = UiTone.Warning,
            statusIcon = Icons.Filled.Warning,
        )
    } else {
        basePresentation
    }
    val playedMillis = session?.let { sessionPlayElapsedMillis(it, nowMillis) }
    val timerValue = when (presentation.state) {
        StationVisualState.Starting -> playedMillis?.let { "Starting · ${formatElapsed(it)}" } ?: "Starting"
        StationVisualState.Active,
        StationVisualState.Overtime,
        StationVisualState.Stopping,
        StationVisualState.StopFailed,
        -> session?.let { current ->
            playedMillis?.let { gamingSessionTimingDetail(current, it) } ?: "Time unavailable"
        } ?: "Time unavailable"
        StationVisualState.Paused -> session?.let { current ->
            playedMillis?.let { "Paused · ${gamingSessionTimingDetail(current, it)}" }
                ?: "Paused · time unavailable"
        } ?: "Paused"
        StationVisualState.PaymentDue,
        StationVisualState.PosLinked,
        StationVisualState.SendPending,
        StationVisualState.SendRejected,
        StationVisualState.CancellationRequired,
        -> (combinedBillSnapshotMinor ?: session?.amountMinor)?.asRupees() ?: "Amount unavailable"
        StationVisualState.BillingMissing -> "Billing unavailable"
        StationVisualState.StartFailed -> "Start needs review"
        StationVisualState.Available -> "Ready"
        StationVisualState.Disabled -> "Unavailable"
        StationVisualState.Unavailable -> "Refresh required"
    }
    val pricingValue = when {
        session?.isPackageBilling() == true -> buildString {
            append(gamingPackageSelectionLabel(session) ?: "Fixed package")
            append(" · ")
            append(session.amountMinor?.let { "booked ${it.asRupees()}" } ?: "package unavailable")
        }
        session?.ratePerHourMinor != null -> "${session.ratePerHourMinor.asRupees()}/hour locked"
        session != null -> "Locked rate unavailable"
        else -> requireNotNull(availablePricing)
    }
    return GamingStationRowProjection(presentation, timerValue, pricingValue)
}

@Composable
private fun GamingStationSelectionGrid(
    state: GamingUiState,
    stations: List<Station>,
    selectedStationId: String?,
    focusStationId: String?,
    wallClock: State<Long>,
    columns: Int,
    dense: Boolean,
    compactHeight: Boolean,
    onSelectStation: (String) -> Unit,
    compactRowHeight: Dp = 60.dp,
    modifier: Modifier = Modifier,
) {
    Column(
        modifier.testTag("gaming-station-board"),
        verticalArrangement = Arrangement.spacedBy(
            if (compactHeight) 2.dp else Spacing.sm,
        ),
    ) {
        stations.chunked(columns).forEach { rowStations ->
            Row(
                Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(Spacing.sm),
            ) {
                rowStations.forEach { station ->
                    val session = state.activeFor(station.id)
                    GamingStationTile(
                        station = station, session = session,
                        sessionAddons = session?.let(state::addonsFor).orEmpty(),
                        packages = state.packages, wallClock = wallClock,
                        selected = station.id == selectedStationId,
                        focused = station.id == focusStationId,
                        combinedBillSnapshotMinor = session?.let(state::pendingBillSnapshotMinor),
                        onSelect = { onSelectStation(station.id) },
                        compact = true, dense = dense,
                        compactHeight = compactHeight,
                        compactRowHeight = compactRowHeight,
                        modifier = Modifier.weight(1f),
                    )
                }
                repeat(columns - rowStations.size) { Spacer(Modifier.weight(1f)) }
            }
        }
    }
}

@Composable
private fun GamingBoardHeadline(
    state: GamingUiState,
    onRefresh: () -> Unit,
    attentionAction: (@Composable () -> Unit)? = null,
    headlineHeight: Dp,
    stackSummary: Boolean,
) {
    val active = operationalActiveGamingSessionCount(state.sessions)
    val available = state.stations.count { it.isActive && state.activeFor(it.id) == null }
    val shift = gamingShiftSummary(
        state.activeShiftId,
        state.activeShiftServerConfirmed,
        state.online,
        state.activeShiftAllowsQueuedStart,
    )
    val refreshContent = gamingGlassStyle(WorkspaceGlassRole.CONTROL).primaryContent
    Box(
        Modifier.fillMaxWidth().height(headlineHeight)
            .testTag("gaming-photo-header"),
    ) {
        Row(
            Modifier.fillMaxSize().padding(horizontal = Spacing.xs),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            // Measure the trailing action first, then bind the readability field to the text
            // block. The 40dp tail and two-axis feather soften every edge without drawing a
            // full-width or full-height black banner across the scene.
            Box(Modifier.weight(1f).fillMaxHeight()) {
                val compactStack = stackSummary && headlineHeight <= 96.dp
                val titleStyle = when {
                    headlineHeight <= 52.dp -> MaterialTheme.typography.headlineSmall.copy(
                        fontSize = 20.sp,
                        lineHeight = 22.sp,
                    )
                    compactStack -> MaterialTheme.typography.headlineSmall.copy(
                        fontSize = 18.sp,
                        lineHeight = 22.sp,
                    )
                    else -> MaterialTheme.typography.headlineMedium
                }
                val subtitleStyle = when {
                    headlineHeight <= 52.dp || compactStack ->
                        MaterialTheme.typography.labelMedium.copy(fontSize = 11.sp, lineHeight = 13.sp)
                    else -> MaterialTheme.typography.labelMedium
                }
                val summaryStyle = when {
                    headlineHeight <= 52.dp || compactStack ->
                        MaterialTheme.typography.labelSmall.copy(fontSize = 10.sp, lineHeight = 12.sp)
                    else -> MaterialTheme.typography.labelSmall
                }
                val washVerticalPadding = if (headlineHeight <= 52.dp || compactStack) 2.dp else 4.dp
                Box(
                    Modifier.wrapContentHeight().align(Alignment.CenterStart)
                        .testTag("gaming-headline-readability-wash")
                        .gamingHeadlineReadabilityWash()
                        .gamingHeadlineWashMeasure(),
                ) {
                    Column(
                        Modifier.fillMaxWidth()
                            .padding(
                                start = 10.dp,
                                top = washVerticalPadding,
                                bottom = washVerticalPadding,
                            )
                            .testTag("gaming-headline-text-region"),
                        verticalArrangement = Arrangement.spacedBy(1.dp),
                    ) {
                        val headlineShadow = Shadow(
                            color = Color.Black.copy(alpha = 0.88f),
                            offset = Offset(0f, 1f),
                            blurRadius = 4f,
                        )
                        Text(
                            "Gaming Stations",
                            modifier = Modifier.fillMaxWidth().testTag("gaming-headline-title"),
                            color = Color.White,
                            style = titleStyle.copy(shadow = headlineShadow),
                            fontWeight = FontWeight.SemiBold,
                            maxLines = 1,
                            overflow = TextOverflow.Clip,
                        )
                        if (stackSummary) {
                            Text(
                                "Manage and monitor all stations",
                                modifier = Modifier.fillMaxWidth().testTag("gaming-headline-subtitle"),
                                color = Color.White.copy(alpha = 0.92f),
                                style = subtitleStyle.copy(shadow = headlineShadow),
                                maxLines = 1,
                                overflow = TextOverflow.Clip,
                            )
                            Text(
                                "$active active · $available available · ${state.readyForPos.size} payment due · ${shift.label}",
                                modifier = Modifier.fillMaxWidth().testTag("gaming-headline-summary"),
                                color = Color.White.copy(alpha = 0.94f),
                                style = summaryStyle.copy(shadow = headlineShadow),
                                maxLines = if (compactStack) 1 else 2,
                                overflow = if (compactStack) TextOverflow.Ellipsis else TextOverflow.Clip,
                            )
                        } else {
                            Row(
                                Modifier.fillMaxWidth(),
                                horizontalArrangement = Arrangement.spacedBy(Spacing.sm),
                                verticalAlignment = Alignment.CenterVertically,
                            ) {
                                Text(
                                    "Manage and monitor all stations",
                                    modifier = Modifier.testTag("gaming-headline-subtitle"),
                                    color = Color.White.copy(alpha = 0.92f),
                                    style = subtitleStyle.copy(shadow = headlineShadow),
                                    maxLines = 1,
                                    overflow = TextOverflow.Clip,
                                )
                                Text("·", color = Color.White.copy(alpha = 0.72f))
                                Text(
                                    "$active active · $available available · ${state.readyForPos.size} payment due · ${shift.label}",
                                    modifier = Modifier.weight(1f).testTag("gaming-headline-summary"),
                                    color = Color.White.copy(alpha = 0.94f),
                                    style = summaryStyle.copy(shadow = headlineShadow),
                                    maxLines = 1,
                                    overflow = TextOverflow.Ellipsis,
                                )
                            }
                        }
                    }
                }
            }
            Spacer(Modifier.width(Spacing.md))
            Box(
                Modifier.heightIn(min = 48.dp),
                contentAlignment = Alignment.Center,
            ) {
                if (attentionAction != null) {
                    attentionAction()
                } else {
                    TextButton(
                        onClick = onRefresh,
                        enabled = !state.refreshing,
                        modifier = Modifier.testTag("gaming-headline-refresh")
                            .clip(GamingTableShape)
                            .gamingGlass(WorkspaceGlassRole.CONTROL, GamingTableShape)
                            .heightIn(min = 48.dp),
                    ) {
                        Icon(Icons.Filled.Refresh, contentDescription = null, tint = refreshContent)
                        Text(
                            if (state.refreshing) "Refreshing" else "Refresh",
                            modifier = Modifier.testTag("gaming-headline-refresh-label"),
                            color = refreshContent,
                        )
                    }
                }
            }
        }
    }
}

/** Measure the same capped wash and independently rounded text tail without subcomposition. */
internal fun Modifier.gamingHeadlineWashMeasure(): Modifier = layout { measurable, constraints ->
    val washWidth = minOf(constraints.maxWidth.toDp(), 580.dp)
    val washWidthPx = constraints.constrainWidth(washWidth.roundToPx())
    val textWidthPx = (washWidth - 40.dp).coerceAtLeast(1.dp).roundToPx().coerceIn(0, washWidthPx)
    val text = measurable.measure(constraints.copy(minWidth = textWidthPx, maxWidth = textWidthPx))
    layout(washWidthPx, text.height) { text.placeRelative(0, 0) }
}

/** One cached GPU layer for the single headline; no bitmap, blur or per-frame allocation. */
private fun Modifier.gamingHeadlineReadabilityWash(): Modifier =
    graphicsLayer { compositingStrategy = CompositingStrategy.Offscreen }
        .drawWithCache {
            val leftFeatherStop = (10.dp.toPx() / size.width).coerceIn(0.01f, 0.12f)
            val horizontal = Brush.horizontalGradient(
                0f to Color.Transparent,
                leftFeatherStop to Color.Black.copy(alpha = 0.68f),
                0.32f to Color.Black.copy(alpha = 0.58f),
                0.62f to Color.Black.copy(alpha = 0.34f),
                0.82f to Color.Black.copy(alpha = 0.14f),
                1f to Color.Transparent,
            )
            val verticalMask = Brush.verticalGradient(
                0f to Color.Transparent,
                0.18f to Color.Black,
                0.82f to Color.Black,
                1f to Color.Transparent,
            )
            onDrawBehind {
                drawRect(horizontal)
                drawRect(verticalMask, blendMode = BlendMode.DstIn)
            }
        }

@Composable
private fun GamingCommandPanel(
    title: String,
    subtitle: String,
    icon: ImageVector,
    modifier: Modifier = Modifier,
    toneProvider: @Composable () -> UiTone = { UiTone.Neutral },
    contentPadding: PaddingValues = PaddingValues(Spacing.md),
    content: @Composable () -> Unit,
) {
    val accent = statusColor(toneProvider())
    Column(
        modifier = modifier.clip(WorkspacePanelShape)
            .gamingGlass(WorkspaceGlassRole.PANEL, WorkspacePanelShape),
    ) {
        Row(
            Modifier.fillMaxWidth()
                .background(MaterialTheme.colorScheme.surfaceContainerHigh.copy(alpha = 0.56f))
                .padding(horizontal = Spacing.lg, vertical = Spacing.md),
            horizontalArrangement = Arrangement.spacedBy(Spacing.md),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Box(
                Modifier.size(38.dp).clip(Radius.shapeMd).background(accent.copy(alpha = 0.12f)),
                contentAlignment = Alignment.Center,
            ) {
                Icon(icon, contentDescription = null, tint = accent, modifier = Modifier.size(20.dp))
            }
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                Text(
                    title.uppercase(),
                    color = MaterialTheme.colorScheme.onPrimaryContainer,
                    style = MaterialTheme.typography.titleMedium,
                )
                Text(
                    subtitle,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    style = MaterialTheme.typography.bodySmall,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
            }
        }
        HorizontalDivider(color = MaterialTheme.colorScheme.primary.copy(alpha = 0.38f))
        Box(
            Modifier.fillMaxWidth().weight(1f).padding(contentPadding),
        ) {
            content()
        }
    }
}

@Composable
private fun GamingCommandMetrics(state: GamingUiState) {
    val active = operationalActiveGamingSessionCount(state.sessions)
    val available = state.stations.count { it.isActive && state.activeFor(it.id) == null }
    val awaitingTotal = state.readyForPos.sumOf(state::pendingBillSnapshotMinor)
    Row(
        Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.spacedBy(Spacing.sm),
    ) {
        CompactStatCard(
            label = "Stations",
            value = state.stations.size.toString(),
            detail = "Configured",
            icon = Icons.Filled.SportsEsports,
            tone = UiTone.Brand,
            modifier = Modifier.weight(1f),
        )
        CompactStatCard(
            label = "Active",
            value = active.toString(),
            detail = "Running now",
            icon = Icons.Filled.PlayArrow,
            tone = UiTone.Success,
            modifier = Modifier.weight(1f),
        )
        CompactStatCard(
            label = "Available",
            value = available.toString(),
            detail = "Ready",
            icon = Icons.Filled.CheckCircle,
            // Availability is routine operational context, not a separate
            // blue brand state. Keep the palette restrained and reserve
            // semantic colour for active, warning and failure states.
            tone = UiTone.Neutral,
            modifier = Modifier.weight(1f),
        )
        CompactStatCard(
            label = "Payment due",
            value = state.readyForPos.size.toString(),
            detail = awaitingTotal.asRupees(),
            icon = Icons.Filled.Payments,
            tone = if (state.readyForPos.isEmpty()) UiTone.Neutral else UiTone.Warning,
            modifier = Modifier.weight(1f),
        )
        CompactStatCard(
            label = "Shift",
            value = gamingShiftSummary(state.activeShiftId, state.activeShiftServerConfirmed, state.online, state.activeShiftAllowsQueuedStart).label,
            detail = gamingShiftSummary(state.activeShiftId, state.activeShiftServerConfirmed, state.online, state.activeShiftAllowsQueuedStart).detail,
            icon = Icons.Filled.Schedule,
            tone = if (state.activeShiftId == null || !state.activeShiftServerConfirmed) UiTone.Warning else UiTone.Success,
            modifier = Modifier.weight(1f),
        )
    }
}

@Composable
internal fun GamingCommandAttentionBar(
    state: GamingUiState,
    access: GamingAccess,
    terminalBlocked: Boolean,
    focusRequested: Boolean,
    orphanedExtensionCount: Int,
    attentionCount: Int,
    onOpen: () -> Unit,
    @Suppress("UNUSED_PARAMETER") onRefresh: () -> Unit,
    compact: Boolean = false,
    modifier: Modifier = Modifier,
) {
    if (attentionCount == 0) return
    val danger = state.needsCancellation.isNotEmpty() ||
        state.rejectedSessionsForReview.isNotEmpty() ||
        state.orphanedPackageExtensionActions().any {
            it.state == GamingPackageExtensionState.REJECTED
        }
    val warning = terminalBlocked || state.refreshError != null ||
        state.readyForPos.isNotEmpty() ||
        (access.canVoidPosLinkedSessions && state.posLinkedReviewSessions.isNotEmpty()) ||
        focusRequested || !access.canManageSessions
    val tone = when {
        danger -> UiTone.Danger
        warning -> UiTone.Warning
        else -> UiTone.Neutral
    }
    val accent = statusColor(tone)
    val details = buildList {
        if (state.rejectedSessionsForReview.isNotEmpty()) {
            add("${state.rejectedSessionsForReview.size} rejected ${sessionWord(state.rejectedSessionsForReview.size)}")
        }
        if (state.needsCancellation.isNotEmpty()) add("${state.needsCancellation.size} need resolution")
        if (state.readyForPos.isNotEmpty()) add("${state.readyForPos.size} payment due")
        if (access.canVoidPosLinkedSessions && state.posLinkedReviewSessions.isNotEmpty()) {
            val count = state.posLinkedReviewSessions.size
            add("$count POS Void ${if (count == 1) "review" else "reviews"}")
        }
        if (orphanedExtensionCount > 0) add("$orphanedExtensionCount retained sync")
        if (state.refreshError != null) add("board may be stale")
        if (terminalBlocked) add("terminal setup")
        if (!access.canManageSessions) add("view only")
        if (focusRequested) add("session alert")
    }
    val statusTitle = if (danger || warning) "Action centre · $attentionCount to review"
        else "Gaming activity · $attentionCount update${if (attentionCount == 1) "" else "s"}"
    val statusDetail = details.joinToString(" · ").ifEmpty { "$attentionCount updates to review" }
    if (compact) {
        Row(
            modifier.height(48.dp).testTag("gaming-attention-bar")
                .semantics { contentDescription = "$statusTitle. $statusDetail"; liveRegion = LiveRegionMode.Polite },
            horizontalArrangement = Arrangement.spacedBy(Spacing.xs),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Icon(
                if (danger) Icons.Filled.Error else Icons.Filled.Warning,
                contentDescription = null, tint = accent, modifier = Modifier.size(18.dp),
            )
            Text(
                statusDetail,
                modifier = Modifier.weight(1f),
                color = MaterialTheme.colorScheme.onSurface,
                style = MaterialTheme.typography.labelSmall,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis,
            )
            ErpButton(
                "Review", onOpen,
                intent = if (danger) ActionIntent.Warning else ActionIntent.Secondary,
                contentPadding = PaddingValues(horizontal = Spacing.sm),
            )
        }
        return
    }
    Row(
        modifier.fillMaxWidth().heightIn(min = 56.dp)
            .clip(Radius.shapeLg)
            .background(MaterialTheme.colorScheme.surface)
            .border(
                1.dp,
                accent.copy(alpha = 0.58f),
                Radius.shapeLg,
            )
            .testTag("gaming-attention-bar")
            .semantics {
                liveRegion = LiveRegionMode.Polite
                contentDescription = "$statusTitle. $statusDetail"
            }
            .padding(horizontal = Spacing.lg, vertical = Spacing.sm),
        horizontalArrangement = Arrangement.spacedBy(Spacing.md),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Box(
            Modifier.size(38.dp).clip(Radius.shapeMd).background(accent.copy(alpha = 0.14f)),
            contentAlignment = Alignment.Center,
        ) {
            Icon(
                if (danger) Icons.Filled.Error else if (warning) Icons.Filled.Warning else Icons.Filled.CheckCircle,
                contentDescription = null,
                tint = accent,
                modifier = Modifier.size(21.dp),
            )
        }
        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Text(
                statusTitle,
                color = MaterialTheme.colorScheme.onSurface,
                style = MaterialTheme.typography.titleSmall,
                fontWeight = FontWeight.SemiBold,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
            )
            Text(
                statusDetail,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                style = MaterialTheme.typography.labelSmall,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
            )
        }
        ErpButton(
            text = "Review",
            onClick = onOpen,
            intent = if (danger) ActionIntent.Warning else ActionIntent.Secondary,
            leadingIcon = Icons.Filled.Visibility,
        )
    }
}

/**
 * Global writes are intentionally serialized to protect session and billing
 * ordering. Keep that temporary lock visible without inserting a row into the
 * station board: adding/removing a banner there was the source of a full-screen
 * jump that staff perceived as flicker.
 */
@Composable
internal fun GamingSavingOverlay(stationName: String) {
    Row(
        Modifier.widthIn(max = 560.dp)
            .clip(Radius.shapeLg)
            .background(MaterialTheme.colorScheme.surfaceContainerHigh)
            .border(1.dp, MaterialTheme.colorScheme.operationalInformation.copy(alpha = 0.62f), Radius.shapeLg)
            .semantics {
                liveRegion = LiveRegionMode.Polite
                contentDescription = "Saving $stationName. Other station actions are temporarily paused."
            }
            .padding(horizontal = Spacing.lg, vertical = Spacing.md),
        horizontalArrangement = Arrangement.spacedBy(Spacing.md),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        CircularProgressIndicator(
            color = MaterialTheme.colorScheme.operationalInformation,
            strokeWidth = 2.dp,
            modifier = Modifier.size(22.dp),
        )
        Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Text(
                "Saving $stationName",
                color = MaterialTheme.colorScheme.onSurface,
                style = MaterialTheme.typography.titleSmall,
                fontWeight = FontWeight.SemiBold,
            )
            Text(
                "Other station actions are paused until this change is safely stored.",
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                style = MaterialTheme.typography.labelSmall,
            )
        }
    }
}

@Composable
private fun GamingStationHero(
    station: Station,
    session: GameSession?,
    sessionAddons: List<GamingSessionAddonUi>,
    wallClock: State<Long>,
    stopActionEnabled: Boolean,
    stopBusy: Boolean,
    onStop: (GameSession) -> Unit,
    ringOnly: Boolean = false,
    modifier: Modifier = Modifier,
) {
    val compactWorkspace = LocalConfiguration.current.screenHeightDp < 700
    val ticking = session?.status in setOf("active", "starting")
    val frozenNow = remember(session?.id, session?.status) { System.currentTimeMillis() }
    val now = if (ticking) wallClock.value else frozenNow
    val presentation = stationPresentation(station, session, now)
    val elapsedSession = session?.takeIf { current ->
        presentation.state in setOf(
            StationVisualState.Starting,
            StationVisualState.Active,
            StationVisualState.Overtime,
            StationVisualState.StopFailed,
        ) || (current.status == "paused" && current.pausedAt != null) || current.endAt != null
    }
    val billedSession = session?.takeIf {
        presentation.state in setOf(
            StationVisualState.PaymentDue,
            StationVisualState.SendPending,
            StationVisualState.SendRejected,
            StationVisualState.CancellationRequired,
        )
    }
    val showsElapsed = elapsedSession != null
    val showsBill = billedSession != null
    val combinedBillMinor = billedSession?.amountMinor?.let {
        Math.addExact(it, gamingSessionAddonBillableTotalMinor(sessionAddons))
    }
    if (ringOnly && elapsedSession != null) {
        val playedMillis = elapsedMillis(elapsedSession, now)
        val bookedMillis = elapsedSession.timerMinutes
            ?.takeIf { it > 0 }
            ?.times(60_000L)
        Box(
            modifier.fillMaxWidth(),
            contentAlignment = Alignment.TopCenter,
        ) {
            GamingElapsedRing(
                clock = formatElapsed(playedMillis),
                clockLabel = if (gamingSessionHasStopped(elapsedSession)) "PLAYED" else "ELAPSED TIME",
                detail = gamingSessionTimingDetail(elapsedSession, playedMillis),
                progress = bookedMillis?.let { booked ->
                    (playedMillis.toFloat() / booked.toFloat()).coerceIn(0f, 1f)
                },
                tint = if (presentation.state in setOf(
                        StationVisualState.Overtime, StationVisualState.StopFailed,
                    )
                ) MaterialTheme.colorScheme.operationalDanger
                else MaterialTheme.colorScheme.onPrimaryContainer,
            )
        }
        return
    }
    Surface(
        modifier = modifier.fillMaxWidth().then(
            if (showsElapsed && compactWorkspace) {
                // This matches the compact draft editor's control-ring slot so
                // starting a session changes the data, not the instrument's position.
                Modifier.padding(top = 18.dp)
            } else {
                Modifier
            },
        ),
        color = MaterialTheme.colorScheme.surface,
        shape = Radius.shapeLg,
        border = BorderStroke(
            1.dp,
            if (showsBill) MaterialTheme.colorScheme.primary.copy(alpha = 0.72f) else MaterialTheme.colorScheme.outlineVariant,
        ),
    ) {
        Row(
            Modifier.fillMaxWidth().padding(Spacing.md),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(Spacing.md),
        ) {
            if (!showsElapsed) GamingStationArtwork(station.type, Modifier.size(92.dp))
            if (elapsedSession != null) {
                val playedMillis = elapsedMillis(elapsedSession, now)
                val bookedMillis = elapsedSession.timerMinutes
                    ?.takeIf { it > 0 }
                    ?.times(60_000L)
                Box(
                    Modifier.weight(0.62f)
                        .then(if (compactWorkspace) Modifier.offset(x = (-3).dp) else Modifier),
                    contentAlignment = Alignment.TopCenter,
                ) {
                GamingElapsedRing(
                    clock = formatElapsed(playedMillis),
                    clockLabel = if (gamingSessionHasStopped(elapsedSession)) "PLAYED" else "ELAPSED TIME",
                    detail = gamingSessionTimingDetail(elapsedSession, playedMillis),
                    progress = bookedMillis?.let { booked ->
                        (playedMillis.toFloat() / booked.toFloat()).coerceIn(0f, 1f)
                    },
                    tint = if (presentation.state in setOf(
                            StationVisualState.Overtime, StationVisualState.StopFailed,
                        )
                    ) MaterialTheme.colorScheme.operationalDanger else MaterialTheme.colorScheme.onPrimaryContainer,
                )
                }
            }
            if (!ringOnly) Column(
                Modifier.weight(if (showsElapsed) 0.38f else 1f),
                verticalArrangement = Arrangement.spacedBy(Spacing.sm),
            ) {
                Text(
                    station.name,
                    color = MaterialTheme.colorScheme.onSurface,
                    style = MaterialTheme.typography.titleLarge,
                    fontWeight = FontWeight.Bold,
                )
                OperationalStatusBadge(
                    label = presentation.statusLabel,
                    tone = presentation.tone,
                    icon = presentation.statusIcon,
                )
                when {
                    elapsedSession != null -> {
                        Text(
                            elapsedSession.startAt.businessClockTime()?.let { "Started $it" }
                                ?: "Session in progress",
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                            style = MaterialTheme.typography.labelMedium,
                        )
                        if (gamingHeroShowsStopAction(elapsedSession, presentation.state)) {
                            GamingStopSessionAction(
                                session = elapsedSession,
                                presentationState = presentation.state,
                                enabled = stopActionEnabled,
                                busy = stopBusy,
                                onStop = onStop,
                                modifier = Modifier.fillMaxWidth(),
                            )
                        }
                    }
                    billedSession != null -> {
                        RemoteSensitiveContent {
                            Text(
                                combinedBillMinor?.asRupees() ?: "Amount unavailable",
                                color = if (combinedBillMinor == null) MaterialTheme.colorScheme.operationalWarning else MaterialTheme.colorScheme.onPrimaryContainer,
                                style = MaterialTheme.typography.headlineLarge,
                                fontWeight = FontWeight.Bold,
                            )
                        }
                        Text(
                            if (presentation.state == StationVisualState.CancellationRequired) {
                                "Stopped · ${billedSession.billableMinutes ?: 0} min · reason required"
                            } else {
                                "Estimated combined bill · stopped ${billedSession.billableMinutes ?: 0} min"
                            },
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                            style = MaterialTheme.typography.labelMedium,
                        )
                        Text(
                            if (presentation.state == StationVisualState.PaymentDue) {
                                "Awaiting POS payment"
                            } else {
                                presentation.statusLabel
                            },
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                            style = MaterialTheme.typography.labelSmall,
                        )
                    }
                    else -> Text(
                        "Actions and billing for this station",
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                }
            }
        }
    }
}

/** Displays authoritative play progress only when the session has a valid booked duration. */
@Composable
private fun GamingElapsedRing(
    clock: String,
    clockLabel: String,
    detail: String? = null,
    progress: Float?,
    tint: Color,
) {
    val ringBorder = MaterialTheme.colorScheme.outlineVariant
    val ringSize = gamingControlRingSize(LocalConfiguration.current.screenHeightDp)
    Box(
        Modifier.size(ringSize).testTag("gaming-control-ring").semantics {
            contentDescription = listOfNotNull(clockLabel, clock, detail).joinToString(". ")
        },
        contentAlignment = Alignment.Center,
    ) {
        Canvas(Modifier.fillMaxSize()) {
            val center = Offset(size.width / 2f, size.height / 2f)
            val radius = size.minDimension / 2f - 14.dp.toPx()
            drawCircle(ringBorder, radius, center, style = Stroke(2.dp.toPx()))
            if (progress != null) {
                drawArc(
                    color = tint,
                    startAngle = 135f,
                    sweepAngle = 360f * progress,
                    useCenter = false,
                    topLeft = Offset(center.x - radius, center.y - radius),
                    size = Size(radius * 2f, radius * 2f),
                    style = Stroke(3.dp.toPx(), cap = StrokeCap.Round),
                )
            }
            drawCircle(tint.copy(alpha = 0.28f), radius - 11.dp.toPx(), center,
                style = Stroke(1.dp.toPx()))
            repeat(48) { tick ->
                val angle = Math.toRadians(tick * 7.5)
                val outer = radius + 8.dp.toPx()
                val inner = outer - if (tick % 4 == 0) 7.dp.toPx() else 4.dp.toPx()
                val dx = cos(angle).toFloat()
                val dy = sin(angle).toFloat()
                drawLine(
                    tint.copy(alpha = if (tick % 4 == 0) 0.56f else 0.22f),
                    Offset(center.x + inner * dx, center.y + inner * dy),
                    Offset(center.x + outer * dx, center.y + outer * dy),
                    strokeWidth = 1.dp.toPx(),
                )
            }
        }
        GamingRingCenterReadout(
            label = clockLabel,
            primary = clock,
            detail = detail,
            radiusFraction = 0.5f,
            radiusInset = 28.dp,
            primaryStyle = MaterialTheme.typography.headlineSmall.copy(fontWeight = FontWeight.Bold),
            labelStyle = MaterialTheme.typography.labelSmall,
            detailStyle = MaterialTheme.typography.labelSmall,
            labelFirst = false,
        )
    }
}

private fun gamingControlRingSize(screenHeightDp: Int) =
    if (screenHeightDp < 700) 232.dp else 320.dp

private fun gamingHeroShowsStopAction(
    session: GameSession?,
    presentationState: StationVisualState?,
): Boolean = session != null &&
    presentationState in setOf(
        StationVisualState.Active,
        StationVisualState.Overtime,
        StationVisualState.Paused,
        StationVisualState.StopFailed,
    ) && (presentationState != StationVisualState.Paused || session.pausedAt != null)

internal data class GamingStationArtworkSpec(
    val sourceWidthPx: Int,
    val sourceHeightPx: Int,
) {
    val aspectRatio: Float get() = sourceWidthPx.toFloat() / sourceHeightPx.toFloat()
}

internal fun gamingStationArtworkSpec(type: String): GamingStationArtworkSpec? =
    when (stationFilterId(type)) {
        "ps5" -> GamingStationArtworkSpec(900, 717)
        "racing" -> GamingStationArtworkSpec(900, 749)
        "vr" -> GamingStationArtworkSpec(900, 600)
        "shisha" -> GamingStationArtworkSpec(900, 1_075)
        "streaming" -> GamingStationArtworkSpec(900, 750)
        else -> null
    }

internal fun gamingFittedStationArtworkSize(
    type: String,
    maxWidth: Dp,
    maxHeight: Dp,
): DpSize? {
    val spec = gamingStationArtworkSpec(type) ?: return null
    if (maxWidth <= 0.dp || maxHeight <= 0.dp) return null
    val widthFromHeight = maxHeight * spec.aspectRatio
    val width = minOf(maxWidth, widthFromHeight)
    return DpSize(width, width / spec.aspectRatio)
}

private fun compactStationTitle(name: String): String = when {
    name.startsWith("PS5 Station ") -> "PS5 " + name.removePrefix("PS5 Station ")
    name.startsWith("Racing Simulator ") -> "Racing " + name.removePrefix("Racing Simulator ")
    name.startsWith("Streaming Booth ") -> "Stream " + name.removePrefix("Streaming Booth ")
    name.startsWith("Shisha Table ") -> "Shisha " + name.removePrefix("Shisha Table ")
    else -> name
}

@Composable
internal fun GamingStationTile(
    station: Station,
    session: GameSession?,
    sessionAddons: List<GamingSessionAddonUi>,
    packages: List<GamingPackage>,
    wallClock: State<Long>,
    selected: Boolean,
    focused: Boolean,
    startsSessionOnTap: Boolean = false,
    combinedBillSnapshotMinor: Long?,
    onSelect: () -> Unit,
    compact: Boolean = false,
    dense: Boolean = false,
    compactHeight: Boolean = false,
    compactRowHeight: Dp = 60.dp,
    modifier: Modifier = Modifier,
    arranging: Boolean = false,
    sharedPs5Artwork: ImageBitmap? = null,
) {
    val shouldTick = session?.status == "active" ||
        (session?.status == "starting" && session.localState == GamingSessionState.START_PENDING)
    val frozenMillis = remember(session?.id, session?.status) { System.currentTimeMillis() }
    val nowMillis = if (shouldTick) wallClock.value else frozenMillis
    val hasActiveAddons = sessionAddons.any { !it.voided && !it.isRejectedLocalAdd() }
    val presentation = stationPresentation(station, session, nowMillis, hasActiveAddons)
    val accent = statusColor(presentation.tone)
    val borderColor = when {
        focused -> MaterialTheme.colorScheme.onPrimaryContainer
        selected -> MaterialTheme.colorScheme.primary
        presentation.state in setOf(StationVisualState.Active, StationVisualState.Overtime) ->
            MaterialTheme.colorScheme.primary.copy(alpha = 0.48f)
        else -> MaterialTheme.colorScheme.outlineVariant
    }
    val primaryValue = when (presentation.state) {
        StationVisualState.Starting,
        StationVisualState.Active,
        StationVisualState.Overtime,
        StationVisualState.Stopping,
        StationVisualState.StopFailed,
        -> formatElapsed(session?.let { elapsedMillis(it, nowMillis) } ?: 0L)
        StationVisualState.Paused -> "Paused"
        StationVisualState.PaymentDue,
        StationVisualState.PosLinked,
        StationVisualState.SendPending,
        StationVisualState.SendRejected,
        StationVisualState.CancellationRequired,
        -> (combinedBillSnapshotMinor ?: session?.amountMinor ?: 0L).asRupees()
        StationVisualState.BillingMissing -> "Review bill"
        StationVisualState.StartFailed -> "Review start"
        StationVisualState.Available -> "Ready"
        StationVisualState.Disabled -> "Unavailable"
        StationVisualState.Unavailable -> "Check station"
    }
    val supportingValue = when (presentation.state) {
        StationVisualState.Starting,
        StationVisualState.Active,
        StationVisualState.Overtime,
        StationVisualState.Paused,
        StationVisualState.Stopping,
        StationVisualState.StopFailed,
        -> session?.let { running ->
            estimatedCurrentAmountMinor(running, nowMillis)?.let {
                val combined = Math.addExact(
                    it,
                    gamingSessionAddonBillableTotalMinor(sessionAddons),
                )
                if (running.isPackageBilling()) {
                    val label = if (hasActiveAddons) "Booked + drinks" else "Booked session"
                    "$label ${combined.asRupees()}"
                } else {
                    "Estimated ${combined.asRupees()}"
                }
            }
        } ?: "Session in progress"
        StationVisualState.PaymentDue,
        StationVisualState.PosLinked,
        StationVisualState.SendPending,
        StationVisualState.SendRejected,
        -> "Send to POS"
        StationVisualState.CancellationRequired -> "Reason required"
        StationVisualState.Available -> availableStationPricingDescription(station, packages)
        StationVisualState.Disabled -> "Disabled"
        StationVisualState.BillingMissing -> "Amount unavailable"
        StationVisualState.StartFailed -> "Evidence retained"
        StationVisualState.Unavailable -> "Refresh required"
    }
    val missingTariff = session == null && supportingValue == "Fixed-price tariff not synced"
    val tileStatusLabel = when {
        missingTariff -> if (dense) "Sync" else if (compact) "Sync rates" else "Rates unavailable"
        dense -> when (presentation.state) {
            StationVisualState.Available -> "Ready"
            StationVisualState.PaymentDue -> "Due"
            StationVisualState.PosLinked -> "POS review"
            StationVisualState.Overtime -> "Overtime"
            StationVisualState.StartFailed, StationVisualState.StopFailed,
            StationVisualState.SendRejected, StationVisualState.BillingMissing -> "Review"
            StationVisualState.CancellationRequired -> "Resolve"
            StationVisualState.SendPending -> "Sending"
            StationVisualState.Unavailable -> "Check"
            else -> presentation.statusLabel
        }
        else -> presentation.statusLabel
    }
    val tileStatusColor = if (missingTariff) MaterialTheme.colorScheme.operationalWarning else accent


    val highlighted = selected || focused
    val tileModifier = modifier.fillMaxWidth().heightIn(min = when {
            compactHeight -> compactRowHeight.coerceIn(60.dp, 100.dp)
            dense -> 98.dp
            compact -> 154.dp
            else -> 178.dp
        })
            .clip(Radius.shapeLg)
            .background(
                if (highlighted) MaterialTheme.colorScheme.surfaceContainerHigh
                else MaterialTheme.colorScheme.surface,
            )
            .border(if (highlighted) 2.dp else 1.dp, borderColor, Radius.shapeLg)
            .clickable(
                role = Role.Button,
                onClickLabel = if (arranging) "Bring station forward" else null,
                onClick = onSelect,
            )
            .testTag("gaming-station-" + station.id)
            .semantics {
                this.selected = selected
                contentDescription = if (arranging) {
                    "${station.name}. ${presentation.statusLabel}"
                } else if (startsSessionOnTap) {
                    station.name + ". Available. Start session. " + supportingValue
                } else if (session == null) {
                    "${station.name}. ${if (missingTariff) "Rates unavailable" else presentation.statusLabel}. " +
                        "$primaryValue. $supportingValue. Select station"
                } else {
                    station.name + ". " + presentation.statusLabel + ". Select station controls"
                }
            }
            .padding(
                horizontal = Spacing.sm,
                vertical = if (dense || compactHeight) Spacing.xs else Spacing.sm,
            )
    if (LocalGamingLockedFloor.current && session == null && compact && dense && compactHeight &&
        !arranging && !startsSessionOnTap && compactRowHeight >= 80.dp
    ) {
        GamingIdleFloorTile(
            type = station.type,
            title = compactStationTitle(station.name),
            status = tileStatusLabel,
            statusColor = tileStatusColor,
            sharedPs5Artwork = sharedPs5Artwork,
            modifier = tileModifier.fillMaxSize(),
        )
    } else if (compactHeight) {
        Row(
            tileModifier.fillMaxSize(),
            horizontalArrangement = Arrangement.spacedBy(Spacing.sm),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            GamingStationArtwork(
                station.type,
                Modifier.size(if (compactRowHeight >= 80.dp) 44.dp else 36.dp)
                    .clip(Radius.shapeSm)
                    .background(MaterialTheme.colorScheme.surfaceContainerLow)
                    .padding(4.dp).fillMaxSize(),
                sharedPs5Artwork,
            )
            Column(
                Modifier.weight(1f),
                verticalArrangement = Arrangement.spacedBy(2.dp),
            ) {
                Text(
                    compactStationTitle(station.name),
                    color = MaterialTheme.colorScheme.onSurface,
                    style = MaterialTheme.typography.titleSmall,
                    fontWeight = FontWeight.SemiBold,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
                Row(
                    Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(Spacing.xs),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Canvas(Modifier.size(8.dp)) { drawCircle(tileStatusColor) }
                    Text(
                        tileStatusLabel,
                        color = tileStatusColor,
                        style = MaterialTheme.typography.labelSmall,
                        fontWeight = FontWeight.SemiBold,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                    )
                }
                if (session != null) RemoteSensitiveContent {
                    Text(primaryValue, color = accent, style = MaterialTheme.typography.labelMedium,
                        fontWeight = FontWeight.SemiBold, maxLines = 1, overflow = TextOverflow.Ellipsis)
                    if (compactRowHeight >= 88.dp) Text(supportingValue,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        style = MaterialTheme.typography.labelSmall, maxLines = 1, overflow = TextOverflow.Ellipsis)
                }
            }
        }
    } else {
        Column(
            tileModifier,
            verticalArrangement = Arrangement.spacedBy(if (dense) 2.dp else 4.dp),
        ) {
            Box(
                Modifier.fillMaxWidth().height(
                    if (dense) 32.dp else if (compact) 76.dp else 96.dp,
                )
                    .clip(Radius.shapeSm)
                    .background(MaterialTheme.colorScheme.surfaceContainerLow)
                    .padding(if (dense) 2.dp else Spacing.xs),
                contentAlignment = Alignment.Center,
            ) {
                GamingStationArtwork(station.type, Modifier.fillMaxSize(), sharedPs5Artwork)
            }
            Text(
                if (dense) compactStationTitle(station.name) else station.name,
                color = MaterialTheme.colorScheme.onSurface,
                style = MaterialTheme.typography.titleSmall,
                fontWeight = FontWeight.SemiBold,
                maxLines = if (compact) 2 else 1,
                overflow = TextOverflow.Ellipsis,
            )
            Row(
                Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(Spacing.xs),
            ) {
                if (compact) {
                    Canvas(Modifier.size(8.dp)) { drawCircle(tileStatusColor) }
                    Text(
                        tileStatusLabel,
                        color = tileStatusColor,
                        style = MaterialTheme.typography.labelSmall,
                        fontWeight = FontWeight.SemiBold,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                    )
                    Spacer(Modifier.weight(1f))
                    if (!missingTariff && !dense) Icon(
                        Icons.Filled.ChevronRight,
                        contentDescription = null,
                        tint = if (selected || focused) MaterialTheme.colorScheme.onPrimaryContainer else MaterialTheme.colorScheme.onSurfaceVariant,
                        modifier = Modifier.size(18.dp),
                    )
                } else {
                    OperationalStatusBadge(
                        label = presentation.statusLabel,
                        tone = presentation.tone,
                        icon = presentation.statusIcon,
                    )
                    Spacer(Modifier.weight(1f))
                    Icon(
                        Icons.Filled.ChevronRight,
                        contentDescription = null,
                        tint = if (selected || focused) MaterialTheme.colorScheme.onPrimaryContainer else MaterialTheme.colorScheme.onSurfaceVariant,
                        modifier = Modifier.size(22.dp),
                    )
                }
            }
            if (session != null) {
                RemoteSensitiveContent {
                    Text(
                        primaryValue,
                        color = accent,
                        style = MaterialTheme.typography.titleMedium,
                        fontWeight = FontWeight.Bold,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                    )
                }
            } else if (!compact) {
                Text(
                    supportingValue,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    style = MaterialTheme.typography.labelSmall,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
            }
        }
    }

}

/** The locked floor's idle card uses the same primitive alignment and spacing as its Row/Column form. */
@Composable
private fun GamingIdleFloorTile(
    type: String,
    title: String,
    status: String,
    statusColor: Color,
    sharedPs5Artwork: ImageBitmap?,
    modifier: Modifier,
) {
    val titleStyle = MaterialTheme.typography.titleSmall.copy(
        color = MaterialTheme.colorScheme.onSurface,
        fontWeight = FontWeight.SemiBold,
    )
    val statusStyle = MaterialTheme.typography.labelSmall.copy(
        color = statusColor,
        fontWeight = FontWeight.SemiBold,
    )
    val artSpacing = Arrangement.spacedBy(Spacing.sm)
    val textSpacing = Arrangement.spacedBy(2.dp)
    val statusSpacing = Arrangement.spacedBy(Spacing.xs)
    Layout(
        modifier = modifier,
        content = {
            GamingStationArtwork(
                type,
                Modifier.size(44.dp)
                    .background(MaterialTheme.colorScheme.surfaceContainerLow, Radius.shapeSm)
                    .padding(4.dp).fillMaxSize(),
                sharedPs5Artwork,
            )
            BasicText(title, style = titleStyle, maxLines = 1, overflow = TextOverflow.Ellipsis)
            Canvas(Modifier.size(8.dp)) { drawCircle(statusColor) }
            BasicText(status, style = statusStyle, maxLines = 1, overflow = TextOverflow.Ellipsis)
        },
    ) { measurables, constraints ->
        val width = constraints.maxWidth
        val height = constraints.maxHeight
        val loose = constraints.copy(minWidth = 0, minHeight = 0)
        val art = measurables[0].measure(loose)
        val columnWidth = (width - art.width - Spacing.sm.roundToPx()).coerceAtLeast(0)
        val titleText = measurables[1].measure(loose.copy(maxWidth = columnWidth))
        val statusHeightBudget = (height - titleText.height - 2.dp.roundToPx()).coerceAtLeast(0)
        val dot = measurables[2].measure(
            Constraints(maxWidth = columnWidth, maxHeight = statusHeightBudget),
        )
        val statusText = measurables[3].measure(
            Constraints(
                maxWidth = (columnWidth - dot.width - Spacing.xs.roundToPx()).coerceAtLeast(0),
                maxHeight = statusHeightBudget,
            ),
        )
        val statusHeight = maxOf(dot.height, statusText.height)
        val columnHeight = (titleText.height + 2.dp.roundToPx() + statusHeight).coerceAtMost(height)
        val rowPositions = IntArray(2)
        with(artSpacing) { arrange(width, intArrayOf(art.width, columnWidth), layoutDirection, rowPositions) }
        val textPositions = IntArray(2)
        with(textSpacing) { arrange(columnHeight, intArrayOf(titleText.height, statusHeight), textPositions) }
        val statusPositions = IntArray(2)
        with(statusSpacing) { arrange(columnWidth, intArrayOf(dot.width, statusText.width), layoutDirection, statusPositions) }
        val columnTop = Alignment.CenterVertically.align(columnHeight, height)
        layout(width, height) {
            art.place(rowPositions[0], Alignment.CenterVertically.align(art.height, height))
            titleText.place(
                rowPositions[1] + Alignment.Start.align(titleText.width, columnWidth, layoutDirection),
                columnTop + textPositions[0],
            )
            dot.place(
                rowPositions[1] + statusPositions[0],
                columnTop + textPositions[1] + Alignment.CenterVertically.align(dot.height, statusHeight),
            )
            statusText.place(
                rowPositions[1] + statusPositions[1],
                columnTop + textPositions[1] + Alignment.CenterVertically.align(statusText.height, statusHeight),
            )
        }
    }
}

@Composable
private fun LinkedPosReviewSummaryBanner(
    count: Int,
    onOpen: () -> Unit,
) {
    OperationalBanner(
        title = "$count linked POS ${if (count == 1) "session needs" else "sessions need"} Owner review",
        detail = "Historical linked bills stay separate from station availability and gameplay controls.",
        tone = UiTone.Warning,
        icon = Icons.Filled.Payments,
    ) {
        ErpButton(
            text = "Review linked bills",
            onClick = onOpen,
            modifier = Modifier.testTag("gaming-owner-pos-review-queue"),
            intent = ActionIntent.Warning,
        )
    }
}

@Composable
internal fun GamingCommandAttentionDialog(
    state: GamingUiState,
    access: GamingAccess,
    activeTerminalPurpose: String?,
    startTerminalBlockMessage: String?,
    focusSessionId: String?,
    focusStationId: String?,
    orphanedExtensionActions: List<PackageExtensionActionUi>,
    onDismiss: () -> Unit,
    onDismissFocus: () -> Unit,
    onRefresh: () -> Unit,
    onReviewOrphan: (PackageExtensionActionUi) -> Unit,
    onReviewRejectedSession: (GameSession) -> Unit,
    onReviewCancellations: () -> Unit,
    onReviewPosLinked: (GameSession) -> Unit,
    onReviewPayments: () -> Unit,
) {
    AlertDialog(
        onDismissRequest = onDismiss,
        containerColor = MaterialTheme.colorScheme.surfaceContainerHigh,
        shape = Radius.shapeLg,
        modifier = Modifier.widthIn(max = 760.dp).fillMaxWidth(0.92f),
        properties = DialogProperties(usePlatformDefaultWidth = false),
        title = { Text("Gaming action centre") },
        text = {
            Column(
                Modifier.fillMaxWidth().heightIn(max = 520.dp)
                    .verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(Spacing.md),
            ) {
                if (!access.canManageSessions) {
                    ViewOnlyNotice(
                        if (access.writeBlockedByMissingShiftRead) {
                            GAMING_SHIFT_ACCESS_REQUIRED_MESSAGE
                        } else {
                            VIEW_ONLY_MESSAGE
                        },
                    )
                }
                startTerminalBlockMessage?.let { message ->
                    OperationalBanner(
                        title = if (activeTerminalPurpose == TerminalPurpose.CAFE_POS) {
                            "Gaming starts are disabled on a POS-only till"
                        } else {
                            "Terminal purpose needs verification"
                        },
                        detail = message,
                        tone = UiTone.Warning,
                        icon = Icons.Filled.Warning,
                    )
                }
                if (focusSessionId != null && focusStationId != null) {
                    GamingNotificationFocusBanner(
                        sessionStillActive = state.sessions.any {
                            it.id == focusSessionId && it.stationId == focusStationId &&
                                it.status in setOf("starting", "active", "paused", "stopping")
                        },
                        stationName = state.stations.firstOrNull { it.id == focusStationId }?.name,
                        onDismiss = onDismissFocus,
                    )
                }
                state.refreshError?.let { message ->
                    OperationalBanner(
                        title = "Gaming board may be out of date",
                        detail = message,
                        tone = UiTone.Warning,
                        icon = Icons.Filled.CloudOff,
                    ) {
                        ErpButton(
                            text = if (state.refreshing) "Refreshing…" else "Retry",
                            onClick = onRefresh,
                            intent = ActionIntent.Secondary,
                            enabled = !state.refreshing,
                            busy = state.refreshing,
                            leadingIcon = Icons.Filled.Refresh,
                        )
                    }
                }
                orphanedExtensionActions.forEach { action ->
                    OrphanPackageExtensionBanner(
                        action = action,
                        activeShiftId = state.activeShiftId,
                        canWrite = access.canManageSessions,
                        busy = state.busyStationId != null,
                        onReview = { onReviewOrphan(action) },
                    )
                }
                state.rejectedSessionsForReview.forEach { session ->
                    val stationName = state.stations.firstOrNull { it.id == session.stationId }?.name
                        ?: "Unknown station"
                    OperationalBanner(
                        title = if (session.localState == GamingSessionState.START_REJECTED) {
                            "Start rejected on $stationName"
                        } else {
                            "Stop rejected on $stationName"
                        },
                        detail = session.lastError?.takeIf(String::isNotBlank)
                            ?: "The saved session action needs review on its station.",
                        tone = UiTone.Danger,
                        icon = Icons.Filled.Error,
                    ) {
                        ErpButton(
                            text = "Review station",
                            onClick = { onReviewRejectedSession(session) },
                            intent = ActionIntent.Warning,
                            leadingIcon = Icons.Filled.Visibility,
                        )
                    }
                }
                if (access.canVoidPosLinkedSessions) {
                    val reviews = state.posLinkedReviewSessions
                    reviews.forEachIndexed { index, session ->
                        val stationName = state.stations.firstOrNull { it.id == session.stationId }?.name
                            ?: "Unknown station"
                        OperationalBanner(
                            title = "POS Void review ${index + 1} of ${reviews.size} · $stationName",
                            detail = "Review the held bill, served items and checkout claim before Void.",
                            tone = UiTone.Warning,
                            icon = Icons.Filled.Payments,
                        ) {
                            ErpButton(
                                text = "Review linked bill",
                                onClick = { onReviewPosLinked(session) },
                                modifier = Modifier.testTag("gaming-owner-pos-void-${session.id}"),
                                intent = ActionIntent.Warning,
                                enabled = state.busyStationId == null,
                            )
                        }
                    }
                }
                if (state.needsCancellation.isNotEmpty()) {
                    OperationalBanner(
                        title = "${state.needsCancellation.size} stopped ${sessionWord(state.needsCancellation.size)} need resolution",
                        detail = "Zero-value sessions cannot become POS bills. Review and cancel each with a reason.",
                        tone = UiTone.Danger,
                        icon = Icons.Filled.Error,
                    ) {
                        ErpButton(
                            text = "Review",
                            onClick = onReviewCancellations,
                            intent = ActionIntent.Destructive,
                            enabled = access.canManageSessions && state.busyStationId == null,
                        )
                    }
                }
                if (state.readyForPos.isNotEmpty()) {
                    val total = state.readyForPos.sumOf(state::pendingBillSnapshotMinor)
                    OperationalBanner(
                        title = "${state.readyForPos.size} ${sessionWord(state.readyForPos.size)} awaiting payment",
                        detail = "Estimated ${total.asRupees()} combined · POS confirms each final total",
                        tone = UiTone.Warning,
                        icon = Icons.Filled.Payments,
                    ) {
                        ErpButton(
                            text = "Review & send",
                            onClick = onReviewPayments,
                            intent = ActionIntent.Primary,
                            enabled = access.canManageSessions && state.busyStationId == null &&
                                state.readyForPos.any { session ->
                                    session.authority(state.activeShiftId) == GamingSessionAuthority.CURRENT_SHIFT ||
                                        (access.canReconcileLegacySessions && state.activeShiftId != null)
                                },
                        )
                    }
                }
            }
        },
        confirmButton = {
            ErpButton(
                text = "Done",
                onClick = onDismiss,
                intent = ActionIntent.Secondary,
            )
        },
    )
}

@Composable
private fun GamingFilterRow(
    filters: List<StationFilter>,
    stations: List<Station>,
    selected: String,
    onSelect: (String) -> Unit,
    modifier: Modifier = Modifier,
) {
    val counts = remember(stations) { stations.groupingBy { stationFilterId(it.type) }.eachCount() }
    Row(
        modifier = modifier.fillMaxWidth().horizontalScroll(rememberScrollState())
            .testTag("gaming-filter-chips"),
        horizontalArrangement = Arrangement.spacedBy(Spacing.sm),
    ) {
        filters.forEach { filter ->
            androidx.compose.runtime.key(filter.id) {
                val count = if (filter.id == "all") stations.size else counts[filter.id] ?: 0
                val role = if (selected == filter.id) WorkspaceGlassRole.SELECTED
                else WorkspaceGlassRole.CONTROL
                val glass = gamingGlassStyle(role)
                Box(
                    modifier = Modifier.height(48.dp)
                        .selectable(
                            selected = selected == filter.id,
                            role = Role.Tab,
                            onClick = { onSelect(filter.id) },
                        )
                        .testTag("gaming-filter-${filter.id}"),
                    contentAlignment = Alignment.Center,
                ) {
                    Row(
                        modifier = Modifier.height(40.dp).clip(Radius.shapeSm)
                            .gamingGlass(role, Radius.shapeSm)
                            .testTag("gaming-filter-face-${filter.id}")
                            .padding(horizontal = Spacing.md),
                        horizontalArrangement = Arrangement.spacedBy(Spacing.xs),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Text(
                            filter.label,
                            color = if (selected == filter.id) glass.primaryContent else glass.secondaryContent,
                            style = MaterialTheme.typography.labelMedium,
                        )
                        Text(
                            count.toString(),
                            color = if (selected == filter.id) glass.primaryContent else glass.secondaryContent,
                            style = MaterialTheme.typography.labelSmall,
                        )
                    }
                }
            }
        }
    }
}

@Composable
private fun GamingCompactBoardHeader(
    state: GamingUiState,
    filters: List<StationFilter>,
    selected: String,
    onSelect: (String) -> Unit,
    onRefresh: () -> Unit,
    attentionAction: (@Composable () -> Unit)? = null,
) {
    val active = operationalActiveGamingSessionCount(state.sessions)
    Row(
        Modifier.fillMaxWidth().height(48.dp).testTag("gaming-board-header"),
        horizontalArrangement = Arrangement.spacedBy(Spacing.md),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        if (attentionAction != null) attentionAction() else Row(
            horizontalArrangement = Arrangement.spacedBy(Spacing.xs),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Icon(
                Icons.Filled.SportsEsports,
                contentDescription = null,
                tint = MaterialTheme.colorScheme.onPrimaryContainer,
                modifier = Modifier.size(22.dp),
            )
            Text(
                "${state.stations.size} stations · $active active",
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                style = MaterialTheme.typography.labelMedium,
                fontWeight = FontWeight.SemiBold,
                maxLines = 1,
            )
        }
        GamingFilterRow(
            filters = filters,
            stations = state.stations,
            selected = selected,
            onSelect = onSelect,
            modifier = Modifier.weight(1f),
        )
        if (attentionAction == null) TextButton(
            onClick = onRefresh, enabled = !state.refreshing,
            modifier = Modifier.heightIn(min = 48.dp),
        ) {
            Icon(Icons.Filled.Refresh, contentDescription = null, modifier = Modifier.size(18.dp))
            Text(if (state.refreshing) "Refreshing…" else "Refresh")
        }
    }
}

internal fun canOfferUnlinkedVoid(
    ownsSession: Boolean,
    canVoidUnlinkedAcrossShifts: Boolean,
): Boolean = ownsSession || canVoidUnlinkedAcrossShifts

@Composable
internal fun GamingStationCard(
    station: Station,
    session: GameSession?,
    packageExtensionAction: PackageExtensionActionUi?,
    sessionAddons: List<GamingSessionAddonUi> = emptyList(),
    wallClock: State<Long>,
    actionInProgress: Boolean,
    busyHere: Boolean,
    focused: Boolean,
    canWrite: Boolean,
    canReconcileLegacy: Boolean,
    canVoidUnlinkedAcrossShifts: Boolean = false,
    canVoidPosLinked: Boolean = false,
    activeShiftId: String?,
    activeShiftServerConfirmed: Boolean,
    activeShiftAllowsQueuedStart: Boolean = false,
    startTerminalBlockMessage: String? = null,
    online: Boolean = true,
    cancellationBlockMessage: String? = null,
    packages: List<GamingPackage>,
    hasTransferTarget: Boolean,
    onStart: () -> Unit,
    onStop: (GameSession) -> Unit,
    onSend: (GameSession) -> Unit,
    onCancelUnbilled: (GameSession) -> Unit,
    onExtendTimer: (GameSession) -> Unit,
    onExtendPackage: (GameSession, List<GamingPackage>) -> Unit,
    onTransfer: (GameSession) -> Unit,
    onReconcile: (GameSession) -> Unit,
    onRepairBilling: (GameSession) -> Unit,
    onResolveLegacyStart: (GameSession) -> Unit,
    onDiscardPackageExtension: (PackageExtensionActionUi) -> Unit,
    onAddItems: (GameSession) -> Unit = {},
    onVoidAddon: (GameSession, GamingSessionAddonUi) -> Unit = { _, _ -> },
    onReviewRejectedAddon: (String) -> Unit = {},
    onManageParticipants: (GameSession) -> Unit = {},
    onPauseResume: (GameSession) -> Unit = {},
    showActiveSessionActions: Boolean = true,
    showActiveStopAction: Boolean = true,
    showStartingActions: Boolean = true,
    pinActiveSessionActions: Boolean = false,
    pinPrimaryStopAction: Boolean = false,
    showSelectedWorkspaceHierarchy: Boolean = false,
    showSelectedWorkspaceToolsFirst: Boolean = false,
    compactDetail: Boolean = false,
    transparentSurface: Boolean = false,
    modifier: Modifier = Modifier,
) {
    // Only operational play ticks. Paused clocks use the server's captured
    // pause instant, including after navigation or a process restart.
    val shouldTick = session?.status == "active" ||
        (session?.status == "starting" && session.localState == GamingSessionState.START_PENDING)
    // Re-capture when the authoritative status changes. Keying only by id made
    // an active -> paused transition jump back to the instant the card first
    // entered composition instead of freezing when the pause was observed.
    val frozenMillis = remember(session?.id, session?.status) { System.currentTimeMillis() }

    val hasActiveSessionAddons = sessionAddons.any {
        !it.voided && !it.isRejectedLocalAdd()
    }
    // The outer card owns actions/authority, not the per-second clock. Only a
    // real presentation change (including crossing the overtime boundary)
    // should recompose its header, extension choices and action buttons.
    val presentation by remember(
        station,
        session,
        wallClock,
        shouldTick,
        frozenMillis,
        hasActiveSessionAddons,
    ) {
        derivedStateOf(structuralEqualityPolicy()) {
            stationPresentation(
                station,
                session,
                if (shouldTick) wallClock.value else frozenMillis,
                hasActiveAddons = hasActiveSessionAddons,
            )
        }
    }
    // Available cards contain one short action and should not consume the same
    // height as active/payment cards with timers, billing and recovery copy.
    // Keep the operational states roomy while fitting more ready stations on
    // an 11-inch 16:10 tablet without shrinking touch targets.
    val minimumCardHeight = if (presentation.state == StationVisualState.Available) {
        224.dp
    } else {
        260.dp
    }
    val stationIcon = stationTypeIcon(station.type)
    // Once the exact stale-session protocol owns this row, ordinary session,
    // item, void, and POS actions must not race its protected owner review.
    // Refresh remains available at the board level and is the only retry path.
    val actionsEnabled = gamingSessionActionsEnabled(
        canWrite = canWrite,
        actionInProgress = actionInProgress,
        lastError = session?.lastError,
    )
    val authority = session?.authority(activeShiftId)
    val ownsSession = authority == GamingSessionAuthority.CURRENT_SHIFT
    val canVoidUnlinked = canOfferUnlinkedVoid(ownsSession, canVoidUnlinkedAcrossShifts)
    val canStopSession = session?.resolvedStopShiftId(
        activeShiftId = activeShiftId,
        activeShiftServerConfirmed = activeShiftServerConfirmed,
        online = online,
    ) != null
    val matchingExtensions = matchingPackageExtensions(session, station, packages)
    val alreadySettledAtPos = session?.orderId != null
    val packageBillingSnapshotMissing = session?.isPackageBilling() == true &&
        !session.hasLockedPackageExtensionSnapshot()
    val matchingPackageExtensionUnavailable = session?.isPackageBilling() == true &&
        !packageBillingSnapshotMissing && matchingExtensions.isEmpty()
    val unresolvedAddonActions = sessionAddons.filter {
        it.localState !in setOf(null, GamingSessionAddonActionState.CONFIRMED)
    }
    val cancellationAddonBlock = cancellationBlockMessage
        ?: if (unresolvedAddonActions.isNotEmpty()) {
            "Saved Gaming item actions must finish syncing or be reviewed before voiding the whole session."
        } else {
            null
        }

    if (pinActiveSessionActions || pinPrimaryStopAction) {
        val hasPinnedActions = packageExtensionAction == null && session != null &&
            presentation.state in GAMING_PINNED_SESSION_ACTION_STATES
        if (hasPinnedActions) {
            Column(modifier.fillMaxSize()) {
                LazyColumn(
                    modifier = Modifier.weight(1f).fillMaxWidth().then(
                        if (pinPrimaryStopAction) {
                            Modifier.testTag("gaming-selected-detail-list")
                        } else {
                            Modifier
                        },
                    ),
                    contentPadding = PaddingValues(bottom = Spacing.xs),
                ) {
                    item(key = session.id) {
                        GamingStationCard(
                            station = station,
                            session = session,
                            packageExtensionAction = packageExtensionAction,
                            sessionAddons = sessionAddons,
                            cancellationBlockMessage = cancellationBlockMessage,
                            wallClock = wallClock,
                            actionInProgress = actionInProgress,
                            busyHere = busyHere,
                            focused = focused,
                            canWrite = canWrite,
                            canReconcileLegacy = canReconcileLegacy,
                            canVoidUnlinkedAcrossShifts = canVoidUnlinked,
                            canVoidPosLinked = canVoidPosLinked,
                            activeShiftId = activeShiftId,
                            activeShiftServerConfirmed = activeShiftServerConfirmed,
                            activeShiftAllowsQueuedStart = activeShiftAllowsQueuedStart,
                            startTerminalBlockMessage = startTerminalBlockMessage,
                            online = online,
                            packages = packages,
                            hasTransferTarget = hasTransferTarget,
                            onStart = onStart,
                            onStop = onStop,
                            onSend = onSend,
                            onCancelUnbilled = onCancelUnbilled,
                            onExtendTimer = onExtendTimer,
                            onExtendPackage = onExtendPackage,
                            onTransfer = onTransfer,
                            onReconcile = onReconcile,
                            onRepairBilling = onRepairBilling,
                            onResolveLegacyStart = onResolveLegacyStart,
                            onDiscardPackageExtension = onDiscardPackageExtension,
                            onAddItems = onAddItems,
                            onManageParticipants = onManageParticipants,
                            onVoidAddon = onVoidAddon,
                            onReviewRejectedAddon = onReviewRejectedAddon,
                            onPauseResume = onPauseResume,
                            // In the four-zone workspace the single detail
                            // owner retains every existing session tool while
                            // only the existing Stop action moves to the fixed
                            // primary footer. The older full-action pin mode
                            // remains byte-for-byte equivalent in behavior.
                            showActiveSessionActions = false,
                            showActiveStopAction = if (pinPrimaryStopAction) {
                                false
                            } else {
                                showActiveStopAction
                            },
                            showStartingActions = false,
                            showSelectedWorkspaceHierarchy = pinPrimaryStopAction,
                            showSelectedWorkspaceToolsFirst = pinPrimaryStopAction,
                            // This recursive card renders the selected
                            // workspace summary. Preserve the caller's compact
                            // contract so the persistent dial remains the only
                            // elapsed-time display.
                            compactDetail = compactDetail,
                            transparentSurface = transparentSurface,
                        )
                    }
                }
                HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
                if (pinPrimaryStopAction) {
                    GamingStopSessionAction(
                        session = session,
                        presentationState = presentation.state,
                        enabled = actionsEnabled && canStopSession,
                        busy = busyHere,
                        onStop = onStop,
                        modifier = Modifier.fillMaxWidth().padding(top = Spacing.sm),
                    )
                    GamingPrimaryActionSupportArea {
                        (cancellationAddonBlock ?: when {
                            !online -> "Reconnect to pause or resume safely across devices."
                            session.pauseVersion == null ->
                                "Refresh Gaming after the server update to enable pause controls."
                            else -> null
                        })?.let { message ->
                            Text(
                                message,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                                style = MaterialTheme.typography.labelSmall,
                                maxLines = 2,
                                overflow = TextOverflow.Ellipsis,
                                modifier = Modifier.padding(top = Spacing.sm),
                            )
                        }
                    }
                } else if (presentation.state == StationVisualState.Starting) {
                    GamingStartingSessionActions(
                        station = station,
                        session = session,
                        actionsEnabled = actionsEnabled,
                        ownsSession = ownsSession,
                        canStopSession = canStopSession,
                        busyHere = busyHere,
                        onAddItems = onAddItems,
                        onManageParticipants = onManageParticipants,
                        onStop = onStop,
                        modifier = Modifier.fillMaxWidth().padding(top = Spacing.sm),
                    )
                } else {
                    GamingActiveSessionActions(
                        session = session,
                        presentationState = presentation.state,
                        actionsEnabled = actionsEnabled,
                        ownsSession = ownsSession,
                        canVoidUnlinkedAcrossShifts = canVoidUnlinkedAcrossShifts,
                        online = online,
                        alreadySettledAtPos = alreadySettledAtPos,
                        packageBillingSnapshotMissing = packageBillingSnapshotMissing,
                        matchingExtensions = matchingExtensions,
                        hasTransferTarget = hasTransferTarget,
                        canStopSession = canStopSession,
                        busyHere = busyHere,
                        onAddItems = onAddItems,
                        onExtendTimer = onExtendTimer,
                        onExtendPackage = onExtendPackage,
                        onTransfer = onTransfer,
                        onPauseResume = onPauseResume,
                        onStop = onStop,
                        onManageParticipants = onManageParticipants,
                        onCancelSession = onCancelUnbilled,
                        cancellationBlockMessage = cancellationAddonBlock,
                        showStopAction = showActiveStopAction,
                        modifier = Modifier.fillMaxWidth().padding(top = Spacing.sm),
                    )
                }
            }
        } else {
            LazyColumn(
                modifier = modifier.fillMaxSize(),
                contentPadding = PaddingValues(bottom = Spacing.xs),
            ) {
                item(key = station.id) {
                    GamingStationCard(
                        station = station,
                        session = session,
                        packageExtensionAction = packageExtensionAction,
                        sessionAddons = sessionAddons,
                        cancellationBlockMessage = cancellationBlockMessage,
                        wallClock = wallClock,
                        actionInProgress = actionInProgress,
                        busyHere = busyHere,
                        focused = focused,
                        canWrite = canWrite,
                        canReconcileLegacy = canReconcileLegacy,
                        canVoidUnlinkedAcrossShifts = canVoidUnlinkedAcrossShifts,
                        canVoidPosLinked = canVoidPosLinked,
                        activeShiftId = activeShiftId,
                        activeShiftServerConfirmed = activeShiftServerConfirmed,
                        activeShiftAllowsQueuedStart = activeShiftAllowsQueuedStart,
                        startTerminalBlockMessage = startTerminalBlockMessage,
                        online = online,
                        packages = packages,
                        hasTransferTarget = hasTransferTarget,
                        onStart = onStart,
                        onStop = onStop,
                        onSend = onSend,
                        onCancelUnbilled = onCancelUnbilled,
                        onExtendTimer = onExtendTimer,
                        onExtendPackage = onExtendPackage,
                        onTransfer = onTransfer,
                        onReconcile = onReconcile,
                        onRepairBilling = onRepairBilling,
                        onResolveLegacyStart = onResolveLegacyStart,
                        onDiscardPackageExtension = onDiscardPackageExtension,
                        onAddItems = onAddItems,
                        onVoidAddon = onVoidAddon,
                        onReviewRejectedAddon = onReviewRejectedAddon,
                        onManageParticipants = onManageParticipants,
                        onPauseResume = onPauseResume,
                        transparentSurface = transparentSurface,
                    )
                }
            }
        }
        return
    }

    val packageSelection = session?.let(::gamingPackageSelectionLabel)
    val pricingDescription = when {
        session?.isPackageBilling() == true -> buildString {
            append(packageSelection ?: "Fixed package")
            append(" · ")
            append(session.amountMinor?.let { "${it.asRupees()} fixed total" }
                ?: "locked total unavailable")
        }
        session?.ratePerHourMinor != null && requiresCanonicalGamingTariff(station.type) ->
            "Legacy locked rate ${session.ratePerHourMinor.asRupees()} per hour"
        session?.ratePerHourMinor != null -> "${session.ratePerHourMinor.asRupees()} per hour"
        session != null -> "Locked session rate unavailable"
        else -> availableStationPricingDescription(station, packages)
    }

    Column(
        modifier.fillMaxWidth().then(
            if (compactDetail) Modifier else Modifier.heightIn(min = minimumCardHeight),
        )
            // Operational state belongs in the badge, icon and copy. Keeping
            // the complete card neutral prevents payment/warning states from
            // turning the board into a field of competing colour blocks.
            .clip(Radius.shapeLg)
            .then(
                if (transparentSurface) Modifier else Modifier.background(
                    if (compactDetail) MaterialTheme.colorScheme.surfaceContainerLow
                    else MaterialTheme.colorScheme.surface,
                ),
            )
            .then(
                when {
                    transparentSurface && focused -> Modifier.border(
                        2.dp,
                        MaterialTheme.colorScheme.primary,
                        Radius.shapeLg,
                    )
                    transparentSurface -> Modifier
                    else -> Modifier.border(
                        if (focused) 2.dp else 1.dp,
                        when {
                            focused -> MaterialTheme.colorScheme.primary
                            compactDetail && presentation.state in setOf(
                                StationVisualState.PaymentDue,
                                StationVisualState.SendRejected,
                            ) -> MaterialTheme.colorScheme.primary.copy(alpha = 0.68f)
                            presentation.state in setOf(StationVisualState.Active, StationVisualState.Overtime) ->
                                MaterialTheme.colorScheme.primary.copy(alpha = 0.48f)
                            else -> MaterialTheme.colorScheme.outlineVariant
                        },
                        Radius.shapeLg,
                    )
                },
            )
            .semantics {
                contentDescription = "${station.name}. ${presentation.statusLabel}. " +
                    "$pricingDescription."
            }
            .padding(Spacing.md),
        verticalArrangement = Arrangement.spacedBy(Spacing.sm),
    ) {
        if (!compactDetail) {
            Row(
                Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.Top,
                horizontalArrangement = Arrangement.spacedBy(Spacing.sm),
            ) {
                Text(
                    station.name,
                    color = MaterialTheme.colorScheme.onSurface,
                    style = MaterialTheme.typography.titleSmall,
                    fontWeight = FontWeight.Bold,
                    maxLines = 2,
                    overflow = TextOverflow.Ellipsis,
                    modifier = Modifier.weight(1f),
                )
                OperationalStatusBadge(
                    label = presentation.statusLabel,
                    tone = presentation.tone,
                    icon = presentation.statusIcon,
                )
            }
        }
        if (showSelectedWorkspaceToolsFirst && session != null) {
            GamingSelectedWorkspaceLayer(
                role = WorkspaceGlassRole.CONTROL,
                tag = "gaming-selected-tools-surface",
                continuous = true,
            ) {
                when (presentation.state) {
                    StationVisualState.Starting -> GamingStartingSessionActions(
                        station = station,
                        session = session,
                        actionsEnabled = actionsEnabled,
                        ownsSession = ownsSession,
                        canStopSession = canStopSession,
                        busyHere = busyHere,
                        onAddItems = onAddItems,
                        onManageParticipants = onManageParticipants,
                        onStop = onStop,
                        showStopAction = false,
                        showHierarchyLabels = true,
                    )

                    StationVisualState.Active,
                    StationVisualState.Overtime,
                    StationVisualState.Paused,
                    StationVisualState.StopFailed,
                    -> {
                        GamingActiveSessionActionRestrictions(
                            alreadySettledAtPos = alreadySettledAtPos,
                            packageBillingSnapshotMissing = packageBillingSnapshotMissing,
                            matchingPackageExtensionUnavailable = matchingPackageExtensionUnavailable,
                        )
                        GamingActiveSessionActions(
                            session = session,
                            presentationState = presentation.state,
                            actionsEnabled = actionsEnabled,
                            ownsSession = ownsSession,
                            canVoidUnlinkedAcrossShifts = canVoidUnlinked,
                            online = online,
                            alreadySettledAtPos = alreadySettledAtPos,
                            packageBillingSnapshotMissing = packageBillingSnapshotMissing,
                            matchingExtensions = matchingExtensions,
                            hasTransferTarget = hasTransferTarget,
                            canStopSession = canStopSession,
                            busyHere = busyHere,
                            onAddItems = onAddItems,
                            onExtendTimer = onExtendTimer,
                            onExtendPackage = onExtendPackage,
                            onTransfer = onTransfer,
                            onPauseResume = onPauseResume,
                            onStop = onStop,
                            onManageParticipants = onManageParticipants,
                            onCancelSession = onCancelUnbilled,
                            cancellationBlockMessage = cancellationAddonBlock,
                            showStopAction = false,
                            showHierarchyLabels = true,
                        )
                    }

                    else -> Unit
                }
            }
        }
        // Keep rate details out of the badge-constrained title row. Long
        // names such as "Racing Simulator 1" remain identifiable and their
        // price never disappears behind an ellipsis on a four-column tablet.
        Text(
            "${stationTypeLabel(station.type)} · $pricingDescription",
            color = if (pricingDescription.contains("unavailable") || pricingDescription.contains("not synced")) {
                MaterialTheme.colorScheme.operationalWarning
            } else {
                MaterialTheme.colorScheme.onSurfaceVariant
            },
            style = MaterialTheme.typography.labelSmall,
            maxLines = 2,
            overflow = TextOverflow.Ellipsis,
        )

        Row(
            // Do not weight this variable-height operational content. A
            // weighted child is measured only into the card's minimum-height
            // remainder and silently clipped the start time, running amount,
            // package total and ownership warning on compact tablets.
            Modifier.fillMaxWidth().then(
                if (showSelectedWorkspaceToolsFirst) {
                    Modifier.testTag("gaming-selected-summary-surface")
                        .padding(horizontal = Spacing.xs, vertical = Spacing.sm)
                } else {
                    Modifier
                },
            ),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(Spacing.md),
        ) {
            if (!compactDetail) {
                Box(
                    Modifier.size(40.dp).clip(Radius.shapeMd).background(statusIconBackground(presentation.tone)),
                    contentAlignment = Alignment.Center,
                ) {
                    Icon(stationIcon, contentDescription = null, tint = statusColor(presentation.tone), modifier = Modifier.size(23.dp))
                }
            }
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                StationBody(
                    presentation = presentation,
                    station = station,
                    session = session,
                    wallClock = wallClock,
                    shouldTick = shouldTick,
                    frozenMillis = frozenMillis,
                    activeShiftId = activeShiftId,
                    activeShiftServerConfirmed = activeShiftServerConfirmed,
                    online = online,
                    combinedBillSnapshotMinor = session?.amountMinor?.let { bookedAmount ->
                        Math.addExact(
                            bookedAmount,
                            gamingSessionAddonBillableTotalMinor(sessionAddons),
                        )
                    },
                    showPrimaryValue = !compactDetail ||
                        (presentation.state == StationVisualState.Paused && session?.pausedAt == null),
                    showCustomerIdentity = !compactDetail,
                )
            }
        }

        if (session != null && sessionAddons.isNotEmpty()) {
            GamingSessionAddonSummary(
                session = session,
                addons = sessionAddons,
                actionsEnabled = actionsEnabled && ownsSession,
                onVoid = { onVoidAddon(session, it) },
                onReviewRejected = onReviewRejectedAddon,
            )
        }

        HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)

        if (packageExtensionAction != null && session != null) {
            PackageExtensionBlockingActions(
                action = packageExtensionAction,
                actionsEnabled = actionsEnabled,
                busyHere = busyHere,
                onDiscard = { onDiscardPackageExtension(packageExtensionAction) },
            )
        } else when (presentation.state) {
            StationVisualState.Available -> ErpButton(
                text = when {
                    startTerminalBlockMessage != null -> "Change terminal"
                    activeShiftId == null -> "Open POS shift to start"
                    !activeShiftServerConfirmed && !activeShiftAllowsQueuedStart -> "Waiting for shift sync"
                    else -> "Start session"
                },
                onClick = onStart,
                enabled = actionsEnabled && startTerminalBlockMessage == null &&
                    activeShiftId != null && (activeShiftServerConfirmed || activeShiftAllowsQueuedStart),
                busy = busyHere,
                // Several available stations may be visible at once. A quiet
                // repeated action keeps Review/Send as the dominant workflow.
                intent = ActionIntent.Secondary,
                leadingIcon = Icons.Filled.PlayArrow,
                modifier = Modifier.fillMaxWidth(),
            )

            StationVisualState.Active,
            StationVisualState.Overtime,
            StationVisualState.Paused,
            StationVisualState.StopFailed,
            -> if (session != null) {
                Column(verticalArrangement = Arrangement.spacedBy(Spacing.sm)) {
                    if (!showSelectedWorkspaceToolsFirst) {
                        GamingActiveSessionActionRestrictions(
                            alreadySettledAtPos = alreadySettledAtPos,
                            packageBillingSnapshotMissing = packageBillingSnapshotMissing,
                            matchingPackageExtensionUnavailable = matchingPackageExtensionUnavailable,
                        )
                    }
                    if (showActiveSessionActions) {
                        GamingActiveSessionActions(
                            session = session,
                            presentationState = presentation.state,
                            actionsEnabled = actionsEnabled,
                            ownsSession = ownsSession,
                            canVoidUnlinkedAcrossShifts = canVoidUnlinkedAcrossShifts,
                            online = online,
                            alreadySettledAtPos = alreadySettledAtPos,
                            packageBillingSnapshotMissing = packageBillingSnapshotMissing,
                            matchingExtensions = matchingExtensions,
                            hasTransferTarget = hasTransferTarget,
                            canStopSession = canStopSession,
                            busyHere = busyHere,
                            onAddItems = onAddItems,
                            onExtendTimer = onExtendTimer,
                            onExtendPackage = onExtendPackage,
                            onTransfer = onTransfer,
                            onPauseResume = onPauseResume,
                            onStop = onStop,
                            onManageParticipants = onManageParticipants,
                            onCancelSession = onCancelUnbilled,
                            cancellationBlockMessage = cancellationAddonBlock,
                            showStopAction = showActiveStopAction,
                            showHierarchyLabels = showSelectedWorkspaceHierarchy,
                        )
                    }
                }
            }

            StationVisualState.StartFailed -> {
                val attemptState = session?.legacyResolutionAttemptState
                ErpButton(
                    text = when (attemptState) {
                        GamingLegacyResolutionAttemptState.RESOLVED -> "Billing review retained"
                        GamingLegacyResolutionAttemptState.PENDING,
                        GamingLegacyResolutionAttemptState.AMBIGUOUS,
                        -> "Retry owner audit"
                        GamingLegacyResolutionAttemptState.REJECTED -> "Review rejected resolution"
                        else -> if (!canReconcileLegacy) {
                            "Request owner approval"
                        } else if (session?.hasCapturedLegacyPlayEvidence() == true) {
                            "Owner resolve captured play"
                        } else {
                            "Owner resolve rejected start"
                        }
                    },
                    onClick = { session?.let(onResolveLegacyStart) },
                    enabled = actionsEnabled &&
                        attemptState != GamingLegacyResolutionAttemptState.RESOLVED,
                    busy = busyHere,
                    intent = ActionIntent.Warning,
                    leadingIcon = Icons.Filled.Warning,
                    modifier = Modifier.fillMaxWidth(),
                )
            }

            StationVisualState.PaymentDue,
            StationVisualState.SendRejected,
            -> Column(verticalArrangement = Arrangement.spacedBy(Spacing.sm)) {
                cancellationAddonBlock?.let { reason ->
                    Text(
                        reason,
                        color = MaterialTheme.colorScheme.operationalWarning,
                        style = MaterialTheme.typography.labelSmall,
                    )
                }
                val canSendOrReconcile = ownsSession || (canReconcileLegacy && activeShiftId != null)
                if (!ownsSession) {
                    Text(
                        CROSS_TERMINAL_PAYMENT_GUIDANCE,
                        color = MaterialTheme.colorScheme.operationalWarning,
                        style = MaterialTheme.typography.labelSmall,
                    )
                }
                if (canVoidUnlinked || canSendOrReconcile) {
                    Row(horizontalArrangement = Arrangement.spacedBy(Spacing.sm)) {
                        if (canVoidUnlinked) OutlinedButton(
                            onClick = { session?.let(onCancelUnbilled) },
                            enabled = actionsEnabled && session != null && cancellationAddonBlock == null,
                            colors = ButtonDefaults.outlinedButtonColors(
                                contentColor = MaterialTheme.colorScheme.operationalDanger,
                            ),
                            contentPadding = PaddingValues(horizontal = Spacing.sm),
                            modifier = Modifier.weight(0.8f).heightIn(min = 48.dp),
                            shape = Radius.shapeMd,
                        ) { Text("Void", style = MaterialTheme.typography.labelLarge, maxLines = 1) }
                        if (canSendOrReconcile) ErpButton(
                        text = when {
                            ownsSession && presentation.state == StationVisualState.SendRejected -> "Retry send"
                            ownsSession -> "Send to POS"
                            canReconcileLegacy && activeShiftId != null -> "Reconcile closed shift"
                            else -> "Reconciliation unavailable"
                        },
                        onClick = {
                            session?.let { if (ownsSession) onSend(it) else onReconcile(it) }
                        },
                        enabled = actionsEnabled && session != null && unresolvedAddonActions.isEmpty(),
                        busy = busyHere,
                        modifier = Modifier.weight(1.7f),
                    )
                    }
                }
            }

            StationVisualState.PosLinked -> Column(
                verticalArrangement = Arrangement.spacedBy(Spacing.sm),
            ) {
                Text(
                    "This unpaid Gaming bill is already in POS. Only an Owner can review a Gaming-charge Void; consumed items remain payable.",
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    style = MaterialTheme.typography.bodySmall,
                )
                ErpButton(
                    text = "Owner review POS Void",
                    onClick = { session?.let(onCancelUnbilled) },
                    enabled = actionsEnabled && canVoidPosLinked && session != null,
                    busy = busyHere,
                    intent = ActionIntent.Destructive,
                    modifier = Modifier.fillMaxWidth().testTag("gaming-owner-pos-void"),
                )
            }

            StationVisualState.CancellationRequired -> Column(
                verticalArrangement = Arrangement.spacedBy(Spacing.sm),
            ) {
                cancellationAddonBlock?.let { reason ->
                    Text(
                        reason,
                        color = MaterialTheme.colorScheme.operationalWarning,
                        style = MaterialTheme.typography.labelSmall,
                    )
                }
                ErpButton(
                    text = "Cancel with reason",
                    onClick = { session?.let(onCancelUnbilled) },
                    enabled = actionsEnabled && session != null &&
                        cancellationAddonBlock == null &&
                        canVoidUnlinked,
                    busy = busyHere,
                    intent = ActionIntent.Destructive,
                    modifier = Modifier.fillMaxWidth(),
                )
            }

            StationVisualState.BillingMissing -> {
                if (canReconcileLegacy) {
                    ErpButton(
                        text = "Owner repair billing",
                        onClick = { session?.let(onRepairBilling) },
                        enabled = actionsEnabled && session != null,
                        busy = busyHere,
                        intent = ActionIntent.Destructive,
                        leadingIcon = Icons.Filled.Warning,
                        modifier = Modifier.fillMaxWidth(),
                    )
                }
            }

            StationVisualState.Starting -> if (showStartingActions && session != null) {
                GamingStartingSessionActions(
                    station = station,
                    session = session,
                    actionsEnabled = actionsEnabled,
                    ownsSession = ownsSession,
                    canStopSession = canStopSession,
                    busyHere = busyHere,
                    onAddItems = onAddItems,
                    onManageParticipants = onManageParticipants,
                    onStop = onStop,
                    showStopAction = showActiveStopAction,
                    showHierarchyLabels = showSelectedWorkspaceHierarchy,
                )
            }

            StationVisualState.Stopping,
            StationVisualState.SendPending,
            -> ErpButton(
                text = when (presentation.state) {
                    StationVisualState.Starting -> "Waiting for server"
                    StationVisualState.Stopping -> "Saving stop request"
                    else -> "Sending to POS"
                },
                onClick = {},
                enabled = false,
                busy = busyHere,
                modifier = Modifier.fillMaxWidth(),
            )

            StationVisualState.Disabled,
            StationVisualState.Unavailable,
            -> Unit
        }

    }
}

@Composable
private fun GamingActiveSessionActionRestrictions(
    alreadySettledAtPos: Boolean,
    packageBillingSnapshotMissing: Boolean,
    matchingPackageExtensionUnavailable: Boolean,
) {
    val message = when {
        alreadySettledAtPos ->
            "This session is already linked to a paid POS order. Extra paid time is locked; Stop still records the final play time without creating another bill."
        packageBillingSnapshotMissing ->
            "Locked package timer or total is unavailable. Refresh Gaming; if it remains missing, ask the protected owner to review billing before extending."
        matchingPackageExtensionUnavailable ->
            "No active extension matches this session's original package variant. Refresh Gaming or ask a manager to check the package catalogue."
        else -> null
    }
    message?.let {
        Text(
            it,
            color = MaterialTheme.colorScheme.operationalWarning,
            style = MaterialTheme.typography.labelSmall,
        )
    }
}

@Composable
private fun GamingStartingSessionActions(
    station: Station,
    session: GameSession,
    actionsEnabled: Boolean,
    ownsSession: Boolean,
    canStopSession: Boolean,
    busyHere: Boolean,
    onAddItems: (GameSession) -> Unit,
    onManageParticipants: (GameSession) -> Unit,
    onStop: (GameSession) -> Unit,
    showStopAction: Boolean = true,
    showHierarchyLabels: Boolean = false,
    modifier: Modifier = Modifier,
) {
    Column(modifier, verticalArrangement = Arrangement.spacedBy(Spacing.sm)) {
        if (showHierarchyLabels) GamingSelectedActionGroupLabel("SESSION TOOLS")
        if (stationFilterId(station.type) == "ps5" && session.isLocallyPendingPs5PackageStart()) {
            ErpButton(
                text = "Players",
                onClick = { onManageParticipants(session) },
                enabled = actionsEnabled && ownsSession && session.orderId == null,
                intent = ActionIntent.Secondary,
                leadingIcon = Icons.Filled.People,
                modifier = Modifier.fillMaxWidth(),
            )
        }
        ErpButton(
            text = "Add drinks & snacks",
            onClick = { onAddItems(session) },
            enabled = actionsEnabled && ownsSession && session.orderId == null,
            intent = ActionIntent.Secondary,
            leadingIcon = Icons.Filled.RestaurantMenu,
            modifier = Modifier.fillMaxWidth(),
        )
        if (showStopAction) {
            Column(Modifier.fillMaxWidth()) {
                if (showHierarchyLabels) GamingSelectedActionGroupLabel("END SESSION")
                ErpButton(
                    text = "Stop & save end",
                    onClick = { onStop(session) },
                    enabled = actionsEnabled && canStopSession && session.canRequestStop(),
                    busy = busyHere,
                    intent = ActionIntent.Destructive,
                    leadingIcon = Icons.Filled.StopCircle,
                    modifier = Modifier.fillMaxWidth().testTag("gaming-primary-action-host"),
                )
                GamingPrimaryActionSupportArea()
            }
        }
    }
}

private val LocalGamingCompactSelectedTools =
    androidx.compose.runtime.staticCompositionLocalOf { false }

@Composable
private fun GamingActiveSessionActions(
    session: GameSession,
    presentationState: StationVisualState,
    actionsEnabled: Boolean,
    ownsSession: Boolean,
    canVoidUnlinkedAcrossShifts: Boolean,
    online: Boolean,
    alreadySettledAtPos: Boolean,
    packageBillingSnapshotMissing: Boolean,
    matchingExtensions: List<GamingPackage>,
    hasTransferTarget: Boolean,
    canStopSession: Boolean,
    busyHere: Boolean,
    onAddItems: (GameSession) -> Unit,
    onExtendTimer: (GameSession) -> Unit,
    onExtendPackage: (GameSession, List<GamingPackage>) -> Unit,
    onTransfer: (GameSession) -> Unit,
    onPauseResume: (GameSession) -> Unit,
    onStop: (GameSession) -> Unit,
    onManageParticipants: (GameSession) -> Unit,
    onCancelSession: (GameSession) -> Unit,
    cancellationBlockMessage: String?,
    showStopAction: Boolean = true,
    showHierarchyLabels: Boolean = false,
    modifier: Modifier = Modifier,
) {
    val showToolsHierarchy = showHierarchyLabels && !LocalGamingCompactSelectedTools.current
    Column(modifier, verticalArrangement = Arrangement.spacedBy(Spacing.sm)) {
        if (showToolsHierarchy) GamingSelectedActionGroupLabel("SESSION TOOLS")
        val pauseSupportMessage = when {
            !online -> "Reconnect to pause or resume safely across devices."
            session.pauseVersion == null ->
                "Refresh Gaming after the server update to enable pause controls."
            session.status != "paused" && !session.pauseAvailable ->
                "Pause is not enabled yet. The owner must update all tablets before enabling it."
            else -> null
        }
        val showsParticipantAction =
            session.status in setOf("active", "paused") &&
            (session.effectivePackageStationType ?: session.packageStationTypeSnapshot) == "ps5"
        BoxWithConstraints(Modifier.fillMaxWidth()) {
            // Four controls need two rows on narrow station cards. Keep their
            // full labels and touch targets; the primary Stop footer stays pinned.
            val compactActions = maxWidth < 480.dp
            val showCancel = session.status in setOf("active", "paused") && session.orderId == null
            val columns = if (showCancel && maxWidth < 360.dp) 2 else if (showCancel) 4 else 3
            val actionSpacing = if (compactActions) Spacing.xs else Spacing.sm
            val actions = listOf<@Composable (Modifier) -> Unit>(
                { actionModifier -> ErpButton(
                    text = if (compactActions || session.isPackageBilling()) "Extend" else "+30 min",
                    onClick = {
                        if (session.isPackageBilling()) onExtendPackage(session, matchingExtensions)
                        else onExtendTimer(session)
                    },
                    enabled = actionsEnabled && ownsSession &&
                        !alreadySettledAtPos &&
                        !packageBillingSnapshotMissing &&
                        (!session.isPackageBilling() || matchingExtensions.isNotEmpty()),
                    intent = ActionIntent.Secondary,
                    leadingIcon = if (compactActions) null else Icons.Filled.Add,
                    contentPadding = PaddingValues(horizontal = actionSpacing),
                    textStyle = MaterialTheme.typography.labelMedium,
                    modifier = actionModifier,
                ) },
                { actionModifier -> ErpButton(
                    text = "Transfer",
                    onClick = { onTransfer(session) },
                    enabled = actionsEnabled && ownsSession && hasTransferTarget,
                    intent = ActionIntent.Secondary,
                    leadingIcon = if (compactActions) null else Icons.Filled.SwapHoriz,
                    contentPadding = PaddingValues(horizontal = actionSpacing),
                    textStyle = MaterialTheme.typography.labelMedium,
                    modifier = actionModifier,
                ) },
                { actionModifier -> ErpButton(
                    text = if (session.status == "paused") "Resume" else "Pause",
                    onClick = { onPauseResume(session) },
                    enabled = actionsEnabled && ownsSession && online &&
                        pauseActionError(session, session.status != "paused", "Operator pause") == null,
                    intent = ActionIntent.Secondary,
                    leadingIcon = if (compactActions) null
                    else if (session.status == "paused") Icons.Filled.PlayArrow else Icons.Filled.PauseCircle,
                    contentPadding = PaddingValues(horizontal = actionSpacing),
                    textStyle = MaterialTheme.typography.labelMedium,
                    modifier = actionModifier,
                ) },
            ) + if (showCancel) listOf<@Composable (Modifier) -> Unit>(
                { actionModifier -> OutlinedButton(
                        onClick = { onCancelSession(session) },
                        enabled = actionsEnabled && (ownsSession || canVoidUnlinkedAcrossShifts) &&
                            session.canCancelUnbilled() &&
                                cancellationBlockMessage == null,
                        contentPadding = PaddingValues(horizontal = actionSpacing),
                        modifier = actionModifier.heightIn(min = 48.dp)
                            .testTag("gaming-cancel-active-session")
                            .semantics { contentDescription = "Cancel session" },
                        colors = ButtonDefaults.outlinedButtonColors(contentColor = MaterialTheme.colorScheme.error),
                    ) {
                        Text(
                            "Cancel",
                            style = MaterialTheme.typography.labelMedium,
                            fontWeight = FontWeight.Medium,
                            maxLines = 1,
                        )
                    } },
            ) else emptyList()
            Column(
                verticalArrangement = Arrangement.spacedBy(
                    if (showToolsHierarchy) Spacing.lg else actionSpacing,
                ),
            ) {
                actions.chunked(columns).forEach { rowActions ->
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(actionSpacing)) {
                        rowActions.forEach { action -> action(Modifier.weight(1f)) }
                    }
                }
            }
        }
        if (showsParticipantAction) {
            Row(
                Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(Spacing.sm),
            ) {
                ErpButton(
                    text = "Players",
                    onClick = { onManageParticipants(session) },
                    enabled = actionsEnabled && ownsSession && session.orderId == null,
                    intent = ActionIntent.Secondary,
                    contentPadding = PaddingValues(horizontal = Spacing.sm),
                    textStyle = MaterialTheme.typography.labelMedium,
                    modifier = Modifier.weight(1f),
                )
                ErpButton(
                    text = "Add drinks",
                    onClick = { onAddItems(session) },
                    enabled = actionsEnabled && ownsSession && session.orderId == null,
                    intent = ActionIntent.Secondary,
                    contentPadding = PaddingValues(horizontal = Spacing.sm),
                    textStyle = MaterialTheme.typography.labelMedium,
                    modifier = Modifier.weight(1f),
                )
            }
        } else {
            ErpButton(
                text = "Add drinks & snacks",
                onClick = { onAddItems(session) },
                enabled = actionsEnabled && ownsSession &&
                    session.orderId == null && session.status in setOf("active", "paused"),
                intent = ActionIntent.Secondary,
                leadingIcon = Icons.Filled.RestaurantMenu,
                textStyle = MaterialTheme.typography.labelMedium,
                modifier = Modifier.fillMaxWidth(),
            )
        }
        val actionSupportMessage = cancellationBlockMessage ?: pauseSupportMessage
        if (showStopAction) {
            Column(Modifier.fillMaxWidth()) {
                if (showHierarchyLabels) GamingSelectedActionGroupLabel("END SESSION")
                GamingStopSessionAction(
                    session = session,
                    presentationState = presentationState,
                    enabled = actionsEnabled && canStopSession,
                    busy = busyHere,
                    onStop = onStop,
                    modifier = Modifier.fillMaxWidth(),
                )
                GamingPrimaryActionSupportArea {
                    actionSupportMessage?.let { message ->
                        Text(
                            message,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                            style = MaterialTheme.typography.labelSmall,
                            maxLines = 2,
                            overflow = TextOverflow.Ellipsis,
                            modifier = Modifier.padding(top = Spacing.sm),
                        )
                    }
                }
            }
        } else if (actionSupportMessage != null) {
            Text(
                actionSupportMessage,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                style = MaterialTheme.typography.labelSmall,
            )
        }
    }
}

@Composable
private fun GamingSelectedActionGroupLabel(text: String) {
    Text(
        text = text,
        color = MaterialTheme.colorScheme.onSurfaceVariant,
        style = MaterialTheme.typography.labelSmall,
        fontWeight = FontWeight.Bold,
        modifier = Modifier.testTag("gaming-selected-action-group-${text.lowercase().replace(' ', '-')}")
            .padding(top = Spacing.xs),
    )
}

@Composable
private fun GamingStopSessionAction(
    session: GameSession,
    presentationState: StationVisualState,
    enabled: Boolean,
    busy: Boolean,
    onStop: (GameSession) -> Unit,
    modifier: Modifier = Modifier,
) {
    val finish = gamingActionFinish(
        intent = ActionIntent.Destructive,
        day = MaterialTheme.colorScheme.background.luminance() > 0.5f,
    ) ?: error("Destructive Gaming finish must be defined")
    ErpButton(
        text = if (presentationState == StationVisualState.StopFailed) "Retry stop" else "Stop & calculate",
        onClick = { onStop(session) },
        enabled = enabled,
        busy = busy,
        intent = ActionIntent.Destructive,
        leadingIcon = Icons.Filled.StopCircle,
        containerColor = finish.container,
        contentColor = finish.content,
        textStyle = MaterialTheme.typography.labelMedium,
        modifier = modifier.testTag("gaming-primary-action-host"),
    )
}

@Composable
internal fun OrphanPackageExtensionBanner(
    action: PackageExtensionActionUi,
    activeShiftId: String?,
    canWrite: Boolean,
    busy: Boolean,
    onReview: () -> Unit,
) {
    val rejected = action.state == GamingPackageExtensionState.REJECTED
    val hasExactShift = !action.shiftId.isNullOrBlank()
    val ownsShift = hasExactShift && action.shiftId == activeShiftId
    val canResolve = canResolveRejectedExtensionForShift(
        actionShiftId = action.shiftId,
        canWrite = canWrite,
    )
    OperationalBanner(
        title = if (rejected) {
            "Rejected paid extension needs verification"
        } else {
            "Paid extension confirmation retained"
        },
        detail = when {
            !hasExactShift ->
                "This retained extension is missing exact shift provenance and cannot be replayed safely. " +
                    "Keep this tablet signed in and contact support; the possible charge was not removed."
            rejected ->
                "Session ${action.serverSessionId.takeLast(8)} is no longer on this board. " +
                    "Replay the original request before resolving it; a possible charge is never discarded."
            else ->
                "Session ${action.serverSessionId.takeLast(8)} is no longer on this board, but its exact charge request is retained for safe replay."
        },
        tone = if (rejected) UiTone.Danger else UiTone.Warning,
        icon = if (rejected) Icons.Filled.Warning else Icons.Filled.CloudUpload,
    ) {
        if (rejected) {
            ErpButton(
                text = when {
                    ownsShift -> "Verify original attempt"
                    hasExactShift -> "Verify saved attempt"
                    else -> "Exact shift missing"
                },
                onClick = onReview,
                enabled = canResolve && !busy,
                busy = busy,
                intent = ActionIntent.Warning,
                leadingIcon = Icons.Filled.Refresh,
            )
        }
    }
}

@Composable
private fun GamingCleanupAcknowledgementBanner(
    state: GamingUiState,
    onRefresh: () -> Unit,
) {
    val content = gamingCleanupAcknowledgementBannerContent(state)
    OperationalBanner(
        title = content.title,
        detail = content.detail,
        tone = if (content.requiresOwnerReview) UiTone.Danger else UiTone.Warning,
        icon = if (content.requiresOwnerReview) Icons.Filled.Warning else Icons.Filled.CloudUpload,
    ) {
        ErpButton(
            text = if (state.refreshing) "Checking…" else "Retry acknowledgement",
            onClick = onRefresh,
            enabled = !state.refreshing,
            busy = state.refreshing,
            intent = ActionIntent.Secondary,
            leadingIcon = Icons.Filled.Refresh,
        )
    }
}

internal data class GamingCleanupAcknowledgementBannerContent(
    val title: String,
    val detail: String,
    val requiresOwnerReview: Boolean,
)

internal fun gamingCleanupAcknowledgementBannerContent(
    state: GamingUiState,
): GamingCleanupAcknowledgementBannerContent {
    val pending = state.cleanupAcknowledgementsPending
    val ownerReview = pending.firstOrNull {
        it.detail == GamingCleanupWorkflowStatus.ACKNOWLEDGEMENT_REVIEW_REQUIRED.persistedMessage
    }
    val singleStationName = pending.singleOrNull()?.let { row ->
        state.stations.firstOrNull { it.id == row.stationId }?.name
    }
    return GamingCleanupAcknowledgementBannerContent(
        title = when {
            ownerReview != null -> "Cleanup acknowledgement needs owner review"
            singleStationName != null -> "$singleStationName cleanup receipt is pending"
            else -> "${pending.size} cleanup receipts are pending"
        },
        detail = ownerReview?.detail
            ?: pending.firstOrNull()?.detail
            ?: GamingCleanupWorkflowStatus.ACKNOWLEDGEMENT_PENDING.persistedMessage,
        requiresOwnerReview = ownerReview != null,
    )
}

@Composable
private fun PackageExtensionBlockingActions(
    action: PackageExtensionActionUi,
    actionsEnabled: Boolean,
    busyHere: Boolean,
    onDiscard: () -> Unit,
) {
    val rejected = action.state == GamingPackageExtensionState.REJECTED
    Column(verticalArrangement = Arrangement.spacedBy(Spacing.sm)) {
        Text(
            when (action.state) {
                GamingPackageExtensionState.AMBIGUOUS ->
                    "The paid extension may already be charged. The original transaction is being confirmed; no other session action is safe yet."
                GamingPackageExtensionState.REJECTED -> action.lastError?.takeIf(String::isNotBlank)
                    ?.let { "The previous request was rejected: $it Verify the original transaction before resolving this blocker." }
                    ?: "The previous request was rejected. Verify the original transaction before resolving this blocker."
                else ->
                    "The paid extension is saved and waiting for server confirmation. Other session actions are temporarily blocked."
            },
            color = if (rejected) MaterialTheme.colorScheme.operationalDanger else MaterialTheme.colorScheme.operationalWarning,
            style = MaterialTheme.typography.labelSmall,
        )
        ErpButton(
            text = when (action.state) {
                GamingPackageExtensionState.REJECTED -> "Verify rejected extension"
                GamingPackageExtensionState.AMBIGUOUS -> "Confirming original charge"
                else -> "Extension queued"
            },
            onClick = { if (rejected) onDiscard() },
            enabled = actionsEnabled && rejected,
            busy = busyHere || !rejected,
            intent = if (rejected) ActionIntent.Warning else ActionIntent.Secondary,
            leadingIcon = if (rejected) Icons.Filled.Warning else Icons.Filled.CloudUpload,
            modifier = Modifier.fillMaxWidth(),
        )
    }
}

@Composable
private fun StationBody(
    presentation: StationPresentation,
    station: Station,
    session: GameSession?,
    wallClock: State<Long>,
    shouldTick: Boolean,
    frozenMillis: Long,
    activeShiftId: String?,
    activeShiftServerConfirmed: Boolean,
    online: Boolean,
    combinedBillSnapshotMinor: Long?,
    showPrimaryValue: Boolean = true,
    showCustomerIdentity: Boolean = true,
) {
    val startedLabel = remember(session?.startAt, session?.timerMinutes) {
        val started = session?.startAt?.businessClockTime()
        buildString {
            if (started != null) append("Started $started")
            session?.timerMinutes?.let { minutes ->
                if (isNotEmpty()) append(" · ")
                append("${minutes}m booking")
            }
        }.ifEmpty { "Session in progress" }
    }
    val cleanupWorkflowMessage = gamingCleanupWorkflowMessageOrNull(session?.lastError)
    when (presentation.state) {
        StationVisualState.Available -> {
            Text("Ready for a new session", color = MaterialTheme.colorScheme.onSurface, style = MaterialTheme.typography.bodyMedium)
            Text(
                "Choose the customer and duration when you start.",
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                style = MaterialTheme.typography.labelSmall,
            )
        }
        StationVisualState.Disabled -> {
            Text("Station disabled", color = MaterialTheme.colorScheme.onSurface, style = MaterialTheme.typography.bodyMedium)
            Text("Ask a manager to enable it before taking a booking.", color = MaterialTheme.colorScheme.onSurfaceVariant, style = MaterialTheme.typography.labelSmall)
        }
        StationVisualState.StartFailed -> {
            Text(
                if (session?.requiresProtectedStartReview() == true) {
                    "Rejected start evidence retained"
                } else {
                    "Start was not accepted"
                },
                color = MaterialTheme.colorScheme.operationalDanger,
                fontWeight = FontWeight.SemiBold,
            )
            Text(
                when {
                    session?.legacyResolutionAttemptState == GamingLegacyResolutionAttemptState.RESOLVED ->
                        session.legacyResolutionError?.takeIf(String::isNotBlank)
                            ?: "The server session was recovered, but ordinary billing actions remain locked for audited owner review."
                    session?.legacyResolutionAttemptState == GamingLegacyResolutionAttemptState.AMBIGUOUS ->
                        "The owner decision may already be recorded. Retry the exact saved audit request; do not start a replacement."
                    session?.legacyResolutionAttemptState == GamingLegacyResolutionAttemptState.PENDING ->
                        "The owner decision is saved and awaiting its server audit receipt."
                    session?.legacyResolutionAttemptState == GamingLegacyResolutionAttemptState.REJECTED ->
                        "The server rejected the saved resolution. The protected owner must review and correct it."
                    session?.hasCapturedLegacyPlayEvidence() == true ->
                        "A Stop timestamp proves possible play. The protected owner must link a verified manual bill or confirm no play with a reason."
                    else ->
                        "No Stop was captured, but that does not prove no play. The protected owner must verify the outcome; an audit receipt is required before reuse."
                },
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                style = MaterialTheme.typography.labelSmall,
                maxLines = 4,
                overflow = TextOverflow.Ellipsis,
            )
        }
        StationVisualState.Starting,
        StationVisualState.Active,
        StationVisualState.Overtime,
        StationVisualState.Paused,
        StationVisualState.Stopping,
        StationVisualState.StopFailed,
        -> {
            if (showPrimaryValue) {
                if (presentation.state == StationVisualState.Paused && session?.pausedAt == null) {
                    Text(
                        "Timer paused",
                        color = MaterialTheme.colorScheme.operationalWarning,
                        style = MaterialTheme.typography.headlineSmall,
                        fontWeight = FontWeight.Bold,
                    )
                } else {
                    StationElapsedValue(
                        session = session,
                        wallClock = wallClock,
                        shouldTick = shouldTick,
                        frozenMillis = frozenMillis,
                        color = if (presentation.state in setOf(StationVisualState.Overtime, StationVisualState.StopFailed)) {
                            MaterialTheme.colorScheme.operationalDanger
                        } else if (presentation.state in setOf(StationVisualState.Starting, StationVisualState.Paused)) {
                            MaterialTheme.colorScheme.operationalWarning
                        } else {
                            MaterialTheme.colorScheme.operationalGood
                        },
                    )
                }
            }
            Text(
                startedLabel,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                style = MaterialTheme.typography.labelSmall,
            )
            Text(
                cleanupWorkflowMessage ?: when (presentation.state) {
                    StationVisualState.Starting ->
                        "Saved locally · sync pending. Play time uses the captured start."
                    StationVisualState.Overtime -> if (session?.isPackageBilling() == true) {
                        "Time is up. Add a paid extension or stop. Package price stays fixed."
                    } else {
                        "Booked time has ended. Stop when play finishes."
                    }
                    StationVisualState.Paused -> "Paused on the server. Play time is frozen; resume or stop when ready."
                    StationVisualState.Stopping -> if (
                        session?.legacyOriginalCapturedStopAt != null &&
                        session.legacyOriginalCapturedStopAt != session.endAt
                    ) {
                        "Original offline Stop is retained in the owner audit. Replay was adjusted to the authoritative server Start time."
                    } else {
                        "Stop is saved; session stays active until confirmed."
                    }
                    StationVisualState.StopFailed -> buildString {
                        append(
                            session?.lastError
                                ?: "Stop was not accepted. Check the connection and retry.",
                        )
                        if (
                            session?.legacyOriginalCapturedStopAt != null &&
                            session.legacyOriginalCapturedStopAt != session.endAt
                        ) {
                            append(
                                " Original offline Stop remains in the owner audit; " +
                                    "the queued replay time stays adjusted to the authoritative server Start.",
                            )
                        }
                    }
                    else -> if (session?.isPackageBilling() == true) {
                        "Booked package price is locked; added players and drinks are extra."
                    } else {
                        "Server calculates the final elapsed-time charge when stopped."
                    }
                },
                color = if (cleanupWorkflowMessage != null) {
                    MaterialTheme.colorScheme.operationalWarning
                } else if (presentation.state in setOf(StationVisualState.Overtime, StationVisualState.StopFailed)) {
                    MaterialTheme.colorScheme.operationalDanger
                } else {
                    MaterialTheme.colorScheme.onSurfaceVariant
                },
                style = MaterialTheme.typography.labelSmall,
                maxLines = if (
                    cleanupWorkflowMessage != null || presentation.state == StationVisualState.StopFailed ||
                    session?.legacyOriginalCapturedStopAt != session?.endAt
                ) 4 else 2,
                overflow = TextOverflow.Ellipsis,
            )
            sessionCustomerLabel(session).takeIf { showCustomerIdentity }?.let { customer ->
                RemoteSensitiveContent {
                    Text(
                        customer,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        style = MaterialTheme.typography.labelSmall,
                        maxLines = 2,
                        overflow = TextOverflow.Ellipsis,
                    )
                }
            }
            session?.let { running ->
                StationBillingValues(
                    session = running,
                    wallClock = wallClock,
                    shouldTick = shouldTick,
                    frozenMillis = frozenMillis,
                    presentationState = presentation.state,
                    combinedBillSnapshotMinor = combinedBillSnapshotMinor,
                )
                sessionAuthorityMessage(
                    running,
                    activeShiftId,
                    activeShiftServerConfirmed,
                    online,
                )?.let { ownership ->
                    Text(
                        ownership,
                        color = MaterialTheme.colorScheme.operationalWarning,
                        style = MaterialTheme.typography.labelSmall,
                        maxLines = 2,
                        overflow = TextOverflow.Ellipsis,
                    )
                }
            }
        }
        StationVisualState.PaymentDue,
        StationVisualState.PosLinked,
        StationVisualState.SendPending,
        StationVisualState.SendRejected,
        StationVisualState.CancellationRequired,
        -> {
            RemoteSensitiveContent {
                if (showPrimaryValue) {
                    NumericValue(
                        value = (combinedBillSnapshotMinor ?: session?.amountMinor ?: 0L).asRupees(),
                        color = if (presentation.state == StationVisualState.CancellationRequired) MaterialTheme.colorScheme.operationalDanger else MaterialTheme.colorScheme.onSurface,
                        style = MaterialTheme.typography.headlineMedium,
                    )
                }
                if (showPrimaryValue) {
                    Text(
                        if (presentation.state == StationVisualState.CancellationRequired) {
                            "Stopped · ${session?.billableMinutes ?: 0} min"
                        } else {
                            "Estimated combined bill · stopped ${session?.billableMinutes ?: 0} min"
                        },
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        style = MaterialTheme.typography.labelMedium,
                    )
                }
                sessionCustomerLabel(session)?.let { customer ->
                    Text(
                        customer,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        style = MaterialTheme.typography.labelSmall,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                    )
                }
                Text(
                    unbilledSessionDetail(presentation.state, session),
                    color = if (presentation.state == StationVisualState.SendRejected) MaterialTheme.colorScheme.operationalDanger else MaterialTheme.colorScheme.onSurfaceVariant,
                    style = MaterialTheme.typography.labelSmall,
                    maxLines = if (presentation.state == StationVisualState.SendRejected) 3 else 2,
                    overflow = TextOverflow.Ellipsis,
                )
                session?.let { ended ->
                    sessionAuthorityMessage(ended, activeShiftId)?.let { ownership ->
                        Text(
                            ownership,
                            color = MaterialTheme.colorScheme.operationalWarning,
                            style = MaterialTheme.typography.labelSmall,
                            maxLines = 2,
                            overflow = TextOverflow.Ellipsis,
                        )
                    }
                }
            }
        }
        StationVisualState.BillingMissing -> {
            Text(
                "Billing data unavailable",
                color = MaterialTheme.colorScheme.operationalDanger,
                style = MaterialTheme.typography.titleMedium,
                fontWeight = FontWeight.SemiBold,
            )
            Text(
                "This stopped session has no authoritative amount. It cannot be sent or voided safely.",
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                style = MaterialTheme.typography.labelSmall,
            )
            Text(
                cleanupWorkflowMessage
                    ?: "Refresh Gaming. If the amount remains missing, ask the protected owner to repair the source record.",
                color = MaterialTheme.colorScheme.operationalWarning,
                style = MaterialTheme.typography.labelSmall,
            )
        }
        StationVisualState.Unavailable -> {
            Text("Action unavailable", color = MaterialTheme.colorScheme.operationalDanger, fontWeight = FontWeight.SemiBold)
            Text("Refresh Gaming or ask a manager to review this station.", color = MaterialTheme.colorScheme.onSurfaceVariant, style = MaterialTheme.typography.labelSmall)
        }
    }
}

internal fun gamingActivePackageItemsSubtotalMinor(
    presentationState: StationVisualState,
    packageBilling: Boolean,
    currentAmountMinor: Long?,
    combinedBillSnapshotMinor: Long?,
): Long? {
    if (
        presentationState !in GAMING_ACTIVE_PACKAGE_SUBTOTAL_STATES ||
        !packageBilling || currentAmountMinor == null || combinedBillSnapshotMinor == null
    ) {
        return null
    }
    val itemAmount = try {
        Math.subtractExact(combinedBillSnapshotMinor, currentAmountMinor)
    } catch (_: ArithmeticException) {
        return null
    }
    return combinedBillSnapshotMinor.takeIf { itemAmount > 0L }
}

// Keep each clock subscription with its changing value so the station body
// can retain its static labels, customer details and ownership guidance.
@Composable
private fun StationElapsedValue(
    session: GameSession?,
    wallClock: State<Long>,
    shouldTick: Boolean,
    frozenMillis: Long,
    color: Color,
) {
    val elapsed = session?.let {
        elapsedMillis(it, if (shouldTick) wallClock.value else frozenMillis)
    } ?: 0L
    NumericValue(
        value = formatElapsed(elapsed),
        color = color,
        style = MaterialTheme.typography.headlineMedium,
    )
}

@Composable
private fun StationBillingValues(
    session: GameSession,
    wallClock: State<Long>,
    shouldTick: Boolean,
    frozenMillis: Long,
    presentationState: StationVisualState,
    combinedBillSnapshotMinor: Long?,
) {
    val packageBilling = session.isPackageBilling()
    val currentAmount = remember(session, wallClock, shouldTick, frozenMillis) {
        derivedStateOf(structuralEqualityPolicy()) {
            // A locked package price never depends on the clock. An hourly
            // estimate only needs to recompose when its rounded value changes.
            val nowMillis = if (shouldTick && !packageBilling) wallClock.value else frozenMillis
            estimatedCurrentAmountMinor(session, nowMillis)
        }
    }.value
    if (currentAmount != null) {
        Text(
            if (packageBilling) {
                "Booked package · ${currentAmount.asRupees()}"
            } else {
                "Estimated now · ${currentAmount.asRupees()}"
            },
            color = MaterialTheme.colorScheme.onSurface,
            style = MaterialTheme.typography.titleSmall,
            fontWeight = FontWeight.SemiBold,
        )
    }
    gamingActivePackageItemsSubtotalMinor(
        presentationState = presentationState,
        packageBilling = packageBilling,
        currentAmountMinor = currentAmount,
        combinedBillSnapshotMinor = combinedBillSnapshotMinor,
    )?.let { subtotalMinor ->
        RemoteSensitiveContent {
            Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
                Text(
                    "Current booked + items subtotal · ${subtotalMinor.asRupees()}",
                    color = MaterialTheme.colorScheme.onSurface,
                    style = MaterialTheme.typography.titleSmall,
                    fontWeight = FontWeight.SemiBold,
                    modifier = Modifier.testTag("gaming-active-package-subtotal"),
                )
                Text(
                    "Added players/controllers are separate",
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    style = MaterialTheme.typography.labelSmall,
                    modifier = Modifier.testTag(
                        "gaming-active-package-subtotal-qualifier",
                    ),
                )
            }
        }
    }
}

internal fun stationPresentation(
    station: Station,
    session: GameSession?,
    nowMillis: Long,
    hasActiveAddons: Boolean = false,
): StationPresentation {
    if (session?.localState == GamingSessionState.SEND_PENDING && session.orderId != null) {
        return StationPresentation(StationVisualState.SendPending, "Loading POS bill", UiTone.Information, Icons.Filled.CloudUpload)
    }
    if (session == null) {
        return if (station.isActive) {
            StationPresentation(StationVisualState.Available, "Available", UiTone.Success, Icons.Filled.CheckCircle)
        } else {
            StationPresentation(StationVisualState.Disabled, "Disabled", UiTone.Neutral, Icons.Filled.Block)
        }
    }
    if (session.status == "start_failed") {
        return if (session.requiresProtectedStartReview()) {
            StationPresentation(StationVisualState.StartFailed, "Owner review", UiTone.Danger, Icons.Filled.Warning)
        } else {
            StationPresentation(StationVisualState.StartFailed, "Start failed", UiTone.Danger, Icons.Filled.Error)
        }
    }
    if (session.status == "starting") {
        return StationPresentation(
            StationVisualState.Starting,
            "Pending sync",
            UiTone.Warning,
            Icons.Filled.CloudUpload,
        )
    }
    if (session.status == "ended" && session.orderId == null) {
        if (session.amountMinor == null) {
            return StationPresentation(
                StationVisualState.BillingMissing,
                "Billing missing",
                UiTone.Danger,
                Icons.Filled.Error,
            )
        }
        if (session.amountMinor <= 0L && !hasActiveAddons) {
            return StationPresentation(
                StationVisualState.CancellationRequired,
                "Needs review",
                UiTone.Danger,
                Icons.Filled.Error,
            )
        }
        if (session.localState == "send_pending") {
            return StationPresentation(StationVisualState.SendPending, "Sending", UiTone.Information, Icons.Filled.CloudUpload)
        }
        if (session.localState == "send_rejected") {
            return StationPresentation(StationVisualState.SendRejected, "Send failed", UiTone.Danger, Icons.Filled.Error)
        }
        return StationPresentation(StationVisualState.PaymentDue, "Payment due", UiTone.Warning, Icons.Filled.Payments)
    }
    if (session.status == "ended" && session.orderId != null) {
        return StationPresentation(
            StationVisualState.PosLinked,
            "In POS review",
            UiTone.Warning,
            Icons.Filled.Payments,
        )
    }
    if (session.status == "stopping") {
        return StationPresentation(StationVisualState.Stopping, "Stopping", UiTone.Information, Icons.Filled.CloudUpload)
    }
    if (
        session.localState == GamingSessionState.STOP_REJECTED &&
        session.status in setOf("active", "paused")
    ) {
        return StationPresentation(StationVisualState.StopFailed, "Stop failed", UiTone.Danger, Icons.Filled.Error)
    }
    if (session.status == "paused") {
        return StationPresentation(StationVisualState.Paused, "Paused", UiTone.Warning, Icons.Filled.PauseCircle)
    }
    if (session.status == "active") {
        val overtime = session.timerEndsAt?.let {
            runCatching { Instant.parse(it).toEpochMilli() < nowMillis }.getOrDefault(false)
        } ?: false
        return if (overtime) {
            StationPresentation(StationVisualState.Overtime, "Overtime", UiTone.Danger, Icons.Filled.Warning)
        } else {
            StationPresentation(StationVisualState.Active, "Active", UiTone.Success, Icons.Filled.PlayArrow)
        }
    }
    return StationPresentation(StationVisualState.Unavailable, "Unavailable", UiTone.Danger, Icons.Filled.Error)
}

internal const val CROSS_TERMINAL_PAYMENT_GUIDANCE =
    "This payment belongs to another terminal. Finish it there while its source shift is open. " +
        "After that source shift closes, ask the protected owner to reconcile it into a current POS shift."

internal fun gamingSessionActionsEnabled(
    canWrite: Boolean,
    actionInProgress: Boolean,
    lastError: String?,
): Boolean = canWrite && !actionInProgress && gamingCleanupWorkflowMessageOrNull(lastError) == null

internal fun unbilledSessionDetail(state: StationVisualState, session: GameSession?): String {
    gamingCleanupWorkflowMessageOrNull(session?.lastError)?.let { return it }
    return when (state) {
        StationVisualState.PaymentDue,
        StationVisualState.SendPending,
        StationVisualState.SendRejected,
        -> if (session?.hasUnverifiedLegacyBillingMode() == true) {
            "Older session · billing mode unverified. The server amount is retained and POS excludes package benefits."
        } else when (state) {
            StationVisualState.SendPending -> "POS handoff saved and waiting for confirmation."
            StationVisualState.SendRejected -> session?.lastError?.takeIf(String::isNotBlank)
                ?: "POS refused the handoff. Check the shift and connection, then retry."
            else -> "Send to POS or Void this unpaid session here before starting again."
        }
        StationVisualState.CancellationRequired -> "No billable amount. Cancel with a reason before reuse."
        StationVisualState.PosLinked -> "Owner Gaming Void review is available from this linked unpaid POS bill."
        else -> "Review this session before continuing."
    }
}

internal fun sessionCustomerLabel(session: GameSession?): String? {
    val name = session?.customerName?.trim().orEmpty()
    val phone = session?.customerPhone?.trim().orEmpty()
    return when {
        name.isNotEmpty() && phone.isNotEmpty() -> "$name · $phone"
        name.isNotEmpty() -> name
        phone.isNotEmpty() -> phone
        else -> null
    }
}

@Composable
private fun GamingQueueDialog(
    title: String,
    detail: String,
    sessions: List<GameSession>,
    stations: List<Station>,
    activeShiftId: String?,
    pendingBillSnapshotMinor: (GameSession) -> Long,
    actionLabel: (GameSession) -> String,
    actionEnabled: (GameSession) -> Boolean,
    actionDisabledReason: (GameSession) -> String? = { null },
    actionIntent: ActionIntent,
    busyStationId: String?,
    onDismiss: () -> Unit,
    onSelect: (GameSession) -> Unit,
) {
    AlertDialog(
        onDismissRequest = onDismiss,
        containerColor = MaterialTheme.colorScheme.surfaceContainerHigh,
        shape = Radius.shapeLg,
        // Never impose a minimum wider than the available tablet content.
        // AlertDialog still uses its platform width on large screens while a
        // small tablet can safely contract the queue instead of clipping it.
        modifier = Modifier.widthIn(max = 720.dp).fillMaxWidth(),
        title = { Text(title, color = MaterialTheme.colorScheme.onSurface) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(Spacing.md)) {
                Text(detail, color = MaterialTheme.colorScheme.onSurfaceVariant, style = MaterialTheme.typography.bodyMedium)
                LazyColumn(
                    Modifier.fillMaxWidth().heightIn(max = 460.dp),
                    verticalArrangement = Arrangement.spacedBy(Spacing.sm),
                ) {
                    items(sessions, key = GameSession::id) { session ->
                        val station = stations.firstOrNull { it.id == session.stationId }
                        Row(
                            Modifier.fillMaxWidth().clip(Radius.shapeMd).background(MaterialTheme.colorScheme.surface)
                                .border(1.dp, MaterialTheme.colorScheme.outlineVariant, Radius.shapeMd)
                                .padding(Spacing.md),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(Spacing.md),
                        ) {
                            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                                Text(
                                    station?.name ?: "Gaming session",
                                    color = MaterialTheme.colorScheme.onSurface,
                                    style = MaterialTheme.typography.labelLarge,
                                )
                                Text(
                                    "${session.billableMinutes ?: 0} min · " +
                                        "${pendingBillSnapshotMinor(session).asRupees()} estimated combined",
                                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                                    style = MaterialTheme.typography.labelSmall,
                                )
                                sessionCustomerLabel(session)?.let { customer ->
                                    Text(
                                        customer,
                                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                                        style = MaterialTheme.typography.labelSmall,
                                        maxLines = 1,
                                        overflow = TextOverflow.Ellipsis,
                                    )
                                }
                                sessionAuthorityMessage(session, activeShiftId)?.let { ownership ->
                                        Text(
                                            ownership,
                                            color = MaterialTheme.colorScheme.operationalWarning,
                                            style = MaterialTheme.typography.labelSmall,
                                        )
                                }
                                if (!actionEnabled(session)) {
                                    actionDisabledReason(session)?.let { reason ->
                                        Text(
                                            reason,
                                            color = MaterialTheme.colorScheme.operationalWarning,
                                            style = MaterialTheme.typography.labelSmall,
                                        )
                                    }
                                }
                            }
                            if (actionEnabled(session)) {
                                ErpButton(
                                    text = actionLabel(session),
                                    onClick = { onSelect(session) },
                                    intent = actionIntent,
                                    enabled = busyStationId == null,
                                    busy = busyStationId == session.stationId,
                                )
                            }
                        }
                    }
                }
            }
        },
        confirmButton = {},
        dismissButton = { TextButton(onClick = onDismiss) { Text("Close") } },
    )
}

@Composable
private fun GamingAddonPickerDialog(
    items: List<MenuItemEntity>,
    onDismiss: () -> Unit,
    onSelect: (MenuItemEntity) -> Unit,
) {
    AlertDialog(
        onDismissRequest = onDismiss,
        containerColor = MaterialTheme.colorScheme.surfaceContainerHigh,
        shape = Radius.shapeLg,
        title = { Text("Add session items") },
        text = {
            if (items.isEmpty()) {
                DesignedEmptyState(
                    title = "No available items",
                    body = "Refresh the menu or ask a manager to enable a drink or snack product.",
                    icon = Icons.Filled.RestaurantMenu,
                )
            } else {
                LazyColumn(
                    Modifier.fillMaxWidth().heightIn(max = 440.dp),
                    verticalArrangement = Arrangement.spacedBy(Spacing.sm),
                ) {
                    items(items, key = MenuItemEntity::id) { item ->
                        Row(
                            Modifier.fillMaxWidth().clip(Radius.shapeMd)
                                .background(MaterialTheme.colorScheme.surface)
                                .border(1.dp, MaterialTheme.colorScheme.outlineVariant, Radius.shapeMd)
                                .padding(Spacing.sm),
                            horizontalArrangement = Arrangement.spacedBy(Spacing.sm),
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            Column(Modifier.weight(1f)) {
                                Text(item.name, color = MaterialTheme.colorScheme.onSurface, fontWeight = FontWeight.SemiBold)
                                Text(
                                    "${item.type.replaceFirstChar { it.titlecase(Locale.ROOT) }} · ${item.basePriceMinor.asRupees()}",
                                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                                    style = MaterialTheme.typography.labelSmall,
                                )
                            }
                            ErpButton(
                                text = "Choose",
                                onClick = { onSelect(item) },
                                intent = ActionIntent.Secondary,
                            )
                        }
                    }
                }
            }
        },
        confirmButton = {},
        dismissButton = { TextButton(onClick = onDismiss) { Text("Close") } },
    )
}

@Composable
internal fun GamingAddonReviewDialog(
    request: AddonReviewRequest,
    onDismiss: () -> Unit,
    onConfirm: () -> Unit,
) {
    val unitPriceMinor = configuredUnitPriceMinor(request.item, request.variant, request.modifiers)
    val totalMinor = Math.multiplyExact(unitPriceMinor, request.qty.toLong())
    AlertDialog(
        onDismissRequest = onDismiss,
        containerColor = MaterialTheme.colorScheme.surfaceContainerHigh,
        shape = Radius.shapeLg,
        title = { Text("Review item before adding") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(Spacing.sm)) {
                Text(
                    "No bill line is created until Confirm add is pressed.",
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    style = MaterialTheme.typography.bodySmall,
                )
                SectionCard(
                    title = request.item.name,
                    subtitle = "${request.stationName} · session ${request.session.id.take(8)}",
                ) {
                    Text("Quantity · ${request.qty}")
                    Text("Unit price · ${unitPriceMinor.asRupees()}")
                    Text("Total · ${totalMinor.asRupees()}", fontWeight = FontWeight.Bold)
                    Text(
                        "Modifiers · ${request.modifiers.joinToString { "${it.modifier.name} × ${it.qty}" }.ifBlank { "None" }}",
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                    request.variant?.let {
                        Text("Variant · ${it.name}", color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                    request.note?.trim()?.takeIf(String::isNotEmpty)?.let {
                        Text("Note · $it", color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                }
                Text(
                    "The immutable item ledger and Sync receipt prevent duplicate retry charges; the server rechecks current catalogue pricing.",
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    style = MaterialTheme.typography.labelSmall,
                )
            }
        },
        confirmButton = {
            ErpButton(text = "Confirm add · ${totalMinor.asRupees()}", onClick = onConfirm)
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}

@Composable
private fun GamingAddonReasonDialog(
    title: String,
    detail: String,
    confirmLabel: String,
    onDismiss: () -> Unit,
    onConfirm: (String) -> Unit,
) {
    var selectedReasonId by rememberSaveable(title) { mutableStateOf<String?>(null) }
    var customReason by rememberSaveable(title) { mutableStateOf("") }
    val reason = resolvedVoidReason(selectedReasonId, customReason)
    AlertDialog(
        onDismissRequest = onDismiss,
        containerColor = MaterialTheme.colorScheme.surfaceContainerHigh,
        shape = Radius.shapeLg,
        modifier = Modifier.widthIn(max = 600.dp).fillMaxWidth(0.92f)
            .statusBarsPadding().navigationBarsPadding().imePadding(),
        properties = gamingImeAwareDialogProperties,
        title = { Text(title) },
        text = {
            Column(
                Modifier.fillMaxWidth().heightIn(max = 440.dp).verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(Spacing.md),
            ) {
                Text(detail, color = MaterialTheme.colorScheme.onSurfaceVariant)
                VoidReasonInput(
                    selectedId = selectedReasonId,
                    customReason = customReason,
                    onPresetSelected = { selectedReasonId = it },
                    onCustomReasonChange = { customReason = it },
                    parentOwnsScrolling = true,
                )
            }
        },
        confirmButton = {
            ErpButton(
                text = confirmLabel,
                onClick = { onConfirm(reason) },
                enabled = reason.length in 3..500,
                intent = ActionIntent.Destructive,
            )
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Not now") } },
    )
}

@Composable
private fun GamingSessionAddonSummary(
    session: GameSession,
    addons: List<GamingSessionAddonUi>,
    actionsEnabled: Boolean,
    onVoid: (GamingSessionAddonUi) -> Unit,
    onReviewRejected: (String) -> Unit,
) {
    Column(
        Modifier.fillMaxWidth().padding(vertical = Spacing.xs),
        verticalArrangement = Arrangement.spacedBy(Spacing.xs),
    ) {
        val activeTotal = gamingSessionAddonBillableTotalMinor(addons)
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
            Text("Session items", color = MaterialTheme.colorScheme.onSurface, style = MaterialTheme.typography.labelLarge)
            Text(
                activeTotal.asRupees(),
                modifier = Modifier.testTag("gaming-session-items-subtotal"),
                color = MaterialTheme.colorScheme.onSurface,
                fontWeight = FontWeight.SemiBold,
            )
        }
        addons.forEach { addon ->
            val status = when {
                addon.voided -> "VOIDED"
                addon.localState == GamingSessionAddonActionState.REJECTED -> "REVIEW"
                addon.localState == GamingSessionAddonActionState.AMBIGUOUS -> "CHECKING"
                addon.localActionType == GamingSessionAddonActionType.VOID -> "VOID PENDING"
                addon.localState == GamingSessionAddonActionState.PENDING -> "SYNCING"
                else -> "SAVED"
            }
            val tone = when (status) {
                "VOIDED" -> UiTone.Neutral
                "REVIEW" -> UiTone.Danger
                "CHECKING", "VOID PENDING", "SYNCING" -> UiTone.Warning
                else -> UiTone.Success
            }
            Row(
                Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(Spacing.sm),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Column(Modifier.weight(1f)) {
                    Text(
                        "${addon.menuItemName} ×${addon.qty}",
                        color = if (addon.voided) MaterialTheme.colorScheme.onSurfaceVariant else MaterialTheme.colorScheme.onSurface,
                        style = MaterialTheme.typography.labelMedium,
                    )
                    Text(
                        if (addon.isRejectedLocalAdd()) {
                            "Not billable · ${addon.lineTotalMinor.asRupees()} requested"
                        } else {
                            addon.lineTotalMinor.asRupees()
                        },
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        style = MaterialTheme.typography.labelSmall,
                    )
                }
                OperationalStatusBadge(label = status, tone = tone)
                when {
                    addon.localState == GamingSessionAddonActionState.REJECTED && addon.actionId != null ->
                        TextButton(
                            onClick = { onReviewRejected(addon.actionId) },
                            enabled = actionsEnabled,
                        ) { Text("Review") }
                    !addon.voided && addon.localActionType != GamingSessionAddonActionType.VOID &&
                        session.orderId == null &&
                        session.status in setOf("starting", "active", "paused", "stopping", "ended") ->
                        TextButton(onClick = { onVoid(addon) }, enabled = actionsEnabled) { Text("Void") }
                }
            }
            addon.lastError?.takeIf(String::isNotBlank)?.let {
                Text(it, color = MaterialTheme.colorScheme.operationalDanger, style = MaterialTheme.typography.labelSmall)
            }
        }
    }
}

@Composable
private fun StopSessionDialog(
    request: StopRequest,
    onDismiss: () -> Unit,
    onConfirm: () -> Unit,
) {
    AlertDialog(
        onDismissRequest = onDismiss,
        containerColor = MaterialTheme.colorScheme.surfaceContainerHigh,
        shape = Radius.shapeLg,
        title = { Text("Stop ${request.station.name}?") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(Spacing.sm)) {
                Text(
                    "This ends billable time. The server will calculate the final duration and amount, then the " +
                        "station will remain blocked until the session is sent to POS or voided.",
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
                Text(
                    "If the tablet is temporarily offline, the stop request is saved and shown as pending until sync completes.",
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    style = MaterialTheme.typography.labelSmall,
                )
            }
        },
        confirmButton = {
            ErpButton(
                text = "Stop & calculate",
                onClick = onConfirm,
                intent = ActionIntent.Destructive,
                leadingIcon = Icons.Filled.StopCircle,
            )
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Keep running") } },
    )
}

@Composable
private fun GamingNotificationFocusBanner(
    sessionStillActive: Boolean,
    stationName: String?,
    onDismiss: () -> Unit,
) {
    OperationalBanner(
        title = if (sessionStillActive) "Session alert · ${stationName ?: "Gaming station"}" else "Session alert resolved",
        detail = if (sessionStillActive) {
            "Review the highlighted station, then stop it explicitly when play finishes."
        } else {
            "This session may already have been stopped on another tablet."
        },
        tone = if (sessionStillActive) UiTone.Warning else UiTone.Neutral,
        icon = if (sessionStillActive) Icons.Filled.Warning else Icons.Filled.CheckCircle,
        modifier = Modifier.semantics { liveRegion = LiveRegionMode.Polite },
    ) {
        TextButton(onClick = onDismiss) { Text("Clear") }
    }
}

/**
 * Owns the ticking Void-policy read so the open review updates at 30 minutes
 * without invalidating the board, dial, editors, or station list every second.
 */
@Composable
internal fun SessionVoidReviewDialog(
    session: GameSession,
    stationName: String,
    wallClock: State<Long>,
    activeAddons: List<SessionAddon> = emptyList(),
    eligibleTargets: List<PosTargetShift> = emptyList(),
    onDismiss: () -> Unit,
    onConfirm: (String, String?) -> Unit,
) {
    val nowMillis = wallClock.value
    CancelUnbilledSessionDialog(
        stationName = stationName,
        amountMinor = session.amountMinor ?: 0L,
        activeSession = session.status in setOf("active", "paused"),
        reasonRequired = session.requiresVoidReason(nowMillis),
        serverPlayElapsedMs = session.serverPlayElapsedMs
            ?: sessionPlayElapsedMillis(session, nowMillis),
        activeAddons = activeAddons,
        eligibleTargets = eligibleTargets,
        onDismiss = onDismiss,
        onConfirm = {},
        onConfirmWithTarget = onConfirm,
    )
}

@Composable
internal fun CancelUnbilledSessionDialog(
    stationName: String,
    amountMinor: Long,
    onDismiss: () -> Unit,
    onConfirm: (String) -> Unit,
    activeSession: Boolean = false,
    reasonRequired: Boolean = true,
    serverPlayElapsedMs: Long? = null,
    activeAddons: List<SessionAddon> = emptyList(),
    eligibleTargets: List<PosTargetShift> = emptyList(),
    postPosOwnerReview: Boolean = false,
    onConfirmWithTarget: ((String, String?) -> Unit)? = null,
) {
    var selectedReasonId by rememberSaveable(stationName) { mutableStateOf<String?>(null) }
    var customReason by rememberSaveable(stationName) { mutableStateOf("") }
    var customOwnerSize by remember(stationName) { mutableStateOf(IntSize.Zero) }
    var formViewportSize by remember(stationName) { mutableStateOf(IntSize.Zero) }
    val screenHeightDp = LocalConfiguration.current.screenHeightDp
    var selectedShiftId by rememberSaveable(stationName, activeAddons) { mutableStateOf<String?>(null) }
    val compactCustomLayout = useCompactVoidCustomLayout(selectedReasonId) && activeAddons.isEmpty()
    val contentMaxHeight = voidDialogBodyMaxHeight(screenHeightDp, compactCustomLayout)
    val normalized = resolvedVoidReason(selectedReasonId, customReason)
    val hasBillableAmount = amountMinor > 0L
    val actionLabel = "Void session"
    val canSubmit = (normalized.isNotEmpty() || !reasonRequired) &&
        (activeAddons.isEmpty() || eligibleTargets.any { it.shiftId == selectedShiftId })
    fun submit() {
        onConfirmWithTarget?.invoke(normalized, selectedShiftId) ?: onConfirm(normalized)
    }

    GamingVisibleWindowDialogFrame(
        onDismissRequest = onDismiss,
        title = "$actionLabel · $stationName",
        maxWidth = 600.dp,
        showFooter = !compactCustomLayout,
        adaptiveChrome = activeAddons.isNotEmpty(),
        minimumBodyHeightPx = customOwnerSize.height.takeIf { selectedReasonId == VOID_REASON_OTHER_ID } ?: 0,
        bodyHeightCap = contentMaxHeight,
        text = { bodyLayout ->
            if (compactCustomLayout) {
                VoidReasonInput(
                    selectedId = selectedReasonId,
                    customReason = customReason,
                    onPresetSelected = { selectedReasonId = it },
                    onCustomReasonChange = { customReason = it },
                    required = reasonRequired,
                    modifier = Modifier.heightIn(max = contentMaxHeight),
                    compactCustomLayout = true,
                    onExitCustomMode = { selectedReasonId = null },
                    compactCustomActions = {
                        TextButton(
                            onClick = onDismiss,
                            modifier = Modifier
                                .weight(1f)
                                .heightIn(min = 48.dp),
                        ) { Text("Keep session", maxLines = 1) }
                        ErpButton(
                            text = actionLabel,
                            onClick = ::submit,
                            enabled = canSubmit,
                            intent = ActionIntent.Destructive,
                            contentPadding = PaddingValues(horizontal = Spacing.sm),
                            modifier = Modifier.weight(1.15f),
                        )
                    },
                )
            } else {
                Column(
                    modifier = Modifier
                        .fillMaxWidth()
                        .then(
                            if (bodyLayout.scrollsChrome) Modifier else Modifier
                                .heightIn(max = contentMaxHeight)
                                .onSizeChanged { formViewportSize = it }
                                .testTag("gaming-void-form-viewport")
                                .verticalScroll(rememberScrollState()),
                        ),
                    verticalArrangement = Arrangement.spacedBy(Spacing.md),
                ) {
                    Text(
                        if (postPosOwnerReview) {
                            "Owner review of the exact unpaid POS bill. The Gaming charge is voided atomically; any consumed items stay on the same payable bill."
                        } else if (activeAddons.isNotEmpty()) {
                            val sessionState = if (activeSession) "mistaken" else "stopped"
                            "Void this $sessionState Gaming session while preserving its consumed items. " +
                                "Those items stay payable on a retained POS bill; the original session, amount, attendance, " +
                                "settlement, employee and reason stay in the audit trail."
                        } else if (activeSession) {
                            "Cancel this mistaken session without creating a POS bill. The original session, employee " +
                                "and Void decision stay in the audit trail. Use Stop and POS for actual customer play."
                        } else if (hasBillableAmount) {
                            "Void this ${amountMinor.asRupees()} stopped session before POS. The original amount, attendance, " +
                                "settlement, employee and reason stay in the audit trail. No POS bill is required."
                        } else {
                            "This session has no billable amount and cannot be sent to POS. Cancellation is still recorded in the audit trail."
                        },
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                    Text(
                        when {
                            postPosOwnerReview ->
                                "An Owner reason is required for the reviewed POS Gaming charge."
                            reasonRequired && serverPlayElapsedMs == null ->
                                "A reason is required because the exact played time is unavailable."
                            reasonRequired ->
                                "A reason is required after 30 minutes of played time."
                            else ->
                                "Reason is optional under 30 minutes. The server checks the exact played time again when you confirm."
                        },
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        style = MaterialTheme.typography.bodySmall,
                    )
                    VoidReasonInput(
                        selectedId = selectedReasonId,
                        customReason = customReason,
                        onPresetSelected = { selectedReasonId = it },
                        onCustomReasonChange = { customReason = it },
                        parentOwnsScrolling = true,
                        parentViewportSize = if (bodyLayout.scrollsChrome) bodyLayout.viewportSize else formViewportSize,
                        parentScrollOwnerIsFrame = bodyLayout.scrollsChrome,
                        onCustomOwnerSizeChanged = { customOwnerSize = it },
                        required = reasonRequired,
                    )
                    if (activeAddons.isNotEmpty()) {
                        Text(
                            "${activeAddons.size} consumed item${if (activeAddons.size == 1) "" else "s"} must remain payable. Choose the exact open shift that will own the retained bill.",
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                            style = MaterialTheme.typography.bodySmall,
                        )
                        eligibleTargets.forEach { target ->
                            OutlinedButton(
                                onClick = { selectedShiftId = target.shiftId },
                                modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp),
                                colors = ButtonDefaults.outlinedButtonColors(
                                    contentColor = if (selectedShiftId == target.shiftId) {
                                        MaterialTheme.colorScheme.primary
                                    } else MaterialTheme.colorScheme.onSurface,
                                ),
                            ) {
                                Text(
                                    "${target.terminalName} · ${target.openedByName}",
                                    maxLines = 2,
                                    overflow = TextOverflow.Ellipsis,
                                )
                            }
                        }
                    }
                }
            }
        },
        confirmButton = {
            if (!compactCustomLayout) {
                ErpButton(
                    text = actionLabel,
                    onClick = ::submit,
                    enabled = canSubmit,
                    intent = ActionIntent.Destructive,
                )
            }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Keep session") } },
    )
}

@Composable
private fun TransferSessionDialog(
    sourceName: String,
    targets: List<Station>,
    packages: List<GamingPackage>,
    onDismiss: () -> Unit,
    onSelect: (Station) -> Unit,
) {
    var selectedId by rememberSaveable(sourceName) { mutableStateOf<String?>(null) }
    val selected = targets.firstOrNull { it.id == selectedId }
    AlertDialog(
        containerColor = MaterialTheme.colorScheme.surfaceContainerHigh,
        shape = Radius.shapeLg,
        onDismissRequest = onDismiss,
        modifier = Modifier.widthIn(max = 600.dp).fillMaxWidth(0.92f),
        properties = DialogProperties(usePlatformDefaultWidth = false),
        title = { Text("Transfer · $sourceName") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(Spacing.md)) {
                Text(
                    "Choose an available station of the same type. The original rate, package, timer and shift stay unchanged.",
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
                if (targets.isEmpty()) {
                    DesignedEmptyState(
                        title = "No transfer target available",
                        body = "Finish or resolve another matching station, then refresh Gaming.",
                        icon = Icons.Filled.SwapHoriz,
                    )
                } else {
                    LazyColumn(
                        Modifier.fillMaxWidth().heightIn(max = 360.dp),
                        verticalArrangement = Arrangement.spacedBy(Spacing.sm),
                    ) {
                        items(targets, key = Station::id) { target ->
                            OutlinedButton(
                                onClick = { selectedId = target.id },
                                modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp),
                                colors = ButtonDefaults.outlinedButtonColors(
                                    containerColor = if (selectedId == target.id) MaterialTheme.colorScheme.secondaryContainer else MaterialTheme.colorScheme.surface,
                                    contentColor = MaterialTheme.colorScheme.onSurface,
                                ),
                            ) {
                                Text(
                                    "${target.name} · " +
                                        availableStationPricingDescription(target, packages),
                                )
                            }
                        }
                    }
                }
            }
        },
        confirmButton = {
            ErpButton(
                text = "Transfer session",
                onClick = { selected?.let(onSelect) },
                enabled = selected != null,
                leadingIcon = Icons.Filled.SwapHoriz,
            )
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}

@Composable
private fun PackageExtensionInlineReview(
    preview: InlinePackageExtensionPreview,
    error: String?,
    confirming: Boolean,
    pinActions: Boolean,
    onSelect: (String) -> Unit,
    onConfirm: () -> Unit,
    onCancel: () -> Unit,
) {
    val hasWorkspaceGlassScene = LocalWorkspaceGlassScene.current != null
    val selected = preview.extensions.firstOrNull { it.id == preview.selectedPackageId }
        ?: return
    val selectedSurcharge = extraControllerExtensionSurchargeMinor(
        extraControllers = preview.session.extraControllers,
        currentDurationMinutes = preview.session.timerMinutes ?: 0,
        extensionMinutes = selected.durationMinutes,
    )
    val incrementalTotal = runCatching {
        Math.addExact(selected.priceMinor, selectedSurcharge)
    }.getOrNull()
    val resultingTotal = incrementalTotal?.let { increment ->
        preview.session.amountMinor?.let { current ->
            runCatching { Math.addExact(current, increment) }.getOrNull()
        }
    }
    val choices = preview.extensions.map { extension ->
        val surcharge = extraControllerExtensionSurchargeMinor(
            extraControllers = preview.session.extraControllers,
            currentDurationMinutes = preview.session.timerMinutes ?: 0,
            extensionMinutes = extension.durationMinutes,
        )
        GamingDurationChoice(
            packageId = extension.id,
            minutes = extension.durationMinutes,
            totalMinor = runCatching { Math.addExact(extension.priceMinor, surcharge) }
                .getOrDefault(extension.priceMinor),
        )
    }
    val reviewBody: @Composable () -> Unit = {
        Text("ADD PAID TIME", color = MaterialTheme.colorScheme.onPrimaryContainer, style = MaterialTheme.typography.labelSmall)
        Text("Review extension", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
        // The elapsed ring is the session's permanent instrument. Paid
        // extensions are explicit review choices beside it; drawing a
        // second dial here made the timer look replaceable and duplicated
        // the hero geometry during a money action.
        Column(
            Modifier.fillMaxWidth(),
            verticalArrangement = Arrangement.spacedBy(Spacing.xs),
        ) {
            choices.forEach { choice ->
                FilterChip(
                    selected = choice.packageId == selected.id,
                    onClick = { onSelect(choice.packageId) },
                    label = {
                        Text("Add ${choice.minutes} min · ${choice.totalMinor.asRupees()}")
                    },
                    modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp),
                    colors = gamingPackageChipColors(),
                )
            }
        }
        Row(
            Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
        ) {
            Column {
                Text("Added time", color = MaterialTheme.colorScheme.onSurfaceVariant, style = MaterialTheme.typography.labelSmall)
                Text("+${selected.durationMinutes} min", fontWeight = FontWeight.Bold)
            }
            Column(horizontalAlignment = Alignment.End) {
                Text("Incremental charge", color = MaterialTheme.colorScheme.onSurfaceVariant, style = MaterialTheme.typography.labelSmall)
                Text(incrementalTotal?.asRupees() ?: "Unavailable", fontWeight = FontWeight.Bold)
            }
        }
        Text(
            "Selecting a duration only updates this review. No time or charge is added until Confirm extension.",
            color = MaterialTheme.colorScheme.onSurfaceVariant,
            style = MaterialTheme.typography.labelSmall,
        )
    }
    val reviewActions: @Composable () -> Unit = {
        Row(
            Modifier.fillMaxWidth().testTag("gaming-extension-actions"),
            horizontalArrangement = Arrangement.spacedBy(Spacing.sm),
        ) {
            ErpButton(
                text = "Cancel",
                onClick = onCancel,
                intent = ActionIntent.Secondary,
                enabled = !confirming,
                modifier = Modifier.weight(1f),
            )
            ErpButton(
                text = "Confirm extension",
                onClick = onConfirm,
                enabled = error == null && resultingTotal != null && !confirming,
                busy = confirming,
                leadingIcon = Icons.Filled.Add,
                modifier = Modifier.weight(1f),
            )
        }
    }
    val reviewFooter: @Composable () -> Unit = {
        Column(
            Modifier.fillMaxWidth(),
            verticalArrangement = Arrangement.spacedBy(Spacing.xs),
        ) {
            Text(
                "Resulting booked total · ${resultingTotal?.asRupees() ?: "Unavailable"}",
                color = MaterialTheme.colorScheme.onPrimaryContainer,
                style = MaterialTheme.typography.titleMedium,
                fontWeight = FontWeight.Bold,
                modifier = Modifier.testTag("gaming-extension-resulting-total"),
            )
            error?.let {
                Text(
                    it,
                    color = MaterialTheme.colorScheme.operationalDanger,
                    style = MaterialTheme.typography.labelMedium,
                    modifier = Modifier.testTag("gaming-extension-review-error"),
                )
            }
            reviewActions()
        }
    }
    Surface(
        color = if (hasWorkspaceGlassScene) Color.Transparent else MaterialTheme.colorScheme.surfaceContainerHigh,
        contentColor = MaterialTheme.colorScheme.onSurface,
        shape = Radius.shapeLg,
        border = BorderStroke(1.dp, MaterialTheme.colorScheme.primary.copy(alpha = 0.35f)),
        modifier = Modifier.fillMaxWidth()
            .then(if (pinActions) Modifier.fillMaxHeight() else Modifier)
            .clip(Radius.shapeLg)
            .then(
                if (hasWorkspaceGlassScene) Modifier.gamingGlass(
                    WorkspaceGlassRole.PANEL,
                    Radius.shapeLg,
                ) else Modifier,
            )
            .testTag("gaming-extension-preview"),
    ) {
        if (pinActions) {
            Column(
                Modifier.fillMaxSize().padding(Spacing.md),
                verticalArrangement = Arrangement.spacedBy(Spacing.sm),
            ) {
                Column(
                    Modifier.fillMaxWidth().then(
                        if (pinActions) Modifier.weight(1f) else Modifier.heightIn(max = 180.dp),
                    ).verticalScroll(rememberScrollState()),
                    verticalArrangement = Arrangement.spacedBy(Spacing.sm),
                    horizontalAlignment = Alignment.CenterHorizontally,
                ) {
                    reviewBody()
                }
                reviewFooter()
            }
        } else {
            Column(
                Modifier.padding(Spacing.md),
                verticalArrangement = Arrangement.spacedBy(Spacing.sm),
                horizontalAlignment = Alignment.CenterHorizontally,
            ) {
                reviewBody()
                reviewFooter()
            }
        }
    }
}

@Composable
private fun PackageExtensionDialog(
    extensions: List<GamingPackage>,
    extraControllers: Int,
    currentDurationMinutes: Int,
    onDismiss: () -> Unit,
    onSelect: (GamingPackage) -> Unit,
) {
    var selectedId by rememberSaveable { mutableStateOf<String?>(null) }
    val selected = extensions.firstOrNull { it.id == selectedId }
    val selectedSurcharge = selected?.let {
        extraControllerExtensionSurchargeMinor(
            extraControllers = extraControllers,
            currentDurationMinutes = currentDurationMinutes,
            extensionMinutes = it.durationMinutes,
        )
    } ?: 0L
    val selectedTotal = selected?.let { it.priceMinor + selectedSurcharge }
    AlertDialog(
        containerColor = MaterialTheme.colorScheme.surfaceContainerHigh,
        shape = Radius.shapeLg,
        onDismissRequest = onDismiss,
        modifier = Modifier.widthIn(max = 600.dp).fillMaxWidth(0.92f),
        properties = DialogProperties(usePlatformDefaultWidth = false),
        title = { Text("Add paid time") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(Spacing.md)) {
                Text(
                    "This adds a priced extension to the package total. It does not replace the existing package.",
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
                LazyColumn(
                    Modifier.fillMaxWidth().heightIn(max = 360.dp),
                    verticalArrangement = Arrangement.spacedBy(Spacing.sm),
                ) {
                    items(extensions, key = GamingPackage::id) { extension ->
                        OutlinedButton(
                            onClick = { selectedId = extension.id },
                            modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp),
                            colors = ButtonDefaults.outlinedButtonColors(
                                containerColor = if (selectedId == extension.id) MaterialTheme.colorScheme.secondaryContainer else MaterialTheme.colorScheme.surface,
                                contentColor = MaterialTheme.colorScheme.onSurface,
                            ),
                        ) {
                            val surcharge = extraControllerExtensionSurchargeMinor(
                                extraControllers = extraControllers,
                                currentDurationMinutes = currentDurationMinutes,
                                extensionMinutes = extension.durationMinutes,
                            )
                            Text(
                                "${extension.name} · ${extension.durationMinutes} min · " +
                                    "${(extension.priceMinor + surcharge).asRupees()} total",
                            )
                        }
                    }
                }
                if (extraControllers > 0) {
                    Text(
                        "Selected extension: ${selected?.priceMinor?.asRupees() ?: "—"} base + " +
                            "${selectedSurcharge.asRupees()} controller surcharge. " +
                            "The controller charge shown is only the increase needed for the " +
                                "session's new total duration; already-paid time is not charged again.",
                        color = MaterialTheme.colorScheme.operationalWarning,
                        style = MaterialTheme.typography.labelSmall,
                    )
                }
            }
        },
        confirmButton = {
            ErpButton(
                text = selectedTotal?.let { "Add · ${it.asRupees()}" } ?: "Choose extension",
                onClick = { selected?.let(onSelect) },
                enabled = selected != null,
                leadingIcon = Icons.Filled.Add,
            )
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}

@Composable
@OptIn(ExperimentalLayoutApi::class)
private fun GamingVisibleWindowDialogFrame(
    onDismissRequest: () -> Unit,
    title: String,
    maxWidth: Dp = 640.dp,
    showFooter: Boolean = true,
    adaptiveChrome: Boolean = false,
    minimumBodyHeightPx: Int = 0,
    bodyHeightCap: Dp = Dp.Unspecified,
    text: @Composable (GamingDialogBodyLayout) -> Unit,
    confirmButton: @Composable () -> Unit,
    dismissButton: @Composable () -> Unit,
) {
    val hasWorkspaceGlassScene = LocalWorkspaceGlassScene.current != null
    Dialog(onDismissRequest = onDismissRequest, properties = gamingImeAwareDialogProperties) {
        val view = LocalView.current
        val density = LocalDensity.current
        val boundsState = remember(view) { LegacyRecoveryBoundsState() }
        fun sampleVisibleBounds(): IntRect? {
            if (!view.isAttachedToWindow) return null
            val frame = android.graphics.Rect()
            view.getWindowVisibleDisplayFrame(frame)
            val origin = IntArray(2)
            view.getLocationOnScreen(origin)
            return legacyRecoveryVisibleBounds(
                visibleFrame = IntRect(frame.left, frame.top, frame.right, frame.bottom),
                rootOriginX = origin[0],
                rootOriginY = origin[1],
                rootWidth = view.width,
                rootHeight = view.height,
            )
        }
        DisposableEffect(view) {
            // Compose 1.7 floating-dialog IME insets can omit the dialog's
            // screen offset. Android's visible frame includes the real IME
            // and system-bar bounds. Sample both frame and origin immediately
            // before draw because WindowManager can relocate this full-height
            // root without dispatching another global layout.
            val listener = android.view.ViewTreeObserver.OnPreDrawListener {
                boundsState.refreshBeforeDraw(sampleVisibleBounds())
            }
            view.viewTreeObserver.addOnPreDrawListener(listener)
            boundsState.refreshBeforeDraw(sampleVisibleBounds())
            onDispose {
                val observer = view.viewTreeObserver
                if (observer.isAlive) observer.removeOnPreDrawListener(listener)
            }
        }
        Box(Modifier.fillMaxSize()) {
            // A sibling backdrop never participates in a field/scroll gesture.
            Box(Modifier.matchParentSize().pointerInput(onDismissRequest) {
                detectTapGestures { onDismissRequest() }
            })
            boundsState.visibleBounds?.let { bounds ->
                Box(
                    modifier = Modifier
                        .absoluteOffset(
                            with(density) { bounds.left.toDp() },
                            with(density) { bounds.top.toDp() },
                        )
                        .size(
                            with(density) { bounds.width.toDp() },
                            with(density) { bounds.height.toDp() },
                        )
                        .padding(Spacing.md),
                    contentAlignment = Alignment.Center,
                ) {
                    Surface(
                        modifier = Modifier.widthIn(max = maxWidth).fillMaxWidth()
                            .clip(Radius.shapeLg)
                            .then(
                                if (hasWorkspaceGlassScene) Modifier.gamingModalGlass(
                                    Radius.shapeLg,
                                ) else Modifier,
                            )
                            .semantics { paneTitle = title },
                        color = if (hasWorkspaceGlassScene) Color.Transparent else MaterialTheme.colorScheme.surfaceContainerHigh,
                        contentColor = MaterialTheme.colorScheme.onSurface,
                        shape = Radius.shapeLg,
                    ) {
                        GamingDialogFrameContent(
                            title = title, showFooter = showFooter, adaptiveChrome = adaptiveChrome,
                            minimumBodyHeightPx = minimumBodyHeightPx, bodyHeightCap = bodyHeightCap,
                            text = text, confirmButton = confirmButton, dismissButton = dismissButton,
                        )
                    }
                }
            }
        }
    }
}

internal data class GamingDialogBodyLayout(val viewportSize: IntSize, val scrollsChrome: Boolean)

@Composable
@OptIn(ExperimentalLayoutApi::class)
internal fun GamingDialogFrameContent(
    title: String,
    showFooter: Boolean = true,
    adaptiveChrome: Boolean = false,
    minimumBodyHeightPx: Int = 0,
    bodyHeightCap: Dp = Dp.Unspecified,
    text: @Composable (GamingDialogBodyLayout) -> Unit,
    confirmButton: @Composable () -> Unit,
    dismissButton: @Composable () -> Unit,
) {
    var bodyViewport by remember { mutableStateOf(IntSize.Zero) }
    var outerViewport by remember { mutableStateOf(IntSize.Zero) }
    val scroll = rememberScrollState()
    BoxWithConstraints {
        val density = LocalDensity.current
        var titleHeight by remember(constraints.maxWidth, density.density, density.fontScale, title) {
            mutableStateOf<Int?>(null)
        }
        var footerHeight by remember(constraints.maxWidth, density.density, density.fontScale, showFooter) {
            mutableStateOf<Int?>(null)
        }
        val padding = with(density) { Spacing.xl.roundToPx() * 2 }
        val gaps = with(density) { Spacing.lg.roundToPx() * if (showFooter) 2 else 1 }
        val cap = if (bodyHeightCap == Dp.Unspecified) Int.MAX_VALUE else with(density) { bodyHeightCap.roundToPx() }
        val capacity = if (constraints.hasBoundedHeight) gamingPinnedBodyCapacityPx(
            constraints.maxHeight, titleHeight, if (showFooter) footerHeight else 0, padding, gaps, cap,
        ) else null
        // Capacity always describes the pinned layout, including while chrome scrolls.
        val scrollChrome = adaptiveChrome &&
            gamingDialogBodyFit(capacity, minimumBodyHeightPx) == GamingDialogBodyFit.ScrollChrome
        Column(
            Modifier.padding(Spacing.xl).then(
                if (scrollChrome) Modifier
                    .heightIn(max = with(density) { (constraints.maxHeight - padding).coerceAtLeast(0).toDp() })
                    .onSizeChanged { outerViewport = it }
                    .testTag("gaming-dialog-scroll-viewport")
                    .verticalScroll(scroll)
                else Modifier,
            ),
            verticalArrangement = Arrangement.spacedBy(Spacing.lg),
        ) {
            Text(title, style = MaterialTheme.typography.headlineSmall,
                modifier = Modifier.layout { measurable, limits ->
                    val measured = measurable.measure(limits)
                    titleHeight = measured.height
                    layout(measured.width, measured.height) { measured.placeRelative(0, 0) }
                }.testTag("gaming-dialog-title"))
            Box(
                if (scrollChrome) Modifier else Modifier.weight(1f, fill = false)
                    .onSizeChanged { bodyViewport = it },
            ) {
                text(GamingDialogBodyLayout(if (scrollChrome) outerViewport else bodyViewport, scrollChrome))
            }
            if (showFooter) {
                FlowRow(
                    modifier = Modifier.fillMaxWidth().layout { measurable, limits ->
                        val measured = measurable.measure(limits)
                        footerHeight = measured.height
                        layout(measured.width, measured.height) { measured.placeRelative(0, 0) }
                    }
                        .testTag("gaming-dialog-footer"),
                    horizontalArrangement = Arrangement.spacedBy(Spacing.sm, Alignment.End),
                    verticalArrangement = Arrangement.spacedBy(Spacing.sm),
                ) {
                    dismissButton()
                    confirmButton()
                }
            }
        }
    }
}

@Composable
internal fun LegacyPackageResolutionDialog(
    session: GameSession,
    stationName: String,
    requiresOwnerStepUp: Boolean,
    onDismiss: () -> Unit,
    onConfirm: (
        resolution: String,
        referenceOrderId: String?,
        reason: String,
        ownerEmail: String?,
        ownerPassword: String?,
    ) -> Unit,
) {
    val noCapturedStop = session.endAt == null
    val exactAttemptLocked = session.legacyResolutionAttemptState in setOf(
        GamingLegacyResolutionAttemptState.PENDING,
        GamingLegacyResolutionAttemptState.AMBIGUOUS,
    )
    var resolution by rememberSaveable(session.id) {
        mutableStateOf(
            session.legacyResolution
                ?: GamingLegacyResolution.SERVER_SESSION_RECOVERED.takeIf {
                    !noCapturedStop
                }.orEmpty(),
        )
    }
    var referenceOrderId by rememberSaveable(session.id) {
        mutableStateOf(session.legacyResolutionReferenceOrderId.orEmpty())
    }
    var reason by rememberSaveable(session.id) {
        mutableStateOf(session.legacyResolutionReason.orEmpty())
    }
    var ownerEmail by rememberSaveable(session.id) { mutableStateOf("") }
    // Passwords must never enter SavedState/Bundle. They live only for this
    // composition and are cleared before dismiss or submit callbacks run.
    var ownerPassword by remember(session.id) { mutableStateOf("") }
    val effectiveReference = referenceOrderId.trim().takeIf {
        resolution == GamingLegacyResolution.MANUAL_BILL_RECORDED && it.isNotEmpty()
    }
    val inputError = legacyResolutionInputError(resolution, effectiveReference, reason)
    val ownerStepUpReady = !requiresOwnerStepUp ||
        (ownerEmail.trim().isNotEmpty() && ownerPassword.isNotEmpty())
    val dismissSecurely = {
        ownerPassword = ""
        onDismiss()
    }

    GamingVisibleWindowDialogFrame(
        onDismissRequest = dismissSecurely,
        title = "Resolve rejected gaming start",
        text = {
            Column(
                Modifier.fillMaxWidth().heightIn(max = 560.dp).verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(Spacing.md),
            ) {
                if (exactAttemptLocked) {
                    Text(
                        "The exact saved decision is locked because the previous response may have committed. " +
                            "Retrying uses the same request and cannot create a second receipt. " +
                            if (requiresOwnerStepUp) {
                                "The same protected owner who made the first attempt must approve this retry."
                            } else {
                                ""
                            },
                        color = MaterialTheme.colorScheme.operationalWarning,
                        style = MaterialTheme.typography.labelSmall,
                    )
                }
                OperationalBanner(
                    title = if (requiresOwnerStepUp) {
                        "Protected-owner approval required"
                    } else {
                        "Protected-owner audit required"
                    },
                    detail = if (session.lastError == LEGACY_PACKAGE_START_REVIEW_ERROR) {
                        "$stationName retained an older package start whose tap-time price cannot be trusted. " +
                            "The tablet could not confirm whether that Start reached the server. " +
                            "Recover the accepted server Start first when play may have happened. Otherwise verify a distinct paid POS order or confirm that play never began. Never bill from the current package price."
                    } else if (noCapturedStop) {
                        "$stationName has no captured Stop timestamp, and the tablet could not confirm whether its saved Start reached the server. " +
                            "Probe for the exact accepted Start if play may have begun. Otherwise explicitly confirm no play or link the distinct paid POS order. " +
                            "The station stays blocked until the server returns an audit receipt."
                    } else {
                        "$stationName retained Start and Stop evidence, but the server rejected the start. " +
                            "Recover the exact accepted server Start so the saved Stop can replay. Use manual bill only for an existing paid order, or confirm no play only after owner verification. The station stays blocked until the server returns an audit receipt."
                    },
                    tone = UiTone.Danger,
                    icon = Icons.Filled.Warning,
                )
                if (requiresOwnerStepUp) {
                    OperationalBanner(
                        title = "Approve without changing accounts",
                        detail = "The staff workspace and saved action stay open. Enter a protected owner's credentials for this one audited decision; they are not saved and will not replace the signed-in staff account.",
                        tone = UiTone.Warning,
                        icon = Icons.Filled.Visibility,
                    )
                    OutlinedTextField(
                        value = ownerEmail,
                        onValueChange = { ownerEmail = it.take(254) },
                        label = { Text("Protected-owner email") },
                        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Email),
                        singleLine = true,
                        modifier = Modifier.fillMaxWidth().semantics {
                            contentDescription = "Protected owner approval email"
                        },
                    )
                    OutlinedTextField(
                        value = ownerPassword,
                        onValueChange = { ownerPassword = it.take(256) },
                        label = { Text("Protected-owner password") },
                        visualTransformation = PasswordVisualTransformation(),
                        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password),
                        singleLine = true,
                        modifier = Modifier.fillMaxWidth().semantics {
                            contentDescription = "Protected owner approval password"
                        },
                    )
                }
                session.legacyResolutionError?.takeIf(String::isNotBlank)?.let { failure ->
                    Text(
                        "Previous attempt: $failure",
                        color = MaterialTheme.colorScheme.operationalDanger,
                        style = MaterialTheme.typography.labelSmall,
                    )
                }
                Text(
                    "Choose one audited recovery path",
                    style = MaterialTheme.typography.labelLarge,
                    color = MaterialTheme.colorScheme.onSurface,
                )
                Column(
                    modifier = Modifier.fillMaxWidth(),
                    verticalArrangement = Arrangement.spacedBy(Spacing.sm),
                ) {
                    FilterChip(
                        selected = resolution == GamingLegacyResolution.SERVER_SESSION_RECOVERED,
                        onClick = {
                            resolution = GamingLegacyResolution.SERVER_SESSION_RECOVERED
                            referenceOrderId = ""
                        },
                        enabled = !exactAttemptLocked,
                        label = { Text("Recover accepted server start") },
                        modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp),
                    )
                    FilterChip(
                        selected = resolution == GamingLegacyResolution.MANUAL_BILL_RECORDED,
                        onClick = {
                            resolution = GamingLegacyResolution.MANUAL_BILL_RECORDED
                        },
                        enabled = !exactAttemptLocked,
                        label = { Text("Manual bill recorded") },
                        modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp),
                    )
                    FilterChip(
                        selected = resolution == GamingLegacyResolution.CONFIRMED_NO_PLAY,
                        onClick = {
                            resolution = GamingLegacyResolution.CONFIRMED_NO_PLAY
                            referenceOrderId = ""
                        },
                        enabled = !exactAttemptLocked,
                        label = { Text("Confirmed no play") },
                        modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp),
                    )
                }
                Text(
                    when (resolution) {
                        GamingLegacyResolution.SERVER_SESSION_RECOVERED ->
                            "Use this when play may have happened. It does not create or guess a bill; the tablet restores the session only when the server proves the exact original Start."
                        GamingLegacyResolution.MANUAL_BILL_RECORDED ->
                            "Use only when an exact paid, invoiced POS order already records this session."
                        GamingLegacyResolution.CONFIRMED_NO_PLAY ->
                            "Use only when the owner has verified that play never began. The server will cancel only an eligible untouched Start."
                        else ->
                            "Select the path that matches the retained evidence."
                    },
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    style = MaterialTheme.typography.bodySmall,
                )
                if (resolution == GamingLegacyResolution.MANUAL_BILL_RECORDED) {
                    OutlinedTextField(
                        value = referenceOrderId,
                        onValueChange = { referenceOrderId = it.take(64) },
                        enabled = !exactAttemptLocked,
                        label = { Text("POS order ID") },
                        supportingText = {
                            Text("Required UUID from the verified non-voided POS order")
                        },
                        singleLine = true,
                        modifier = Modifier.fillMaxWidth().semantics {
                            contentDescription = "Legacy resolution POS order ID"
                        },
                    )
                }
                OutlinedTextField(
                    value = reason,
                    onValueChange = { reason = it.take(500) },
                    enabled = !exactAttemptLocked,
                    label = { Text("Resolution reason") },
                    supportingText = { Text("Required audit explanation · ${reason.length}/500") },
                    minLines = 3,
                    maxLines = 5,
                    modifier = Modifier.fillMaxWidth().semantics {
                        contentDescription = "Legacy package resolution reason"
                    },
                )
            }
        },
        confirmButton = {
            ErpButton(
                text = when {
                    exactAttemptLocked && requiresOwnerStepUp -> "Owner approve & retry"
                    exactAttemptLocked -> "Retry audit receipt"
                    resolution == GamingLegacyResolution.SERVER_SESSION_RECOVERED &&
                        requiresOwnerStepUp -> "Owner approve & recover"
                    resolution == GamingLegacyResolution.SERVER_SESSION_RECOVERED ->
                        "Recover accepted Start"
                    requiresOwnerStepUp -> "Owner approve & record"
                    else -> "Record resolution"
                },
                onClick = {
                    val approvalEmail = ownerEmail.trim().lowercase().takeIf { requiresOwnerStepUp }
                    val approvalPassword = ownerPassword.takeIf { requiresOwnerStepUp }
                    ownerPassword = ""
                    onConfirm(
                        resolution,
                        effectiveReference,
                        reason.trim(),
                        approvalEmail,
                        approvalPassword,
                    )
                },
                enabled = inputError == null && ownerStepUpReady,
                intent = ActionIntent.Destructive,
                leadingIcon = Icons.Filled.Warning,
            )
        },
        dismissButton = {
            TextButton(onClick = dismissSecurely) { Text("Keep station blocked") }
        },
    )
}

@Composable
private fun RepairSessionBillingDialog(
    stationName: String,
    onDismiss: () -> Unit,
    onConfirm: (Long, String) -> Unit,
) {
    var amountInput by rememberSaveable(stationName) { mutableStateOf("") }
    var reason by rememberSaveable(stationName) { mutableStateOf("") }
    val amountMinor = parseRupeesToMinor(amountInput)
    val normalizedReason = reason.trim()
    AlertDialog(
        containerColor = MaterialTheme.colorScheme.surfaceContainerHigh,
        shape = Radius.shapeLg,
        onDismissRequest = onDismiss,
        modifier = Modifier
            .widthIn(max = 600.dp)
            .fillMaxWidth(0.92f)
            .statusBarsPadding()
            .navigationBarsPadding()
            .imePadding(),
        properties = gamingImeAwareDialogProperties,
        title = { Text("Repair missing billing") },
        text = {
            Column(
                Modifier.fillMaxWidth().heightIn(max = 500.dp).verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(Spacing.md),
            ) {
                OperationalBanner(
                    title = "Protected-owner recovery",
                    detail = "$stationName ended without an authoritative amount. Enter the verified bill only after checking the session record. This action is audited and cannot be used to void or send an unknown amount.",
                    tone = UiTone.Danger,
                    icon = Icons.Filled.Warning,
                )
                TouchMoneyEntry(
                    value = amountInput,
                    onValueChange = { amountInput = it },
                    label = "Verified bill amount",
                    enabled = true,
                    modifier = Modifier.fillMaxWidth(),
                )
                OutlinedTextField(
                    value = reason,
                    onValueChange = { reason = it.take(500) },
                    label = { Text("Repair reason") },
                    supportingText = { Text("Required audit explanation · ${reason.length}/500") },
                    minLines = 3,
                    maxLines = 5,
                    modifier = Modifier.fillMaxWidth().semantics {
                        contentDescription = "Billing repair reason"
                    },
                )
            }
        },
        confirmButton = {
            ErpButton(
                text = amountMinor?.let { "Save ${it.asRupees()}" } ?: "Enter amount",
                onClick = { amountMinor?.let { onConfirm(it, normalizedReason) } },
                enabled = amountMinor != null && normalizedReason.length >= 3,
                intent = ActionIntent.Destructive,
                leadingIcon = Icons.Filled.Warning,
            )
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}

@Composable
private fun DiscardRejectedExtensionDialog(
    errorDetail: String?,
    onDismiss: () -> Unit,
    onConfirm: (String) -> Unit,
) {
    var reason by rememberSaveable { mutableStateOf("") }
    val normalizedReason = reason.trim()
    AlertDialog(
        containerColor = MaterialTheme.colorScheme.surfaceContainerHigh,
        shape = Radius.shapeLg,
        onDismissRequest = onDismiss,
        modifier = Modifier
            .widthIn(max = 600.dp)
            .fillMaxWidth(0.92f)
            .statusBarsPadding()
            .navigationBarsPadding()
            .imePadding(),
        properties = gamingImeAwareDialogProperties,
        title = { Text("Verify rejected extension") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(Spacing.md)) {
                Text(
                    "The app will first replay the exact original request with the same transaction ID. " +
                        "If the server confirms a charge, it is kept and cannot be discarded. Only a definitive refusal plus an exact session check releases this blocker, with your reason retained.",
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
                errorDetail?.takeIf(String::isNotBlank)?.let {
                    Text("Server reason: $it", color = MaterialTheme.colorScheme.operationalDanger, style = MaterialTheme.typography.labelSmall)
                }
                OutlinedTextField(
                    value = reason,
                    onValueChange = { reason = it.take(500) },
                    label = { Text("Resolution reason") },
                    supportingText = { Text("Required · 3–500 characters · ${reason.length}/500") },
                    minLines = 3,
                    maxLines = 5,
                    modifier = Modifier.fillMaxWidth().semantics {
                        contentDescription = "Rejected extension resolution reason"
                    },
                )
            }
        },
        confirmButton = {
            ErpButton(
                text = "Verify original attempt",
                onClick = { onConfirm(normalizedReason) },
                enabled = normalizedReason.length >= 3,
                intent = ActionIntent.Destructive,
                leadingIcon = Icons.Filled.Warning,
            )
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Keep blocked") } },
    )
}

internal fun packageExtensionReviewError(
    review: PackageExtensionReview,
    state: GamingUiState,
    access: GamingAccess,
): String? {
    if (!access.canManageSessions) return "Session access changed. Reopen the extension after access is restored."
    if (state.busyStationId != null) return "Another station action is saving. Reopen the extension when it finishes."
    val currentStation = state.stations.firstOrNull { it.id == review.station.id }
        ?: return "This station is no longer available. Reopen the station before extending."
    if (currentStation != review.station) {
        return "The station details changed. Reopen Extend and review the current station."
    }
    if (!currentStation.isActive) return "This station is disabled. No extension was added."
    val currentSession = state.sessions.firstOrNull { it.id == review.session.id }
        ?: return "This session is no longer available. No extension was added."
    if (currentSession != review.session) {
        return "The session changed after this review opened. Reopen Extend to review its current timer and total."
    }
    val currentExtension = state.packages.firstOrNull { it.id == review.extension.id }
        ?: return "This extension is no longer available. Reopen Extend and choose a current option."
    if (currentExtension != review.extension) {
        return "The extension price or duration changed. Reopen Extend and review the new total."
    }
    if (currentExtension.durationMinutes !in 1..1_440 || currentExtension.priceMinor <= 0L) {
        return "This extension has an invalid duration or price. Refresh Gaming before extending."
    }
    if (currentSession.status !in setOf("active", "paused")) {
        return "This session is no longer running. No extension was added."
    }
    if (currentSession.orderId != null) {
        return "This session is already linked to POS. No extension was added."
    }
    gamingCleanupWorkflowMessageOrNull(currentSession.lastError)?.let {
        return "Finish the protected session recovery before adding paid time."
    }
    if (!currentSession.hasLockedPackageExtensionSnapshot()) {
        return "The locked package timer or total is unavailable. Refresh Gaming before extending."
    }
    val currentMinutes = currentSession.timerMinutes
        ?: return "The booked timer is unavailable. Refresh Gaming."
    val resultingMinutes = currentMinutes.toLong() + currentExtension.durationMinutes.toLong()
    if (currentMinutes !in 1..1_440 || resultingMinutes !in 1L..1_440L) {
        return "This extension would exceed the 24-hour gaming limit. Choose a shorter extension."
    }
    val currentAmount = currentSession.amountMinor
        ?: return "The locked package total is unavailable. Refresh Gaming before extending."
    val surcharge = extraControllerExtensionSurchargeMinor(
        extraControllers = currentSession.extraControllers,
        currentDurationMinutes = currentMinutes,
        extensionMinutes = currentExtension.durationMinutes,
    )
    val safeTotal = runCatching {
        Math.addExact(currentAmount, Math.addExact(currentExtension.priceMinor, surcharge))
    }.getOrNull()
    if (currentAmount < 0L || safeTotal == null) {
        return "The reviewed extension total is invalid. Refresh Gaming before extending."
    }
    if (currentSession.authority(state.activeShiftId) != GamingSessionAuthority.CURRENT_SHIFT) {
        return "The current POS shift no longer owns this session. Reopen it on the terminal that started it."
    }
    if (state.packageExtensionFor(currentSession.id) != null) {
        return "A paid extension is already unresolved. Wait for it to finish or review it before adding another."
    }
    if (state.unresolvedSequencedActionsFor(currentSession).any {
            it.state == GamingSessionActionState.REJECTED
        }
    ) {
        return "Resolve the refused saved session action before adding paid time."
    }
    if (matchingPackageExtensions(currentSession, currentStation, state.packages).none {
            it == currentExtension
        }
    ) {
        return "This extension no longer matches the session's locked package. Reopen Extend and choose again."
    }
    return null
}

@Composable
private fun ExpectedSessionFinishPreview(durationMinutes: Int) {
    var nowMillis by remember(durationMinutes) { mutableLongStateOf(System.currentTimeMillis()) }
    LaunchedEffect(durationMinutes) {
        while (isActive) {
            val untilNextMinute = 60_000L - (System.currentTimeMillis() % 60_000L)
            delay(untilNextMinute)
            nowMillis = System.currentTimeMillis()
        }
    }
    val finish = remember(durationMinutes, nowMillis) {
        Instant.ofEpochMilli(nowMillis + durationMinutes.toLong() * 60_000L)
            .toString()
            .businessClockTime()
    }
    Text(
        "Est. finish · $finish",
        color = MaterialTheme.colorScheme.onPrimaryContainer,
        style = MaterialTheme.typography.labelMedium,
        modifier = Modifier.semantics {
            contentDescription = "Expected finish if started now, about $finish"
        },
    )
}

@Composable
private fun ReconcileSessionDialog(
    stationName: String,
    pendingBillSnapshotMinor: Long,
    onDismiss: () -> Unit,
    onConfirm: (String) -> Unit,
) {
    var reason by rememberSaveable(stationName) { mutableStateOf("") }
    val normalized = reason.trim()
    AlertDialog(
        containerColor = MaterialTheme.colorScheme.surfaceContainerHigh,
        shape = Radius.shapeLg,
        onDismissRequest = onDismiss,
        modifier = Modifier
            .widthIn(max = 600.dp)
            .fillMaxWidth(0.92f)
            .statusBarsPadding()
            .navigationBarsPadding()
            .imePadding(),
        properties = gamingImeAwareDialogProperties,
        title = { Text("Reconcile to current POS shift") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(Spacing.md)) {
                Text(
                    "$stationName · estimated combined bill ${pendingBillSnapshotMinor.asRupees()}. " +
                        "POS confirms the final total. The original closed shift remains unchanged; " +
                        "a traceable unpaid POS order is created on the current shift.",
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
                OutlinedTextField(
                    value = reason,
                    onValueChange = { reason = it.take(500) },
                    label = { Text("Reconciliation reason") },
                    supportingText = { Text("Required for the audit trail · ${reason.length}/500") },
                    minLines = 3,
                    maxLines = 5,
                    modifier = Modifier.fillMaxWidth().semantics {
                        contentDescription = "Reconciliation reason"
                    },
                )
            }
        },
        confirmButton = {
            ErpButton(
                text = "Reconcile & send",
                onClick = { onConfirm(normalized) },
                enabled = normalized.length >= 3,
                leadingIcon = Icons.AutoMirrored.Filled.Send,
            )
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
}

/** Station keys stay above Row/LazyColumn branches, so orientation cannot replace a booking draft. */
@Composable
internal fun rememberGamingStationStartSelections(
    stations: List<Station>,
    packages: List<GamingPackage>,
    authorityKey: Any? = LocalGamingDraftAuthority.current
        ?: androidx.lifecycle.viewmodel.compose.LocalViewModelStoreOwner.current,
    requestedStationIds: Set<String>? = null,
): Map<String, GamingStartSelectionState> = androidx.compose.runtime.key(authorityKey) {
    // Only IDs enter saved state. Customer fields remain inside the visited station's memory owner.
    val visited = rememberSaveable(
        saver = listSaver<MutableSet<String>, String>(
            save = { it.toList() },
            restore = { it.toMutableSet() },
        ),
    ) { mutableSetOf<String>() }
    val eligible = if (requestedStationIds == null) {
        stations
    } else {
        val requested = stations.filter { it.id in requestedStationIds }
        SideEffect { requested.forEach { visited.add(it.id) } }
        stations.filter { it.id in visited || it.id in requestedStationIds }
    }
    eligible.associate { station ->
        androidx.compose.runtime.key(station.id) {
            station.id to rememberGamingStartSelectionState(
                station, packages.filter { it.stationType == station.type && it.kind == "base" },
            )
        }
    }
}

@Composable
private fun rememberGamingStartSelectionState(
    station: Station,
    packages: List<GamingPackage>,
): GamingStartSelectionState {
    val basePackages = remember(packages) {
        packages.filter {
            it.kind == "base" && it.code.isNotBlank() && it.pricingTier == "standard"
        }
    }
    val availableVariants = remember(basePackages) {
        basePackages.map(GamingPackage::variant).distinct()
    }
    val initialVariant = availableVariants.firstOrNull { it == "simdrive" }
        ?: availableVariants.firstOrNull()
    val selectedVariant = rememberSaveable(station.id) { mutableStateOf(initialVariant) }
    val playerCount = rememberSaveable(station.id) { mutableIntStateOf(1) }
    val requiredVariant = if (
        stationFilterId(station.type) == "ps5" &&
        basePackages.any { it.variant in setOf("single", "dual") }
    ) {
        if (playerCount.intValue == 1) "single" else "dual"
    } else {
        selectedVariant.value
    }
    val initialPackageId = basePackages.firstOrNull {
        requiredVariant == null || it.variant == requiredVariant
    }?.id
    val selectedPackageId = rememberSaveable(station.id) { mutableStateOf(initialPackageId) }
    return remember(station.id, selectedVariant, playerCount, selectedPackageId) {
        GamingStartSelectionState(selectedVariant, playerCount, selectedPackageId)
    }
}

internal class GamingStartSelectionState(
    val selectedVariant: MutableState<String?>,
    val playerCount: MutableIntState,
    val selectedPackageId: MutableState<String?>,
) {
    private var customerRevision = 0L
    private var captureAttempt = 0L
    // These stay in session memory. Every edit invalidates an older capture acknowledgement.
    val customerName: MutableState<String> = GamingCustomerDraftField("") { customerRevision++ }
    val customerPhone: MutableState<String> = GamingCustomerDraftField("") { customerRevision++ }
    val customerMode: MutableState<String> = GamingCustomerDraftField("search") { customerRevision++ }
    val customerQuery: MutableState<String> = GamingCustomerDraftField("") { customerRevision++ }
    val customer: MutableState<GamingCustomerOption?> = GamingCustomerDraftField(null) { customerRevision++ }

    /** Only the matching successful local insert consumes this customer's exact submitted draft. */
    fun customerCaptureReceipt(): (String) -> Unit {
        val attempt = ++captureAttempt
        val revision = customerRevision
        return { localSessionId ->
            if (localSessionId.isNotBlank() && attempt == captureAttempt && revision == customerRevision) {
                ++captureAttempt
                customerName.value = ""
                customerPhone.value = ""
                customerMode.value = "search"
                customerQuery.value = ""
                customer.value = null
            }
        }
    }
}

private class GamingCustomerDraftField<T>(initial: T, private val edited: () -> Unit) : MutableState<T> {
    private val backing = mutableStateOf(initial)
    override var value: T
        get() = backing.value
        set(value) {
            if (backing.value != value) { edited(); backing.value = value }
        }
    override fun component1(): T = value
    override fun component2(): (T) -> Unit = { value = it }
}

private fun gamingDurationChoices(
    station: Station,
    packages: List<GamingPackage>,
    selection: GamingStartSelectionState,
): List<GamingDurationChoice> {
    val basePackages = packages.filter {
        it.kind == "base" && it.code.isNotBlank() && it.pricingTier == "standard"
    }
    val supportsPlayerModes = stationFilterId(station.type) == "ps5" &&
        basePackages.any { it.variant in setOf("single", "dual") }
    val requiredVariant = if (supportsPlayerModes) {
        if (selection.playerCount.intValue == 1) "single" else "dual"
    } else selection.selectedVariant.value
    return basePackages.filter { requiredVariant == null || it.variant == requiredVariant }.map { option ->
        val extraControllers = if (option.variant == "dual") {
            (selection.playerCount.intValue - option.includedPlayers).coerceAtLeast(0)
        } else 0
        GamingDurationChoice(
            packageId = option.id,
            minutes = option.durationMinutes,
            totalMinor = option.priceMinor + extraControllerSurchargeMinor(
                extraControllers,
                option.durationMinutes,
            ),
        )
    }
}

@OptIn(ExperimentalLayoutApi::class, androidx.compose.foundation.ExperimentalFoundationApi::class)
@Composable
internal fun StartSessionEditor(
    station: Station,
    packages: List<GamingPackage> = emptyList(),
    customers: List<GamingCustomerOption> = emptyList(),
    online: Boolean = false,
    onSearchCustomer: (String) -> Unit = {},
    onDismiss: () -> Unit,
    onConfirm: (String?, String?, String?, Int?, String?, Int) -> Unit,
    embedded: Boolean = false,
    startEnabled: Boolean = true,
    startBlockMessage: String? = null,
    blockerActions: (@Composable () -> Unit)? = null,
    blockerContent: (@Composable () -> Unit)? = null,
    selectionState: GamingStartSelectionState? = null,
    externallyHostedDial: Boolean = false,
    showInlineBlocker: Boolean = false,
    pinActions: Boolean = false,
    compactEmbeddedControls: Boolean = false,
    workspaceRelocation: (suspend () -> Unit)? = null,
    workspaceViewportSize: IntSize = IntSize.Zero,
    workspaceExpansionHeight: Dp = Dp.Unspecified,
    modifier: Modifier = Modifier,
) {
    var minutes by remember { mutableStateOf<Int?>(60) }
    val basePackages = remember(packages) {
        packages.filter {
            it.kind == "base" && it.code.isNotBlank() && it.pricingTier == "standard"
        }
    }
    val availableVariants = remember(basePackages) {
        basePackages.map(GamingPackage::variant).distinct()
    }
    val localSelectionState = rememberGamingStartSelectionState(station, packages)
    val effectiveSelectionState = selectionState ?: localSelectionState
    var name by effectiveSelectionState.customerName
    var phone by effectiveSelectionState.customerPhone
    var customerMode by effectiveSelectionState.customerMode
    var customerQuery by effectiveSelectionState.customerQuery
    var selectedCustomer by effectiveSelectionState.customer
    var selectedVariant by effectiveSelectionState.selectedVariant
    val customerSearchView = remember(station.id) { BringIntoViewRequester() }
    val customerNameView = remember(station.id) { BringIntoViewRequester() }
    val customerPhoneView = remember(station.id) { BringIntoViewRequester() }
    var focusedCustomerInput by remember(
        station.id, customerMode, selectedCustomer != null, showInlineBlocker,
    ) { mutableStateOf<BringIntoViewRequester?>(null) }
    var customerViewportSize by remember(
        station.id, embedded, externallyHostedDial, pinActions,
    ) { mutableStateOf(IntSize.Zero) }
    val customerImeBottom = WindowInsets.ime.getBottom(LocalDensity.current)
    LaunchedEffect(
        focusedCustomerInput, customerViewportSize, customerImeBottom,
        workspaceRelocation, workspaceViewportSize, workspaceExpansionHeight,
    ) {
        val focused = focusedCustomerInput ?: return@LaunchedEffect
        if (customerViewportSize.width > 0 && customerViewportSize.height > 0) {
            // First expose the bounded workspace including its pinned action,
            // then relocate the field within its editor. Await both requests so
            // parent and child scroll requests run in order.
            withFrameNanos { }
            if (customerImeBottom > 0) workspaceRelocation?.invoke()
            focused.bringIntoView()
        }
    }
    val supportsPlayerModes = stationFilterId(station.type) == "ps5" &&
        basePackages.any { it.variant in setOf("single", "dual") }
    var playerCount by effectiveSelectionState.playerCount
    val maximumPlayers = remember(basePackages) {
        basePackages.maxOfOrNull(GamingPackage::maxPlayers)?.coerceIn(1, 8) ?: 1
    }
    val requiredVariant = if (supportsPlayerModes) {
        if (playerCount == 1) "single" else "dual"
    } else {
        selectedVariant
    }
    val eligiblePackages = basePackages.filter {
        requiredVariant == null || it.variant == requiredVariant
    }
    var selectedPackageId by effectiveSelectionState.selectedPackageId
    LaunchedEffect(selectedVariant, playerCount, packages) {
        if (selectedVariant !in availableVariants) {
            selectedVariant = availableVariants.firstOrNull { it == "simdrive" }
                ?: availableVariants.firstOrNull()
        }
        playerCount = playerCount.coerceAtMost(maximumPlayers)
        if (eligiblePackages.none { it.id == selectedPackageId }) {
            selectedPackageId = eligiblePackages.firstOrNull()?.id
        }
    }
    val selectedPackage = eligiblePackages.firstOrNull { it.id == selectedPackageId }
    val extraControllers = if (selectedPackage?.variant == "dual") {
        (playerCount - selectedPackage.includedPlayers).coerceAtLeast(0)
    } else 0
    val selectedControllerSurchargeMinor = selectedPackage?.let {
        extraControllerSurchargeMinor(extraControllers, it.durationMinutes)
    } ?: 0L
    val selectedPackageTotalMinor = selectedPackage?.let {
        it.priceMinor + selectedControllerSurchargeMinor
    }
    val durationChoices = eligiblePackages.map { option ->
        val optionExtraControllers = if (option.variant == "dual") {
            (playerCount - option.includedPlayers).coerceAtLeast(0)
        } else 0
        GamingDurationChoice(
            packageId = option.id,
            minutes = option.durationMinutes,
            totalMinor = option.priceMinor + extraControllerSurchargeMinor(
                optionExtraControllers,
                option.durationMinutes,
            ),
        )
    }
    val prominentDurationDial = stationFilterId(station.type) in setOf("ps5", "racing", "vr") &&
        durationChoices.size >= 2 &&
        durationChoices.map(GamingDurationChoice::minutes).distinct().size == durationChoices.size
    val hasFixedTariff = basePackages.isNotEmpty()
    val fixedTariffRequired = requiresCanonicalGamingTariff(station.type)
    val fixedTariffUnavailable = fixedTariffRequired && !hasFixedTariff
    val customerResults = remember(customers, customerQuery) {
        filterGamingCustomerOptions(customers, customerQuery).take(8)
    }
    // Search results are partial/current reads, not proof that a selected identity was deleted.
    // Keep the selected customer until staff clear it or the exact Start is validated by the server.

    // One form owns the package, customer and start payload in either presentation.
    val optionsContent: @Composable () -> Unit = {
        if (!prominentDurationDial) Row(
            Modifier.fillMaxWidth().clip(Radius.shapeMd)
                .gamingGlass(WorkspaceGlassRole.PANEL, Radius.shapeMd).padding(Spacing.md),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.SpaceBetween,
        ) {
            Column {
                Text(stationTypeLabel(station.type), color = MaterialTheme.colorScheme.onSurfaceVariant, style = MaterialTheme.typography.labelSmall)
                Text(
                    if (fixedTariffRequired) "Fixed-price tariff" else "Hourly rate",
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    style = MaterialTheme.typography.labelSmall,
                )
            }
            NumericValue(
                value = when {
                    selectedPackageTotalMinor != null -> selectedPackageTotalMinor.asRupees()
                    fixedTariffUnavailable -> "Unavailable"
                    fixedTariffRequired -> "Select a package"
                    else -> "${station.ratePerHourMinor.asRupees()}/hour"
                },
                style = MaterialTheme.typography.titleLarge,
                color = MaterialTheme.colorScheme.onSurface,
            )
        }
        if (!prominentDurationDial) Text(
            "Billing option", color = MaterialTheme.colorScheme.onSurface,
            style = MaterialTheme.typography.labelLarge,
        )
        if (fixedTariffUnavailable) {
            Text(
                "The fixed-price tariff has not synced to this tablet. Connect to the " +
                    "server and refresh Gaming before starting this station; the old " +
                    "hourly fallback is intentionally disabled so the customer is not " +
                    "charged the wrong amount.",
                color = MaterialTheme.colorScheme.operationalDanger,
                style = MaterialTheme.typography.bodyMedium,
            )
        } else if (hasFixedTariff) {
            if (stationFilterId(station.type) in setOf("racing", "vr") && availableVariants.size > 1) {
                Text("Mode", color = MaterialTheme.colorScheme.onSurfaceVariant, style = MaterialTheme.typography.labelMedium)
                LazyRow(horizontalArrangement = Arrangement.spacedBy(Spacing.sm)) {
                    items(availableVariants) { variant ->
                        FilterChip(
                            selected = selectedVariant == variant,
                            onClick = { selectedVariant = variant },
                            label = { Text(gamingModeLabel(variant)) },
                            colors = gamingPackageChipColors(),
                            modifier = Modifier.heightIn(min = 48.dp),
                        )
                    }
                }
            }
            if (!prominentDurationDial) Text(
                "Duration", color = MaterialTheme.colorScheme.onSurfaceVariant,
                style = MaterialTheme.typography.labelMedium,
            )
            if (!prominentDurationDial && durationChoices.size in 2..4 &&
                durationChoices.map(GamingDurationChoice::minutes).distinct().size == durationChoices.size
            ) {
                GamingDurationDial(
                    choices = durationChoices,
                    selectedPackageId = selectedPackageId,
                    onSelect = { selectedPackageId = it },
                    gestureContextKey = station,
                )
            } else if (!prominentDurationDial) {
                LazyRow(horizontalArrangement = Arrangement.spacedBy(Spacing.sm)) {
                    items(durationChoices, key = GamingDurationChoice::packageId) { option ->
                        FilterChip(
                            selected = selectedPackageId == option.packageId,
                            onClick = { selectedPackageId = option.packageId },
                            label = { Text("${option.minutes} min · ${option.totalMinor.asRupees()} total") },
                            colors = gamingPackageChipColors(),
                            modifier = Modifier.heightIn(min = 48.dp),
                        )
                    }
                }
            }
        } else {
            Text("Booked time", color = MaterialTheme.colorScheme.onSurface, style = MaterialTheme.typography.labelLarge)
            LazyRow(horizontalArrangement = Arrangement.spacedBy(Spacing.sm)) {
                items(listOf<Int?>(30, 60, 90, 120, null)) { option ->
                FilterChip(
                    selected = minutes == option,
                    onClick = { minutes = option },
                    label = { Text(option?.let { "${it}m" } ?: "Open-ended") },
                    colors = gamingPackageChipColors(),
                    modifier = Modifier.heightIn(min = 48.dp),
                )
                }
            }
        }
        if (selectedPackage != null && !prominentDurationDial) {
            SectionCard(
                title = selectedPackage.name,
                subtitle = "${selectedPackage.durationMinutes} minutes · ${requireNotNull(selectedPackageTotalMinor).asRupees()} total",
            ) {
                if (supportsPlayerModes) {
                    Text(
                        if (extraControllers == 0) {
                            "$playerCount ${if (playerCount == 1) "player" else "players"} · controllers included."
                        } else {
                            "$playerCount players · ${extraControllers.asControllerCount()} · " +
                                "${selectedControllerSurchargeMinor.asRupees()} surcharge."
                        },
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        style = MaterialTheme.typography.labelSmall,
                    )
                }
            }
        }
        val previewMinutes = selectedPackage?.durationMinutes ?: minutes
        if (previewMinutes != null && !externallyHostedDial) {
            ExpectedSessionFinishPreview(previewMinutes)
        }
        if (supportsPlayerModes) {
            if (!embedded) Text("Mode", color = MaterialTheme.colorScheme.onSurfaceVariant,
                style = MaterialTheme.typography.labelMedium)
            val compactEmbeddedPlayers = embedded && (
                compactEmbeddedControls || LocalConfiguration.current.screenHeightDp < 700
            )
            Row(
                Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(
                    if (compactEmbeddedPlayers) Spacing.xs else Spacing.sm,
                ),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                FilterChip(
                    selected = playerCount == 1,
                    onClick = { playerCount = 1 },
                    label = { Text(if (compactEmbeddedPlayers) "Single" else "Single · 1 player") },
                    colors = gamingPackageChipColors(),
                    modifier = Modifier.weight(1f).heightIn(min = 48.dp).testTag("gaming-mode-single"),
                )
                if (maximumPlayers >= 2) FilterChip(
                    selected = playerCount >= 2,
                    onClick = { playerCount = 2 },
                    label = { Text(if (compactEmbeddedPlayers) {
                        if (playerCount > 2) "Dual $playerCount" else "Dual"
                    } else "Dual · 2+ players") },
                    colors = gamingPackageChipColors(),
                    modifier = Modifier.weight(1f).heightIn(min = 48.dp).testTag("gaming-mode-dual"),
                )
                if (compactEmbeddedPlayers) IconButton(
                    onClick = { playerCount = (playerCount + 1).coerceAtMost(maximumPlayers) },
                    enabled = playerCount < maximumPlayers,
                    modifier = Modifier.size(48.dp),
                ) {
                    Icon(Icons.Filled.Add, contentDescription = "Add player")
                }
            }
            if (!compactEmbeddedPlayers) FlowRow(
                Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(Spacing.sm),
                verticalArrangement = Arrangement.spacedBy(Spacing.xs),
            ) {
                Row(Modifier.widthIn(min = 76.dp).heightIn(min = 48.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(Spacing.sm)) {
                    Text("Players", color = MaterialTheme.colorScheme.onSurfaceVariant,
                        style = MaterialTheme.typography.labelMedium)
                    Text("$playerCount/$maximumPlayers", color = MaterialTheme.colorScheme.onSurface,
                        style = MaterialTheme.typography.titleSmall,
                        modifier = Modifier.testTag("gaming-booked-player-count"))
                }
                TextButton(
                    onClick = { playerCount = (playerCount + 1).coerceAtMost(maximumPlayers) },
                    enabled = playerCount < maximumPlayers,
                    modifier = Modifier.heightIn(min = 48.dp),
                ) {
                    Icon(Icons.Filled.Add, contentDescription = null)
                    Text("Add player")
                }
                if (playerCount > 2) TextButton(
                    onClick = { playerCount-- },
                    modifier = Modifier.heightIn(min = 48.dp),
                ) { Text("Remove last") }
            }
            if (compactEmbeddedPlayers && playerCount > 2) TextButton(
                onClick = { playerCount-- },
                modifier = Modifier.heightIn(min = 48.dp),
            ) { Text("Remove last player") }
            if (extraControllers > 0) {
                Text(
                    "${extraControllers.asControllerCount()} · " +
                        "${selectedControllerSurchargeMinor.asRupees()} surcharge",
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    style = MaterialTheme.typography.labelSmall,
                )
            }
            if (playerCount > 1) Text(
                "Only the selected customer is linked at start. Add each friend's saved customer in the live session to track individual play time.",
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                style = MaterialTheme.typography.labelSmall,
            )
        }
        if (!embedded) Text("Customer", color = MaterialTheme.colorScheme.onSurface,
            style = MaterialTheme.typography.labelLarge)
        selectedCustomer?.let { selected ->
            SectionCard(
                title = selected.name?.takeIf(String::isNotBlank) ?: "Saved customer",
                subtitle = selected.phone + if (selected.pending) " · waiting to sync" else "",
            ) {
                Row(horizontalArrangement = Arrangement.spacedBy(Spacing.sm)) {
                    TextButton(
                        onClick = {
                            selectedCustomer = null
                            customerMode = "search"
                            customerQuery = ""
                            onSearchCustomer("")
                            name = ""
                            phone = ""
                        },
                    ) { Text("Change") }
                    TextButton(
                        onClick = {
                            selectedCustomer = null
                            customerMode = "search"
                            customerQuery = ""
                            onSearchCustomer("")
                            name = ""
                            phone = ""
                        },
                    ) { Text("Clear") }
                }
            }
        } ?: run {
            val compactEmbeddedCustomer = embedded && externallyHostedDial && (
                compactEmbeddedControls || LocalConfiguration.current.screenHeightDp < 700
            )
            if (embedded && !compactEmbeddedCustomer) Row(
                Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween,
            ) {
                Text("Customer", color = MaterialTheme.colorScheme.onSurface,
                    style = MaterialTheme.typography.labelLarge)
                TextButton(onClick = {
                    customerMode = if (customerMode == "search") "add" else "search"
                    customerQuery = ""
                    onSearchCustomer("")
                    name = ""
                    phone = ""
                }) { Text(if (customerMode == "search") "Add new" else "Saved customer") }
            } else if (!compactEmbeddedCustomer) Row(horizontalArrangement = Arrangement.spacedBy(Spacing.sm)) {
                FilterChip(
                    selected = customerMode == "search",
                    onClick = {
                        customerMode = "search"
                        customerQuery = ""
                        onSearchCustomer("")
                        name = ""
                        phone = ""
                    },
                    label = { Text("Saved customer") },
                    colors = gamingPackageChipColors(),
                )
                FilterChip(
                    selected = customerMode == "add",
                    onClick = {
                        customerMode = "add"
                        customerQuery = ""
                        onSearchCustomer("")
                    },
                    label = { Text("Add new") },
                    colors = gamingPackageChipColors(),
                )
            }
            if (customerMode == "search") {
                OutlinedTextField(
                    value = customerQuery,
                    onValueChange = {
                        customerQuery = it.take(200)
                        onSearchCustomer(customerQuery)
                    },
                    placeholder = { Text(if (embedded) "Search customer" else "Search by name or phone") },
                    leadingIcon = if (embedded && !compactEmbeddedCustomer) {
                        { Icon(Icons.Filled.Search, contentDescription = null, tint = MaterialTheme.colorScheme.primary) }
                    } else null,
                    trailingIcon = if (compactEmbeddedCustomer) {
                        {
                            IconButton(onClick = {
                                customerMode = "add"
                                customerQuery = ""
                                onSearchCustomer("")
                                name = ""
                                phone = ""
                            }) {
                                Icon(Icons.Filled.Add, contentDescription = "Add new customer")
                            }
                        }
                    } else null,
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth()
                        .bringIntoViewRequester(customerSearchView)
                        .onFocusChanged { focus ->
                            if (focus.isFocused) focusedCustomerInput = customerSearchView
                            else if (focusedCustomerInput === customerSearchView) focusedCustomerInput = null
                        }
                        .semantics { contentDescription = "Search saved customers by name or phone" },
                )
                customerResults.forEach { option ->
                    TextButton(
                        onClick = {
                            selectedCustomer = option
                            name = option.name.orEmpty()
                            phone = option.phone
                        },
                        modifier = Modifier.fillMaxWidth(),
                    ) {
                        Column(Modifier.fillMaxWidth()) {
                            Text(option.name?.takeIf(String::isNotBlank) ?: "— no name —")
                            Text(
                                option.phone + if (option.pending) " · waiting to sync" else "",
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                                style = MaterialTheme.typography.labelSmall,
                            )
                        }
                    }
                }
                if (customerQuery.isNotBlank() && customerResults.isEmpty()) {
                    Text(
                        if (online) {
                            "Searching saved customers online. Cached matches appear immediately; online matches may take a moment."
                        } else {
                            "No match in this tablet's latest saved customer cache (up to 500). Connect to search beyond it, or choose Add new."
                        },
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        style = MaterialTheme.typography.labelSmall,
                    )
                } else if (!embedded || !online || customerQuery.isNotBlank()) {
                    Text(
                        if (online) {
                            "Search checks the server by name or phone and saves matches on this tablet for offline reuse."
                        } else {
                            "Offline search uses this workspace's latest cached customers (up to 500)."
                        },
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        style = MaterialTheme.typography.labelSmall,
                    )
                }
            } else {
                OutlinedTextField(
                    value = name,
                    onValueChange = { name = it.take(200) },
                    label = { Text("Customer name (optional)") },
                    trailingIcon = if (compactEmbeddedCustomer) {
                        {
                            IconButton(onClick = {
                                customerMode = "search"
                                customerQuery = ""
                                onSearchCustomer("")
                                name = ""
                                phone = ""
                            }) {
                                Icon(Icons.Filled.Search, contentDescription = "Search saved customer")
                            }
                        }
                    } else null,
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth()
                        .bringIntoViewRequester(customerNameView)
                        .onFocusChanged { focus ->
                            if (focus.isFocused) focusedCustomerInput = customerNameView
                            else if (focusedCustomerInput === customerNameView) focusedCustomerInput = null
                        }
                        .semantics { contentDescription = "Customer name (optional)" },
                )
                OutlinedTextField(
                    value = phone,
                    onValueChange = { phone = it.take(20) },
                    label = { Text("Customer phone (optional)") },
                    supportingText = {
                        Text("A valid new phone is saved on Start. A name alone stays an untracked receipt note.")
                    },
                    singleLine = true,
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Phone),
                    modifier = Modifier.fillMaxWidth()
                        .bringIntoViewRequester(customerPhoneView)
                        .onFocusChanged { focus ->
                            if (focus.isFocused) focusedCustomerInput = customerPhoneView
                            else if (focusedCustomerInput === customerPhoneView) focusedCustomerInput = null
                        }
                        .semantics { contentDescription = "Customer phone (optional)" },
                )
            }
        }
        startBlockMessage?.let { message ->
            Text(message, color = MaterialTheme.colorScheme.operationalWarning, style = MaterialTheme.typography.labelMedium)
        }
        blockerContent?.invoke()
        if (!embedded) Text(
            if (selectedPackage != null) {
                "Price, duration and controller surcharge are captured now and verified by the server. The timer starts at this tap."
            } else if (fixedTariffUnavailable) {
                "Starting is disabled until the exact tariff has synced. No session or charge will be created."
            } else if (minutes == null) {
                "The start time is saved at this tap. The server verifies it and calculates the final elapsed-time bill."
            } else {
                "The timer and alarm begin at this tap. If the connection drops, the saved start syncs automatically."
            },
            style = MaterialTheme.typography.labelSmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
    }

    val startActionText = selectedPackageTotalMinor?.let {
        "Start ${selectedPackage?.durationMinutes} min · ${it.asRupees()}"
    } ?: "Start session"
    val startActionEnabled = startEnabled && !fixedTariffUnavailable &&
        (!hasFixedTariff || selectedPackage != null)
    val startAction: @Composable (Modifier) -> Unit = { actionModifier ->
        Button(
            onClick = {
                val selected = selectedCustomer
                val snapshotName = when {
                    selected?.customerId != null -> null
                    selected != null -> selected.name?.takeIf(String::isNotBlank)
                    customerMode == "add" -> name.takeIf(String::isNotBlank)
                    else -> null
                }
                val snapshotPhone = when {
                    selected?.customerId != null -> null
                    selected != null -> selected.phone.takeIf(String::isNotBlank)
                    customerMode == "add" -> phone.takeIf(String::isNotBlank)
                    else -> null
                }
                onConfirm(
                    selected?.customerId,
                    snapshotName,
                    snapshotPhone,
                    if (selectedPackage == null) minutes else null,
                    selectedPackage?.id,
                    extraControllers,
                )
            },
            enabled = startActionEnabled,
            shape = Radius.shapeMd,
            colors = ButtonDefaults.buttonColors(
                containerColor = MaterialTheme.colorScheme.primary,
                contentColor = MaterialTheme.colorScheme.onPrimary,
                disabledContainerColor = MaterialTheme.colorScheme.surfaceVariant,
                disabledContentColor = MaterialTheme.colorScheme.onSurfaceVariant,
            ),
            border = BorderStroke(
                1.dp,
                if (startActionEnabled) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.outlineVariant,
            ),
            modifier = actionModifier.heightIn(min = 48.dp).testTag("gaming-start-action"),
        ) {
            Icon(Icons.Filled.PlayArrow, contentDescription = null, modifier = Modifier.size(19.dp))
            Spacer(Modifier.width(Spacing.sm))
            Text(startActionText, style = MaterialTheme.typography.labelLarge, maxLines = 1)
        }
    }
    if (embedded && externallyHostedDial) {
        Column(
            modifier.fillMaxSize().testTag("gaming-start-inline")
                .then(if (pinActions) Modifier else Modifier.onSizeChanged { customerViewportSize = it })
                // Match the shared starting/active footer baseline. A draft-
                // only bottom inset moved Start four pixels above Stop even
                // though both actions use the same reserved support region.
                .padding(top = Spacing.xs),
            verticalArrangement = Arrangement.spacedBy(Spacing.xs),
        ) {
            val editorModifier = if (pinActions) {
                Modifier.weight(1f).fillMaxWidth()
                    .onSizeChanged { customerViewportSize = it }
                    .verticalScroll(rememberScrollState())
            } else {
                Modifier.fillMaxWidth()
            }
            Column(
                editorModifier,
                verticalArrangement = Arrangement.spacedBy(Spacing.xs),
            ) {
                // Keyboard insets can transfer scroll ownership while the
                // inline Shift form is open. Keep its amount and focus mounted.
                if (showInlineBlocker) blockerContent?.invoke() else optionsContent()
            }
            if (!showInlineBlocker) {
                HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
                Column(Modifier.fillMaxWidth()) {
                    blockerActions?.invoke()
                    Box(Modifier.fillMaxWidth().testTag("gaming-primary-action-host")) {
                        startAction(Modifier.fillMaxWidth())
                    }
                    GamingPrimaryActionSupportArea()
                }
            }
        }
        return
    }
    val wideEmbeddedWorkspace = embedded && prominentDurationDial &&
        LocalConfiguration.current.screenWidthDp >= 700
    val hasWorkspaceGlassScene = LocalWorkspaceGlassScene.current != null

    val formContent: @Composable (Boolean, Modifier) -> Unit = { compactIme, formModifier ->
        Surface(
            color = if (embedded || hasWorkspaceGlassScene) {
                Color.Transparent
            } else {
                MaterialTheme.colorScheme.background
            },
            contentColor = MaterialTheme.colorScheme.onSurface,
            modifier = formModifier,
        ) {
            Column(
                Modifier.fillMaxSize()
                    .then(if (embedded) Modifier.background(
                        Brush.verticalGradient(
                            colors = listOf(
                                MaterialTheme.colorScheme.primary.copy(alpha = 0.055f),
                                Color.Transparent,
                                MaterialTheme.colorScheme.primary.copy(alpha = 0.012f),
                            ),
                            endY = 800f,
                        ),
                    ) else Modifier)
                    .padding(
                    horizontal = if (embedded) Spacing.md else Spacing.lgPlus,
                    vertical = if (compactIme || embedded) Spacing.sm else Spacing.md,
                ),
                verticalArrangement = Arrangement.spacedBy(if (compactIme || embedded) Spacing.sm else Spacing.md),
            ) {
                Row(
                    Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(Spacing.md),
                ) {
                    if (!embedded) TextButton(onClick = onDismiss, modifier = Modifier.heightIn(min = 48.dp)) {
                        Icon(Icons.Filled.ChevronLeft, contentDescription = null)
                        Text("Back")
                    }
                    val compactEmbeddedHeader = embedded && LocalConfiguration.current.screenHeightDp < 700
                    Column(Modifier.weight(1f), horizontalAlignment = if (embedded) Alignment.Start else Alignment.CenterHorizontally) {
                        if (embedded && !compactEmbeddedHeader) Text(
                            "START SESSION",
                            color = MaterialTheme.colorScheme.onPrimaryContainer,
                            style = MaterialTheme.typography.labelSmall,
                            fontWeight = FontWeight.SemiBold,
                        )
                        Text(
                            if (embedded) station.name else "START SESSION",
                            color = MaterialTheme.colorScheme.onSurface,
                            style = if (compactEmbeddedHeader) MaterialTheme.typography.titleMedium
                                else if (embedded) MaterialTheme.typography.titleLarge
                                else MaterialTheme.typography.headlineSmall,
                            fontWeight = FontWeight.Bold,
                        )
                        if (!compactIme && !embedded) Text(station.name, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        if (embedded && !compactEmbeddedHeader) Text("Available · select a published duration",
                            color = statusColor(UiTone.Success), style = MaterialTheme.typography.labelMedium)
                    }
                    if (supportsPlayerModes && !embedded) {
                        Text(
                            if (playerCount == 1) "Single mode" else "$playerCount players",
                            color = MaterialTheme.colorScheme.onPrimaryContainer,
                            style = MaterialTheme.typography.labelLarge,
                        )
                    }
                }
                BoxWithConstraints(
                    Modifier.fillMaxWidth().weight(1f),
                    contentAlignment = Alignment.TopCenter,
                ) {
                    val availableFormWidth = maxWidth
                    val availableFormHeight = maxHeight
                    Column(
                        Modifier.widthIn(max = 760.dp).fillMaxWidth()
                            .onSizeChanged { customerViewportSize = it }
                            .verticalScroll(rememberScrollState())
                            .padding(vertical = if (embedded) Spacing.xs else Spacing.md),
                        verticalArrangement = Arrangement.spacedBy(if (embedded) Spacing.xs else Spacing.md),
                    ) {
                        // On tablets the primary action belongs beside the ring. Keeping it
                        // out of a separate footer gives the ring and authoritative timer the
                        // same measured slot while leaving customer controls visible.
                        val wideEmbeddedDial = wideEmbeddedWorkspace && availableFormWidth >= 420.dp
                        if (wideEmbeddedDial) {
                            val dialColumnWidth = (availableFormWidth - Spacing.md) * 0.62f
                            val dialSize = minOf(
                                gamingControlRingSize(LocalConfiguration.current.screenHeightDp),
                                dialColumnWidth,
                                (availableFormHeight - Spacing.xs * 2).coerceAtLeast(160.dp),
                            )
                            Row(
                                Modifier.fillMaxWidth(),
                                horizontalArrangement = Arrangement.spacedBy(Spacing.md),
                                verticalAlignment = Alignment.Top,
                            ) {
                                GamingDurationDial(
                                    choices = durationChoices,
                                    selectedPackageId = selectedPackageId,
                                    onSelect = { selectedPackageId = it },
                                    modifier = Modifier.weight(0.62f),
                                    dialSize = dialSize,
                                    showChoiceChips = durationChoices.size > 2,
                                    gestureContextKey = station,
                                )
                                Column(
                                    Modifier.weight(0.38f),
                                    verticalArrangement = Arrangement.spacedBy(Spacing.xs),
                                ) {
                                    optionsContent()
                                    HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
                                    blockerActions?.invoke()
                                    startAction(Modifier.fillMaxWidth())
                                }
                            }
                        } else {
                            if (prominentDurationDial) {
                                GamingDurationDial(
                                    choices = durationChoices,
                                    selectedPackageId = selectedPackageId,
                                    onSelect = { selectedPackageId = it },
                                    dialSize = when {
                                        embedded && LocalConfiguration.current.screenHeightDp < 700 -> 170.dp
                                        embedded || LocalConfiguration.current.screenHeightDp < 700 -> 220.dp
                                        else -> 320.dp
                                    },
                                    showChoiceChips = durationChoices.size > 2,
                                    gestureContextKey = station,
                                )
                            }
                            optionsContent()
                        }
                    }
                }
                if (!wideEmbeddedWorkspace) {
                    blockerActions?.invoke()
                    HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
                    Box(Modifier.fillMaxWidth(), contentAlignment = Alignment.Center) {
                        startAction(
                            Modifier.widthIn(max = 760.dp)
                                .fillMaxWidth(if (embedded) 1f else 0.9f),
                        )
                    }
                }
                if (!compactIme && !embedded) Text(
                    "No payment yet. Bill after the session ends.",
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    style = MaterialTheme.typography.labelMedium,
                    modifier = Modifier.align(Alignment.CenterHorizontally),
                )
            }
        }
    }
    if (embedded) {
        formContent(false, modifier.fillMaxSize().testTag("gaming-start-inline"))
    } else {
        Dialog(onDismissRequest = onDismiss, properties = gamingImeAwareDialogProperties) {
            val view = LocalView.current
            val density = LocalDensity.current
            val boundsState = remember(view) { LegacyRecoveryBoundsState() }
            fun sampleVisibleBounds(): IntRect? {
                if (!view.isAttachedToWindow) return null
                val frame = android.graphics.Rect()
                view.getWindowVisibleDisplayFrame(frame)
                val origin = IntArray(2)
                view.getLocationOnScreen(origin)
                return legacyRecoveryVisibleBounds(
                    visibleFrame = IntRect(frame.left, frame.top, frame.right, frame.bottom),
                    rootOriginX = origin[0], rootOriginY = origin[1],
                    rootWidth = view.width, rootHeight = view.height,
                )
            }
            DisposableEffect(view) {
                val listener = android.view.ViewTreeObserver.OnPreDrawListener {
                    boundsState.refreshBeforeDraw(sampleVisibleBounds())
                }
                view.viewTreeObserver.addOnPreDrawListener(listener)
                boundsState.refreshBeforeDraw(sampleVisibleBounds())
                onDispose {
                    val observer = view.viewTreeObserver
                    if (observer.isAlive) observer.removeOnPreDrawListener(listener)
                }
            }
            Box(
                Modifier.fillMaxSize()
                    .gamingModalGlass(RectangleShape)
                    .testTag("gaming-start-dialog"),
            ) {
                boundsState.visibleBounds?.let { bounds ->
                    formContent(
                        bounds.height < view.height * 0.75f,
                        Modifier.absoluteOffset(
                            with(density) { bounds.left.toDp() },
                            with(density) { bounds.top.toDp() },
                        ).size(
                            with(density) { bounds.width.toDp() },
                            with(density) { bounds.height.toDp() },
                        ),
                    )
                }
            }
        }
    }
}

@Composable
internal fun StartSessionDialog(
    station: Station,
    packages: List<GamingPackage> = emptyList(),
    customers: List<GamingCustomerOption> = emptyList(),
    online: Boolean = false,
    onSearchCustomer: (String) -> Unit = {},
    onDismiss: () -> Unit,
    onConfirm: (String?, String?, String?, Int?, String?, Int) -> Unit,
    startEnabled: Boolean = true,
    startBlockMessage: String? = null,
    blockerActions: (@Composable () -> Unit)? = null,
    blockerContent: (@Composable () -> Unit)? = null,
) = StartSessionEditor(
    station = station, packages = packages, customers = customers,
    online = online, onSearchCustomer = onSearchCustomer,
    onDismiss = onDismiss, onConfirm = onConfirm,
    startEnabled = startEnabled, startBlockMessage = startBlockMessage,
    blockerActions = blockerActions, blockerContent = blockerContent,
)

@Composable
internal fun gamingPackageChipColors() = FilterChipDefaults.filterChipColors(
    containerColor = MaterialTheme.colorScheme.surface,
    labelColor = MaterialTheme.colorScheme.onSurfaceVariant,
    selectedContainerColor = MaterialTheme.colorScheme.primary,
    selectedLabelColor = MaterialTheme.colorScheme.background,
)

/** One operational action per stable person; attendance intervals remain intact for billing. */
internal fun currentGamingParticipantRows(
    participants: List<GamingParticipantUi>,
): List<GamingParticipantUi> = participants
    .groupBy(GamingParticipantUi::participantIdentityId)
    .values
    .mapNotNull { intervals ->
        val activeIntervals = intervals.filter(GamingParticipantUi::active)
        (activeIntervals.ifEmpty { intervals }).maxWithOrNull(
            compareBy<GamingParticipantUi> { it.joinedAtMillis ?: Long.MIN_VALUE }
                .thenBy { it.leftAtMillis ?: Long.MIN_VALUE }
                .thenBy(GamingParticipantUi::reference),
        )
    }

/** The first retained join orders people, not attendance intervals or raw database IDs. */
internal fun gamingParticipantDisplayName(
    participant: GamingParticipantUi,
    participants: List<GamingParticipantUi>,
): String {
    participant.name?.takeIf(String::isNotBlank)?.let { return it }
    if (participant.customerId != null) return "Saved customer · name not retained"
    val identities = participants.groupBy(GamingParticipantUi::participantIdentityId)
        .entries.sortedWith(compareBy<Map.Entry<String, List<GamingParticipantUi>>> {
            it.value.mapNotNull(GamingParticipantUi::joinedAtMillis).minOrNull() ?: Long.MAX_VALUE
        }.thenBy { it.key })
    val ordinal = identities.indexOfFirst { it.key == participant.participantIdentityId }
    return if (ordinal >= 0) "Added player ${ordinal + 1}" else "Added player · identity not retained"
}

internal fun gamingParticipantStateLabel(participant: GamingParticipantUi): String = when {
    participant.lastError != null -> "Needs review"
    participant.pending && participant.active -> "Waiting to sync Join"
    participant.pending -> "Waiting to sync Leave"
    participant.active -> "Playing now"
    else -> "Left · cumulative fee retained"
}

@Composable
internal fun GamingInlineParticipantEditor(
    session: GameSession,
    participants: List<GamingParticipantUi>,
    customers: List<GamingCustomerOption>,
    wallClock: State<Long>,
    busy: Boolean,
    onJoin: (String?, String?, String?, String?) -> Unit,
    onLeave: (String) -> Unit,
    onClose: () -> Unit,
    modifier: Modifier = Modifier,
    pinConfirmAction: Boolean = false,
    transparentSurface: Boolean = false,
) {
    // rememberSaveable inputs reset live state, but do not validate restored inputs.
    // Player identity and registration drafts belong to the exact session, not just its station.
    androidx.compose.runtime.key(session.id) {
        GamingInlineParticipantEditorContent(
            session = session, participants = participants, customers = customers,
            wallClock = wallClock, busy = busy, onJoin = onJoin, onLeave = onLeave,
            onClose = onClose, modifier = modifier, pinConfirmAction = pinConfirmAction,
            transparentSurface = transparentSurface,
        )
    }
}

@Composable
private fun GamingInlineParticipantEditorContent(
    session: GameSession,
    participants: List<GamingParticipantUi>,
    customers: List<GamingCustomerOption>,
    wallClock: State<Long>,
    busy: Boolean,
    onJoin: (String?, String?, String?, String?) -> Unit,
    onLeave: (String) -> Unit,
    onClose: () -> Unit,
    modifier: Modifier = Modifier,
    pinConfirmAction: Boolean = false,
    transparentSurface: Boolean = false,
) {
    var savedCustomerMode by rememberSaveable(session.id) { mutableStateOf(false) }
    var registerCustomerMode by rememberSaveable(session.id) { mutableStateOf(false) }
    var query by rememberSaveable(session.id) { mutableStateOf("") }
    var guestName by rememberSaveable(session.id) { mutableStateOf("") }
    var registrationPhone by rememberSaveable(session.id) { mutableStateOf("") }
    var selected by remember(session.id) { mutableStateOf<GamingCustomerOption?>(null) }
    val active = participants.filter(GamingParticipantUi::active)
    val currentParticipants = remember(participants) { currentGamingParticipantRows(participants) }
    val activeIdentityIds = active.map(GamingParticipantUi::participantIdentityId).toSet()
    val basePlayers = gamingBookedPlayerCount(session)
    val pendingStart = session.isLocallyPendingPs5PackageStart()
    val canAdd = (session.status == "active" || pendingStart) &&
        gamingLateJoinHasCapacity(session, active.size)
    val frozenNow = remember(session.id, session.status) { System.currentTimeMillis() }
    val nowMillis = if (session.status in setOf("active", "starting")) wallClock.value else frozenNow
    val playElapsedMs = sessionPlayElapsedMillis(session, nowMillis) ?: 0L
    val matches = remember(customers, query) {
        filterGamingCustomerOptions(customers, query).take(5)
    }
    SectionCard(
        title = "Players · ${basePlayers + active.size}/4",
        subtitle = "${active.size} added ${if (active.size == 1) "player" else "players"} playing now · $basePlayers booked",
        modifier = modifier.testTag("gaming-player-inline"),
        contentPadding = PaddingValues(horizontal = Spacing.md, vertical = Spacing.sm),
        contentFillsAvailableHeight = pinConfirmAction,
        surfaceMode = if (transparentSurface) SectionCardSurfaceMode.Transparent
            else SectionCardSurfaceMode.Standard,
        action = {
            TextButton(
                onClick = onClose,
                modifier = Modifier
                    .heightIn(min = 48.dp)
                    .testTag("gaming-player-inline-close"),
            ) { Text("Close") }
        },
    ) {
        val editorBody: @Composable () -> Unit = {
        if (pendingStart) Text(
            "Start and player changes are saved on this tablet and sync in order. Final charges are confirmed at Stop.",
            color = MaterialTheme.colorScheme.operationalWarning,
            style = MaterialTheme.typography.labelSmall,
            modifier = Modifier.testTag("gaming-player-pending-start-guidance"),
        )
        currentParticipants.forEach { participant ->
            Row(
                Modifier.fillMaxWidth().padding(vertical = Spacing.xs),
                horizontalArrangement = Arrangement.spacedBy(Spacing.sm),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Column(Modifier.weight(1f)) {
                    Text(
                        gamingParticipantDisplayName(participant, participants),
                        style = MaterialTheme.typography.labelLarge,
                    )
                    Text(
                        gamingParticipantStateLabel(participant),
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        style = MaterialTheme.typography.labelSmall,
                    )
                    val joinedLabel = participant.joinedAtMillis?.let {
                        Instant.ofEpochMilli(it).toString().businessClockTime()
                    } ?: "time pending"
                    Text(
                        "Joined $joinedLabel",
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        style = MaterialTheme.typography.labelSmall,
                    )
                    val identityIntervals = participants.filter {
                        it.participantIdentityId == participant.participantIdentityId
                    }
                    val cumulativeMillis = gamingParticipantCumulativePlayMillis(
                        identityIntervals,
                        playElapsedMs,
                    )
                    val estimatedFeeMinor = estimatedGamingFriendControllerMinor(
                        identityIntervals,
                        playElapsedMs,
                    )
                    Text(
                        "${formatGamingParticipantDuration(cumulativeMillis)} cumulative play · " +
                            "${estimatedFeeMinor.asRupees()} estimated",
                        color = MaterialTheme.colorScheme.onSurface,
                        style = MaterialTheme.typography.labelMedium,
                        fontWeight = FontWeight.SemiBold,
                    )
                    Text(
                        "30 per started cumulative hour · paused time excluded",
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        style = MaterialTheme.typography.labelSmall,
                    )
                    participant.lastError?.let { error ->
                        Text(
                            error,
                            color = MaterialTheme.colorScheme.operationalDanger,
                            style = MaterialTheme.typography.labelSmall,
                            maxLines = 2,
                            overflow = TextOverflow.Ellipsis,
                        )
                    }
                }
                TextButton(
                    enabled = !busy && (participant.active || (
                        canAdd && participant.identityResolved &&
                            participant.participantIdentityId !in activeIdentityIds
                        )),
                    modifier = Modifier.testTag(
                        "gaming-participant-${participant.participantIdentityId}-" +
                            if (participant.active) "leave" else "rejoin",
                    ),
                    onClick = {
                        if (participant.active) onLeave(participant.reference)
                        else onJoin(participant.customerId, participant.name, null, participant.participantIdentityId)
                    },
                ) { Text(if (participant.active) "Leave" else "Rejoin") }
            }
        }
        if (canAdd) {
            Column(verticalArrangement = Arrangement.spacedBy(Spacing.xs)) {
                Row(
                    Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(Spacing.sm),
                ) {
                    FilterChip(
                        selected = !savedCustomerMode && !registerCustomerMode,
                        onClick = {
                            savedCustomerMode = false
                            registerCustomerMode = false
                            selected = null
                            registrationPhone = ""
                        },
                        label = { Text("Guest") },
                        colors = gamingPackageChipColors(),
                        modifier = Modifier.weight(1f).heightIn(min = 48.dp),
                    )
                    FilterChip(
                        selected = savedCustomerMode,
                        onClick = {
                            savedCustomerMode = true
                            registerCustomerMode = false
                            selected = null
                            registrationPhone = ""
                        },
                        label = { Text("Saved customer") },
                        colors = gamingPackageChipColors(),
                        modifier = Modifier.weight(1f).heightIn(min = 48.dp),
                    )
                }
                FilterChip(
                    selected = registerCustomerMode,
                    onClick = {
                        savedCustomerMode = false
                        registerCustomerMode = true
                        selected = null
                        registrationPhone = ""
                    },
                    label = { Text("Save new customer") },
                    colors = gamingPackageChipColors(),
                    modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp),
                )
            }
            if (savedCustomerMode) {
                OutlinedTextField(
                    value = query,
                    onValueChange = { query = it.take(200); selected = null },
                    label = { Text("Search name or phone") },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth(),
                )
                matches.forEach { option ->
                    TextButton(
                        onClick = { selected = option },
                        modifier = Modifier.fillMaxWidth(),
                    ) {
                        Text(
                            "${option.name?.takeIf(String::isNotBlank) ?: "Saved customer"} · ${option.phone}" +
                                if (selected == option) " · selected" else "",
                            modifier = Modifier.fillMaxWidth(),
                        )
                    }
                }
            } else if (registerCustomerMode) {
                OutlinedTextField(
                    value = guestName,
                    onValueChange = { guestName = it.take(200) },
                    label = { Text("Customer name (optional)") },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth(),
                )
                OutlinedTextField(
                    value = registrationPhone,
                    onValueChange = { registrationPhone = it.take(20) },
                    label = { Text("Phone (required)") },
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Phone),
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth(),
                )
                Text(
                    "This deliberately saves a customer profile before linking the player.",
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    style = MaterialTheme.typography.labelSmall,
                )
            } else {
                OutlinedTextField(
                    value = guestName,
                    onValueChange = { guestName = it.take(200) },
                    label = { Text("Guest name (optional · no points)") },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth(),
                )
            }
        } else {
            Text(
                when {
                    session.status == "paused" -> "Resume the session before adding a player."
                    session.status == "active" || pendingStart ->
                        "All four player places are assigned. A player must leave before another can join."
                    else -> "Resolve this session's saved Start or Stop before adding a player."
                },
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                style = MaterialTheme.typography.labelSmall,
            )
        }
        }
        val confirmAction: @Composable () -> Unit = {
            if (canAdd) ErpButton(
                text = "Confirm join · 30 first hour",
                onClick = {
                    onJoin(
                        selected?.customerId,
                        if (selected == null) guestName.trim().ifEmpty { null } else null,
                        gamingInlineJoinPhone(registerCustomerMode, registrationPhone),
                        null,
                    )
                },
                enabled = !busy && when {
                    savedCustomerMode -> selected?.customerId != null
                    registerCustomerMode -> registrationPhone.trim().length in 4..20
                    else -> true
                },
                leadingIcon = Icons.Filled.People,
                modifier = Modifier.fillMaxWidth().testTag("gaming-player-inline-confirm"),
            )
        }
        if (pinConfirmAction) {
            Column(Modifier.fillMaxSize(), verticalArrangement = Arrangement.spacedBy(Spacing.xs)) {
                Column(
                    Modifier.fillMaxWidth().weight(1f).verticalScroll(rememberScrollState()),
                    verticalArrangement = Arrangement.spacedBy(Spacing.sm),
                ) { editorBody() }
                confirmAction()
            }
        } else {
            editorBody()
            confirmAction()
        }
    }
}

internal fun gamingInlineJoinPhone(registerCustomerMode: Boolean, rawPhone: String): String? =
    rawPhone.trim().takeIf { registerCustomerMode && it.length in 4..20 }

/** Preserve the reviewed entity across tab changes, never rebind it to a live catalogue row. */
private val GamingDrinkReviewSaver = mapSaver<MenuItemEntity?>(
    save = { reviewed ->
        reviewed?.let { item ->
            mapOf(
                "id" to item.id, "categoryId" to item.categoryId, "sku" to item.sku,
                "name" to item.name, "type" to item.type, "basePriceMinor" to item.basePriceMinor,
                "taxRate" to item.taxRate, "hsnCode" to item.hsnCode,
                "priceIncludesTax" to item.priceIncludesTax, "isAvailable" to item.isAvailable,
                "description" to item.description,
            )
        } ?: emptyMap()
    },
    restore = { saved ->
        runCatching {
            if (saved.isEmpty()) null else MenuItemEntity(
                id = saved.getValue("id") as String,
                categoryId = saved.getValue("categoryId") as String,
                sku = saved.getValue("sku") as String,
                name = saved.getValue("name") as String,
                type = saved.getValue("type") as String,
                basePriceMinor = saved.getValue("basePriceMinor") as Long,
                taxRate = saved.getValue("taxRate") as Double,
                hsnCode = saved["hsnCode"] as String?,
                priceIncludesTax = saved.getValue("priceIncludesTax") as Boolean,
                isAvailable = saved.getValue("isAvailable") as Boolean,
                description = saved["description"] as String?,
            )
        }.getOrNull()
    },
)

@Composable
internal fun GamingInlineDrinkEditor(
    session: GameSession,
    items: List<MenuItemEntity>,
    configurableItemIds: Set<String>,
    busy: Boolean,
    onConfirm: (MenuItemEntity, Int) -> Unit,
    onConfigure: (MenuItemEntity) -> Unit,
    onClose: () -> Unit,
    modifier: Modifier = Modifier,
    pinActions: Boolean = false,
    transparentSurface: Boolean = false,
) {
    // rememberSaveable inputs reset live state, but do not validate restored inputs.
    // A replacement session at the same station must never restore another session's reviewed item or quantity.
    androidx.compose.runtime.key(session.id) {
        GamingInlineDrinkEditorContent(
            session = session, items = items, configurableItemIds = configurableItemIds,
            busy = busy, onConfirm = onConfirm, onConfigure = onConfigure,
            onClose = onClose, modifier = modifier, pinActions = pinActions,
            transparentSurface = transparentSurface,
        )
    }
}

@Composable
private fun GamingInlineDrinkEditorContent(
    session: GameSession,
    items: List<MenuItemEntity>,
    configurableItemIds: Set<String>,
    busy: Boolean,
    onConfirm: (MenuItemEntity, Int) -> Unit,
    onConfigure: (MenuItemEntity) -> Unit,
    onClose: () -> Unit,
    modifier: Modifier = Modifier,
    pinActions: Boolean = false,
    transparentSurface: Boolean = false,
) {
    var selected by rememberSaveable(session.id, stateSaver = GamingDrinkReviewSaver) {
        mutableStateOf<MenuItemEntity?>(null)
    }
    var quantity by rememberSaveable(session.id) { mutableIntStateOf(1) }
    var query by rememberSaveable(session.id) { mutableStateOf("") }
    var selectedType by rememberSaveable(session.id) { mutableStateOf<String?>(null) }
    val selectionCurrent = selected?.let { reviewed ->
        reviewed.isAvailable && items.firstOrNull { it.id == reviewed.id } == reviewed &&
            reviewed.id !in configurableItemIds
    } ?: true
    val types = remember(items) { items.map(MenuItemEntity::type).distinct().sorted() }
    val visibleItems = remember(items, query, selectedType) {
        val normalizedQuery = query.trim().lowercase(Locale.ROOT)
        items.asSequence()
            .filter { selectedType == null || it.type == selectedType }
            .filter { normalizedQuery.isEmpty() || it.name.lowercase(Locale.ROOT).contains(normalizedQuery) }
            .sortedBy(MenuItemEntity::name)
            .toList()
    }
    SectionCard(
        title = "Drinks & snacks",
        subtitle = "Add to this session without leaving the timer.",
        modifier = modifier.testTag("gaming-drinks-inline"),
        contentPadding = PaddingValues(horizontal = Spacing.md, vertical = Spacing.sm),
        contentFillsAvailableHeight = pinActions,
        surfaceMode = if (transparentSurface) SectionCardSurfaceMode.Transparent
            else SectionCardSurfaceMode.Standard,
        action = {
            TextButton(
                onClick = onClose,
                modifier = Modifier
                    .heightIn(min = 48.dp)
                    .testTag("gaming-drinks-inline-close"),
            ) { Text("Close") }
        },
    ) {
        if (items.isEmpty() && selected == null) {
            Text(
                "No session items are available. Refresh the menu or enable products in Menu.",
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                style = MaterialTheme.typography.bodySmall,
            )
        } else Column(
            modifier = if (pinActions) Modifier.fillMaxSize() else Modifier.fillMaxWidth(),
            verticalArrangement = Arrangement.spacedBy(Spacing.xs),
        ) {
            val reviewed = selected
            if (reviewed == null) {
                // The real tablet side pane is short once the permanent timer
                // and action footer are accounted for. Search, categories and
                // results therefore share one scroll owner instead of letting
                // the headers consume the catalogue's entire measured height.
                LazyColumn(
                    Modifier.fillMaxWidth().then(
                        if (pinActions) Modifier.weight(1f) else Modifier.heightIn(max = 360.dp),
                    ).testTag("gaming-drinks-catalogue"),
                    verticalArrangement = Arrangement.spacedBy(Spacing.xs),
                ) {
                    item(key = "search") {
                        OutlinedTextField(
                            value = query,
                            onValueChange = {
                                query = it.take(100)
                                selected = null
                                quantity = 1
                            },
                            label = { Text("Search drinks & snacks") },
                            singleLine = true,
                            modifier = Modifier.fillMaxWidth().testTag("gaming-drinks-search"),
                        )
                    }
                    item(key = "categories") {
                        LazyRow(horizontalArrangement = Arrangement.spacedBy(Spacing.xs)) {
                            item {
                                FilterChip(
                                    selected = selectedType == null,
                                    onClick = {
                                        selectedType = null
                                        selected = null
                                        quantity = 1
                                    },
                                    label = { Text("All") },
                                    colors = gamingPackageChipColors(),
                                )
                            }
                            items(types, key = { it }) { type ->
                                FilterChip(
                                    selected = selectedType == type,
                                    onClick = {
                                        selectedType = type
                                        selected = null
                                        quantity = 1
                                    },
                                    label = { Text(type.replaceFirstChar { it.titlecase(Locale.ROOT) }) },
                                    colors = gamingPackageChipColors(),
                                )
                            }
                        }
                    }
                    if (visibleItems.isEmpty()) {
                        item(key = "empty") {
                            Text(
                                "No catalogue items match this search.",
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                                style = MaterialTheme.typography.bodySmall,
                            )
                        }
                    } else {
                        items(visibleItems, key = MenuItemEntity::id) { item ->
                            Row(
                                Modifier.fillMaxWidth().padding(vertical = Spacing.xs),
                                horizontalArrangement = Arrangement.spacedBy(Spacing.sm),
                                verticalAlignment = Alignment.CenterVertically,
                            ) {
                                Column(Modifier.weight(1f)) {
                                    Text(item.name, fontWeight = FontWeight.SemiBold)
                                    Text(
                                        item.basePriceMinor.asRupees(),
                                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                                        style = MaterialTheme.typography.labelSmall,
                                    )
                                }
                                TextButton(
                                    enabled = !busy,
                                    onClick = {
                                        if (item.id in configurableItemIds) onConfigure(item)
                                        else {
                                            selected = item
                                            quantity = 1
                                        }
                                    },
                                ) { Text(if (item.id in configurableItemIds) "Customise" else "Select") }
                            }
                        }
                    }
                }
            } else {
                Column(
                    Modifier.fillMaxWidth().then(
                        if (pinActions) {
                            Modifier.weight(1f).verticalScroll(rememberScrollState())
                        } else {
                            Modifier
                        },
                    ),
                    verticalArrangement = Arrangement.spacedBy(Spacing.xs),
                ) {
                    Row(
                        Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(Spacing.sm),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Column(Modifier.weight(1f)) {
                            Text("Review ${reviewed.name}", fontWeight = FontWeight.SemiBold)
                            Text(
                                "No bill line is created until Confirm add.",
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                                style = MaterialTheme.typography.labelSmall,
                            )
                        }
                        OutlinedButton(
                            enabled = quantity > 1 && !busy && selectionCurrent,
                            onClick = { quantity = (quantity - 1).coerceAtLeast(1) },
                        ) { Text("−") }
                        Text("$quantity", fontWeight = FontWeight.Bold)
                        OutlinedButton(
                            enabled = quantity < 20 && !busy && selectionCurrent,
                            onClick = { quantity = (quantity + 1).coerceAtMost(20) },
                        ) { Text("+") }
                    }
                    if (!selectionCurrent) Text(
                        "This item changed or is no longer available. Choose it again to review the current name and price.",
                        color = MaterialTheme.colorScheme.operationalWarning,
                        style = MaterialTheme.typography.bodySmall,
                        modifier = Modifier.testTag("gaming-drinks-review-stale"),
                    )
                    TextButton(
                        onClick = { selected = null; quantity = 1 },
                        enabled = !busy,
                    ) { Text("Choose another item") }
                }
                ErpButton(
                    text = "Confirm add · ${Math.multiplyExact(reviewed.basePriceMinor, quantity.toLong()).asRupees()}",
                    enabled = !busy && selectionCurrent,
                    onClick = {
                        if (selectionCurrent && selected == reviewed) {
                            val confirmedQuantity = quantity
                            selected = null
                            quantity = 1
                            onConfirm(reviewed, confirmedQuantity)
                        }
                    },
                    modifier = Modifier.fillMaxWidth().testTag("gaming-drinks-inline-confirm"),
                )
            }
        }
    }
}

@Composable
internal fun GamingParticipantsDialog(
    session: GameSession,
    participants: List<GamingParticipantUi>,
    rejectedAction: LocalGamingSessionActionEntity?,
    customers: List<GamingCustomerOption>,
    online: Boolean,
    amendTarget: GamingPackage?,
    onSearchCustomer: (String) -> Unit,
    onJoin: (String?, String?, String?, String?) -> Unit,
    onLeave: (String) -> Unit,
    onAmend: (GamingPackage) -> Unit,
    onDiscardRejected: (String) -> Unit,
    onDismiss: () -> Unit,
) {
    var customerMode by rememberSaveable(session.id) { mutableStateOf("search") }
    var query by rememberSaveable(session.id) { mutableStateOf("") }
    var selected by remember(session.id) { mutableStateOf<GamingCustomerOption?>(null) }
    var name by rememberSaveable(session.id) { mutableStateOf("") }
    var phone by rememberSaveable(session.id) { mutableStateOf("") }
    var pendingJoin by remember(session.id) { mutableStateOf<ParticipantJoinReview?>(null) }
    var pendingLeave by remember(session.id) { mutableStateOf<GamingParticipantUi?>(null) }
    val matches = remember(customers, query) { filterGamingCustomerOptions(customers, query).take(8) }
    val active = participants.filter(GamingParticipantUi::active)
    val basePlayers = gamingBookedPlayerCount(session)
    val includedPlayers = if ((session.effectivePackageVariant ?: session.packageVariantSnapshot) == "dual") 2 else 1
    val playElapsedMs = sessionPlayElapsedMillis(session, System.currentTimeMillis()) ?: 0L
    val friendControllerMinor = estimatedGamingFriendControllerMinor(participants, playElapsedMs)
    val bookedControllerMinor = extraControllerSurchargeMinor(
        session.extraControllers,
        session.timerMinutes ?: session.effectivePackageDurationMinutes
            ?: session.packageDurationMinutesSnapshot ?: 0,
    )
    GamingVisibleWindowDialogFrame(
        onDismissRequest = {
            when {
                pendingJoin != null -> pendingJoin = null
                pendingLeave != null -> pendingLeave = null
                else -> onDismiss()
            }
        },
        title = when {
            pendingJoin != null -> "Review friend join"
            pendingLeave != null -> "Confirm friend leave"
            else -> "Players & booking"
        },
        text = {
            val focusManager = LocalFocusManager.current
            val keyboardController = LocalSoftwareKeyboardController.current
            val review = pendingJoin
            val leaving = pendingLeave
            when {
                review != null -> {
                    val afterJoinFriendMinor = estimatedGamingFriendControllerMinorAfterJoin(
                        participants = participants,
                        currentPlayElapsedMs = playElapsedMs,
                        customerId = review.customerId,
                        phone = review.phone,
                    )
                    Column(verticalArrangement = Arrangement.spacedBy(Spacing.sm)) {
                        Text(
                            review.name?.takeIf(String::isNotBlank)
                                ?: review.phone?.takeIf(String::isNotBlank)
                                ?: "Saved customer",
                            fontWeight = FontWeight.SemiBold,
                        )
                        Text("$basePlayers booked and fixed · ${active.size} late active · ${basePlayers + active.size}/4 now")
                        Text("30 per started cumulative hour · 30 minimum · paused time excluded")
                        Text(
                            "Player-controller fees after join · ${(bookedControllerMinor + afterJoinFriendMinor).asRupees()} estimated",
                            fontWeight = FontWeight.Bold,
                        )
                        Text(
                            "No attendance interval or charge is saved until Confirm join is pressed.",
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                            style = MaterialTheme.typography.labelSmall,
                        )
                    }
                }
                leaving != null -> Text(
                    "${leaving.name?.takeIf(String::isNotBlank) ?: "This friend"} will be marked left at the current actual play-time. Saved intervals remain in the audit history; a later rejoin continues the same cumulative 30-per-started-hour charge.",
                )
                else -> LazyColumn(
                modifier = Modifier
                    .fillMaxWidth()
                    .heightIn(max = 520.dp)
                    .testTag("gaming-players-list"),
                verticalArrangement = Arrangement.spacedBy(Spacing.sm),
            ) {
                item {
                    SectionCard(
                        title = "$basePlayers booked and fixed · ${active.size} late active · ${basePlayers + active.size}/4 total",
                        subtitle = "$includedPlayers included in the package · capacity four",
                    ) {
                        Text(
                            "Added friends are 30 per started cumulative hour each, minimum 30 per friend. Paused time is excluded.",
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                            style = MaterialTheme.typography.bodySmall,
                        )
                        Text(
                            "Player-controller fees now · ${(bookedControllerMinor + friendControllerMinor).asRupees()} estimated",
                            fontWeight = FontWeight.SemiBold,
                        )
                    }
                }
                if (session.isLocallyPendingStart()) {
                    item {
                        Text(
                            "Start and player changes are saved on this tablet. They will sync in order; the final charge is confirmed when the session stops.",
                            color = MaterialTheme.colorScheme.operationalWarning,
                            style = MaterialTheme.typography.labelSmall,
                        )
                    }
                }
                rejectedAction?.let { rejected ->
                    item {
                        SectionCard(
                            title = "Saved action needs review",
                            subtitle = rejected.lastError
                                ?: "The server refused this saved session action.",
                        ) {
                            if (rejected.actionType in setOf(
                                    GamingSessionActionType.AMEND,
                                    GamingSessionActionType.PARTICIPANT_JOIN,
                                    GamingSessionActionType.PARTICIPANT_LEAVE,
                                )
                            ) {
                                TextButton(onClick = { onDiscardRejected(rejected.actionId) }) {
                                    Text("Remove refused action")
                                }
                            }
                        }
                    }
                }
                if (canAmendGamingPackageTo30(session, amendTarget, System.currentTimeMillis())) {
                    item {
                        val target = requireNotNull(amendTarget)
                        val preservedControllerMinor = ((session.amountMinor ?: 0L) -
                            (session.packagePriceMinorSnapshot ?: 0L)).coerceAtLeast(0L)
                        SectionCard(
                            title = "Change booking to 30 minutes",
                            subtitle = "Published ${target.priceMinor.asRupees()} base + " +
                                "${preservedControllerMinor.asRupees()} existing controller fee",
                        ) {
                            ErpButton(
                                text = "Use 30 min · ${(target.priceMinor + preservedControllerMinor).asRupees()}",
                                onClick = { onAmend(target) },
                                intent = ActionIntent.Warning,
                                modifier = Modifier.fillMaxWidth(),
                            )
                        }
                    }
                }
                item {
                    Text("Added friends", style = MaterialTheme.typography.titleSmall)
                }
                if (participants.isEmpty()) {
                    item {
                        Text("No late friends are recorded.", color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                } else {
                    items(participants, key = GamingParticipantUi::reference) { participant ->
                        SectionCard(
                            title = gamingParticipantDisplayName(participant, participants),
                            subtitle = listOfNotNull(
                                participant.phone?.takeIf(String::isNotBlank),
                                when {
                                    participant.lastError != null -> "Needs review"
                                    participant.pending && participant.active -> "Waiting to sync Join"
                                    participant.pending -> "Waiting to sync Leave"
                                    participant.active -> "Playing"
                                    else -> "Left"
                                },
                            ).joinToString(" · "),
                        ) {
                            val joinedLabel = participant.joinedAtMillis?.let {
                                Instant.ofEpochMilli(it).toString().businessClockTime()
                            } ?: "time pending"
                            val leftLabel = participant.leftAtMillis?.let {
                                Instant.ofEpochMilli(it).toString().businessClockTime()
                            }
                            val playedMs = ((participant.leftPlayElapsedMs ?: playElapsedMs) -
                                (participant.joinedPlayElapsedMs ?: playElapsedMs)).coerceAtLeast(0L)
                            val identityIntervals = participants.filter {
                                it.participantIdentityId == participant.participantIdentityId
                            }
                            val cumulativeMillis = gamingParticipantCumulativePlayMillis(
                                identityIntervals,
                                playElapsedMs,
                            )
                            val estimatedFeeMinor = estimatedGamingFriendControllerMinor(
                                identityIntervals,
                                playElapsedMs,
                            )
                            Text(
                                "Joined $joinedLabel · ${leftLabel?.let { "Left $it" } ?: "Playing now"} · " +
                                    "${formatGamingParticipantDuration(playedMs)} this interval",
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                                style = MaterialTheme.typography.labelSmall,
                            )
                            Text(
                                "${formatGamingParticipantDuration(cumulativeMillis)} cumulative · " +
                                    "${estimatedFeeMinor.asRupees()} estimated · 30 per started cumulative hour",
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                                style = MaterialTheme.typography.labelSmall,
                            )
                            if (participant.active) {
                                TextButton(onClick = { pendingLeave = participant }) {
                                    Text(if (session.status == "paused") "Leave at paused time" else "Leave now")
                                }
                            } else if (session.status == "active" &&
                                participant.identityResolved &&
                                participant.participantIdentityId !in active.map(
                                    GamingParticipantUi::participantIdentityId,
                                ).toSet() &&
                                basePlayers + active.size < 4
                            ) {
                                TextButton(onClick = {
                                    pendingJoin = ParticipantJoinReview(
                                        customerId = participant.customerId,
                                        name = participant.name,
                                        phone = null,
                                        participantIdentityId = participant.participantIdentityId,
                                    )
                                }) { Text("Rejoin") }
                            }
                        }
                    }
                }
                if (session.status == "paused") {
                    item {
                        Text(
                            "Friends may leave while paused. Resume before adding another friend.",
                            color = MaterialTheme.colorScheme.operationalWarning,
                            style = MaterialTheme.typography.labelSmall,
                        )
                    }
                } else if (basePlayers + active.size < 4) {
                    item {
                        Row(horizontalArrangement = Arrangement.spacedBy(Spacing.sm)) {
                            FilterChip(
                                selected = customerMode == "search",
                                onClick = { customerMode = "search"; selected = null },
                                label = { Text("Saved customer") },
                                colors = gamingPackageChipColors(),
                            )
                            FilterChip(
                                selected = customerMode == "add",
                                onClick = { customerMode = "add"; selected = null },
                                label = { Text("Guest player") },
                                colors = gamingPackageChipColors(),
                            )
                        }
                    }
                    if (customerMode == "search") {
                        item {
                            OutlinedTextField(
                                value = query,
                                onValueChange = { query = it.take(200); selected = null; onSearchCustomer(query) },
                                label = { Text("Search name or phone") },
                                singleLine = true,
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .testTag("gaming-customer-search"),
                            )
                        }
                        items(matches, key = { it.customerId ?: it.phone }) { option ->
                            TextButton(
                                onClick = {
                                    selected = option
                                    focusManager.clearFocus(force = true)
                                    keyboardController?.hide()
                                },
                                modifier = Modifier.fillMaxWidth(),
                            ) {
                                Text(
                                    "${option.name?.takeIf(String::isNotBlank) ?: "Saved customer"} · ${option.phone}" +
                                        if (selected == option) " · selected" else "",
                                    modifier = Modifier.fillMaxWidth(),
                                )
                            }
                        }
                    } else {
                        item {
                            OutlinedTextField(
                                value = name,
                                onValueChange = { name = it.take(200) },
                                label = { Text("Guest name (optional)") },
                                singleLine = true,
                                modifier = Modifier.fillMaxWidth(),
                            )
                        }
                    }
                    item {
                        ErpButton(
                            text = "Add player",
                            onClick = {
                                focusManager.clearFocus(force = true)
                                keyboardController?.hide()
                                if (customerMode == "search") {
                                    selected?.let {
                                        pendingJoin = ParticipantJoinReview(it.customerId, it.name, it.phone)
                                    }
                                } else {
                                    pendingJoin = ParticipantJoinReview(
                                        customerId = null,
                                        name = name.trim().takeIf(String::isNotEmpty),
                                        phone = null,
                                    )
                                }
                            },
                            enabled = if (customerMode == "search") {
                                selected?.customerId != null
                            } else {
                                true
                            },
                            leadingIcon = Icons.Filled.People,
                            modifier = Modifier
                                .fillMaxWidth()
                                .testTag("gaming-add-player"),
                        )
                        Text(
                            if (online) "Saved actions upload in session order." else "Offline: Join/Leave/Stop remain queued in this exact session order.",
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                            style = MaterialTheme.typography.labelSmall,
                        )
                    }
                } else {
                    item {
                        Text(
                            "Capacity full: this PS5 session already has four players.",
                            color = MaterialTheme.colorScheme.operationalWarning,
                            fontWeight = FontWeight.SemiBold,
                        )
                    }
                }
            }
            }
        },
        confirmButton = {
            val review = pendingJoin
            val leaving = pendingLeave
            when {
                review != null -> {
                    ErpButton(
                        text = "Confirm join",
                        onClick = {
                            pendingJoin = null
                            if (review.customerId != null) {
                                onJoin(review.customerId, null, null, review.participantIdentityId)
                            } else {
                                onJoin(null, review.name, review.phone, review.participantIdentityId)
                            }
                        },
                    )
                }
                leaving != null -> {
                ErpButton(
                    text = if (session.status == "paused") "Confirm leave at paused time" else "Confirm leave now",
                    onClick = {
                        pendingLeave = null
                        onLeave(leaving.reference)
                    },
                )
                }
                else -> TextButton(onClick = onDismiss) { Text("Done") }
            }
        },
        dismissButton = {
            when {
                pendingJoin != null -> TextButton(onClick = { pendingJoin = null }) { Text("Edit") }
                pendingLeave != null -> TextButton(onClick = { pendingLeave = null }) { Text("Keep playing") }
                else -> Unit
            }
        },
    )
}

internal fun estimatedGamingFriendControllerMinor(
    participants: List<GamingParticipantUi>,
    currentPlayElapsedMs: Long,
): Long {
    val cumulativeByCustomer = mutableMapOf<String, Long>()
    participants.filterNot {
        it.pending && !it.active && it.leftPlayElapsedMs == null && it.leftAtMillis == null
    }.forEach { participant ->
        val joined = participant.joinedPlayElapsedMs ?: return@forEach
        val ended = participant.leftPlayElapsedMs ?: currentPlayElapsedMs
        val identity = participant.participantIdentityId
        cumulativeByCustomer[identity] = (cumulativeByCustomer[identity] ?: 0L) +
            (ended - joined).coerceAtLeast(0L)
    }
    return cumulativeByCustomer.values.sumOf { duration ->
        maxOf(1L, (duration + 3_599_999L) / 3_600_000L) * 3_000L
    }
}

internal fun gamingParticipantCumulativePlayMillis(
    participantIntervals: List<GamingParticipantUi>,
    currentPlayElapsedMs: Long,
): Long = participantIntervals.filterNot {
    it.pending && !it.active && it.leftPlayElapsedMs == null && it.leftAtMillis == null
}.sumOf { participant ->
    val joined = participant.joinedPlayElapsedMs ?: return@sumOf 0L
    val ended = participant.leftPlayElapsedMs ?: currentPlayElapsedMs
    (ended - joined).coerceAtLeast(0L)
}

internal fun formatGamingParticipantDuration(durationMillis: Long): String {
    val totalMinutes = durationMillis.coerceAtLeast(0L) / 60_000L
    val hours = totalMinutes / 60L
    val minutes = totalMinutes % 60L
    return if (hours > 0L) "${hours}h ${minutes}m" else "${minutes}m"
}

internal fun estimatedGamingFriendControllerMinorAfterJoin(
    participants: List<GamingParticipantUi>,
    currentPlayElapsedMs: Long,
    customerId: String?,
    phone: String?,
): Long {
    val normalizedPhone = phone?.filter(Char::isDigit)?.takeLast(10)?.takeIf(String::isNotEmpty)
    val resolvedCustomerId = customerId ?: normalizedPhone?.let { candidate ->
        participants.mapNotNull { participant ->
            participant.customerId?.takeIf {
                participant.phone?.filter(Char::isDigit)?.takeLast(10) == candidate
            }
        }.distinct().singleOrNull()
    }
    return estimatedGamingFriendControllerMinor(
        participants + GamingParticipantUi(
            reference = "join-review",
            participantIdentityId = resolvedCustomerId ?: "join-review",
            customerId = resolvedCustomerId,
            name = null,
            phone = normalizedPhone,
            active = true,
            pending = true,
            joinedPlayElapsedMs = currentPlayElapsedMs,
        ),
        currentPlayElapsedMs,
    )
}

internal fun canAmendGamingPackageTo30(
    session: GameSession,
    target: GamingPackage?,
    nowMillis: Long,
): Boolean =
    target != null &&
        (session.status in setOf("active", "paused") ||
            session.isLocallyPendingPs5PackageStart()) &&
        session.orderId == null && session.pauseVersion != null && session.amountMinor != null &&
        session.billingRevision == 0 && session.participantRevision == 0 &&
        session.timerMinutes == 60 && session.packageDurationMinutesSnapshot == 60 &&
        session.packageVariantSnapshot in setOf("single", "dual") &&
        target.kind == "base" && target.durationMinutes == 30 &&
        target.variant == session.packageVariantSnapshot &&
        target.stationType == session.packageStationTypeSnapshot &&
        target.pricingTier == session.packagePricingTierSnapshot &&
        (sessionPlayElapsedMillis(session, nowMillis) ?: Long.MAX_VALUE) < 1_800_000L

private fun Int.asControllerCount(): String =
    "$this extra ${if (this == 1) "controller" else "controllers"}"

internal fun stationFilters(stations: List<Station>): List<StationFilter> {
    val order = listOf("ps5", "racing", "vr", "streaming", "shisha", "other")
    val labels = mapOf(
        "all" to "All",
        "ps5" to "PS5",
        "racing" to "Racing",
        "vr" to "VR",
        "streaming" to "Streaming",
        "shisha" to "Shisha",
        "other" to "Other",
    )
    val present = stations.map { stationFilterId(it.type) }.toSet()
    return listOf(StationFilter("all", "All")) + order.filter { it in present }.map { StationFilter(it, labels.getValue(it)) }
}

private val StationTypeWhitespace = Regex("\\s+")

internal fun stationFilterId(type: String): String {
    val normalized = type.trim().lowercase(Locale.ROOT)
        .replace('_', ' ')
        .replace('-', ' ')
        .replace(StationTypeWhitespace, " ")
    return when (normalized) {
        "ps5", "ps 5", "playstation", "playstation 5", "console", "gaming console" -> "ps5"
        "simulator", "racing", "racing simulator", "simdrive" -> "racing"
        "vr", "virtual reality", "vr pod" -> "vr"
        "streaming", "streaming booth" -> "streaming"
        "hookah", "shisha", "shisha table" -> "shisha"
        else -> "other"
    }
}

internal fun requiresCanonicalGamingTariff(stationType: String): Boolean =
    stationFilterId(stationType) in setOf("ps5", "racing", "vr")

private fun matchingRequiredCanonicalGamingTariffs(
    station: Station,
    packages: List<GamingPackage>,
): List<GamingPackage> = if (requiresCanonicalGamingTariff(station.type)) {
    packages.filter {
        it.stationType == station.type && it.kind == "base" &&
            it.pricingTier == "standard" && it.code.isNotBlank()
    }
} else {
    emptyList()
}

internal fun isRequiredCanonicalGamingTariffMissing(
    station: Station,
    packages: List<GamingPackage>,
): Boolean = requiresCanonicalGamingTariff(station.type) &&
    matchingRequiredCanonicalGamingTariffs(station, packages).isEmpty()

/**
 * Price copy for an available station. PS5 and simulator operation is governed
 * by Code22's fixed catalogue, so the legacy station hourly field must never be
 * advertised as a valid customer tariff for those station types.
 */
internal fun availableStationPricingDescription(
    station: Station,
    packages: List<GamingPackage>,
): String {
    if (!requiresCanonicalGamingTariff(station.type)) {
        return "${station.ratePerHourMinor.asRupees()}/hour"
    }
    val baseTariffs = matchingRequiredCanonicalGamingTariffs(station, packages)
    return baseTariffs.minOfOrNull(GamingPackage::priceMinor)?.let {
        "Fixed packages from ${it.asRupees()}"
    } ?: "Fixed-price tariff not synced"
}

internal fun gamingPackageSelectionLabel(session: GameSession): String? {
    if (!session.isPackageBilling()) return null
    val tier = session.packagePricingTierSnapshot?.takeIf { it == "premium" }?.let { "Premium" }
    val mode = when (session.packageVariantSnapshot) {
        "single" -> "Single"
        "dual" -> when (val players = 2 + session.extraControllers.coerceAtLeast(0)) {
            2 -> "Two players"
            else -> "$players players"
        }
        else -> session.packageVariantSnapshot?.takeIf(String::isNotBlank)?.let(::gamingModeLabel)
    }
    return listOfNotNull(tier, mode).takeIf { it.isNotEmpty() }?.joinToString(" · ")
}

internal fun gamingModeLabel(variant: String): String = when (variant) {
    "simdrive" -> "Racing Sim"
    "vr_racing" -> "VR Racing Sim"
    "vr_games" -> "VR Games"
    else -> variant.replace('_', ' ').split(' ').joinToString(" ") { word ->
        word.replaceFirstChar { if (it.isLowerCase()) it.titlecase() else it.toString() }
    }
}

private fun stationTypeLabel(type: String): String = when (stationFilterId(type)) {
    "ps5" -> "PS5"
    "racing" -> "Racing simulator"
    "vr" -> "VR"
    "streaming" -> "Streaming"
    "shisha" -> "Shisha"
    else -> type.replaceFirstChar { if (it.isLowerCase()) it.titlecase() else it.toString() }
}

private fun stationTypeIcon(type: String): ImageVector = when (stationFilterId(type)) {
    "racing" -> Icons.Filled.DirectionsCar
    "vr" -> Icons.Filled.Visibility
    "streaming" -> Icons.Filled.LiveTv
    "shisha" -> Icons.Filled.Air
    else -> Icons.Filled.SportsEsports
}

@Composable
private fun statusColor(tone: UiTone): Color = when (tone) {
    UiTone.Success -> MaterialTheme.colorScheme.operationalGood
    UiTone.Warning -> MaterialTheme.colorScheme.operationalWarning
    UiTone.Danger -> MaterialTheme.colorScheme.operationalDanger
    UiTone.Information -> MaterialTheme.colorScheme.operationalInformation
    UiTone.Brand -> MaterialTheme.colorScheme.primary
    UiTone.Neutral -> MaterialTheme.colorScheme.onSurfaceVariant
}

@Composable
private fun statusIconBackground(tone: UiTone): Color = when (tone) {
    UiTone.Success -> MaterialTheme.colorScheme.operationalGoodContainer
    UiTone.Warning -> MaterialTheme.colorScheme.operationalWarningContainer
    UiTone.Danger -> MaterialTheme.colorScheme.operationalDangerContainer
    UiTone.Information -> MaterialTheme.colorScheme.operationalInformationContainer
    UiTone.Brand -> MaterialTheme.colorScheme.primary.copy(alpha = 0.12f)
    UiTone.Neutral -> MaterialTheme.colorScheme.secondaryContainer
}

internal fun hasTickingGamingSession(sessions: List<GameSession>): Boolean =
    sessions.any {
        it.status == "active" ||
            (it.status == "starting" && it.localState == GamingSessionState.START_PENDING)
    }

/** START_PENDING is operational play, even before the durable start reaches the server. */
internal fun operationalActiveGamingSessionCount(sessions: List<GameSession>): Int =
    sessions.count {
        it.status in setOf("active", "paused", "stopping") ||
            (it.status == "starting" && it.localState == GamingSessionState.START_PENDING)
    }

/** A locally queued Stop owns an immutable tap timestamp; never keep its visible clock running. */
internal fun elapsedMillis(session: GameSession, nowMillis: Long): Long =
    sessionPlayElapsedMillis(session, nowMillis) ?: 0L

/** Mirrors the fixed backend package surcharge for a session's cumulative duration. */
internal fun extraControllerSurchargeMinor(extraControllers: Int, durationMinutes: Int): Long {
    if (extraControllers <= 0 || durationMinutes <= 0) return 0L
    val startedHours = (durationMinutes + 59L) / 60L
    return extraControllers.toLong() * startedHours * 3_000L
}

/** An extension only charges the increase across the cumulative started-hour boundary. */
internal fun extraControllerExtensionSurchargeMinor(
    extraControllers: Int,
    currentDurationMinutes: Int,
    extensionMinutes: Int,
): Long {
    if (currentDurationMinutes < 0 || extensionMinutes <= 0) return 0L
    return (
        extraControllerSurchargeMinor(extraControllers, currentDurationMinutes + extensionMinutes) -
            extraControllerSurchargeMinor(extraControllers, currentDurationMinutes)
        ).coerceAtLeast(0L)
}

internal fun matchingPackageExtensions(
    session: GameSession?,
    station: Station,
    packages: List<GamingPackage>,
): List<GamingPackage> {
    val lockedSession = session ?: return emptyList()
    val lockedVariant = lockedSession.effectivePackageVariant?.takeIf(String::isNotBlank)
        ?: lockedSession.packageVariantSnapshot?.takeIf(String::isNotBlank)
        ?: return emptyList()
    val lockedStationType = lockedSession.effectivePackageStationType?.takeIf(String::isNotBlank)
        ?: lockedSession.packageStationTypeSnapshot?.takeIf(String::isNotBlank)
        ?: return emptyList()
    val compatibleTiers = packages.filter {
        it.kind == "extension" && it.stationType == lockedStationType &&
            it.variant == lockedVariant
    }.map(GamingPackage::pricingTier).distinct()
    val lockedPricingTier = lockedSession.effectivePackagePricingTier?.takeIf(String::isNotBlank)
        ?: lockedSession.packagePricingTierSnapshot?.takeIf(String::isNotBlank)
        ?: lockedSession.packageId?.let { packageId ->
        packages.firstOrNull { it.id == packageId && it.kind == "base" }?.pricingTier
    } ?: compatibleTiers.singleOrNull() ?: return emptyList()
    return packages.filter {
        it.kind == "extension" && it.stationType == station.type &&
            it.stationType == lockedStationType && it.variant == lockedVariant &&
            it.pricingTier == lockedPricingTier
    }
}

/** Mirrors backend minute-ceiling and minor-unit rounding for a labelled estimate. */
internal fun estimatedCurrentAmountMinor(session: GameSession, nowMillis: Long): Long? {
    if (session.isPackageBilling()) return session.amountMinor
    val rate = session.ratePerHourMinor ?: return null
    val elapsedMillis = sessionPlayElapsedMillis(session, nowMillis) ?: return null
    val billableMinutes = if (elapsedMillis == 0L) 0L else (elapsedMillis + 59_999L) / 60_000L
    if (billableMinutes == 0L || rate <= 0L) return 0L
    return (billableMinutes * rate + 59L) / 60L
}

internal fun sessionAuthorityMessage(
    session: GameSession,
    activeShiftId: String?,
    activeShiftServerConfirmed: Boolean = false,
    online: Boolean = false,
): String? =
    when (session.authority(activeShiftId)) {
        GamingSessionAuthority.CURRENT_SHIFT -> null
        GamingSessionAuthority.NO_OPEN_SHIFT -> "Open a shift to manage this session."
        GamingSessionAuthority.OTHER_SHIFT -> "Managed by the POS shift or terminal that started it."
        GamingSessionAuthority.UNKNOWN -> if (
            session.resolvedStopShiftId(activeShiftId, activeShiftServerConfirmed, online) != null
        ) {
            "This server omitted the session shift. The server will verify this terminal's confirmed open shift."
        } else if (activeShiftServerConfirmed && !online) {
            "The session shift could not be verified while offline. Reconnect and refresh Gaming."
        } else {
            "The session shift could not be verified. Refresh Gaming."
        }
    }

private fun formatElapsed(millis: Long): String {
    val totalSeconds = millis / 1_000
    val hours = totalSeconds / 3_600
    val minutes = (totalSeconds % 3_600) / 60
    val seconds = totalSeconds % 60
    return String.format(Locale.ROOT, "%02d:%02d:%02d", hours, minutes, seconds)
}

private fun sessionWord(count: Int): String = if (count == 1) "session" else "sessions"
