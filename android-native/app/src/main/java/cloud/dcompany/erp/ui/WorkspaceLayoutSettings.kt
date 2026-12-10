package cloud.dcompany.erp.ui

import android.content.Context
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import cloud.dcompany.erp.ui.components.LiquidAlertDialog
import kotlinx.serialization.SerializationException
import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json

@Composable
internal fun rememberWorkspaceLayout(companyId: String, userId: String): ReviewLayoutController {
    val context = LocalContext.current.applicationContext
    return remember(context, companyId, userId) {
        val preferences = context.getSharedPreferences("workspace_layout", Context.MODE_PRIVATE)
        val accountKey = "layout_v1:${companyId.length}:$companyId$userId"
        val format = Json { ignoreUnknownKeys = true }
        val saved = try {
            preferences.getString(accountKey, null)?.let { format.decodeFromString<ReviewLayoutSnapshot>(it) }
        } catch (_: SerializationException) {
            null
        } catch (_: ClassCastException) {
            null
        }
        // Long presses navigate normally until this login enters layout editing.
        ReviewLayoutController((saved ?: ReviewLayoutSnapshot(useBottomDock = true)).copy(locked = true)) { next ->
            preferences.edit()
                .putString(accountKey, format.encodeToString(next.copy(locked = true)))
                .apply()
        }
    }
}

@Composable
internal fun WorkspaceLayoutDialog(
    layout: ReviewLayoutController,
    onDismiss: () -> Unit,
) {
    val snapshot = layout.state
    val activePanelKey = layout.activePanelKey
    val activePanel = activePanelKey?.let(snapshot.panels::get)
    LiquidAlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("My layout") },
        confirmButton = {
            TextButton(onClick = {
                layout.setLocked(!snapshot.locked)
                onDismiss()
            }) {
                Text(if (snapshot.locked) "Edit layout" else "Finish editing")
            }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Close") } },
        text = {
            Column(
                modifier = Modifier.verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(4.dp),
            ) {
                Text(
                    if (snapshot.locked) "Your layout is saved for this login on this tablet."
                    else "Hold and drag the sidebar, a station, or its open panel to move it.",
                )
                if (!snapshot.locked) {
                    TextButton(onClick = { layout.setBottomDock(!snapshot.useBottomDock) }) {
                        Text(if (snapshot.useBottomDock) "Use sidebar in landscape" else "Use bottom dock in landscape")
                    }
                    TextButton(onClick = layout::undo, enabled = layout.canUndo) { Text("Undo last change") }
                    if (activePanelKey != null) {
                        if (activePanel != null) {
                            TextButton(onClick = { layout.setPanel(activePanelKey, null) }) {
                                Text("Return panel to station")
                            }
                        }
                        TextButton(onClick = {
                            layout.setPanel(
                                activePanelKey,
                                (activePanel ?: ReviewPanelLayout()).copy(tucked = activePanel?.tucked != true),
                            )
                            onDismiss()
                        }) {
                            Text(if (activePanel?.tucked == true) "Restore panel" else "Tuck panel")
                        }
                    }
                    TextButton(
                        onClick = layout::reset,
                        enabled = snapshot != ReviewLayoutSnapshot(useBottomDock = snapshot.useBottomDock),
                    ) { Text("Reset positions") }
                }
            }
        },
    )
}
