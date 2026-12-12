package cloud.dcompany.erp.ui

import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.width
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.unit.Density
import androidx.compose.ui.unit.dp
import cloud.dcompany.erp.core.sync.OutboxWorkStatus
import cloud.dcompany.erp.ui.components.SyncAvailabilityProblem
import cloud.dcompany.erp.ui.theme.DCompanyTheme
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import kotlin.math.abs

class WorkspaceTillStatusUiTest {
    @get:Rule val compose = createComposeRule()

    @Test
    fun unrecordedOperatorKeepsOneTruthfulStatusAndScaledWrapping() {
        val width = mutableStateOf(1_200)
        val fontScale = mutableStateOf(1f)
        val display = mutableStateOf(TillOperatorDisplay(
            actorName = "Rishan", status = TillOperatorStatus.VERIFIED,
            verified = TillOperatorRead("fixture-shift", "open", revision = 0, tracking = "untracked"),
            shiftOpenerName = "Mushraff",
        ))
        compose.setContent {
            val density = LocalDensity.current
            CompositionLocalProvider(LocalDensity provides Density(density.density, fontScale.value)) {
                DCompanyTheme {
                    val layout = remember { ReviewLayoutController(ReviewLayoutSnapshot(locked = true, useBottomDock = true)) {} }
                    Box(Modifier.width(width.value.dp).height(740.dp)) {
                        WorkspaceScaffold(
                            destinations = listOf(Destination.Gaming, Destination.Pos, Destination.Shift),
                            currentDestination = Destination.Gaming, employeeName = "Rishan", locationLabel = "Fixture branch",
                            connectivityProblem = SyncAvailabilityProblem.NONE, outboxWorkStatus = OutboxWorkStatus(),
                            syncing = false, tillOperator = display.value, signedInActorUserId = "fixture-rishan",
                            canChangeTill = false, onOpenSupport = {}, onChangeTill = {}, onSignOut = {}, reviewLayout = layout,
                        ) { _, _ -> }
                    }
                }
            }
        }
        compose.onNodeWithText("Running the till").assertDoesNotExist()
        compose.onNodeWithText("Operator not recorded").assertDoesNotExist()
        assertCompleteBannerText(display.value.shiftContextLabel)
        assertCompleteBannerText(display.value.detail)
        compose.runOnIdle {
            width.value = 600
            fontScale.value = 1.3f
            display.value = TillOperatorDisplay("Rishan", TillOperatorStatus.STALE,
                TillOperatorRead("fixture-shift", "open", "fixture-mushraff", "Mushraff", 1, "recorded"))
        }
        compose.onNodeWithText("Running the till").assertDoesNotExist()
        assertCompleteBannerText(display.value.shiftContextLabel)
        assertCompleteBannerText(display.value.detail)
        compose.onNodeWithTag("workspace-header").assertIsDisplayed()
    }

    private fun assertCompleteBannerText(value: String) {
        val node = compose.onNodeWithText(value).assertIsDisplayed().fetchSemanticsNode()
        val visible = node.boundsInRoot
        val banner = compose.onNodeWithTag("till-current-operator").fetchSemanticsNode().boundsInRoot
        assertTrue("Full till status must remain readable: $value bounds=$visible size=${node.size} banner=$banner",
            node.size.width > 0 && node.size.height > 0 &&
                abs(visible.width - node.size.width) <= 1f && abs(visible.height - node.size.height) <= 1f &&
                visible.left >= banner.left && visible.right <= banner.right + 1f &&
                visible.top >= banner.top && visible.bottom <= banner.bottom + 1f)
    }
}
