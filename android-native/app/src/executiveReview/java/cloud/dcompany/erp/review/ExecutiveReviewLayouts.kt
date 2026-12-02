package cloud.dcompany.erp.review

import android.content.SharedPreferences
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import cloud.dcompany.erp.ui.ReviewLayoutController
import cloud.dcompany.erp.ui.ReviewLayoutSnapshot
import cloud.dcompany.erp.ui.ReviewPanelLayout
import cloud.dcompany.erp.ui.components.ActionIntent
import cloud.dcompany.erp.ui.components.ErpButton
import cloud.dcompany.erp.ui.components.LiquidAlertDialog
import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json

internal enum class ReviewLayoutLogin(val label: String) {
    StaffA("Demo staff A"),
    StaffB("Demo staff B"),
}

/** Review APK only. Synthetic logins have no access to the operational account or its data. */
internal class ExecutiveReviewLayoutStore(private val preferences: SharedPreferences) {
    private val format = Json { ignoreUnknownKeys = true }

    fun lastLogin(): ReviewLayoutLogin = ReviewLayoutLogin.entries.firstOrNull {
        it.name == preferences.getString("demo_login", null)
    } ?: ReviewLayoutLogin.StaffA

    fun select(login: ReviewLayoutLogin) {
        preferences.edit().putString("demo_login", login.name).apply()
    }

    fun controller(login: ReviewLayoutLogin): ReviewLayoutController {
        val key = "layout_v1_${login.name}"
        val initial = preferences.getString(key, null)?.let { raw ->
            runCatching { format.decodeFromString<ReviewLayoutSnapshot>(raw) }.getOrNull()
        } ?: ReviewLayoutSnapshot()
        return ReviewLayoutController(initial) { next ->
            preferences.edit().putString(key, format.encodeToString(next)).apply()
        }
    }
}

@Composable
internal fun ExecutiveReviewLayoutDialog(
    login: ReviewLayoutLogin,
    layout: ReviewLayoutController,
    onSwitch: (ReviewLayoutLogin) -> Unit,
    onDismiss: () -> Unit,
) {
    val state = layout.state
    val panelKey = layout.activePanelKey
    val panel = panelKey?.let(state.panels::get)
    LiquidAlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("My layout") },
        confirmButton = { TextButton(onClick = onDismiss) { Text("Done") } },
        text = {
            Column(
                Modifier.fillMaxWidth().verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                Text("Saved for ${login.label} on this tablet")
                ReviewLayoutAction(if (state.locked) "Unlock layout" else "Lock layout") {
                    layout.setLocked(!state.locked)
                }
                ReviewLayoutAction("Undo last change", enabled = layout.canUndo, onClick = layout::undo)
                if (panelKey != null) {
                    if (panel != null) {
                        ReviewLayoutAction("Return panel to station", enabled = !state.locked) {
                            layout.setPanel(panelKey, null)
                            onDismiss()
                        }
                    }
                    if (panel?.tucked == true) {
                        ReviewLayoutAction("Restore panel", enabled = !state.locked) {
                            layout.setPanel(panelKey, panel.copy(tucked = false))
                            onDismiss()
                        }
                    } else {
                        ReviewLayoutAction("Tuck panel", enabled = !state.locked) {
                            layout.setPanel(panelKey, (panel ?: ReviewPanelLayout()).copy(tucked = true))
                            onDismiss()
                        }
                    }
                }
                ReviewLayoutAction(
                    "Reset layout",
                    enabled = !state.locked && state != ReviewLayoutSnapshot(),
                    onClick = layout::reset,
                )
                Text("Demo login", style = MaterialTheme.typography.labelLarge)
                ReviewLayoutLogin.entries.forEach { choice ->
                    ReviewLayoutAction(choice.label, enabled = choice != login) { onSwitch(choice) }
                }
            }
        },
    )
}

@Composable
private fun ReviewLayoutAction(label: String, enabled: Boolean = true, onClick: () -> Unit) {
    ErpButton(
        text = label,
        onClick = onClick,
        enabled = enabled,
        intent = ActionIntent.Secondary,
        modifier = Modifier.fillMaxWidth(),
    )
}
