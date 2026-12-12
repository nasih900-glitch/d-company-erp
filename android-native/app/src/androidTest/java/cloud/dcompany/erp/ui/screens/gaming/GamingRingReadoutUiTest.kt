package cloud.dcompany.erp.ui.screens.gaming

import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.size
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.SideEffect
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Density
import androidx.compose.ui.unit.dp
import cloud.dcompany.erp.ui.theme.DCompanyTheme
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import kotlin.math.abs
import kotlin.math.hypot

class GamingRingReadoutUiTest {
    @get:Rule val compose = createComposeRule()

    @Test
    fun completeLongTimersFitInsideBothInnerRingsAtScaledFonts() {
        val samples = linkedMapOf<String, Pair<Float, GamingRingReadoutLayout>>()
        compose.setContent {
            DCompanyTheme {
                val deviceDensity = LocalDensity.current.density
                listOf(1f, 1.5f, 2f).forEach { fontScale ->
                    CompositionLocalProvider(LocalDensity provides Density(deviceDensity, fontScale)) {
                        val density = LocalDensity.current
                        val measurer = rememberTextMeasurer()
                        listOf(true, false).forEach { duration ->
                            listOf("9999:59:59 remaining", "+9999:59:59 overtime", "Booked 9999:59:59").forEach { detail ->
                                val radius = with(density) {
                                    if (duration) 196.dp.toPx() * 0.40f * (74f / 96f) - 3.dp.toPx()
                                    else 232.dp.toPx() * 0.5f - 28.dp.toPx()
                                }
                                val result = gamingRingReadoutLayout(
                                    measurer = measurer,
                                    label = "TIME UNAVAILABLE",
                                    primary = "9999:59:59",
                                    detail = detail,
                                    labelStyle = MaterialTheme.typography.labelMedium.copy(fontWeight = FontWeight.SemiBold),
                                    primaryStyle = MaterialTheme.typography.headlineLarge.copy(fontWeight = FontWeight.Bold),
                                    detailStyle = MaterialTheme.typography.labelLarge,
                                    radiusPx = radius,
                                    gapPx = with(density) { 2.dp.toPx() },
                                    labelFirst = duration,
                                    showDivider = duration,
                                )
                                val degenerate = gamingRingReadoutLayout(
                                    measurer, "ELAPSED TIME", "9999:59:59", detail,
                                    MaterialTheme.typography.labelMedium,
                                    MaterialTheme.typography.headlineLarge,
                                    MaterialTheme.typography.labelLarge,
                                    radiusPx = 1f, gapPx = 4f,
                                    labelFirst = duration, showDivider = duration,
                                )
                                SideEffect {
                                    assertTrue("An impossible resize must not paint outside the ring", degenerate.lines.isEmpty())
                                    samples["$fontScale/$duration/$detail"] = radius to result
                                }
                            }
                        }
                    }
                }
            }
        }
        compose.runOnIdle {
            assertEquals(18, samples.size)
            samples.forEach { (name, sample) ->
                val (radius, result) = sample
                assertEquals(name, 3, result.lines.size)
                result.lines.forEach { line ->
                    val farY = maxOf(abs(line.topLeft.y), abs(line.topLeft.y + line.layout.size.height))
                    assertTrue("$name text crossed inner ring: $line radius=$radius",
                        hypot(line.layout.size.width / 2f, farY) <= radius + 0.01f)
                    assertFalse("$name must fit complete text", line.layout.hasVisualOverflow)
                    assertEquals("tnum", line.layout.layoutInput.style.fontFeatureSettings)
                    assertEquals(TextAlign.Center, line.layout.layoutInput.style.textAlign)
                }
                val detail = name.substringAfterLast('/')
                assertEquals(detail, result.lines.last().layout.layoutInput.text.text.replace('\n', ' '))
                result.dividerY?.let { y ->
                    assertTrue(name, hypot(result.dividerHalfWidth, y) <= radius + 0.01f)
                }
            }
        }
    }

    @Test
    fun compactActiveDialRetainsCompleteAccessibleTimesWithoutChangingTariff() {
        var selections = 0
        val detail = "+9999:59:59 overtime"
        compose.setContent {
            DCompanyTheme {
                Box(Modifier.size(196.dp)) {
                    GamingDurationDial(
                        choices = listOf(GamingDurationChoice("published-30", 30, 8_000)),
                        selectedPackageId = "published-30",
                        onSelect = { selections++ },
                        dialSize = 196.dp,
                        showChoiceChips = false,
                        readout = GamingDurationDialReadout("9999:59:59", "ELAPSED TIME", detail),
                        remainingFraction = 0f,
                    )
                }
            }
        }
        compose.onNodeWithContentDescription("ELAPSED TIME. 9999:59:59. $detail").assertIsDisplayed()
        compose.onNodeWithText("9999:59:59").assertIsDisplayed()
        compose.onNodeWithText(detail).assertIsDisplayed()
        val ringBounds = compose.onNodeWithTag("gaming-control-ring").fetchSemanticsNode().boundsInRoot
        val textBounds = compose.onNodeWithTag("gaming-ring-center-readout").fetchSemanticsNode().boundsInRoot
        assertTrue("Readout semantics must not cover the numeric-marker band: $textBounds ring=$ringBounds",
            textBounds.width > 0f && textBounds.height > 0f &&
                textBounds.width <= ringBounds.width * 0.42f + 1f &&
                textBounds.height <= ringBounds.height * 0.42f + 1f)
        assertTrue(abs(textBounds.center.x - ringBounds.center.x) <= 1f)
        assertTrue(abs(textBounds.center.y - ringBounds.center.y) <= 1f)
        compose.onNodeWithText("30").assertIsDisplayed()
        compose.runOnIdle { assertEquals(0, selections) }
    }
}
