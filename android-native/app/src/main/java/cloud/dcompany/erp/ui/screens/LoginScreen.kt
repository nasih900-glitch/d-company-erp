package cloud.dcompany.erp.ui.screens

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Canvas as AndroidCanvas
import android.graphics.LinearGradient
import android.graphics.Paint
import android.graphics.Shader
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxScope
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.only
import androidx.compose.foundation.layout.safeDrawing
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.WindowInsetsSides
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowForward
import androidx.compose.material.icons.filled.CheckCircleOutline
import androidx.compose.material.icons.filled.Brightness6
import androidx.compose.material.icons.filled.ErrorOutline
import androidx.compose.material.icons.outlined.Visibility
import androidx.compose.material.icons.outlined.VisibilityOff
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.focus.FocusDirection
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.focus.onFocusChanged
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.luminance
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.platform.LocalSoftwareKeyboardController
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.input.VisualTransformation
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import cloud.dcompany.erp.BuildConfig
import cloud.dcompany.erp.R
import cloud.dcompany.erp.ui.components.DCompanyBrandMark
import cloud.dcompany.erp.ui.components.LiquidDropdownMenu
import cloud.dcompany.erp.ui.theme.AppearancePreference
import cloud.dcompany.erp.ui.theme.DisplayedSceneState
import cloud.dcompany.erp.ui.theme.LocalWorkspaceGlassScene
import cloud.dcompany.erp.ui.theme.Radius
import cloud.dcompany.erp.ui.theme.WorkspaceBackgroundImage
import cloud.dcompany.erp.ui.theme.WorkspaceBackgroundDecoder
import cloud.dcompany.erp.ui.theme.WorkspaceBackgroundRenderer
import cloud.dcompany.erp.ui.theme.WorkspaceBackgroundSlot
import cloud.dcompany.erp.ui.theme.WorkspaceBackgroundSource
import cloud.dcompany.erp.ui.theme.WorkspaceGlassRole
import cloud.dcompany.erp.ui.theme.WorkspaceGlassScene
import cloud.dcompany.erp.ui.theme.decodeMeasuredBackground
import cloud.dcompany.erp.ui.theme.workspaceGlass
import kotlin.math.ceil

internal const val LoginReferenceAssetSha256 =
    "679707186d15f553b719ec0313a906f3ce2ce49303ea3ddf2b9a19a59930d49a"
internal const val LoginSceneHdR1Sha256 =
    "13aa59b3860110f143b0b0a0bba6e84a6847667bacc2e01ae0b3b5990cef2844"
internal const val LoginSceneGtaSha256 =
    "e281ec18926442d85c4eb4bb81992eafa9d1d0af28a93e29a69dd03094bbd57b"

private val LoginSceneBackground = WorkspaceBackgroundImage(
    slot = WorkspaceBackgroundSlot.WORKSPACE,
    source = WorkspaceBackgroundSource.BUNDLED,
    width = 1_920,
    height = 1_080,
    generation = 0L,
    contentId = LoginSceneGtaSha256,
    resource = R.drawable.workspace_gta_original,
)

/** Produces one immutable scene identity whose pixels exactly match the visible Login backdrop. */
private object LoginSceneDecoder : WorkspaceBackgroundDecoder {
    override fun decodeRequested(
        image: WorkspaceBackgroundImage,
        targetWidth: Int,
        targetHeight: Int,
        context: android.content.Context,
    ): Bitmap? {
        val isGtaScene = image.contentId == LoginSceneGtaSha256 && image.resource == R.drawable.workspace_gta_original
        val isLegacyScene = image.contentId == LoginSceneHdR1Sha256 && image.resource == R.drawable.login_scene_hd_r1
        if (!isGtaScene && !isLegacyScene) return null
        val decoded = decodeMeasuredBackground(
            sourceWidth = image.width,
            sourceHeight = image.height,
            targetWidth = targetWidth,
            targetHeight = targetHeight,
            decode = { options ->
                BitmapFactory.decodeResource(context.resources, image.resource ?: R.drawable.login_scene_hd_r1, options)
            },
        ) ?: return null
        val mutable = if (decoded.isMutable) {
            decoded
        } else {
            decoded.copy(Bitmap.Config.ARGB_8888, true)?.also { decoded.recycle() } ?: run {
                decoded.recycle()
                return null
            }
        }
        return try {
            applyLoginSceneGrade(mutable)
            mutable
        } catch (failure: OutOfMemoryError) {
            mutable.recycle()
            throw failure
        } catch (failure: RuntimeException) {
            mutable.recycle()
            throw failure
        }
    }

    override fun decodeBundled(
        slot: WorkspaceBackgroundSlot,
        targetWidth: Int,
        targetHeight: Int,
        context: android.content.Context,
    ): Bitmap? = null
}

private fun applyLoginSceneGrade(bitmap: Bitmap) {
    val width = bitmap.width.toFloat()
    val height = bitmap.height.toFloat()
    if (width <= 0f || height <= 0f) return
    val canvas = AndroidCanvas(bitmap)
    val paint = Paint(Paint.ANTI_ALIAS_FLAG)
    paint.shader = LinearGradient(
        0f,
        0f,
        width * .56f,
        0f,
        intArrayOf(
            LoginPanelBackground.copy(alpha = .58f).toArgb(),
            LoginPanelBackground.copy(alpha = .28f).toArgb(),
            Color.Transparent.toArgb(),
        ),
        floatArrayOf(0f, .42f, 1f),
        Shader.TileMode.CLAMP,
    )
    canvas.drawRect(0f, 0f, width, height, paint)
    val edgeFadeHeight = height * .055f
    paint.shader = LinearGradient(
        0f,
        0f,
        0f,
        edgeFadeHeight,
        LoginPanelBackground.toArgb(),
        Color.Transparent.toArgb(),
        Shader.TileMode.CLAMP,
    )
    canvas.drawRect(0f, 0f, width, edgeFadeHeight, paint)
    paint.shader = LinearGradient(
        0f,
        height - edgeFadeHeight,
        0f,
        height,
        Color.Transparent.toArgb(),
        LoginPanelBackground.toArgb(),
        Shader.TileMode.CLAMP,
    )
    canvas.drawRect(0f, height - edgeFadeHeight, width, height, paint)
    paint.shader = null
}

private val LoginPurple = Color(0xFFF4C763)
private val LoginButtonInk = Color(0xFF211B10)
internal val LoginPanelBackground = Color(0xFF101924)
private val LoginGold = Color(0xFFF4C763)
internal val LoginText = Color(0xFFF5F6F8)
private val LoginMutedText = Color(0xFFBBCAD5)
private val LoginControlShape = RoundedCornerShape(10.dp)
private val LoginGlassShape = RoundedCornerShape(18.dp)

internal data class LoginArtworkSourceCrop(
    val left: Int,
    val top: Int,
    val width: Int,
    val height: Int,
) {
    val right: Int get() = left + width
    val bottom: Int get() = top + height
}

internal val LoginReferenceArtworkBounds = LoginArtworkSourceCrop(
    left = 221,
    top = 42,
    width = 266,
    height = 261,
)

internal data class LoginWideGeometry(
    val compositionWidth: Float,
    val compositionHeight: Float,
    val compositionLeft: Float,
    val compositionTop: Float,
    val panelLeft: Float,
    val panelTop: Float,
    val panelHeight: Float,
    val formZoneWidth: Float,
    val artworkZoneWidth: Float,
    val controlWidth: Float,
    val brandTop: Float,
    val brandHeight: Float,
    val formTop: Float,
    val condensedForIme: Boolean,
    val showIdentity: Boolean,
)

internal data class LoginBackdropCrop(
    val left: Int,
    val top: Int,
    val width: Int,
    val height: Int,
) {
    val right: Int get() = left + width
    val bottom: Int get() = top + height
}

internal fun loginBackdropCenterCrop(
    sourceWidth: Int,
    sourceHeight: Int,
    containerWidth: Int,
    containerHeight: Int,
): LoginBackdropCrop {
    require(sourceWidth > 0 && sourceHeight > 0 && containerWidth > 0 && containerHeight > 0)
    val scale = maxOf(
        containerWidth.toFloat() / sourceWidth,
        containerHeight.toFloat() / sourceHeight,
    )
    // Round outward so integer rasterization can never expose an uncovered edge.
    val width = ceil(sourceWidth * scale).toInt()
    val height = ceil(sourceHeight * scale).toInt()
    return LoginBackdropCrop(
        left = (containerWidth - width) / 2,
        top = (containerHeight - height) / 2,
        width = width,
        height = height,
    )
}

internal fun loginWideGeometry(
    containerWidth: Float,
    containerHeight: Float,
    fontScale: Float = 1f,
): LoginWideGeometry {
    require(containerWidth.isFinite() && containerWidth > 0f)
    require(containerHeight.isFinite() && containerHeight >= 0f)
    require(fontScale.isFinite() && fontScale > 0f)
    // Insets can consume the entire viewport during an IME/resize frame. Keep the
    // same composition alive at zero height so focus and typed state survive.
    val compositionWidth = containerWidth
    val compositionHeight = containerHeight
    // The IME changes only the available height. Keep the horizontal composition anchored to
    // width so opening the keyboard cannot move focused controls sideways, while the vertical
    // inset can still contract with the safe viewport.
    // The prototype keeps the sign-in card on the right with a generous
    // 72dp scene inset, leaving the characters visible on the left.
    val panelHorizontalInset = minOf(72f, compositionWidth * 0.06f)
    // The GTA prototype keeps a compact 420x494 card centered on the scene.
    // Let it contract only when the available viewport is genuinely shorter.
    val panelHeight = minOf(494f, (compositionHeight - 32f).coerceAtLeast(0f))
    val panelVerticalInset = ((compositionHeight - panelHeight) / 2f).coerceAtLeast(0f)
    val formZoneWidth = minOf(420f, compositionWidth * 0.36f)
    val canonicalFormTop = minOf(104f, panelHeight)
    val minimumFormTop = minOf(88f, panelHeight)
    val formTop = if (panelHeight <= 64f) {
        panelHeight
    } else {
        minOf(canonicalFormTop, maxOf(minimumFormTop, panelHeight - 356f))
    }
    // Form placement is intentionally compact in the normal 800dp viewport;
    // condensation follows the actual available height rather than that top
    // coordinate, so the horizontal brand remains visible on the wide login.
    val condensedForIme = compositionHeight < 520f || panelHeight < 260f
    val canonicalBrandTop = minOf(28f, panelHeight)
    val brandTop = if (condensedForIme) {
        8f
    } else {
        minOf(canonicalBrandTop, maxOf(8f, formTop - 140f))
    }
    val brandHeight = if (condensedForIme) {
        48f
    } else {
        minOf(52f, formTop - brandTop - 8f)
    }
    val identityMinimumHeight = 48f
    val showIdentity = !condensedForIme && brandHeight >= identityMinimumHeight
    return LoginWideGeometry(
        compositionWidth = compositionWidth,
        compositionHeight = compositionHeight,
        compositionLeft = (containerWidth - compositionWidth) / 2f,
        compositionTop = 0f,
        panelLeft = compositionWidth - panelHorizontalInset - formZoneWidth,
        panelTop = panelVerticalInset,
        panelHeight = panelHeight,
        formZoneWidth = formZoneWidth,
        artworkZoneWidth = compositionWidth - panelHorizontalInset - formZoneWidth,
        controlWidth = formZoneWidth * 0.79f,
        brandTop = brandTop,
        brandHeight = brandHeight,
        formTop = formTop,
        condensedForIme = condensedForIme,
        showIdentity = showIdentity,
    )
}

internal fun useWideLoginLayout(containerWidth: Float): Boolean = containerWidth >= 840f

@Composable
fun LoginScreen(
    signingIn: Boolean,
    error: String?,
    onSignIn: (String, String) -> Unit,
    appearancePreference: AppearancePreference,
    onAppearancePreferenceChanged: (AppearancePreference) -> Unit,
    overlay: @Composable () -> Unit = {},
) {
    val recovery: PasswordRecoveryViewModel = viewModel()
    val recoveryState by recovery.state.collectAsStateWithLifecycle()

    LoginWorkspace(
        signingIn = signingIn,
        error = error,
        onSignIn = onSignIn,
        appearancePreference = appearancePreference,
        onAppearancePreferenceChanged = onAppearancePreferenceChanged,
        successfulEmail = recoveryState.successfulEmail,
        successNotice = recoveryState.successNotice,
        onRecover = recovery::open,
        onDismissSuccess = recovery::dismissSuccess,
        overlay = {
            PasswordRecoveryDialog(
                state = recoveryState,
                onEmailChanged = recovery::emailChanged,
                onCodeChanged = recovery::codeChanged,
                onNewPasswordChanged = recovery::newPasswordChanged,
                onConfirmPasswordChanged = recovery::confirmPasswordChanged,
                onRequestCode = recovery::requestCode,
                onConfirm = recovery::confirm,
                onUseDifferentEmail = recovery::useDifferentEmail,
                onCancel = recovery::cancel,
            )
            overlay()
        },
    )
}

/** The real login workspace, separated from recovery IO for layout and input tests. */
@Composable
internal fun LoginWorkspace(
    signingIn: Boolean,
    error: String?,
    onSignIn: (String, String) -> Unit,
    appearancePreference: AppearancePreference,
    onAppearancePreferenceChanged: (AppearancePreference) -> Unit,
    successfulEmail: String? = null,
    successNotice: String? = null,
    onRecover: (String) -> Unit,
    onDismissSuccess: () -> Unit = {},
    overlay: @Composable () -> Unit = {},
) {
    var email by rememberSaveable { mutableStateOf("") }
    // Never save a password (or its visibility) in restored instance state.
    var password by remember { mutableStateOf("") }
    var showPassword by remember { mutableStateOf(false) }
    val focus = LocalFocusManager.current
    val keyboard = LocalSoftwareKeyboardController.current
    val view = LocalView.current
    val emailFocus = remember { FocusRequester() }
    val passwordFocus = remember { FocusRequester() }
    var focusedInput by remember { mutableStateOf<FocusRequester?>(null) }
    var inputToRestore by remember { mutableStateOf<FocusRequester?>(null) }
    var restoreVisibleKeyboard by remember { mutableStateOf(false) }

    LaunchedEffect(successfulEmail) { successfulEmail?.let { email = it } }
    val lifecycle = LocalLifecycleOwner.current.lifecycle
    DisposableEffect(lifecycle) {
        val observer = LifecycleEventObserver { _, event ->
            if (event == Lifecycle.Event.ON_STOP) {
                password = ""
                showPassword = false
            }
        }
        lifecycle.addObserver(observer)
        onDispose { lifecycle.removeObserver(observer) }
    }
    val canSubmit = email.isNotBlank() && password.isNotBlank() && !signingIn
    fun submit() {
        if (canSubmit) {
            inputToRestore = null
            focus.clearFocus()
            keyboard?.hide()
            showPassword = false
            onSignIn(email, password)
        }
    }

    val form: @Composable () -> Unit = {
        LoginForm(
            email = email,
            password = password,
            showPassword = showPassword,
            signingIn = signingIn,
            canSubmit = canSubmit,
            error = error,
            successNotice = successNotice,
            onEmailChanged = { email = it },
            onPasswordChanged = { password = it },
            onTogglePassword = { showPassword = !showPassword },
            onNext = { focus.moveFocus(FocusDirection.Next) },
            onSubmit = ::submit,
            onRecover = {
                inputToRestore = null
                focus.clearFocus()
                keyboard?.hide()
                password = ""
                showPassword = false
                onRecover(email)
            },
            onDismissSuccess = onDismissSuccess,
            emailFocus = emailFocus,
            passwordFocus = passwordFocus,
            onInputFocusChanged = { input, focused ->
                if (focused) focusedInput = input else if (focusedInput === input) focusedInput = null
            },
        )
    }

    BoxWithConstraints(
        Modifier.fillMaxSize()
            .background(LoginPanelBackground)
            .windowInsetsPadding(WindowInsets.safeDrawing.only(WindowInsetsSides.Bottom))
            .imePadding(),
    ) {
        val wide = useWideLoginLayout(maxWidth.value)
        val collapsed = maxHeight.value == 0f
        // Capture before zero-sized descendants lose focus. Restoring only that
        // input avoids stealing focus from another control after a resize.
        val focusBeforeCollapse = remember(collapsed) { if (collapsed) focusedInput else null }
        val keyboardBeforeCollapse = remember(collapsed) {
            collapsed && ViewCompat.getRootWindowInsets(view)
                ?.isVisible(WindowInsetsCompat.Type.ime()) == true
        }
        LaunchedEffect(collapsed) {
            if (collapsed) {
                inputToRestore = focusBeforeCollapse
                restoreVisibleKeyboard = keyboardBeforeCollapse
            } else {
                val input = inputToRestore
                inputToRestore = null
                if (!signingIn && input != null) {
                    input.requestFocus()
                    // Restoring input focus must respect a keyboard the user dismissed.
                    if (!restoreVisibleKeyboard) keyboard?.hide()
                }
            }
        }
        WorkspaceBackgroundRenderer(
            image = LoginSceneBackground,
            modifier = Modifier.fillMaxSize().testTag("login-composition"),
            decoder = LoginSceneDecoder,
            allowBundledFallback = false,
            applyWorkspaceSceneGrade = false,
            adaptNightGlassForegrounds = false,
            backgroundColor = LoginPanelBackground,
            testTagPrefix = "login-scene",
        ) {
            LoginBackdropGrade(
                modifier = Modifier.fillMaxSize().testTag("login-backdrop"),
            )
            if (wide) {
                val geometry = loginWideGeometry(
                    containerWidth = maxWidth.value,
                    containerHeight = maxHeight.value,
                    fontScale = LocalDensity.current.fontScale,
                )
                Box(Modifier.fillMaxSize().testTag("login-layout-wide")) {
                    LoginGlassPanel(
                        Modifier.width(geometry.formZoneWidth.dp)
                            .height(geometry.panelHeight.dp)
                            .offset(x = geometry.panelLeft.dp, y = geometry.panelTop.dp)
                            .testTag("login-form-zone"),
                    ) {
                        LoginBrandHeader(
                            appearancePreference = appearancePreference,
                            onAppearancePreferenceChanged = onAppearancePreferenceChanged,
                            modifier = Modifier.width(geometry.controlWidth.dp)
                                .height(geometry.brandHeight.dp)
                                .align(Alignment.TopCenter)
                                .offset(y = geometry.brandTop.dp),
                            wide = true,
                            showIdentity = geometry.showIdentity,
                        )
                        Column(
                            Modifier.fillMaxWidth()
                                .height((geometry.panelHeight - geometry.formTop).dp)
                                .align(Alignment.BottomCenter),
                            horizontalAlignment = Alignment.CenterHorizontally,
                        ) {
                            // Reserve the measured footer outside the scroll viewport. Content
                            // padding can scroll away when the IME brings a field into view.
                            Column(
                                Modifier.fillMaxWidth().weight(1f)
                                    .verticalScroll(rememberScrollState())
                                    .padding(bottom = 16.dp),
                                horizontalAlignment = Alignment.CenterHorizontally,
                            ) {
                                Box(Modifier.width(geometry.controlWidth.dp)) {
                                    LoginFormContainer(wide = true, content = form)
                                }
                                Spacer(Modifier.height(24.dp))
                            }
                            Text(
                                text = "v${BuildConfig.VERSION_NAME} · Build ${BuildConfig.VERSION_CODE}",
                                modifier = Modifier.width(geometry.controlWidth.dp)
                                    .padding(top = 8.dp, bottom = 10.dp)
                                    .testTag("login-version"),
                                style = MaterialTheme.typography.labelSmall,
                                color = Color.White.copy(alpha = 0.70f),
                                textAlign = TextAlign.Center,
                            )
                        }
                    }
                    Box(
                        Modifier.fillMaxHeight().width(geometry.artworkZoneWidth.dp)
                            .align(Alignment.CenterEnd)
                            .testTag("login-photo-zone"),
                    ) {
                        Box(
                            Modifier.fillMaxSize().testTag("login-photo")
                                .semantics { contentDescription = "D Company illustrated login artwork" },
                        )
                    }
                }
            } else {
                Box(Modifier.fillMaxSize().testTag("login-layout-compact")) {
                    Box(
                        Modifier.fillMaxSize().testTag("login-photo")
                            .semantics { contentDescription = "D Company illustrated login artwork" },
                    )
                    LoginGlassPanel(
                        Modifier.align(Alignment.Center)
                            .padding(16.dp)
                            .widthIn(max = 488.dp)
                            .fillMaxWidth()
                            .testTag("login-form-zone"),
                    ) {
                        Column(
                            Modifier.fillMaxWidth().verticalScroll(rememberScrollState())
                                .padding(horizontal = 24.dp, vertical = 20.dp),
                        ) {
                            LoginBrandHeader(
                                appearancePreference = appearancePreference,
                                onAppearancePreferenceChanged = onAppearancePreferenceChanged,
                                modifier = Modifier.fillMaxWidth(),
                                wide = false,
                            )
                            Box(
                                Modifier.fillMaxWidth().padding(top = 28.dp),
                            ) { LoginFormContainer(wide = false, content = form) }
                            Text(
                                text = "v${BuildConfig.VERSION_NAME} · Build ${BuildConfig.VERSION_CODE}",
                                modifier = Modifier.fillMaxWidth().padding(top = 24.dp, bottom = 4.dp)
                                    .testTag("login-version"),
                                style = MaterialTheme.typography.labelSmall,
                                color = Color.White.copy(alpha = 0.70f),
                                textAlign = TextAlign.Center,
                            )
                        }
                    }
                }
            }
            // Recovery remains at one stable call site inside the same scene provider, so a
            // decoder/derivative readiness update cannot recreate its fields or transient state.
            overlay()
        }
    }
}

@Composable
private fun LoginGlassPanel(
    modifier: Modifier,
    content: @Composable BoxScope.() -> Unit,
) {
    val clipped = modifier.shadow(24.dp, LoginGlassShape, clip = false)
        .clip(LoginGlassShape)
    Box(
        // The original card is dark and readable over the artwork. Avoid applying the
        // workspace's softened scene here: it made the login controls look like a large
        // translucent sheet while the reference is mostly opaque.
        clipped.background(
            Brush.verticalGradient(
                0f to Color(0xFF182838).copy(alpha = 0.985f),
                0.52f to Color(0xFF101D2A).copy(alpha = 0.985f),
                1f to Color(0xFF0E1925).copy(alpha = 0.985f),
            ),
        ).border(1.dp, Color(0xFF6B8295).copy(alpha = 0.72f), LoginGlassShape),
    ) {
        Canvas(Modifier.matchParentSize().testTag("login-glass-material")) {
            drawRect(
                    brush = Brush.linearGradient(
                        0f to Color.White.copy(alpha = 0.10f),
                        0.34f to Color.White.copy(alpha = 0.025f),
                        0.72f to Color.Transparent,
                        start = androidx.compose.ui.geometry.Offset.Zero,
                        end = androidx.compose.ui.geometry.Offset(size.width, size.height * 0.72f),
                    ),
                )
            drawRect(
                    brush = Brush.verticalGradient(
                        0f to Color.White.copy(alpha = 0.12f),
                        0.14f to Color.Transparent,
                        startY = 0f,
                        endY = size.height,
                    ),
            )
        }
        content()
    }
}

private fun WorkspaceGlassScene?.isRequestedGlassReady(): Boolean {
    val current = this ?: return false
    return current.frame.state == DisplayedSceneState.REQUESTED_READY &&
        current.frame.actualKey == current.frame.requestedKey &&
        current.softenedBitmap != null &&
        current.softenedKey?.actualKey == current.frame.actualKey
}

@Composable
private fun LoginBrandHeader(
    appearancePreference: AppearancePreference,
    onAppearancePreferenceChanged: (AppearancePreference) -> Unit,
    modifier: Modifier = Modifier,
    wide: Boolean,
    showIdentity: Boolean = true,
) {
    Box(modifier.testTag("login-brand-panel")) {
        if (showIdentity) {
            if (wide) {
                Row(
                    Modifier.fillMaxSize().padding(end = 44.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    DCompanyBrandMark(
                        size = 44.dp,
                        contentDescription = "D Company logo",
                        modifier = Modifier.testTag("login-brand-mark"),
                    )
                    Column(Modifier.padding(start = 12.dp)) {
                        Text(
                            "D COMPANY",
                            modifier = Modifier.testTag("login-brand-name"),
                            style = MaterialTheme.typography.titleMedium.copy(fontSize = 15.sp, lineHeight = 18.sp),
                            fontWeight = FontWeight.Bold,
                            letterSpacing = 2.2.sp,
                            color = LoginText,
                        )
                        Text(
                            "GAMING LOUNGE",
                            modifier = Modifier.testTag("login-brand-subtitle"),
                            style = MaterialTheme.typography.labelSmall.copy(fontSize = 10.sp, lineHeight = 13.sp),
                            letterSpacing = 1.8.sp,
                            color = LoginGold,
                        )
                    }
                }
            } else Column(
                Modifier.fillMaxSize(),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                DCompanyBrandMark(
                    size = 44.dp,
                    contentDescription = "D Company logo",
                    modifier = Modifier.testTag("login-brand-mark"),
                )
                Text(
                    "D COMPANY",
                    modifier = Modifier.fillMaxWidth().testTag("login-brand-name"),
                    style = MaterialTheme.typography.titleMedium,
                    fontWeight = FontWeight.Bold,
                    letterSpacing = 3.sp,
                    color = LoginText,
                    textAlign = TextAlign.Center,
                )
                Text(
                    "GAMING LOUNGE",
                    modifier = Modifier.fillMaxWidth().testTag("login-brand-subtitle"),
                    style = MaterialTheme.typography.labelSmall,
                    letterSpacing = 2.sp,
                    color = LoginGold,
                    textAlign = TextAlign.Center,
                )
            }
        }
        LoginAppearanceControl(
            preference = appearancePreference,
            onChange = onAppearancePreferenceChanged,
            modifier = Modifier.align(Alignment.TopEnd).testTag("login-appearance"),
        )
    }
}

@Composable
private fun LoginBackdropGrade(modifier: Modifier) {
    val requestedImageReady = LocalWorkspaceGlassScene.current?.let { scene ->
        scene.frame.state == DisplayedSceneState.REQUESTED_READY &&
            scene.frame.actualKey == scene.frame.requestedKey
    } == true
    Canvas(modifier) {
        val width = size.width
        val height = size.height
        if (width <= 0f || height <= 0f) return@Canvas
        if (requestedImageReady) return@Canvas
        drawRect(
            brush = Brush.horizontalGradient(
                listOf(Color(0xFF0A131D), LoginPanelBackground, Color(0xFF09111B)),
            ),
        )
        drawRect(
            brush = Brush.horizontalGradient(
                0f to LoginPanelBackground.copy(alpha = 0.58f),
                0.42f to LoginPanelBackground.copy(alpha = 0.28f),
                1f to Color.Transparent,
                startX = 0f,
                endX = width * 0.56f,
            ),
            size = androidx.compose.ui.geometry.Size(width, height),
        )
        val edgeFadeHeight = height * 0.055f
        drawRect(
            brush = Brush.verticalGradient(
                0f to LoginPanelBackground,
                1f to Color.Transparent,
                startY = 0f,
                endY = edgeFadeHeight,
            ),
            size = androidx.compose.ui.geometry.Size(width, edgeFadeHeight),
        )
        drawRect(
            brush = Brush.verticalGradient(
                0f to Color.Transparent,
                1f to LoginPanelBackground,
                startY = height - edgeFadeHeight,
                endY = height,
            ),
            topLeft = androidx.compose.ui.geometry.Offset(0f, height - edgeFadeHeight),
            size = androidx.compose.ui.geometry.Size(width, edgeFadeHeight),
        )
    }
}

@Composable
private fun LoginFormContainer(wide: Boolean, content: @Composable () -> Unit) {
    androidx.compose.runtime.CompositionLocalProvider(LocalLoginWide provides wide) { content() }
}

private val LocalLoginWide = androidx.compose.runtime.staticCompositionLocalOf { false }

@Composable
private fun LoginAppearanceControl(
    preference: AppearancePreference,
    onChange: (AppearancePreference) -> Unit,
    modifier: Modifier,
) {
    var expanded by remember { mutableStateOf(false) }
    val resolvedNight = preference == AppearancePreference.Night ||
        (preference == AppearancePreference.System && isSystemInDarkTheme())
    val state = when (preference) {
        AppearancePreference.Day -> "Day"
        AppearancePreference.Night -> "Night"
        AppearancePreference.System -> "System · ${if (resolvedNight) "Night" else "Day"}"
    }
    Box(modifier) {
        IconButton(
            onClick = { expanded = true },
            modifier = Modifier.size(48.dp).semantics {
                contentDescription = "Day, night and system appearance"
                stateDescription = state
            },
        ) {
            Icon(Icons.Filled.Brightness6, contentDescription = null, tint = Color.White.copy(alpha = 0.78f))
        }
        LiquidDropdownMenu(expanded = expanded, onDismissRequest = { expanded = false }) {
            AppearancePreference.entries.forEach { option ->
                DropdownMenuItem(
                    text = { Text(when (option) {
                        AppearancePreference.System -> "Use system setting"
                        AppearancePreference.Day -> "Day"
                        AppearancePreference.Night -> "Night"
                    }) },
                    onClick = { expanded = false; onChange(option) },
                    modifier = Modifier.testTag("appearance-option-${option.name}"),
                )
            }
        }
    }
}

@Composable
private fun LoginForm(
    email: String,
    password: String,
    showPassword: Boolean,
    signingIn: Boolean,
    canSubmit: Boolean,
    error: String?,
    successNotice: String?,
    onEmailChanged: (String) -> Unit,
    onPasswordChanged: (String) -> Unit,
    onTogglePassword: () -> Unit,
    onNext: () -> Unit,
    onSubmit: () -> Unit,
    onRecover: () -> Unit,
    onDismissSuccess: () -> Unit,
    emailFocus: FocusRequester,
    passwordFocus: FocusRequester,
    onInputFocusChanged: (FocusRequester, Boolean) -> Unit,
) {
    val colors = MaterialTheme.colorScheme
    val wide = LocalLoginWide.current
    val controlHeight = if (wide) 48.dp else 56.dp
    val inputColors = OutlinedTextFieldDefaults.colors(
        focusedBorderColor = LoginPurple,
        unfocusedBorderColor = Color(0xFF536575).copy(alpha = 0.94f),
        focusedContainerColor = Color(0xFF101E2B).copy(alpha = 0.96f),
        unfocusedContainerColor = Color(0xFF101E2B).copy(alpha = 0.90f),
        disabledContainerColor = Color(0xFF101E2B).copy(alpha = 0.66f),
        cursorColor = LoginPurple,
        focusedTextColor = LoginText,
        unfocusedTextColor = LoginText,
        disabledTextColor = LoginText.copy(alpha = 0.70f),
        focusedPlaceholderColor = LoginMutedText,
        unfocusedPlaceholderColor = LoginMutedText,
    )
    Column(Modifier.fillMaxWidth().testTag("login-form")) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(
                "STAFF ACCESS",
                style = MaterialTheme.typography.labelMedium,
                fontWeight = FontWeight.Bold,
                letterSpacing = 1.6.sp,
                color = LoginGold,
            )
        }
        Spacer(Modifier.height(if (wide) 8.dp else 16.dp))
        Text(
            "Sign in",
            style = if (wide) {
                MaterialTheme.typography.headlineLarge.copy(fontSize = 40.sp, lineHeight = 44.sp)
            } else MaterialTheme.typography.headlineSmall,
            fontWeight = FontWeight.Bold,
            color = LoginText,
        )
        Spacer(Modifier.height(if (wide) 12.dp else 20.dp))
        Text(
            "Email",
            Modifier.fillMaxWidth().testTag("login-email-label"),
            style = if (wide) MaterialTheme.typography.bodyLarge else MaterialTheme.typography.labelLarge,
            fontWeight = FontWeight.Medium,
            color = LoginText,
        )
        Spacer(Modifier.height(6.dp))
        OutlinedTextField(
            value = email,
            onValueChange = onEmailChanged,
            enabled = !signingIn,
            placeholder = { Text("Enter email", color = LoginMutedText) },
            singleLine = true,
            modifier = Modifier.fillMaxWidth().heightIn(min = controlHeight).testTag("login-email")
                .onFocusChanged { onInputFocusChanged(emailFocus, it.isFocused) }
                .focusRequester(emailFocus)
                .semantics { contentDescription = "Email" },
            shape = LoginControlShape,
            colors = inputColors,
            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Email, imeAction = ImeAction.Next),
            keyboardActions = KeyboardActions(onNext = { onNext() }),
        )
        Spacer(Modifier.height(if (wide) 8.dp else 16.dp))
        Text(
            "Password",
            style = if (wide) MaterialTheme.typography.bodyLarge else MaterialTheme.typography.labelLarge,
            fontWeight = FontWeight.Medium,
            color = LoginText,
        )
        Spacer(Modifier.height(6.dp))
        OutlinedTextField(
            value = password,
            onValueChange = onPasswordChanged,
            enabled = !signingIn,
            placeholder = { Text("Enter your password", color = LoginMutedText) },
            trailingIcon = {
                IconButton(
                    onClick = onTogglePassword,
                    enabled = !signingIn,
                    modifier = Modifier.size(48.dp).testTag("login-password-visibility"),
                ) {
                    Icon(
                        if (showPassword) Icons.Outlined.VisibilityOff else Icons.Outlined.Visibility,
                        contentDescription = if (showPassword) "Hide password" else "Show password",
                        tint = if (signingIn) LoginMutedText.copy(alpha = 0.72f) else LoginMutedText,
                    )
                }
            },
            singleLine = true,
            modifier = Modifier.fillMaxWidth().heightIn(min = controlHeight).testTag("login-password")
                .onFocusChanged { onInputFocusChanged(passwordFocus, it.isFocused) }
                .focusRequester(passwordFocus)
                .semantics { contentDescription = "Password" },
            shape = LoginControlShape,
            colors = inputColors,
            visualTransformation = if (showPassword) VisualTransformation.None else PasswordVisualTransformation(),
            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password, imeAction = ImeAction.Done),
            keyboardActions = KeyboardActions(onDone = { onSubmit() }),
        )
        TextButton(
            onClick = onRecover,
            enabled = !signingIn,
            colors = ButtonDefaults.textButtonColors(
                contentColor = LoginMutedText,
                disabledContentColor = LoginMutedText.copy(alpha = 0.72f),
            ),
            modifier = Modifier.fillMaxWidth().heightIn(min = if (wide) 36.dp else 48.dp).testTag("login-recover"),
        ) {
            Text(
                "Forgot password?",
                Modifier.fillMaxWidth(),
                style = MaterialTheme.typography.labelMedium,
                textAlign = TextAlign.End,
            )
        }
        successNotice?.let {
            LoginNotice(it, success = true)
            TextButton(onClick = onDismissSuccess, modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp)) {
                Text("Dismiss", Modifier.fillMaxWidth(), textAlign = TextAlign.End)
            }
        }
        error?.let {
            LoginNotice(it, success = false)
            Spacer(Modifier.height(16.dp))
        }
        Spacer(Modifier.height(8.dp))
        Button(
            onClick = onSubmit,
            enabled = canSubmit,
            shape = LoginControlShape,
            colors = if (signingIn) {
                ButtonDefaults.buttonColors(
                    containerColor = LoginPurple,
                    contentColor = LoginButtonInk,
                    disabledContainerColor = colors.surfaceContainerHigh,
                    disabledContentColor = colors.onSurface,
                )
            } else {
                ButtonDefaults.buttonColors(
                    containerColor = LoginPurple,
                    contentColor = LoginButtonInk,
                    disabledContainerColor = Color(0xFF3A4650),
                    disabledContentColor = Color(0xFFD8E0E6),
                )
            },
            modifier = Modifier.fillMaxWidth().heightIn(min = controlHeight).testTag("login-submit")
                .semantics { if (signingIn) stateDescription = "Signing in" },
        ) {
            Box(Modifier.fillMaxWidth()) {
                Text(
                    if (signingIn) "Signing in…" else "Sign in",
                    modifier = Modifier.fillMaxWidth()
                        .padding(horizontal = 32.dp)
                        .align(Alignment.Center),
                    style = MaterialTheme.typography.titleMedium,
                    textAlign = TextAlign.Center,
                )
                if (signingIn) {
                    CircularProgressIndicator(
                        Modifier.align(Alignment.CenterEnd).size(20.dp).testTag("login-progress"),
                        strokeWidth = 2.dp,
                        color = colors.onSurface,
                    )
                } else {
                    Icon(
                        Icons.AutoMirrored.Filled.ArrowForward,
                        null,
                        Modifier.align(Alignment.CenterEnd).size(20.dp),
                    )
                }
            }
        }
    }
}

@Composable
private fun LoginNotice(message: String, success: Boolean) {
    val scene = LocalWorkspaceGlassScene.current
    val glassReady = scene.isRequestedGlassReady()
    val day = MaterialTheme.colorScheme.background.luminance() > .5f
    val shape = Radius.shapeLg
    Surface(
        modifier = Modifier.fillMaxWidth()
            .then(
                if (glassReady) {
                    Modifier.clip(shape).workspaceGlass(
                        scene = scene,
                        role = WorkspaceGlassRole.CONTROL,
                        day = day,
                        shape = shape,
                    )
                } else {
                    Modifier
                },
            )
            .testTag("login-notice")
            .semantics {
                liveRegion = if (success) LiveRegionMode.Polite else LiveRegionMode.Assertive
            },
        color = if (glassReady) Color.Transparent else MaterialTheme.colorScheme.surfaceContainerHigh,
        shape = shape,
        border = if (glassReady) null else BorderStroke(1.dp, MaterialTheme.colorScheme.onSurfaceVariant),
    ) {
        Row(
            Modifier.padding(16.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            Icon(if (success) Icons.Filled.CheckCircleOutline else Icons.Filled.ErrorOutline, null, Modifier.size(20.dp))
            Text(message, style = MaterialTheme.typography.bodyMedium, modifier = Modifier.weight(1f))
        }
    }
}
