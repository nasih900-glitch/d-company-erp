package cloud.dcompany.erp.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.DialogProperties
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import cloud.dcompany.erp.core.handover.HandoverAction
import cloud.dcompany.erp.core.handover.HandoverIntent
import cloud.dcompany.erp.core.handover.HandoverStage
import cloud.dcompany.erp.core.handover.OriginalOperationBinding
import cloud.dcompany.erp.core.handover.TillOperatorCandidate
import cloud.dcompany.erp.core.net.MeResponse
import cloud.dcompany.erp.ui.remote.RemoteSensitiveContent

internal data class TillTakeoverUi(
    val shiftId: String,
    val revision: Int? = null,
    val people: List<TillOperatorCandidate> = emptyList(),
    val nextCursor: String? = null,
    val intent: HandoverIntent? = null,
    val busy: Boolean = false,
    val error: String? = null,
    val preparationBlocker: cloud.dcompany.erp.core.handover.TillPreparationBlocker? = null,
)

internal fun mayPresentOrdinaryTillTakeover(
    expected: TillTakeoverUi,
    current: TillTakeoverUi?,
    expectedProfile: MeResponse,
    currentProfile: MeResponse?,
    original: OriginalOperationBinding?,
): Boolean = expected.intent == null && current === expected && currentProfile === expectedProfile &&
    original?.isCurrent() == true

internal fun matchesFreshTillHandoverAcceptance(
    action: HandoverAction,
    completed: HandoverIntent,
    retained: HandoverIntent?,
): Boolean = completed.action == action && completed.stage == HandoverStage.ACCEPTED &&
    completed == retained && runCatching { completed.validate() }.isSuccess

@Composable
internal fun TillTakeoverDialog(state: TillTakeoverUi, onDismiss: () -> Unit, onMore: () -> Unit,
    onConfirm: (TillTakeoverUi, String, String, String) -> Unit, savedWorkLabel: String? = null) {
    var selectedId by remember(state.shiftId, state.revision) { mutableStateOf<String?>(null) }
    val canChoose = state.revision != null && state.preparationBlocker == null
    val selected = if (canChoose) state.people.firstOrNull { it.id == selectedId } else null
    var email by remember(state.shiftId, state.revision, selected?.id) { mutableStateOf("") }
    var password by remember(state.shiftId, state.revision, selected?.id) { mutableStateOf("") }
    fun clearCredentials() { email = ""; password = "" }
    val lifecycle = LocalLifecycleOwner.current.lifecycle
    DisposableEffect(lifecycle, state.shiftId, state.revision, selected?.id) {
        val observer = LifecycleEventObserver { _, event ->
            if (event == Lifecycle.Event.ON_STOP) clearCredentials()
        }
        lifecycle.addObserver(observer)
        onDispose { clearCredentials(); lifecycle.removeObserver(observer) }
    }
    AlertDialog(
        onDismissRequest = { if (!state.busy) { clearCredentials(); onDismiss() } },
        modifier = Modifier.widthIn(max = 520.dp).fillMaxWidth(.94f)
            .statusBarsPadding().navigationBarsPadding().imePadding(),
        properties = DialogProperties(usePlatformDefaultWidth = false, decorFitsSystemWindows = false),
        title = { Text("Hand over this till") },
        text = {
            RemoteSensitiveContent {
                Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("The same shop shift and running games stay open during handover.")
                    if (savedWorkLabel != null && state.preparationBlocker == null) {
                        Text("Tablet sync · $savedWorkLabel", style = MaterialTheme.typography.bodyMedium,
                            modifier = Modifier.testTag("till-takeover-saved-work"))
                    }
                    if (state.busy) Text("Verifying this till…")
                    (state.preparationBlocker?.guidance ?: state.error)?.let { message ->
                        Text(message, style = MaterialTheme.typography.bodyMedium,
                            modifier = Modifier.testTag("till-takeover-guidance").semantics { liveRegion = LiveRegionMode.Polite })
                    }
                    if (canChoose && selected == null) {
                        if (!state.busy && state.people.isEmpty() && state.nextCursor == null) {
                            Text("No other eligible staff were found for this till.")
                        }
                        if (state.people.isNotEmpty()) Text("Who is taking over?", style = MaterialTheme.typography.titleSmall)
                        LazyColumn(Modifier.heightIn(max = 200.dp)) {
                            items(state.people, key = { it.id }) { person ->
                                TextButton(onClick = { selectedId = person.id }, enabled = !state.busy,
                                    modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp)) {
                                    Text(person.name, modifier = Modifier.fillMaxWidth())
                                }
                            }
                        }
                        if (state.nextCursor != null) TextButton(onClick = onMore, enabled = !state.busy) { Text("More staff") }
                    }
                    selected?.let {
                        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.SpaceBetween) {
                            Column(Modifier.weight(1f)) {
                                Text("Incoming cashier", style = MaterialTheme.typography.labelMedium)
                                Text(it.name, style = MaterialTheme.typography.titleLarge)
                            }
                            TextButton(onClick = { selectedId = null }, enabled = !state.busy,
                                modifier = Modifier.heightIn(min = 48.dp)) { Text("Change cashier") }
                        }
                        OutlinedTextField(email, { email = it.take(254) }, label = { Text("${it.name}’s email") },
                            enabled = !state.busy, singleLine = true,
                            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Email),
                            modifier = Modifier.fillMaxWidth().testTag("till-takeover-email"))
                        TillPasswordField(password, { password = it }, "${it.name}’s password", !state.busy)
                    }
                }
            }
        },
        confirmButton = {
            Button(onClick = {
                val person = selected ?: return@Button
                val enteredEmail = email
                val enteredPassword = password
                clearCredentials()
                onConfirm(state, person.id, enteredEmail, enteredPassword)
            }, enabled = !state.busy && selected != null && email.isNotBlank() && password.isNotEmpty(),
                modifier = Modifier.heightIn(min = 48.dp).testTag("till-takeover-confirm")) {
                Text("Hand over and sign in")
            }
        },
        dismissButton = {
            TextButton(onClick = { clearCredentials(); onDismiss() }, enabled = !state.busy,
                modifier = Modifier.heightIn(min = 48.dp)) { Text(if (state.preparationBlocker != null || (!canChoose && state.error != null)) "Back to till" else "Cancel") }
        },
    )
}

@Composable
internal fun TillTakeoverRecovery(state: TillTakeoverUi, onRecover: (TillTakeoverUi, String?) -> Unit,
    onActivate: (TillTakeoverUi, String, String, Boolean) -> Unit,
    onVerifyOriginal: (TillTakeoverUi, String, String) -> Unit, onCancelUnsent: (TillTakeoverUi) -> Unit) {
    val intent = requireNotNull(state.intent)
    var email by remember(intent.action.key, intent.stage) { mutableStateOf("") }
    var password by remember(intent.action.key, intent.stage) { mutableStateOf("") }
    var verifyOriginal by remember(intent.action.key, intent.stage) { mutableStateOf(false) }
    var ownerReturned by remember(intent.action.key, intent.stage) { mutableStateOf(false) }
    val clipboard = LocalClipboardManager.current
    RemoteSensitiveContent {
        Column(Modifier.widthIn(max = 460.dp).padding(24.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            if (intent.stage == HandoverStage.ACCEPTED && state.busy) {
                Text("Finishing till handover")
                Text("Verifying the cashier and loading the open shift…")
                return@Column
            }
            Text(when {
                ownerReturned -> "Verify Owner recovery"
                intent.stage == HandoverStage.ACCEPTED -> "Incoming operator sign-in"
                else -> "Verify the saved till handover"
            })
            Text(when {
                ownerReturned -> "Sign in as the original cashier. The tablet will verify the Owner’s return for this exact handover."
                intent.stage == HandoverStage.ACCEPTED -> "The handover was recorded. The incoming operator must sign in before this till reopens."
                else -> "This tablet is holding the original handover. Check its receipt or retry the same handover with the incoming operator’s password."
            })
            state.error?.let { Text(it) }
            if (intent.stage == HandoverStage.ACCEPTED || verifyOriginal) {
                OutlinedTextField(email, { email = it.take(254) },
                    label = { Text(if (verifyOriginal || ownerReturned) "Original cashier email" else "Incoming operator email") },
                    enabled = !state.busy, singleLine = true, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Email),
                    modifier = Modifier.fillMaxWidth())
            }
            TillPasswordField(password, { password = it },
                if (verifyOriginal || ownerReturned) "Original cashier password" else "Incoming operator password", !state.busy)
            Button(onClick = {
                val entered = password
                password = ""
                when {
                    verifyOriginal -> { onVerifyOriginal(state, email, entered); verifyOriginal = false }
                    intent.stage == HandoverStage.ACCEPTED -> onActivate(state, email, entered, ownerReturned)
                    else -> onRecover(state, entered)
                }
            }, enabled = !state.busy && password.isNotEmpty() &&
                ((!verifyOriginal && intent.stage != HandoverStage.ACCEPTED) || email.isNotBlank()),
                modifier = Modifier.heightIn(min = 48.dp)) {
                Text(when {
                    state.busy -> "Verifying…"
                    verifyOriginal -> "Verify original cashier"
                    ownerReturned -> "Verify return and reopen till"
                    intent.stage == HandoverStage.ACCEPTED -> "Sign in and reopen till"
                    else -> "Retry this handover"
                })
            }
            if (intent.stage == HandoverStage.SENT_UNKNOWN && !verifyOriginal) {
                TextButton(onClick = { password = ""; onRecover(state, null) }, enabled = !state.busy,
                    modifier = Modifier.heightIn(min = 48.dp)) { Text("Check handover receipt") }
            }
            if (intent.stage == HandoverStage.ACCEPTED) {
                TextButton(onClick = { password = ""; email = ""; ownerReturned = !ownerReturned },
                    enabled = !state.busy, modifier = Modifier.heightIn(min = 48.dp)) {
                    Text(if (ownerReturned) "Back to incoming operator sign-in" else "Owner returned this till")
                }
                TextButton(onClick = {
                    clipboard.setText(AnnotatedString("/#/operations/operator-recovery/${intent.action.shiftId}"))
                }, enabled = !state.busy, modifier = Modifier.heightIn(min = 48.dp)) {
                    Text("Copy recovery path for Owner")
                }
            }
            if (intent.stage != HandoverStage.ACCEPTED) {
                TextButton(onClick = { password = ""; email = ""; verifyOriginal = !verifyOriginal },
                    enabled = !state.busy, modifier = Modifier.heightIn(min = 48.dp)) {
                    Text(if (verifyOriginal) "Back to saved handover" else "Sign in as original cashier")
                }
                if (intent.stage == HandoverStage.NOT_SENT && !verifyOriginal) {
                    TextButton(onClick = { password = ""; onCancelUnsent(state) }, enabled = !state.busy,
                        modifier = Modifier.heightIn(min = 48.dp)) { Text("Cancel unsent handover") }
                }
            }
        }
    }
}

@Composable
private fun TillPasswordField(password: String, update: (String) -> Unit, label: String, enabled: Boolean) {
    OutlinedTextField(password, { update(it.take(256)) }, label = { Text(label) }, enabled = enabled, singleLine = true,
        visualTransformation = PasswordVisualTransformation(), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password),
        modifier = Modifier.fillMaxWidth().testTag("till-takeover-password"))
}
