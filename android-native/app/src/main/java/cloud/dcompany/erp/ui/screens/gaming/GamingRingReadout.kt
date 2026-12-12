package cloud.dcompany.erp.ui.screens.gaming

import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawWithCache
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.TextLayoutResult
import androidx.compose.ui.text.TextMeasurer
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.drawText
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.TextUnit
import androidx.compose.ui.unit.dp
import kotlin.math.hypot

internal data class GamingRingReadoutLine(val layout: TextLayoutResult, val topLeft: Offset)
internal data class GamingRingReadoutLayout(
    val lines: List<GamingRingReadoutLine>,
    val dividerY: Float?,
    val dividerHalfWidth: Float,
)

/** Fit complete text rectangles inside the actual clear inner circle, not the outer dial box. */
internal fun gamingRingReadoutLayout(
    measurer: TextMeasurer,
    label: String,
    primary: String,
    detail: String?,
    labelStyle: TextStyle,
    primaryStyle: TextStyle,
    detailStyle: TextStyle,
    radiusPx: Float,
    gapPx: Float,
    labelFirst: Boolean,
    showDivider: Boolean,
): GamingRingReadoutLayout {
    val compactDetail = detail?.replace(" remaining", "\nremaining")
        ?.replace(" overtime", "\novertime")
    val values = if (labelFirst) listOf(label to labelStyle, primary to primaryStyle)
        else listOf(primary to primaryStyle, label to labelStyle)
    val text = values + listOfNotNull(compactDetail?.let { it to detailStyle })
    var scale = 1f
    var result = GamingRingReadoutLayout(emptyList(), null, 0f)
    repeat(6) {
        val layouts = text.map { (value, style) ->
            measurer.measure(
                text = value,
                style = style.copy(
                    fontSize = style.fontSize * scale,
                    lineHeight = if (style.lineHeight == TextUnit.Unspecified) TextUnit.Unspecified
                        else style.lineHeight * scale,
                    fontFeatureSettings = "tnum",
                    textAlign = TextAlign.Center,
                ),
                softWrap = false,
            )
        }
        val dividerSpace = if (showDivider && detail != null) gapPx else 0f
        val height = layouts.sumOf { it.size.height } + gapPx * (layouts.size - 1) + dividerSpace
        var y = -height / 2f
        var dividerY: Float? = null
        val lines = layouts.mapIndexed { index, layout ->
            if (index == 2 && showDivider) {
                dividerY = y
                y += dividerSpace
            }
            GamingRingReadoutLine(layout, Offset(-layout.size.width / 2f, y)).also {
                y += layout.size.height + gapPx
            }
        }
        val halfDivider = radiusPx * 0.68f
        val furthestText = lines.maxOfOrNull { line ->
            val farY = maxOf(kotlin.math.abs(line.topLeft.y),
                kotlin.math.abs(line.topLeft.y + line.layout.size.height))
            hypot(line.layout.size.width / 2f, farY)
        } ?: 0f
        val furthest = maxOf(furthestText, dividerY?.let { hypot(halfDivider, it) } ?: 0f)
        result = GamingRingReadoutLayout(lines, dividerY, halfDivider)
        if (furthest <= radiusPx) return result
        scale *= (radiusPx / furthest * 0.98f).coerceIn(0.01f, 0.98f)
    }
    // A degenerate resize cannot fit even the fixed gaps. Keep the full
    // accessible readout, but never paint a failed layout across the ring.
    return GamingRingReadoutLayout(emptyList(), null, 0f)
}

/** Visual leaf; the enclosing ring keeps the complete, unabridged accessible readout. */
@Composable
internal fun GamingRingCenterReadout(
    label: String,
    primary: String,
    detail: String?,
    radiusFraction: Float,
    radiusInset: Dp,
    primaryStyle: TextStyle,
    labelStyle: TextStyle = MaterialTheme.typography.labelMedium.copy(fontWeight = FontWeight.SemiBold),
    detailStyle: TextStyle = MaterialTheme.typography.labelLarge,
    labelFirst: Boolean = true,
    showDivider: Boolean = false,
) {
    val measurer = rememberTextMeasurer()
    val primaryColor = MaterialTheme.colorScheme.onSurface
    val secondaryColor = MaterialTheme.colorScheme.onSurfaceVariant
    val dividerColor = primaryColor.copy(alpha = 0.28f)
    Box(Modifier.fillMaxSize().drawWithCache {
        val radius = (size.minDimension * radiusFraction - radiusInset.toPx()).coerceAtLeast(1f)
        val fitted = gamingRingReadoutLayout(
            measurer, label, primary, detail, labelStyle, primaryStyle, detailStyle,
            radius, 2.dp.toPx(), labelFirst, showDivider,
        )
        onDrawBehind {
            val center = Offset(size.width / 2f, size.height / 2f)
            fitted.lines.forEachIndexed { index, line ->
                val primaryIndex = if (labelFirst) 1 else 0
                drawText(line.layout, if (index == primaryIndex) primaryColor else secondaryColor,
                    topLeft = center + line.topLeft)
            }
            fitted.dividerY?.let { y ->
                drawLine(dividerColor, center + Offset(-fitted.dividerHalfWidth, y),
                    center + Offset(fitted.dividerHalfWidth, y), strokeWidth = 1.dp.toPx())
            }
        }
    }, contentAlignment = Alignment.Center) {
        Box(Modifier.fillMaxSize(0.42f).testTag("gaming-ring-center-readout").semantics {
            this[SemanticsProperties.Text] = listOfNotNull(label, primary, detail).map { AnnotatedString(it) }
        })
    }
}
