package cloud.dcompany.erp

import cloud.dcompany.erp.ui.theme.operationalDanger
import cloud.dcompany.erp.ui.theme.operationalDangerContainer
import cloud.dcompany.erp.ui.theme.operationalGood
import cloud.dcompany.erp.ui.theme.operationalGoodContainer
import cloud.dcompany.erp.ui.theme.operationalInformation
import cloud.dcompany.erp.ui.theme.operationalInformationContainer
import cloud.dcompany.erp.ui.theme.operationalWarning
import cloud.dcompany.erp.ui.theme.operationalWarningContainer

import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.provider.Settings
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.WindowInsetsSides
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.only
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawing
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.material3.Button
import cloud.dcompany.erp.ui.components.LiquidAlertDialog as AlertDialog
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.SideEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.key
import androidx.compose.ui.graphics.Color
import cloud.dcompany.erp.ui.components.liquidWorkspaceSurface
import cloud.dcompany.erp.ui.theme.LocalWorkspaceGlassScene
import cloud.dcompany.erp.ui.theme.WorkspaceGlassRole
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.unit.dp
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat
import androidx.core.content.FileProvider
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.lifecycle.ViewModelStore
import androidx.lifecycle.ViewModelStoreOwner
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.LocalViewModelStoreOwner
import androidx.lifecycle.viewmodel.compose.viewModel
import cloud.dcompany.erp.ui.AuthState
import cloud.dcompany.erp.ui.SessionViewModel
import cloud.dcompany.erp.ui.TillTakeoverDialog
import cloud.dcompany.erp.ui.TillTakeoverRecovery
import cloud.dcompany.erp.ui.TerminalChangeUiState
import cloud.dcompany.erp.ui.Destination
import cloud.dcompany.erp.ui.WorkspaceScaffold
import cloud.dcompany.erp.ui.WorkspaceLayoutDialog
import cloud.dcompany.erp.ui.rememberWorkspaceLayout
import cloud.dcompany.erp.ui.WorkspaceHomeMode
import cloud.dcompany.erp.ui.MutableWorkspaceRouteAuthority
import cloud.dcompany.erp.ui.WorkspaceRouteRejection
import cloud.dcompany.erp.ui.WorkspaceRouteRequestResult
import cloud.dcompany.erp.ui.allowedDestinations
import cloud.dcompany.erp.ui.canManageSystemSettings
import cloud.dcompany.erp.ui.resolveWorkspaceDestination
import cloud.dcompany.erp.ui.workspaceLocationLabel
import cloud.dcompany.erp.ui.workspaceHomeMode
import cloud.dcompany.erp.ui.usesAdvancedTerminalWorkflow
import cloud.dcompany.erp.ui.screens.accesscontrol.AccessControlScreen
import cloud.dcompany.erp.ui.screens.audit.AuditLogScreen
import cloud.dcompany.erp.ui.screens.analytics.AnalyticsScreen
import cloud.dcompany.erp.ui.screens.home.ExecutiveHomeScreen
import cloud.dcompany.erp.ui.screens.home.StaffHomeScreen
import cloud.dcompany.erp.ui.screens.FreshLoginSuccessScreen
import cloud.dcompany.erp.ui.screens.customers.CustomersScreen
import cloud.dcompany.erp.ui.screens.events.EventsScreen
import cloud.dcompany.erp.ui.screens.memberships.MembershipsScreen
import cloud.dcompany.erp.ui.screens.finance.FinanceScreen
import cloud.dcompany.erp.ui.screens.inventory.InventoryScreen
import cloud.dcompany.erp.ui.screens.kitchen.KitchenScreen
import cloud.dcompany.erp.ui.screens.menu.MenuScreen
import cloud.dcompany.erp.ui.screens.refunds.RefundsScreen
import cloud.dcompany.erp.ui.screens.reports.ReportsScreen
import cloud.dcompany.erp.ui.screens.reservations.ReservationsScreen
import cloud.dcompany.erp.ui.screens.tables.TablesScreen
import cloud.dcompany.erp.ui.screens.settings.SettingsScreen
import cloud.dcompany.erp.ui.screens.settings.HelpScreen
import cloud.dcompany.erp.ui.screens.settings.SupportInboxScreen
import cloud.dcompany.erp.ui.screens.settings.BugReportDialog
import cloud.dcompany.erp.ui.screens.settings.BugReportLaunchContext
import cloud.dcompany.erp.ui.screens.settings.BugReportOwnerScope
import cloud.dcompany.erp.ui.screens.settings.BugReportViewModel
import cloud.dcompany.erp.ui.screens.settings.bugReportConnectivity
import cloud.dcompany.erp.ui.screens.settings.currentAndroidBugReportContext
import cloud.dcompany.erp.ui.screens.staff.StaffScreen
import cloud.dcompany.erp.ui.screens.gaming.GamingScreen
import cloud.dcompany.erp.ui.screens.gaming.GamingDraftScope
import cloud.dcompany.erp.ui.screens.gaming.gamingDraftAuthority
import cloud.dcompany.erp.ui.screens.shift.ShiftScreen
import cloud.dcompany.erp.ui.screens.LoginScreen
import cloud.dcompany.erp.ui.screens.ExecutiveEntrySplash
import cloud.dcompany.erp.ui.screens.PosFavouritesStore
import cloud.dcompany.erp.ui.screens.PosScreen
import cloud.dcompany.erp.ui.screens.posFavouritesScope
import cloud.dcompany.erp.ui.screens.PosViewModel
import cloud.dcompany.erp.ui.screens.TerminalSelectionScreen
import cloud.dcompany.erp.ui.theme.Brand
import cloud.dcompany.erp.ui.theme.AppearancePreference
import cloud.dcompany.erp.ui.theme.syncLaunchAppearance
import cloud.dcompany.erp.ui.theme.AppearanceStore
import cloud.dcompany.erp.ui.theme.DCompanyTheme
import cloud.dcompany.erp.ui.theme.WorkspaceBackgroundController
import cloud.dcompany.erp.core.net.ClientCompatibilityState
import cloud.dcompany.erp.core.net.ClientUpdateNotice
import cloud.dcompany.erp.core.net.safeHttpsUpdateUrl
import cloud.dcompany.erp.core.update.AppUpdateUiState
import cloud.dcompany.erp.core.update.AppUpdateViewModel
import cloud.dcompany.erp.core.update.DirectUpdateMetadataResult
import cloud.dcompany.erp.core.update.InstallerLaunchResult
import cloud.dcompany.erp.core.update.matchesDescriptor
import cloud.dcompany.erp.core.update.validateDirectUpdateMetadata
import cloud.dcompany.erp.core.auth.EffectivePermissions
import cloud.dcompany.erp.core.auth.ErpPermission
import cloud.dcompany.erp.core.auth.canVoidPosLinkedSessions
import cloud.dcompany.erp.core.auth.hasNormalizedOwnerRole
import cloud.dcompany.erp.core.alarm.OperationalNotificationDestination
import cloud.dcompany.erp.core.alarm.OperationalNotificationTarget
import cloud.dcompany.erp.core.alarm.OperationalRouteDecision
import cloud.dcompany.erp.core.alarm.operationalRouteDecision
import cloud.dcompany.erp.core.alarm.operationalTargetExistsInCurrentScope
import cloud.dcompany.erp.core.remote.RemoteUiCommandHost
import cloud.dcompany.erp.core.remote.remoteSemanticUiAdmission
import cloud.dcompany.erp.core.sync.outboxWorkVisibleLabel
import cloud.dcompany.erp.core.sync.summarizeOutboxWork
import cloud.dcompany.erp.core.sync.savedWorkUpdateGuidance
import cloud.dcompany.erp.ui.screens.finance.TenderJournal
import cloud.dcompany.erp.ui.screens.finance.TenderJournalReadiness
import cloud.dcompany.erp.ui.screens.finance.privateTenderJournalStorage
import cloud.dcompany.erp.core.sync.OutboxWorkStatus
import cloud.dcompany.erp.core.diagnostics.AppHealthRecorder
import cloud.dcompany.erp.ui.components.syncAvailabilityProblem
import cloud.dcompany.erp.ui.remote.LocalRemoteCapturePrivacyController
import cloud.dcompany.erp.ui.remote.RemoteAssistanceConsentDialog
import cloud.dcompany.erp.ui.remote.RemoteAssistanceSettingsCard
import cloud.dcompany.erp.ui.remote.RemoteSensitiveContent
import cloud.dcompany.erp.ui.remote.destination
import cloud.dcompany.erp.ui.remote.remoteModule
import cloud.dcompany.erp.ui.remote.remoteRouteKey
import cloud.dcompany.erp.ui.remote.rememberRemoteNotificationAccessAction
import java.io.File

internal fun retainedGamingBillTarget(
    orderId: String,
    allowedDestinations: List<Destination>,
): OperationalNotificationTarget.HeldOrder? = orderId
    .takeIf { it.isNotBlank() && Destination.Pos in allowedDestinations }
    ?.let { OperationalNotificationTarget.HeldOrder(it) }

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        DCompanyApp.instance.notificationRoutes.accept(intent)
        // Use one deterministic edge-to-edge contract on every supported API.
        // Android 15 ignores decor-fitting for targetSdk 35; asking for it on
        // older releases while also applying Compose insets risks divergent
        // (and, on some OEM builds, double-inset) tablet geometry.
        WindowCompat.setDecorFitsSystemWindows(window, false)
        val appearanceStore = AppearanceStore(applicationContext)
        val initialAppearance = appearanceStore.load()
        syncLaunchAppearance(initialAppearance)
        setContent {
            var appearance by remember { mutableStateOf(initialAppearance) }
            CompositionLocalProvider(
                LocalRemoteCapturePrivacyController provides
                    DCompanyApp.instance.remoteAssistance.privacy,
            ) {
                DCompanyTheme(preference = appearance, refinedWorkspaceFinish = true) {
                    Surface(
                        // Android 15 enforces edge-to-edge for targetSdk 35 even
                        // when decor fitting is requested. Paint MaterialTheme.colorScheme.background
                        // across the complete window, including the system-bar
                        // regions, then inset only the interactive workspace.
                        Modifier.fillMaxSize(),
                        color = MaterialTheme.colorScheme.background,
                    ) {
                        Box(
                            // Keep the dock's paint surface under the gesture strip. Individual
                            // controls consume mandatory bottom gestures in the dock itself so
                            // the final system gesture inset cannot become an unpainted chin or a
                            // dead tap zone.
                            Modifier.fillMaxSize().windowInsetsPadding(
                                WindowInsets.safeDrawing.only(
                                    WindowInsetsSides.Top + WindowInsetsSides.Horizontal,
                                ),
                            ),
                        ) {
                            AppRoot(
                                onOpenUpdateLink = ::openSecureUpdate,
                                onInstallVerifiedUpdate = ::requestVerifiedUpdateInstall,
                                onStartHealthRecording = { AppHealthRecorder.start(window) },
                                appearancePreference = appearance,
                                onAppearancePreferenceChanged = { next ->
                                    appearanceStore.save(next)
                                    syncLaunchAppearance(next)
                                    appearance = next
                                },
                            )
                        }
                    }
                }
            }
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        DCompanyApp.instance.notificationRoutes.accept(intent)
    }

    override fun onStart() {
        super.onStart()
        DCompanyApp.instance.remoteAssistance.attachWindow(window)
    }

    override fun onStop() {
        AppHealthRecorder.stop("background")
        DCompanyApp.instance.remoteAssistance.detachWindow(window)
        super.onStop()
    }

    private fun openSecureUpdate(rawUrl: String) {
        val safeUrl = safeHttpsUpdateUrl(rawUrl)
        if (safeUrl == null) {
            Toast.makeText(this, "No safe HTTPS update link is available. Ask an owner for the current app.", Toast.LENGTH_LONG).show()
            return
        }
        val intent = Intent(Intent.ACTION_VIEW, Uri.parse(safeUrl)).apply {
            addCategory(Intent.CATEGORY_BROWSABLE)
        }
        runCatching { startActivity(intent) }.onFailure {
            Toast.makeText(this, "Could not open the update link. Ask an owner for the current app.", Toast.LENGTH_LONG).show()
        }
    }

    /**
     * Direct-distribution builds may hand a fully verified private APK to the
     * system installer. Android still owns the final confirmation. The Play
     * build has neither this capability nor the corresponding manifest entry.
     */
    private fun requestVerifiedUpdateInstall(file: File): InstallerLaunchResult {
        if (!BuildConfig.DIRECT_UPDATES_ENABLED) {
            Toast.makeText(this, "This app build uses the normal update link.", Toast.LENGTH_LONG).show()
            return InstallerLaunchResult.INSTALLER_UNAVAILABLE
        }
        val updateDirectory = File(cacheDir, "verified-updates").canonicalFile
        val candidate = runCatching { file.canonicalFile }.getOrNull()
        if (candidate == null || candidate.parentFile != updateDirectory || !candidate.isFile) {
            Toast.makeText(this, "The verified update file is no longer available. Download it again.", Toast.LENGTH_LONG).show()
            return InstallerLaunchResult.VERIFIED_FILE_UNAVAILABLE
        }
        if (!packageManager.canRequestPackageInstalls()) {
            val settingsIntent = Intent(
                Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                Uri.parse("package:$packageName"),
            )
            return runCatching { startActivity(settingsIntent) }.fold(
                onSuccess = {
                Toast.makeText(
                    this,
                    "Allow installs for D Company ERP, return here, then tap Install update again.",
                    Toast.LENGTH_LONG,
                ).show()
                    InstallerLaunchResult.PERMISSION_REQUIRED
                },
                onFailure = {
                    Toast.makeText(
                        this,
                        "Android could not open the install permission. Ask the device owner for help.",
                        Toast.LENGTH_LONG,
                    ).show()
                    InstallerLaunchResult.INSTALLER_UNAVAILABLE
                },
            )
        }

        val contentUri = runCatching {
            FileProvider.getUriForFile(this, "$packageName.updates", candidate)
        }.getOrElse {
            Toast.makeText(this, "The verified update could not be handed to Android.", Toast.LENGTH_LONG).show()
            return InstallerLaunchResult.INSTALLER_UNAVAILABLE
        }
        val installIntent = Intent(Intent.ACTION_VIEW).apply {
            setDataAndType(contentUri, "application/vnd.android.package-archive")
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            putExtra(Intent.EXTRA_NOT_UNKNOWN_SOURCE, true)
            putExtra(Intent.EXTRA_RETURN_RESULT, false)
        }
        return runCatching { startActivity(installIntent) }.fold(
            onSuccess = { InstallerLaunchResult.OPENED },
            onFailure = {
                Toast.makeText(
                    this,
                    "Android Package Installer could not open. The app was not changed.",
                    Toast.LENGTH_LONG,
                ).show()
                InstallerLaunchResult.INSTALLER_UNAVAILABLE
            },
        )
    }
}

@Composable
private fun WorkspaceNavigationBars() {
    val view = LocalView.current
    val activity = view.context as ComponentActivity
    DisposableEffect(activity, view) {
        val controller = WindowCompat.getInsetsController(activity.window, view)
        val previousBehavior = controller.systemBarsBehavior
        controller.systemBarsBehavior = WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
        controller.hide(WindowInsetsCompat.Type.navigationBars())
        onDispose {
            controller.show(WindowInsetsCompat.Type.navigationBars())
            controller.systemBarsBehavior = previousBehavior
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun AppRoot(
    onOpenUpdateLink: (String) -> Unit,
    onInstallVerifiedUpdate: (File) -> InstallerLaunchResult,
    onStartHealthRecording: () -> Boolean,
    appearancePreference: AppearancePreference,
    onAppearancePreferenceChanged: (AppearancePreference) -> Unit,
    session: SessionViewModel = viewModel(),
    appUpdate: AppUpdateViewModel = viewModel(),
    workspaceBackgrounds: WorkspaceBackgroundController = viewModel(),
) {
    val lifecycle = LocalLifecycleOwner.current.lifecycle
    DisposableEffect(lifecycle, session) {
        val observer = LifecycleEventObserver { _, event ->
            if (event == Lifecycle.Event.ON_STOP) session.clearFreshIncomingTillCredentials()
        }
        lifecycle.addObserver(observer)
        onDispose {
            session.clearFreshIncomingTillCredentials()
            lifecycle.removeObserver(observer)
        }
    }
    val compatibility = DCompanyApp.instance.clientCompatibility
    val compatibilityState by compatibility.state.collectAsStateWithLifecycle()
    val appUpdateState by appUpdate.state.collectAsStateWithLifecycle()
    val workspaceBackgroundState by workspaceBackgrounds.state.collectAsStateWithLifecycle()
    // The connectivity observer owns the user-visible state. Raw per-request
    // outcomes still protect writes immediately, but cannot repeatedly
    // invalidate this entire application root while the network is flapping.
    val connectivity by DCompanyApp.instance.connectivity.presentation.collectAsStateWithLifecycle()
    val networkValidated = connectivity.networkValidated
    val effectiveOnline = connectivity.online
    val syncAvailability = syncAvailabilityProblem(connectivity.phase)
    val unresolvedOutboxGroups by DCompanyApp.instance.db.outboxSafetyDao()
        .observeUnresolvedGroups()
        .collectAsStateWithLifecycle(initialValue = emptyList())
    val protectedWorkFlow = remember { TenderJournal(privateTenderJournalStorage(DCompanyApp.instance)).observeReadiness() }
    val protectedWork by protectedWorkFlow.collectAsStateWithLifecycle(initialValue = TenderJournalReadiness())
    val outboxWorkStatus = remember(unresolvedOutboxGroups, protectedWork) {
        summarizeOutboxWork(unresolvedOutboxGroups).copy(
            protectedReviewCount = protectedWork.reviewCount,
            protectedReviewUnknown = !protectedWork.verified,
        )
    }
    val syncing by DCompanyApp.instance.sync.syncing.collectAsStateWithLifecycle()
    val state by session.state.collectAsStateWithLifecycle()
    val freshLoginPending = (state as? AuthState.SignedIn)?.freshLoginNonce != null
    val signingIn by session.signingIn.collectAsStateWithLifecycle()
    val loginError by session.loginError.collectAsStateWithLifecycle()
    val accountSafetyNotice by session.accountSafetyNotice.collectAsStateWithLifecycle()
    val accessChangeNotice by session.accessChangeNotice.collectAsStateWithLifecycle()
    val terminalChange by session.terminalChange.collectAsStateWithLifecycle()
    val remoteAssistance = DCompanyApp.instance.remoteAssistance
    val remoteAssistanceState by remoteAssistance.uiState.collectAsStateWithLifecycle()
    val remoteActionBinding = remember(remoteAssistanceState) { remoteAssistance.captureUiActions(remoteAssistanceState) }
    val remotePrivacyBlocked by remoteAssistance.privacy.blocked.collectAsStateWithLifecycle()
    val enableRemoteNotifications = rememberRemoteNotificationAccessAction(
        notificationReady = remoteAssistanceState.notificationReady,
        onStatusChanged = remoteAssistance::refreshNotificationReadiness,
    )
    val activeTerminal by DCompanyApp.instance.terminalStore.activeValidatedTerminal.collectAsStateWithLifecycle()
    val pendingNotificationTarget by DCompanyApp.instance.notificationRoutes.pending.collectAsStateWithLifecycle()
    val rejectedNotificationOpenNotice by
        DCompanyApp.instance.notificationRoutes.rejectedOpenNotice.collectAsStateWithLifecycle()
    var notificationRouteNotice by rememberSaveable { mutableStateOf<String?>(null) }

    when (val update = compatibilityState) {
        is ClientCompatibilityState.UpdateRequired -> {
            Box(
                Modifier.fillMaxSize().windowInsetsPadding(
                    WindowInsets.safeDrawing.only(WindowInsetsSides.Bottom),
                ),
            ) {
                RequiredUpdateScreen(
                    notice = update.notice,
                    updateState = appUpdateState,
                    outboxWorkStatus = outboxWorkStatus,
                    onDownload = { appUpdate.download(update.notice) },
                    onCancelDownload = appUpdate::cancel,
                    onDiscardDownload = appUpdate::discard,
                    onOpenUpdateLink = onOpenUpdateLink,
                    onInstall = {
                        appUpdate.verifiedFile(update.notice)?.let { file ->
                            appUpdate.installerLaunchResult(
                                update.notice,
                                onInstallVerifiedUpdate(file),
                            )
                        }
                    },
                )
            }
            return
        }

        // Keep the cached workspace usable while the bounded compatibility
        // preflight runs. An authoritative HTTP 426/UpdateRequired result is
        // still handled above as the only blocking update state.
        ClientCompatibilityState.Checking,
        is ClientCompatibilityState.UpdateAvailable,
        ClientCompatibilityState.Supported -> Unit
    }

    // Keep the notice privacy lease at a stable root call site while its UI
    // moves between Login, setup and workspace scene hosts.
    RemoteSensitiveContent(enabled = !freshLoginPending && (
        accountSafetyNotice != null || accessChangeNotice != null ||
            rejectedNotificationOpenNotice != null || notificationRouteNotice != null
    )) { }
    val rootOverlays: @Composable () -> Unit = {
        if (!freshLoginPending && compatibilityState is ClientCompatibilityState.Checking) {
            CompatibilityCheckOverlay()
        }
        if (!freshLoginPending && accountSafetyNotice != null) {
            RemoteSensitiveContent { AlertDialog(
                onDismissRequest = session::dismissAccountSafetyNotice,
                title = { Text("Account safety lock") },
                text = { Text(accountSafetyNotice.orEmpty()) },
                confirmButton = {
                    TextButton(onClick = session::dismissAccountSafetyNotice) { Text("OK") }
                },
            ) }
        } else if (!freshLoginPending && accessChangeNotice != null) {
            RemoteSensitiveContent { AlertDialog(
                onDismissRequest = session::dismissAccessChangeNotice,
                title = { Text("Access updated") },
                text = { Text(accessChangeNotice.orEmpty()) },
                confirmButton = {
                    TextButton(onClick = session::dismissAccessChangeNotice) { Text("OK") }
                },
            ) }
        } else if (!freshLoginPending && rejectedNotificationOpenNotice != null) {
            RemoteSensitiveContent { AlertDialog(
                onDismissRequest = DCompanyApp.instance.notificationRoutes::dismissRejectedOpenNotice,
                title = { Text("Alert not opened") },
                text = { Text(rejectedNotificationOpenNotice.orEmpty()) },
                confirmButton = {
                    TextButton(
                        onClick = DCompanyApp.instance.notificationRoutes::dismissRejectedOpenNotice,
                    ) { Text("OK") }
                },
            ) }
        } else if (!freshLoginPending && notificationRouteNotice != null) {
            RemoteSensitiveContent { AlertDialog(
                onDismissRequest = { notificationRouteNotice = null },
                title = { Text("Alert could not be opened") },
                text = { Text(notificationRouteNotice.orEmpty()) },
                confirmButton = {
                    TextButton(onClick = { notificationRouteNotice = null }) { Text("OK") }
                },
            ) }
        } else if (!freshLoginPending && compatibilityState is ClientCompatibilityState.UpdateAvailable) {
            val notice = (compatibilityState as ClientCompatibilityState.UpdateAvailable).notice
            OptionalUpdateBanner(
                notice = notice,
                updateState = appUpdateState,
                outboxWorkStatus = outboxWorkStatus,
                onDismiss = compatibility::dismissOptionalUpdate,
                onDownload = { appUpdate.download(notice) },
                onCancelDownload = appUpdate::cancel,
                onDiscardDownload = appUpdate::discard,
                onOpenUpdateLink = onOpenUpdateLink,
                onInstall = {
                    appUpdate.verifiedFile(notice)?.let { file ->
                        appUpdate.installerLaunchResult(notice, onInstallVerifiedUpdate(file))
                    }
                },
            )
        }
    }

    // The authenticated workspace owns its own route/dock inset policy. Every
    // non-workspace auth surface retains the bottom safe inset at this shell.
    Box(
        Modifier.fillMaxSize().then(
            if (state !is AuthState.SignedIn) {
                Modifier.windowInsetsPadding(WindowInsets.safeDrawing.only(WindowInsetsSides.Bottom))
            } else Modifier,
        ),
    ) {
    when (val s = state) {
        is AuthState.Loading -> ExecutiveEntrySplash()

        is AuthState.VerifyingCached -> ExecutiveEntrySplash(
            statusText = "Restoring ${s.me.name}'s workspace safely",
        )

        is AuthState.SigningOut -> Box(Modifier.fillMaxSize(), Alignment.Center) {
            Column(
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(12.dp),
            ) {
                CircularProgressIndicator(color = MaterialTheme.colorScheme.primary)
                Text("Signing out safely…", color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
        }

        is AuthState.SignOutFailed -> Box(Modifier.fillMaxSize(), Alignment.Center) {
            Column(
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(12.dp),
                modifier = Modifier.padding(24.dp),
            ) {
                Text("Couldn't finish sign-out", style = MaterialTheme.typography.titleLarge)
                Text(s.message, color = MaterialTheme.colorScheme.onSurfaceVariant)
                Button(onClick = session::signOut) { Text("Retry sign-out") }
                Text(
                    "If retry still fails, keep this tablet with a manager and contact support.",
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
            }
        }

        is AuthState.SignedOut -> PreLoginViewModelScope {
            Box(Modifier.fillMaxSize()) {
                RemoteSensitiveContent {
                    LoginScreen(
                        signingIn = signingIn,
                        error = loginError,
                        onSignIn = session::signIn,
                        appearancePreference = appearancePreference,
                        onAppearancePreferenceChanged = onAppearancePreferenceChanged,
                        overlay = {
                            if (pendingNotificationTarget != null) {
                                PendingNotificationSignInBanner(pendingNotificationTarget!!)
                            }
                            rootOverlays()
                        },
                    )
                }
            }
        }

        is AuthState.SelectTerminal -> SessionViewModelScope(s.me) {
            val reportConnectivity = bugReportConnectivity(effectiveOnline, networkValidated)
            val bugReportVm: BugReportViewModel = viewModel(
                factory = BugReportViewModel.factory(
                    app = DCompanyApp.instance,
                    owner = BugReportOwnerScope(
                        companyId = s.me.companyId,
                        userId = s.me.userId,
                    ),
                ),
            )
            val bugReportState by bugReportVm.state.collectAsStateWithLifecycle()
            fun openSetupSupport() {
                bugReportVm.open(
                    BugReportLaunchContext(
                        currentScreen = "Workspace setup",
                        lastAction = "Choosing a workspace",
                        errorCode = s.error?.let { "workspace_selection_error" },
                    ),
                )
            }
            TerminalSelectionScreen(
                employeeName = s.me.name,
                selectionCompanyId = s.me.companyId,
                selectionBranchId = s.me.branchId,
                selectionUserId = s.me.userId,
                terminals = s.terminals,
                choosing = s.choosing,
                error = s.error,
                isReassignment = s.reassigning,
                previousTerminalName = s.previousTerminalName,
                onConfirm = session::selectTerminal,
                onRefresh = session::refreshTerminalChoices,
                onExit = if (s.reassigning) session::cancelTerminalReassignment else session::signOut,
                backgroundState = workspaceBackgroundState,
                trailingOverlay = {
                    TextButton(
                        onClick = ::openSetupSupport,
                        modifier = Modifier.align(Alignment.TopEnd).padding(12.dp),
                    ) {
                        Text("Help")
                    }
                    BugReportDialog(
                        state = bugReportState,
                        connectivity = reportConnectivity,
                        onReasonChange = bugReportVm::reasonChanged,
                        onContinuationChange = bugReportVm::continuationChanged,
                        onDescriptionChange = bugReportVm::descriptionChanged,
                        onAttachmentChange = bugReportVm::attachmentChanged,
                        onAttachmentRejected = bugReportVm::attachmentRejected,
                        onAttachmentPreviewReadyChange = bugReportVm::attachmentPreviewReadyChanged,
                        onAttachmentConsentChange = bugReportVm::attachmentConsentChanged,
                        onSubmit = {
                            bugReportVm.submit(
                                currentAndroidBugReportContext(
                                    launchContext = bugReportState.launchContext,
                                    branchId = s.me.branchId,
                                    branchName = s.me.branchName,
                                    terminalId = null,
                                    terminalName = null,
                                    connectivity = reportConnectivity,
                                ),
                            )
                        },
                        onRetry = bugReportVm::retrySubmitted,
                        onOpenHistory = bugReportVm::showHistory,
                        onCloseHistory = bugReportVm::closeHistory,
                        onRefreshHistory = { bugReportVm.refreshHistory(silent = false) },
                        onRetryHistoryItem = bugReportVm::retryHistoryItem,
                        onDiscardHistoryItem = bugReportVm::discardHistoryItem,
                        onDismiss = bugReportVm::dismiss,
                    )
                    rootOverlays()
                },
            )
        }

        // Credentials are intact — this is a connectivity problem, so the fix
        // is a retry, never a login screen that makes staff re-enter a
        // password they never lost.
        is AuthState.Unreachable -> Box(Modifier.fillMaxSize(), Alignment.Center) {
            Column(
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(12.dp),
                modifier = Modifier.padding(24.dp),
            ) {
                Text("Can't reach the server", style = MaterialTheme.typography.titleLarge)
                Text(s.message, color = MaterialTheme.colorScheme.onSurfaceVariant)
                Button(onClick = session::restore) { Text("Retry") }
                TextButton(onClick = session::signOut) { Text("Sign in as someone else") }
            }
        }

        is AuthState.Blocked -> Box(Modifier.fillMaxSize(), Alignment.Center) {
            val takeover by session.tillTakeover.collectAsStateWithLifecycle()
            val retained = takeover?.takeIf { it.intent != null }
            if (retained != null) {
                TillTakeoverRecovery(retained, session::recoverTillTakeover, session::activateIncomingTill,
                    session::verifyOriginalTillLogin, session::cancelUnsentTillTakeover)
            } else {
                Column(
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.spacedBy(12.dp),
                    modifier = Modifier.padding(24.dp),
                ) {
                    Text("Cannot open this workspace", style = MaterialTheme.typography.titleLarge)
                    Text(s.message, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    Button(onClick = session::restore) { Text("Verify again") }
                    TextButton(onClick = session::signOut) { Text("Sign in as someone else") }
                }
            }
        }

        is AuthState.SignedIn -> AuthenticatedWorkspaceHandoff(
            signedIn = s,
            backgroundState = workspaceBackgroundState,
            onContinue = session::acknowledgeFreshLoginHandoff,
        ) {
            WorkspaceNavigationBars()
            // Authority is part of the workspace lifetime. If an owner revokes
            // a module, dispose every feature ViewModel from the old profile
            // so its polling/queued actions cannot continue behind a removed tab.
            SessionViewModelScope(s.me) {
                val workspaceLayout = rememberWorkspaceLayout(s.me.companyId, s.me.userId)
                var showWorkspaceLayout by remember(workspaceLayout) { mutableStateOf(false) }
                DisposableEffect(s.me.companyId, s.me.userId) {
                    AppHealthRecorder.activateScope(
                        DCompanyApp.instance,
                        s.me.companyId,
                        s.me.userId,
                    )
                    onDispose {
                        AppHealthRecorder.deactivateScope(s.me.companyId, s.me.userId)
                    }
                }
                val tillOperator by session.tillOperator.collectAsStateWithLifecycle()
                val tillTakeover by session.tillTakeover.collectAsStateWithLifecycle()
                val tillCompletion by session.tillCompletion.collectAsStateWithLifecycle()
                val operatorLifecycle = LocalLifecycleOwner.current.lifecycle
                DisposableEffect(operatorLifecycle, session) {
                    val observer = LifecycleEventObserver { _, event ->
                        if (event == Lifecycle.Event.ON_RESUME) session.refreshTillOperator()
                    }
                    operatorLifecycle.addObserver(observer)
                    onDispose { operatorLifecycle.removeObserver(observer) }
                }
                val permissions = remember(s.me) { EffectivePermissions.from(s.me) }
                val dailyShift = if (permissions.has(ErpPermission.PosShiftOpen)) cloud.dcompany.erp.ui.screens.shift.sharedShiftViewModel() else null
                val dailyWork = dailyShift?.startWorkState?.collectAsStateWithLifecycle()?.value
                val attendanceWorkspace = cloud.dcompany.erp.ui.screens.staff.time.LocalSharedStaffTime.current
                LaunchedEffect(dailyWork?.completion) {
                    if (dailyWork?.completion != null) {
                        session.refreshTillOperator()
                        if (permissions.has(ErpPermission.StaffAttendanceWrite)) attendanceWorkspace?.refreshShared()
                    }
                }
                val destinations = remember(s.me) { allowedDestinations(s.me) }
                val bugReportVm: BugReportViewModel = viewModel(
                    factory = BugReportViewModel.factory(
                        app = DCompanyApp.instance,
                        owner = BugReportOwnerScope(
                            companyId = s.me.companyId,
                            userId = s.me.userId,
                        ),
                    ),
                )
                val bugReportState by bugReportVm.state.collectAsStateWithLifecycle()
                var confirmSignOut by remember(s.me.userId) { mutableStateOf(false) }
                val currentDestinationState = rememberSaveable(s.me.userId) {
                    // The original GTA prototype opens Staff Home after sign-in.
                    // Notification/deep-link navigation still replaces this explicit default.
                    mutableStateOf(
                        if (Destination.Dashboard in destinations) Destination.Dashboard
                        else resolveWorkspaceDestination(null, destinations),
                    )
                }
                val currentDestination by currentDestinationState
                val operationalFocusState = remember(s.me.userId) {
                    mutableStateOf<OperationalNotificationTarget?>(null)
                }
                var operationalFocus by operationalFocusState
                var exactRefundReceiptOrderId by remember(s.me.userId) {
                    mutableStateOf<String?>(null)
                }
                val currentDestinations = rememberUpdatedState(destinations)
                val routeAuthority = remember(s.me.userId, currentDestinationState) {
                    MutableWorkspaceRouteAuthority(
                        readDestination = { currentDestinationState.value },
                        writeDestination = { currentDestinationState.value = it },
                        allowedDestinations = { currentDestinations.value },
                    )
                }
                fun acceptWorkspaceNavigation(
                    target: Destination,
                    beforeCommit: () -> Unit = {},
                    afterCommit: () -> Unit = {},
                ): Boolean = when (
                    val result = routeAuthority.replace(
                        target = target,
                        beforeCommit = beforeCommit,
                        afterCommit = afterCommit,
                    )
                ) {
                    is WorkspaceRouteRequestResult.Accepted -> {
                        true
                    }

                    is WorkspaceRouteRequestResult.Rejected -> {
                        if (result.reason == WorkspaceRouteRejection.SAME_DESTINATION) {
                            true
                        } else {
                            false
                        }
                    }
                }
                fun finishShellNavigation(target: Destination) {
                    val focusDestination = when (operationalFocusState.value?.destination) {
                        OperationalNotificationDestination.POS -> Destination.Pos
                        OperationalNotificationDestination.GAMING -> Destination.Gaming
                        null -> null
                    }
                    if (focusDestination != target) operationalFocusState.value = null
                }
                LaunchedEffect(pendingNotificationTarget, destinations, s.me.userId) {
                    val target = pendingNotificationTarget ?: return@LaunchedEffect
                    val destination = when (target.destination) {
                        OperationalNotificationDestination.POS -> Destination.Pos
                        OperationalNotificationDestination.GAMING -> Destination.Gaming
                    }
                    when (
                        operationalRouteDecision(
                            signedIn = true,
                            destinationAllowed = destination in destinations,
                        )
                    ) {
                        OperationalRouteDecision.WAIT_FOR_SIGN_IN -> Unit
                        OperationalRouteDecision.ACCESS_DENIED -> {
                            notificationRouteNotice =
                                "This account cannot access ${destination.label}. Ask a manager or " +
                                    "sign in with an authorised account. No order or session was changed."
                            DCompanyApp.instance.notificationRoutes.consume(target)
                        }
                        OperationalRouteDecision.NAVIGATE -> {
                            val resource = if (destination == Destination.Pos) "orders" else "gaming"
                            DCompanyApp.instance.sync.refresh(resource)
                            val exists = operationalTargetExistsInCurrentScope(
                                context = DCompanyApp.instance,
                                target = target,
                            )
                            if (exists) {
                                acceptWorkspaceNavigation(
                                    target = destination,
                                    beforeCommit = {
                                        operationalFocus = target
                                        remoteAssistance.uiGateway.markRouteTransition()
                                    },
                                )
                            } else {
                                notificationRouteNotice = if (
                                    DCompanyApp.instance.connectivity.online.value
                                ) {
                                    when (target) {
                                        is OperationalNotificationTarget.HeldOrder ->
                                            "This order is no longer waiting. It may have been billed or voided on another till."
                                        is OperationalNotificationTarget.GamingSession ->
                                            "This gaming session is no longer active. It may have been stopped on another tablet."
                                    }
                                } else {
                                    "This tablet cannot verify the alert while offline. Reconnect, then refresh ${destination.label}."
                                }
                            }
                            DCompanyApp.instance.notificationRoutes.consume(target)
                        }
                    }
                }
                val validTillCompletion = tillCompletion?.takeIf { session.currentTillCompletion(s.me) === it }
                LaunchedEffect(validTillCompletion) {
                    val notice = validTillCompletion ?: return@LaunchedEffect
                    if (session.currentTillCompletion(s.me) === notice && Destination.Dashboard in destinations &&
                        workspaceHomeMode(s.me, permissions = permissions) == WorkspaceHomeMode.STAFF) {
                        acceptWorkspaceNavigation(Destination.Dashboard, beforeCommit = {
                            finishShellNavigation(Destination.Dashboard)
                            remoteAssistance.uiGateway.markRouteTransition()
                        })
                    }
                }
                val visibleDestination = resolveWorkspaceDestination(currentDestination, destinations)
                LaunchedEffect(visibleDestination) {
                    AppHealthRecorder.setScreen(visibleDestination.name)
                }
                val remoteCommandHost = remember(s.me.userId, destinations, bugReportVm, remoteAssistanceState.actionAuthority) {
                    RemoteUiCommandHost(
                        currentRouteKey = {
                            resolveWorkspaceDestination(
                                currentDestination,
                                destinations,
                            ).remoteRouteKey()
                        },
                        availableModules = {
                            destinations.mapNotNull(Destination::remoteModule).toSet()
                        },
                        semanticActionsAllowed = {
                            remoteSemanticUiAdmission(
                                routeKey = resolveWorkspaceDestination(
                                    currentDestination,
                                    destinations,
                                ).remoteRouteKey(),
                                sensitiveOverlayVisible = remoteAssistance.privacy.snapshot().blocked,
                            )
                        },
                        navigate = { module ->
                            val destination = module.destination()
                            if (destination in destinations) {
                                acceptWorkspaceNavigation(
                                    target = destination,
                                    beforeCommit = remoteAssistance.uiGateway::markRouteTransition,
                                )
                            }
                        },
                        refreshCurrent = {
                            when (resolveWorkspaceDestination(currentDestination, destinations)) {
                                Destination.Help -> {
                                    bugReportVm.refreshHistoryAndAwait(silent = true)
                                }
                                else -> false
                            }
                        },
                    )
                }
                DisposableEffect(remoteCommandHost) {
                    remoteAssistance.uiGateway.attach(remoteCommandHost)
                    onDispose {
                        if (remoteAssistance.uiGateway.detach(remoteCommandHost)) {
                            remoteActionBinding?.original?.let(remoteAssistance::onVisibleWorkspaceUnavailable)
                        }
                    }
                }
                SideEffect {
                    remoteAssistance.uiGateway.reportVisibleRoute(
                        remoteCommandHost,
                        visibleDestination.remoteRouteKey(),
                    )
                }
                val requiresTill = permissions.requiresOperationalWorkspace()
                val locationLabel = workspaceLocationLabel(
                    branchId = s.me.branchId,
                    branchName = s.me.branchName,
                    requiresTill = requiresTill,
                    activeTerminal = activeTerminal,
                )
                val advancedTerminalWorkflow = usesAdvancedTerminalWorkflow(activeTerminal)
                val reportConnectivity = bugReportConnectivity(effectiveOnline, networkValidated)
                fun openSupport() {
                    bugReportVm.open(
                        BugReportLaunchContext(
                            currentScreen = visibleDestination.label,
                            lastAction = "Opened Help from ${visibleDestination.label}",
                            errorCode = when (syncAvailability) {
                                cloud.dcompany.erp.ui.components.SyncAvailabilityProblem.NO_NETWORK ->
                                    "network_offline"
                                cloud.dcompany.erp.ui.components.SyncAvailabilityProblem.SERVER_UNREACHABLE ->
                                    "server_unreachable"
                                cloud.dcompany.erp.ui.components.SyncAvailabilityProblem.VERIFYING ->
                                    "connection_verifying"
                                cloud.dcompany.erp.ui.components.SyncAvailabilityProblem.RECOVERING ->
                                    "connection_recovering"
                                cloud.dcompany.erp.ui.components.SyncAvailabilityProblem.NONE -> null
                            },
                        ),
                    )
                }
                var presentedRemoteGrantId by remember(s.me.userId) { mutableStateOf<String?>(null) }
                val pendingRemoteGrant = remoteAssistanceState.pendingGrant
                LaunchedEffect(
                    pendingRemoteGrant?.grantId,
                    visibleDestination,
                    remotePrivacyBlocked,
                ) {
                    presentedRemoteGrantId = when {
                        pendingRemoteGrant == null -> null
                        !remoteSemanticUiAdmission(
                            visibleDestination.remoteRouteKey(),
                            sensitiveOverlayVisible = false,
                        ) -> null
                        presentedRemoteGrantId == pendingRemoteGrant.grantId -> presentedRemoteGrantId
                        !remotePrivacyBlocked -> pendingRemoteGrant.grantId
                        else -> null
                    }
                }
                WorkspaceScaffold(
                    destinations = destinations,
                    staffAttendanceOnly = permissions.staffAccess().let { !it.canReadDirectory && !it.canManageDirectory },
                    currentDestination = currentDestination,
                    employeeName = s.me.name,
                    tillOperator = tillOperator,
                    signedInActorUserId = s.me.userId,
                    locationLabel = locationLabel,
                    connectivityProblem = syncAvailability,
                    outboxWorkStatus = outboxWorkStatus,
                    syncing = syncing,
                    pendingSupportCount = bugReportState.pendingCount,
                    remoteSupportRequestWaiting = remoteAssistanceState.pendingGrant != null &&
                        Destination.Help in destinations,
                    remoteSupportActive = remoteAssistanceState.activeSession != null,
                    remoteSupportSharingConfirmed = remoteAssistanceState.sharingConfirmed,
                    remoteSupportTarget = remoteActionBinding?.target,
                    remoteSupportResumeAvailable = remoteAssistanceState.canResumeSharing,
                    onResumeRemoteSupport = { remoteActionBinding?.let(remoteAssistance::resumeSharing) },
                    remoteSupportOnline = effectiveOnline,
                    remoteSupportPrivacyProtected = remoteAssistanceState.privacyProtected,
                    remoteSupportLastCommandLabel = remoteAssistanceState.lastCommandLabel,
                    canChangeTill = s.me.protectedAccess && requiresTill && advancedTerminalWorkflow,
                    appearancePreference = appearancePreference,
                    onAppearancePreferenceChanged = onAppearancePreferenceChanged,
                    onOpenSupport = ::openSupport,
                    onChangeTill = session::requestTerminalReassignment,
                    onSignOut = { confirmSignOut = true },
                    onReviewRemoteSupportRequest = {
                        if (Destination.Help in destinations) {
                            acceptWorkspaceNavigation(
                                target = Destination.Help,
                                beforeCommit = remoteAssistance.uiGateway::markRouteTransition,
                                afterCommit = { operationalFocus = null },
                            )
                        }
                    },
                    onStopRemoteSupport = { remoteActionBinding?.let(remoteAssistance::stopByUser) },
                    onDestinationChanged = {
                        acceptWorkspaceNavigation(
                            target = it,
                            beforeCommit = remoteAssistance.uiGateway::markRouteTransition,
                            afterCommit = { finishShellNavigation(it) },
                        )
                    },
                    railRouteAuthority = routeAuthority,
                    onRailDestinationBeforeCommit = {
                        remoteAssistance.uiGateway.markRouteTransition()
                    },
                    onRailDestinationAccepted = ::finishShellNavigation,
                    backgroundState = workspaceBackgroundState,
                    reviewLayout = workspaceLayout,
                    onOpenReviewLayout = { showWorkspaceLayout = true },
                    overlays = {
                        key(s.me.companyId, s.me.userId) {
                            if (showWorkspaceLayout) {
                                WorkspaceLayoutDialog(workspaceLayout) { showWorkspaceLayout = false }
                            }
                            pendingRemoteGrant
                                ?.takeIf { it.grantId == presentedRemoteGrantId }
                                ?.let { grant ->
                                RemoteSensitiveContent {
                                    RemoteAssistanceConsentDialog(
                                        grant = grant,
                                        busy = remoteAssistanceState.decisionInFlight,
                                        onDeny = { remoteActionBinding?.let(remoteAssistance::denyPendingGrant) },
                                        onAllow = { remoteActionBinding?.let(remoteAssistance::allowPendingGrant) },
                                    )
                                }
                            }

                            BugReportDialog(
                                    state = bugReportState,
                                    connectivity = reportConnectivity,
                                    onReasonChange = bugReportVm::reasonChanged,
                                    onContinuationChange = bugReportVm::continuationChanged,
                                    onDescriptionChange = bugReportVm::descriptionChanged,
                                    onAttachmentChange = bugReportVm::attachmentChanged,
                                    onAttachmentRejected = bugReportVm::attachmentRejected,
                                    onAttachmentPreviewReadyChange = bugReportVm::attachmentPreviewReadyChanged,
                                    onAttachmentConsentChange = bugReportVm::attachmentConsentChanged,
                                    onSubmit = {
                                        bugReportVm.submit(
                                            currentAndroidBugReportContext(
                                                launchContext = bugReportState.launchContext,
                                                branchId = s.me.branchId,
                                                branchName = s.me.branchName,
                                                terminalId = activeTerminal?.terminalId,
                                                terminalName = activeTerminal?.terminalName,
                                                connectivity = reportConnectivity,
                                            ),
                                        )
                                    },
                                    onRetry = bugReportVm::retrySubmitted,
                                    onOpenHistory = bugReportVm::showHistory,
                                    onCloseHistory = bugReportVm::closeHistory,
                                    onRefreshHistory = { bugReportVm.refreshHistory(silent = false) },
                                    onRetryHistoryItem = bugReportVm::retryHistoryItem,
                                    onDiscardHistoryItem = bugReportVm::discardHistoryItem,
                                    onDismiss = bugReportVm::dismiss,
                            )

                            if (confirmSignOut) {
                                RemoteSensitiveContent { AlertDialog(
                                    onDismissRequest = { confirmSignOut = false },
                                    title = { Text("Sign out of this tablet?") },
                                    text = {
                                        Text(
                                            (if (cloud.dcompany.erp.ui.hasCashierDuty(s.me)) {
                                                "Close the shop shift or use Change cashier before signing out of cashier duty. " +
                                                    "Attendance is separate; record staff departures from Attendance. "
                                            } else "") + "Unsaved carts and form edits will be discarded; saved work stays on this tablet.",
                                        )
                                    },
                                    confirmButton = {
                                        TextButton(
                                            onClick = {
                                                confirmSignOut = false
                                                session.signOut()
                                            },
                                        ) { Text("Sign out") }
                                    },
                                    dismissButton = {
                                        TextButton(onClick = { confirmSignOut = false }) {
                                            Text("Stay signed in")
                                        }
                                    },
                                ) }
                            }

                            when (val change = terminalChange) {
                                TerminalChangeUiState.Idle -> Unit
                                is TerminalChangeUiState.Confirm -> RemoteSensitiveContent { AlertDialog(
                                    onDismissRequest = session::dismissTerminalChange,
                                    title = { Text("Change this tablet's till?") },
                                    text = {
                                        Text(
                                            "Current till: ${change.terminalName}. The app will first verify a live " +
                                                "connection, a clean Sync queue, no open/closing shift, and no active " +
                                                "or unbilled gaming work. If any check fails, this assignment stays unchanged.",
                                        )
                                    },
                                    confirmButton = {
                                        TextButton(onClick = session::confirmTerminalReassignment) {
                                            Text("Run safety checks")
                                        }
                                    },
                                    dismissButton = {
                                        TextButton(onClick = session::dismissTerminalChange) { Text("Cancel") }
                                    },
                                ) }
                                TerminalChangeUiState.Checking -> RemoteSensitiveContent { AlertDialog(
                                    onDismissRequest = {},
                                    title = { Text("Checking this tablet") },
                                    text = {
                                        Row(
                                            horizontalArrangement = Arrangement.spacedBy(12.dp),
                                            verticalAlignment = Alignment.CenterVertically,
                                        ) {
                                            CircularProgressIndicator(color = MaterialTheme.colorScheme.primary)
                                            Text("Verifying the current till, Shift, Gaming and saved Sync work…")
                                        }
                                    },
                                    confirmButton = {},
                                ) }
                                is TerminalChangeUiState.Blocked -> RemoteSensitiveContent { AlertDialog(
                                    onDismissRequest = session::dismissTerminalChange,
                                    title = { Text("Till not changed") },
                                    text = { Text(change.message) },
                                    confirmButton = {
                                        TextButton(onClick = session::dismissTerminalChange) { Text("OK") }
                                    },
                                ) }
                            }
                            tillTakeover?.takeIf { session.mayPresentTillTakeover(it, s.me) }?.let { expected ->
                                TillTakeoverDialog(expected,
                                    onDismiss = {
                                        if (session.mayPresentTillTakeover(expected, s.me)) session.dismissTillTakeover()
                                    },
                                    onMore = {
                                        if (session.mayPresentTillTakeover(expected, s.me)) session.moreTillCandidates()
                                    },
                                    onConfirm = session::confirmTillTakeover,
                                    savedWorkLabel = outboxWorkVisibleLabel(outboxWorkStatus, syncing, showDetail = true))
                            }
                            rootOverlays()
                        }
                    },
                ) { destination, navigateTo ->
                    when (destination) {
                            Destination.Dashboard -> when (workspaceHomeMode(s.me, permissions = permissions)) {
                                WorkspaceHomeMode.EXECUTIVE -> ExecutiveHomeScreen(
                                    employeeName = s.me.name,
                                    locationLabel = locationLabel,
                                    destinations = destinations,
                                    navigateTo = navigateTo,
                                )
                                WorkspaceHomeMode.STAFF -> StaffHomeScreen(
                                    employeeName = s.me.name,
                                    locationLabel = locationLabel,
                                    destinations = destinations,
                                    navigateTo = navigateTo,
                                    savedWorkLabel = outboxWorkVisibleLabel(outboxWorkStatus, syncing, showDetail = true),
                                    attendanceWork = if (permissions.has(ErpPermission.StaffAttendanceWrite)) {
                                        { cloud.dcompany.erp.ui.screens.staff.time.InlineSharedAttendance() }
                                    } else null,
                                    shiftWork = if (Destination.Shift in destinations) {
                                        {
                                            cloud.dcompany.erp.ui.screens.shift.InlineShiftOpeningWorkspace(
                                                permissions.shiftAccess(), { navigateTo(Destination.Shift) }, fromStaffHome = true,
                                            )
                                        }
                                    } else null,
                                    tillOperator = tillOperator,
                                    online = effectiveOnline,
                                    onAttendance = if (Destination.Staff in destinations &&
                                        cloud.dcompany.erp.ui.screens.staff.time.staffTimeAccess(s.me).canRead) {
                                        { navigateTo(Destination.Staff) }
                                    } else null,
                                    onHandover = if (permissions.has(ErpPermission.PosWrite)) {
                                        { tillOperator?.let { session.showTillTakeoverFromHome(s.me, it) } }
                                    } else null,
                                    onRefreshTill = session::refreshTillOperator,
                                    completionMessage = validTillCompletion?.message,
                                    onDismissCompletion = tillCompletion?.let { notice -> { session.dismissTillCompletion(notice) } },
                                )
                                null -> Unit
                            }
                            Destination.Pos -> {
                                // Constructing a feature ViewModel starts its
                                // initial API pulls. Keep it inside its allowed
                                // destination so hidden tabs cannot generate
                                // background 403s for low-privilege accounts.
                                val pos: PosViewModel = viewModel()
                                LaunchedEffect(pos) { pos.refreshRegisterOnEntry() }
                                val posState by pos.state.collectAsStateWithLifecycle()
                                val recentPosReceipts by pos.recentReceipts.collectAsStateWithLifecycle()
                                val canonicalPosReceipts by pos.canonicalReceipts.collectAsStateWithLifecycle()
                                val receiptHistorySyncState by
                                    pos.receiptHistorySyncState.collectAsStateWithLifecycle()
                                val receiptHistoryLoading by
                                    pos.receiptHistoryLoading.collectAsStateWithLifecycle()
                                val receiptHistoryError by
                                    pos.receiptHistoryError.collectAsStateWithLifecycle()
                                val receiptSearch by pos.receiptSearch.collectAsStateWithLifecycle()
                                val receiptFilterChoices by pos.receiptFilterChoices.collectAsStateWithLifecycle()
                                val eligibleRewardCatalog by
                                    pos.eligibleRewardCatalog.collectAsStateWithLifecycle()
                                val unacknowledgedPosReceipt by pos.unacknowledgedReceipt.collectAsStateWithLifecycle()
                                val posAccess = permissions.posAccess()
                                val app = DCompanyApp.instance
                                val cacheIsolation = app.cacheIsolation
                                val posLease by cacheIsolation.activeLeaseFlow.collectAsStateWithLifecycle()
                                val capturedLease = posLease
                                val favouriteScope = posFavouritesScope(s.me, capturedLease, activeTerminal)
                                val favouritesStore = remember { PosFavouritesStore(app) }
                                var favouriteIds by remember(posLease, favouriteScope) {
                                    mutableStateOf(favouriteScope?.let(favouritesStore::load).orEmpty())
                                }
                                val toggleFavourite: ((String) -> Unit)? = if (
                                    favouriteScope != null && posAccess.canCreateAndCollect
                                ) {
                                    { itemId: String ->
                                        val currentProfile = (session.state.value as? AuthState.SignedIn)?.me
                                        if (currentProfile == s.me && cacheIsolation.currentLease() == capturedLease &&
                                            posFavouritesScope(s.me, capturedLease, app.terminalStore.activeValidatedTerminal.value) == favouriteScope &&
                                            pos.state.value.operationalItems.any { it.id == itemId }
                                        ) {
                                            favouriteIds = favouritesStore.toggle(favouriteScope, itemId)
                                        }
                                    }
                                } else null
                                val heldFocus = operationalFocus
                                    as? OperationalNotificationTarget.HeldOrder
                                LaunchedEffect(heldFocus?.orderId) {
                                    heldFocus?.let { pos.focusHeldOrder(it.orderId) }
                                }
                                PosScreen(
                                    state = posState,
                                    recentReceipts = recentPosReceipts,
                                    canonicalReceipts = canonicalPosReceipts,
                                    receiptHistoryHasMore = receiptHistorySyncState?.hasMore == true,
                                    receiptHistoryLoading = receiptHistoryLoading,
                                    receiptHistoryError = receiptHistoryError,
                                    receiptSearch = receiptSearch,
                                    receiptFilterChoices = receiptFilterChoices,
                                    eligibleRewardCatalog = eligibleRewardCatalog,
                                    unacknowledgedReceipt = unacknowledgedPosReceipt,
                                    access = posAccess,
                                    favouriteItemIds = favouriteIds,
                                    onToggleFavourite = toggleFavourite,
                                    shiftAccess = permissions.shiftAccess(),
                                    onAccessChanged = pos::updateAccess,
                                    onAdd = pos::add,
                                    onAddConfigured = pos::addConfigured,
                                    onRemove = pos::remove,
                                    onIncrementLine = pos::incrementLine,
                                    onDecrementLine = pos::decrementLine,
                                    onSelectCategory = pos::selectCategory,
                                    onClearCart = pos::clearCart,
                                    onUpdateDraftDetails = pos::updateDraftDetails,
                                    onRefresh = pos::refresh,
                                    onPrepareDirectCheckout = pos::prepareDirectCheckout,
                                    onContinueDirectCheckout = pos::continueDirectCheckout,
                                    onDismissDirectCheckout = pos::dismissDirectCheckout,
                                    onConfirmDirectZero = pos::confirmDirectZero,
                                    onRedeemDirectPoints = pos::redeemDirectPoints,
                                    onRedeemDirectReward = pos::redeemDirectReward,
                                    onRefreshEligibleRewards = pos::refreshEligibleRewards,
                                    onCapture = pos::captureSale,
                                    onCaptureSplit = pos::captureSplitSale,
                                    onRetryRejectedSale = pos::retryRejectedSale,
                                    onRetryHeldPayment = pos::retryRejectedHeldPayment,
                                    onPrepareHeldOrder = pos::prepareHeldOrderReview,
                                    onUpdateHeldOrderDiscount = pos::updateHeldOrderDiscount,
                                    onContinueHeldOrder = pos::prepareHeldOrderCheckout,
                                    onConfirmHeldOrder = pos::confirmHeldOrderPayment,
                                    onConfirmHeldOrderSplit = pos::confirmHeldOrderSplitPayment,
                                    onConfirmHeldOrderZero = pos::confirmHeldOrderZero,
                                    onVoidOrder = pos::voidOrder,
                                    onDismissHeldOrderReview = pos::dismissHeldOrderReview,
                                    onDismissHeldOrder = pos::dismissHeldOrderCheckout,
                                    onDismissNotice = pos::dismissNotice,
                                    onAcknowledgeReceipt = pos::acknowledgeReceipt,
                                    onRefreshReceiptHistory = pos::refreshReceiptHistory,
                                    onLoadMoreReceiptHistory = pos::loadMoreReceiptHistory,
                                    onOpenCanonicalReceipt = pos::refreshReceiptHistoryDetail,
                                    onSearchReceiptHistory = pos::searchReceiptHistory,
                                    onLoadMoreReceiptSearch = pos::loadMoreReceiptSearch,
                                    onRefundCanonicalReceipt = if (Destination.Refunds in destinations) {
                                        { receipt ->
                                            acceptWorkspaceNavigation(
                                                target = Destination.Refunds,
                                                beforeCommit = {
                                                    exactRefundReceiptOrderId = receipt.orderId
                                                },
                                            )
                                        }
                                    } else null,
                                    onFocusOldestOverdue = pos::focusOldestOverdueOrder,
                                    onSnoozeOverdue = pos::snoozeOverdueBanner,
                                    onUnmuteOverdue = pos::unmuteOverdueBanner,
                                    onDismissHeldFocus = {
                                        pos.dismissHeldOrderFocus()
                                        if (operationalFocus is OperationalNotificationTarget.HeldOrder) {
                                            operationalFocus = null
                                        }
                                    },
                                )
                            }
                            Destination.Gaming -> {
                                val gamingFocus = operationalFocus
                                    as? OperationalNotificationTarget.GamingSession
                                GamingDraftScope(
                                    gamingDraftAuthority(
                                        s.me, DCompanyApp.instance.cacheIsolation.currentLease(),
                                        activeTerminal?.terminalId,
                                    ),
                                ) {
                                    GamingScreen(
                                        access = permissions.gamingAccess().let { granted ->
                                            granted.copy(
                                                canVoidUnlinkedSessionsAcrossShifts =
                                                    s.me.roles.hasNormalizedOwnerRole(),
                                                canVoidPosLinkedSessions =
                                                    s.me.canVoidPosLinkedSessions(),
                                                canReconcileLegacySessions =
                                                    granted.canReconcileLegacySessions &&
                                                        s.me.protectedAccess && s.me.auditAccess,
                                            )
                                        },
                                        shiftAccess = permissions.shiftAccess(),
                                        focusSessionId = gamingFocus?.sessionId,
                                        focusStationId = gamingFocus?.stationId,
                                        reviewLayout = workspaceLayout,
                                        onDismissFocus = { operationalFocus = null },
                                        onOpenRetainedOrder = { orderId ->
                                            retainedGamingBillTarget(orderId, destinations)?.let { target ->
                                                acceptWorkspaceNavigation(
                                                    target = Destination.Pos,
                                                    beforeCommit = { operationalFocus = target },
                                                )
                                            }
                                        },
                                    )
                                }
                            }
                            Destination.Tables -> TablesScreen(access = permissions.tablesAccess())
                            Destination.Reservations -> ReservationsScreen(
                                access = permissions.reservationsAccess(),
                            )
                            Destination.Kitchen -> KitchenScreen(
                                access = permissions.kitchenAccess(),
                                onExit = {
                                    // A dedicated kitchen account has no POS
                                    // destination.  Sending it to POS used to
                                    // be silently ignored, which made "Exit
                                    // KDS" look broken.  Operational accounts
                                    // return to POS; kitchen-only accounts get
                                    // the normal, explicit sign-out warning.
                                    if (Destination.Pos in destinations) {
                                        navigateTo(Destination.Pos)
                                    } else {
                                        confirmSignOut = true
                                    }
                                },
                            )
                            Destination.Shift -> {
                                ShiftScreen(access = permissions.shiftAccess(),
                                    operatorLabel = tillOperator?.shiftContextLabel ?: "Cashier status unavailable",
                                    operatorDetail = tillOperator?.detail ?: "Signed in: ${s.me.name}",
                                    onAttendance = if (Destination.Staff in destinations && cloud.dcompany.erp.ui.screens.staff.time.staffTimeAccess(s.me).canRead) {
                                        { navigateTo(Destination.Staff) }
                                    } else null,
                                    onHandover = (session::showTillTakeover).takeIf { permissions.has(ErpPermission.PosWrite) },
                                    onReviewPos = if (Destination.Pos in destinations) {
                                        { navigateTo(Destination.Pos) }
                                    } else null,
                                    onReviewGaming = if (Destination.Gaming in destinations) {
                                        { navigateTo(Destination.Gaming) }
                                    } else null,
                                )
                            }
                            Destination.Customers -> CustomersScreen(access = permissions.customersAccess())
                            Destination.Menu -> MenuScreen(access = permissions.menuAccess())
                            Destination.Staff -> StaffScreen(
                                profile = s.me,
                                access = permissions.staffAccess(),
                            )
                            Destination.Inventory -> InventoryScreen(access = permissions.inventoryAccess())
                            Destination.Reports -> ReportsScreen(access = permissions.reportsAccess())
                            Destination.Analytics -> AnalyticsScreen()
                            Destination.Finance -> FinanceScreen(access = permissions.financeAccess())
                            Destination.Events -> EventsScreen(access = permissions.eventsAccess())
                            Destination.Memberships -> MembershipsScreen(
                                access = permissions.membershipAccess(s.me),
                            )
                            Destination.Refunds -> RefundsScreen(
                                exactReceiptOrderId = exactRefundReceiptOrderId,
                                onExactReceiptConsumed = { exactRefundReceiptOrderId = null },
                            )
                            Destination.AuditLog -> AuditLogScreen()
                            Destination.AccessControl -> AccessControlScreen()
                            Destination.Settings -> SettingsScreen(
                                canManageSystem = canManageSystemSettings(s.me),
                                statusProfile = s.me,
                                onPasswordChanged = session::expireAfterPasswordChange,
                                onReportProblem = ::openSupport,
                                onStartHealthRecording = onStartHealthRecording,
                                remoteAssistanceContent = {
                                    RemoteAssistanceSettingsCard(
                                        state = remoteAssistanceState,
                                        onStop = { remoteActionBinding?.let(remoteAssistance::stopByUser) },
                                        onRevoke = { remoteActionBinding?.let(remoteAssistance::revokeConsent) },
                                        onResume = { remoteActionBinding?.let(remoteAssistance::resumeSharing) },
                                        onEnableNotifications = enableRemoteNotifications,
                                        onReplaceDeviceKey = { remoteActionBinding?.let(remoteAssistance::startDeviceKeyReplacement) },
                                    )
                                },
                                workspaceBackgroundState = workspaceBackgroundState,
                                onImportWorkspaceBackground = workspaceBackgrounds::import,
                                onResetWorkspaceBackground = workspaceBackgrounds::reset,
                                onSelectWorkspaceBackgroundPreset = workspaceBackgrounds::selectPreset,
                                onUseSavedWorkspaceBackground = workspaceBackgrounds::useSavedCustom,
                                onCancelWorkspaceBackgroundOperation = workspaceBackgrounds::cancel,
                                onClearWorkspaceBackgroundNotice = workspaceBackgrounds::clearNotice,
                            )
                            Destination.SupportInbox -> SupportInboxScreen()
                            Destination.Help -> HelpScreen(
                                pendingRequestCount = bugReportState.pendingCount,
                                onReportProblem = ::openSupport,
                                onOpenMyRequests = {
                                    openSupport()
                                    bugReportVm.showHistory()
                                },
                            )
                    }
                }


            }
        }
    }
    }

    val recoveryState by androidx.compose.runtime.rememberUpdatedState(state)
    val recoverySigningIn by androidx.compose.runtime.rememberUpdatedState(signingIn)
    val expectedRecoveryState = state
    cloud.dcompany.erp.ui.screens.shift.work.SavedStartWorkRecoveryHost(
        workspaceKey = state,
        available = !signingIn && (state is AuthState.SignedOut || state is AuthState.Blocked ||
            state is AuthState.Unreachable || state is AuthState.SelectTerminal || state is AuthState.SignOutFailed),
        stillVisible = { !recoverySigningIn && recoveryState === expectedRecoveryState },
    )

    if (state !is AuthState.SignedIn && state !is AuthState.SignedOut &&
        state !is AuthState.SelectTerminal) {
        rootOverlays()
    }

}

/**
 * Keeps the entire authenticated workspace subtree absent until the exact
 * explicit-login handoff is consumed. Tests exercise this same production
 * branch with a sentinel workspace rather than mirroring its condition.
 */
@Composable
internal fun AuthenticatedWorkspaceHandoff(
    signedIn: AuthState.SignedIn,
    backgroundState: cloud.dcompany.erp.ui.theme.WorkspaceBackgroundUiState,
    onContinue: (Long) -> Boolean,
    workspace: @Composable () -> Unit,
) {
    val nonce = signedIn.freshLoginNonce
    if (nonce == null) {
        workspace()
    } else {
        // The original GTA flow lands directly on Staff Home. Keep the exact
        // one-shot nonce acknowledgement and lineage guard, but do not make
        // staff swipe through a cosmetic interstitial before the workspace.
        var automaticAcknowledgementFailed by remember(nonce) { mutableStateOf(false) }
        LaunchedEffect(nonce) {
            if (!onContinue(nonce)) automaticAcknowledgementFailed = true
        }
        if (automaticAcknowledgementFailed) {
            // Preserve the existing guarded recovery for a rare stale-session
            // race; the normal successful path never composes this prompt.
            RemoteSensitiveContent {
                FreshLoginSuccessScreen(
                    nonce = nonce,
                    employeeName = signedIn.me.name,
                    backgroundState = backgroundState,
                    onContinue = onContinue,
                )
            }
        } else {
            Box(Modifier.fillMaxSize().testTag("fresh-login-acknowledging"))
        }
    }
}

@Composable
private fun CompatibilityCheckOverlay() {
    val glass = LocalWorkspaceGlassScene.current != null
    Box(
        Modifier.fillMaxWidth().padding(16.dp),
        contentAlignment = Alignment.TopCenter,
    ) {
        Surface(
            modifier = if (glass) Modifier.liquidWorkspaceSurface(
                cloud.dcompany.erp.ui.theme.Radius.shapePill, WorkspaceGlassRole.UTILITY,
            ) else Modifier,
            color = if (glass) Color.Transparent else MaterialTheme.colorScheme.surfaceVariant,
            shape = cloud.dcompany.erp.ui.theme.Radius.shapePill,
            shadowElevation = if (glass) 0.dp else 4.dp,
        ) {
            Row(
                Modifier.padding(horizontal = 16.dp, vertical = 10.dp),
                horizontalArrangement = Arrangement.spacedBy(12.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                CircularProgressIndicator(
                    color = MaterialTheme.colorScheme.primary,
                    strokeWidth = 2.dp,
                    modifier = Modifier.size(18.dp),
                )
                Text(
                    "Checking for app updates · cached work remains available",
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    style = MaterialTheme.typography.bodySmall,
                )
            }
        }
    }
}

@Composable
private fun PendingNotificationSignInBanner(target: OperationalNotificationTarget) {
    val glass = LocalWorkspaceGlassScene.current != null
    Box(
        Modifier.fillMaxSize().padding(16.dp),
        contentAlignment = Alignment.TopCenter,
    ) {
        Surface(
            modifier = if (glass) Modifier.liquidWorkspaceSurface(
                cloud.dcompany.erp.ui.theme.Radius.shapeMd, WorkspaceGlassRole.UTILITY,
            ) else Modifier,
            color = if (glass) Color.Transparent else MaterialTheme.colorScheme.surfaceVariant,
            shape = cloud.dcompany.erp.ui.theme.Radius.shapeMd,
        ) {
            Text(
                text = when (target) {
                    is OperationalNotificationTarget.HeldOrder ->
                        "Sign in to open this held-order alert. Nothing will be billed automatically."
                    is OperationalNotificationTarget.GamingSession ->
                        "Sign in to open this gaming-session alert. Nothing will be stopped automatically."
                },
                modifier = Modifier.padding(horizontal = 16.dp, vertical = 10.dp),
                color = MaterialTheme.colorScheme.onSurface,
                style = MaterialTheme.typography.bodySmall,
            )
        }
    }
}

/**
 * Feature ViewModels belong to one authenticated session, not to the whole
 * Activity. Clearing this store on logout/account switch prevents carts,
 * form drafts, polling jobs, and one employee's notices appearing for the
 * next employee who uses the same cafe tablet.
 */
private class AuthenticatedViewModelStoreOwner : ViewModelStoreOwner {
    override val viewModelStore = ViewModelStore()
}

/** Password-recovery secrets and challenges live only while Login is visible. */
@Composable
private fun PreLoginViewModelScope(content: @Composable () -> Unit) {
    val owner = remember { AuthenticatedViewModelStoreOwner() }
    DisposableEffect(owner) {
        onDispose { owner.viewModelStore.clear() }
    }
    CompositionLocalProvider(LocalViewModelStoreOwner provides owner, content = content)
}

@Composable
private fun SessionViewModelScope(
    sessionKey: Any,
    content: @Composable () -> Unit,
) {
    val owner = remember(sessionKey) { AuthenticatedViewModelStoreOwner() }
    DisposableEffect(owner) {
        onDispose { owner.viewModelStore.clear() }
    }
    CompositionLocalProvider(LocalViewModelStoreOwner provides owner) {
        if (sessionKey is cloud.dcompany.erp.core.net.MeResponse) cloud.dcompany.erp.ui.screens.staff.time.SharedStaffTimeWorkspace(sessionKey, content)
        else content()
    }
}

internal fun optionalUpdateMayDismiss(
    notice: ClientUpdateNotice,
    state: AppUpdateUiState,
    installedVersionCode: Int = BuildConfig.VERSION_CODE,
): Boolean {
    val descriptor = (validateDirectUpdateMetadata(notice, installedVersionCode) as? DirectUpdateMetadataResult.Valid)
        ?.descriptor ?: return true
    val active = state is AppUpdateUiState.Downloading || state is AppUpdateUiState.Verifying
    return !active || !state.matchesDescriptor(descriptor)
}

/** A banner, not a dialog: staff can keep using the till without dismissing it. */
@Composable
internal fun OptionalUpdateBanner(
    notice: ClientUpdateNotice,
    updateState: AppUpdateUiState,
    outboxWorkStatus: OutboxWorkStatus,
    onDismiss: () -> Unit,
    onDownload: () -> Unit,
    onCancelDownload: () -> Unit,
    onDiscardDownload: () -> Unit,
    onOpenUpdateLink: (String) -> Unit,
    onInstall: () -> Unit,
) {
    val glass = LocalWorkspaceGlassScene.current != null
    Box(
        modifier = Modifier.fillMaxSize().padding(16.dp),
        contentAlignment = Alignment.TopCenter,
    ) {
        Surface(
            modifier = if (glass) Modifier.liquidWorkspaceSurface(
                cloud.dcompany.erp.ui.theme.Radius.shapeMd, WorkspaceGlassRole.UTILITY,
            ) else Modifier,
            color = if (glass) Color.Transparent else MaterialTheme.colorScheme.surfaceVariant,
            shape = cloud.dcompany.erp.ui.theme.Radius.shapeMd,
        ) {
            Column(
                modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 10.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                Row(
                    horizontalArrangement = Arrangement.spacedBy(12.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Column(Modifier.weight(1f)) {
                    Text("App update available", color = MaterialTheme.colorScheme.onSurface, style = MaterialTheme.typography.titleSmall)
                    Text(notice.message, color = MaterialTheme.colorScheme.onSurfaceVariant, style = MaterialTheme.typography.bodySmall)
                        UpdateVersionAndNotes(notice, compact = true)
                    }
                    TextButton(
                        onClick = onDismiss,
                        enabled = optionalUpdateMayDismiss(notice, updateState),
                    ) { Text("Later") }
                }
                UpdateActionArea(
                    notice = notice,
                    state = updateState,
                    outboxWorkStatus = outboxWorkStatus,
                    onDownload = onDownload,
                    onCancelDownload = onCancelDownload,
                    onDiscardDownload = onDiscardDownload,
                    onOpenUpdateLink = {
                        onDismiss()
                        onOpenUpdateLink(it)
                    },
                    onInstall = onInstall,
                    compact = true,
                )
            }
        }
    }
}

@Composable
private fun RequiredUpdateScreen(
    notice: ClientUpdateNotice,
    updateState: AppUpdateUiState,
    outboxWorkStatus: OutboxWorkStatus,
    onDownload: () -> Unit,
    onCancelDownload: () -> Unit,
    onDiscardDownload: () -> Unit,
    onOpenUpdateLink: (String) -> Unit,
    onInstall: () -> Unit,
) {
    Box(Modifier.fillMaxSize().padding(24.dp), Alignment.Center) {
        Surface(
            color = MaterialTheme.colorScheme.surfaceVariant,
            shape = cloud.dcompany.erp.ui.theme.Radius.shapeLg,
        ) {
            Column(
                modifier = Modifier.padding(24.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(14.dp),
            ) {
                Text("App update required", style = MaterialTheme.typography.headlineSmall, color = MaterialTheme.colorScheme.onSurface)
                Text(notice.message, color = MaterialTheme.colorScheme.onSurfaceVariant)
                if (notice.minimumSupportedVersionCode != null) {
                    Text(
                        "Installed build ${notice.currentVersionCode ?: BuildConfig.VERSION_CODE} · " +
                            "minimum supported ${notice.minimumSupportedVersionCode}",
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        style = MaterialTheme.typography.labelMedium,
                    )
                }
                UpdateVersionAndNotes(notice, compact = false)
                Text(
                    "This is an in-place update. Your signed-in account, local database, and saved offline work stay on this device. Never uninstall or clear app data to update.",
                    color = MaterialTheme.colorScheme.onSurface,
                )
                UpdateActionArea(
                    notice = notice,
                    state = updateState,
                    outboxWorkStatus = outboxWorkStatus,
                    onDownload = onDownload,
                    onCancelDownload = onCancelDownload,
                    onDiscardDownload = onDiscardDownload,
                    onOpenUpdateLink = onOpenUpdateLink,
                    onInstall = onInstall,
                    compact = false,
                )
            }
        }
    }
}

@Composable
private fun UpdateVersionAndNotes(notice: ClientUpdateNotice, compact: Boolean) {
    val version = notice.latestVersionName?.trim()?.take(80)?.takeIf(String::isNotEmpty)
    val notes = notice.releaseNotes?.trim()?.take(2_000)?.takeIf(String::isNotEmpty)
    Text(
        "Running ${BuildConfig.VERSION_NAME} · build ${BuildConfig.VERSION_CODE}",
        color = MaterialTheme.colorScheme.onSurfaceVariant,
        style = MaterialTheme.typography.labelMedium,
    )
    if (version != null || notice.latestVersionCode != null) {
        Text(
            "Offered ${version ?: "version not reported"} · build ${notice.latestVersionCode ?: "unknown"}",
            color = MaterialTheme.colorScheme.onSurfaceVariant,
            style = MaterialTheme.typography.labelMedium,
        )
    }
    if (notes != null) {
        Text(
            if (compact) notes.lineSequence().first().take(180) else "What's new\n$notes",
            color = MaterialTheme.colorScheme.onSurfaceVariant,
            style = MaterialTheme.typography.bodySmall,
        )
    }
}

@Composable
private fun UpdateActionArea(
    notice: ClientUpdateNotice,
    state: AppUpdateUiState,
    outboxWorkStatus: OutboxWorkStatus,
    onDownload: () -> Unit,
    onCancelDownload: () -> Unit,
    onDiscardDownload: () -> Unit,
    onOpenUpdateLink: (String) -> Unit,
    onInstall: () -> Unit,
    compact: Boolean,
) {
    val safeUrl = safeHttpsUpdateUrl(notice.updateUrl)
    val directMetadata = validateDirectUpdateMetadata(notice)
    val directDescriptor = (directMetadata as? DirectUpdateMetadataResult.Valid)?.descriptor
    val directAvailable = BuildConfig.DIRECT_UPDATES_ENABLED &&
        directDescriptor != null
    val noticeVersion = notice.latestVersionCode
    val stateForNotice = when (state) {
        is AppUpdateUiState.Downloading,
        is AppUpdateUiState.Paused,
        is AppUpdateUiState.Verifying,
        is AppUpdateUiState.Ready ->
            directDescriptor?.let { state.takeIf { current -> current.matchesDescriptor(it) } }
        is AppUpdateUiState.Failed -> state.takeIf {
            if (it.descriptor != null) {
                it.descriptor == directDescriptor
            } else {
                it.versionCode == null || it.versionCode == noticeVersion
            }
        }
        AppUpdateUiState.Idle -> state
    } ?: AppUpdateUiState.Idle

    if (!outboxWorkStatus.isClear) {
        Surface(
            color = MaterialTheme.colorScheme.operationalWarningContainer,
            shape = cloud.dcompany.erp.ui.theme.Radius.shapeSm,
        ) {
            Text(
                savedWorkUpdateGuidance(outboxWorkStatus),
                modifier = Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 8.dp),
                color = MaterialTheme.colorScheme.operationalWarning,
                style = MaterialTheme.typography.bodySmall,
            )
        }
    }

    when (stateForNotice) {
        AppUpdateUiState.Idle -> {
            if (directAvailable) {
                Button(onClick = onDownload) { Text("Download verified update") }
                Text(
                    "The APK will be checked for exact size, checksum, package, version and signing lineage before Android can open it.",
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    style = MaterialTheme.typography.bodySmall,
                )
            } else if (safeUrl != null) {
                if (BuildConfig.DIRECT_UPDATES_ENABLED) {
                    Text(
                        "Verified in-app download details are not available for this release. Use the HTTPS update link.",
                        color = MaterialTheme.colorScheme.operationalWarning,
                        style = MaterialTheme.typography.bodySmall,
                    )
                }
                Button(onClick = { onOpenUpdateLink(safeUrl) }) { Text("Open update link") }
            } else {
                Text(
                    "No safe HTTPS update link was supplied. Ask an owner for the current D Company ERP release.",
                    color = MaterialTheme.colorScheme.operationalDanger,
                )
            }
        }
        is AppUpdateUiState.Downloading -> {
            val progress = if (stateForNotice.totalBytes > 0) {
                stateForNotice.downloadedBytes.toFloat() / stateForNotice.totalBytes.toFloat()
            } else 0f
            LinearProgressIndicator(
                progress = { progress.coerceIn(0f, 1f) },
                modifier = Modifier.fillMaxWidth(),
                color = MaterialTheme.colorScheme.operationalInformation,
                trackColor = MaterialTheme.colorScheme.surface,
            )
            Text(
                "Downloading ${(progress * 100).toInt()}% · saved progress can resume after a pause or connection interruption",
                color = MaterialTheme.colorScheme.onSurface,
                style = MaterialTheme.typography.bodySmall,
            )
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                TextButton(onClick = onCancelDownload) { Text("Pause") }
                TextButton(onClick = onDiscardDownload) { Text("Discard saved download") }
            }
        }
        is AppUpdateUiState.Paused -> {
            val percent = if (stateForNotice.totalBytes > 0) {
                (stateForNotice.downloadedBytes * 100 / stateForNotice.totalBytes).coerceIn(0, 100)
            } else 0
            Text(
                "Paused at $percent%. The saved bytes remain private on this device.",
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                style = MaterialTheme.typography.bodySmall,
            )
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(onClick = onDownload) { Text("Resume saved download") }
                TextButton(onClick = onDiscardDownload) { Text("Discard saved download") }
            }
        }
        is AppUpdateUiState.Verifying -> Row(
            horizontalArrangement = Arrangement.spacedBy(10.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            CircularProgressIndicator(color = MaterialTheme.colorScheme.primary, modifier = Modifier.size(20.dp), strokeWidth = 2.dp)
            Text("Verifying package, version and signature…", color = MaterialTheme.colorScheme.onSurface)
        }
        is AppUpdateUiState.Ready -> {
            Text(
                "Verified. Android Package Installer will show the app identity and require your confirmation.",
                color = MaterialTheme.colorScheme.operationalGood,
                style = MaterialTheme.typography.bodySmall,
            )
            Button(onClick = onInstall) { Text("Install update") }
            Text(
                "If Android asks for install permission, allow it, return here, and tap Install update again.",
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                style = MaterialTheme.typography.bodySmall,
            )
        }
        is AppUpdateUiState.Failed -> {
            Text(stateForNotice.message, color = MaterialTheme.colorScheme.operationalDanger, style = MaterialTheme.typography.bodySmall)
            if (directAvailable) {
                Button(onClick = onDownload) {
                    Text(if (stateForNotice.canResume) "Resume saved download" else "Try download again")
                }
            }
            if (stateForNotice.canResume) {
                TextButton(onClick = onDiscardDownload) { Text("Discard saved download") }
            }
            if (safeUrl != null) {
                TextButton(onClick = { onOpenUpdateLink(safeUrl) }) { Text("Open HTTPS update link") }
            }
        }
    }

    if (!compact && !BuildConfig.DIRECT_UPDATES_ENABLED && safeUrl != null) {
        Text(
            "Android will handle the download/install flow and ask for confirmation. This app does not install updates silently.",
            color = MaterialTheme.colorScheme.onSurfaceVariant,
            style = MaterialTheme.typography.bodySmall,
        )
    }
}
