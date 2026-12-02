package cloud.dcompany.erp.ui.screens.gaming

import androidx.compose.foundation.layout.Box
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.LiveTv
import androidx.compose.material.icons.outlined.Speed
import androidx.compose.material.icons.outlined.SportsEsports
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.draw.drawWithCache
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ColorFilter
import androidx.compose.ui.graphics.FilterQuality
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.scale
import androidx.compose.ui.graphics.drawscope.translate
import androidx.compose.ui.graphics.vector.rememberVectorPainter
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.imageResource
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.IntSize
import androidx.compose.ui.unit.dp
import cloud.dcompany.erp.R
import kotlin.math.roundToInt

@Composable
internal fun GamingStationArtwork(type: String, modifier: Modifier = Modifier) {
    val kind = remember(type) { stationFilterId(type) }
    val ink = MaterialTheme.colorScheme.onSurface
    val brand = if (kind == "ps5") ImageBitmap.imageResource(R.drawable.station_ps5_brand) else null
    val vector = when (kind) {
        "racing" -> Icons.Outlined.Speed
        "streaming" -> Icons.Outlined.LiveTv
        "ps5", "vr", "shisha" -> null
        else -> if (type.equals("projector", ignoreCase = true)) Icons.Outlined.LiveTv
            else Icons.Outlined.SportsEsports
    }?.let { rememberVectorPainter(it) }

    Box(modifier.testTag("gaming-station-mark-$kind").drawWithCache {
        val side = size.minDimension
        val compact = side < 64.dp.toPx()
        val tint = ColorFilter.tint(ink)
        val symbolSize = if (compact) side * 0.73f else minOf(side * 0.54f, 78.dp.toPx())
        val symbolLeft = (size.width - symbolSize) / 2
        val symbolTop = (size.height - symbolSize) / 2
        // Crop the official mark to the PS5 lettering at thumbnail sizes.
        val logoSource = when {
            brand == null -> IntSize.Zero
            compact -> IntSize(506, 125)
            else -> IntSize(brand.width, brand.height)
        }
        val logoSize = if (brand == null) IntSize.Zero else {
            val ratio = logoSource.width.toFloat() / logoSource.height
            val width = minOf(size.width * 0.90f, 145.dp.toPx(), minOf(size.height * 0.55f, 40.dp.toPx()) * ratio)
            IntSize(width.roundToInt(), (width / ratio).roundToInt())
        }
        val outline = when (kind) {
            "vr" -> headsetOutline()
            "shisha" -> shishaOutline()
            else -> null
        }
        val stroke = Stroke(1.85f, cap = StrokeCap.Round, join = StrokeJoin.Round)

        onDrawBehind {
            if (brand != null && logoSize.width > 0 && logoSize.height > 0) {
                drawImage(
                    image = brand,
                    srcOffset = if (compact) IntOffset(280, 37) else IntOffset.Zero,
                    srcSize = logoSource,
                    dstOffset = IntOffset(
                        ((size.width - logoSize.width) / 2).roundToInt(),
                        ((size.height - logoSize.height) / 2).roundToInt(),
                    ),
                    dstSize = logoSize,
                    colorFilter = tint,
                    filterQuality = FilterQuality.Medium,
                )
            } else if (vector != null) {
                translate(symbolLeft, symbolTop) {
                    with(vector) { draw(Size(symbolSize, symbolSize), colorFilter = tint) }
                }
            } else if (outline != null) {
                translate(symbolLeft, symbolTop) {
                    scale(symbolSize / 24f, symbolSize / 24f, pivot = Offset.Zero) {
                        drawPath(outline, ink, style = stroke)
                        if (kind == "vr") {
                            drawCircle(ink, 1.6f, Offset(7.4f, 12.1f), style = stroke)
                            drawCircle(ink, 1.6f, Offset(16.6f, 12.1f), style = stroke)
                        }
                    }
                }
            }
        }
    })
}

private fun headsetOutline(): Path = Path().apply {
    moveTo(5f, 6.5f)
    lineTo(19f, 6.5f)
    quadraticTo(21.5f, 6.5f, 22f, 9f)
    lineTo(22f, 14f)
    quadraticTo(21.8f, 17.5f, 18.5f, 17.5f)
    lineTo(15.6f, 17.5f)
    quadraticTo(14.6f, 17.5f, 14f, 16.3f)
    quadraticTo(12f, 12.8f, 10f, 16.3f)
    quadraticTo(9.4f, 17.5f, 8.4f, 17.5f)
    lineTo(5.5f, 17.5f)
    quadraticTo(2.2f, 17.5f, 2f, 14f)
    lineTo(2f, 9f)
    quadraticTo(2.5f, 6.5f, 5f, 6.5f)
    close()
}

private fun shishaOutline(): Path = Path().apply {
    moveTo(6.4f, 3.8f)
    lineTo(12f, 3.8f)
    lineTo(10.8f, 6.2f)
    lineTo(7.6f, 6.2f)
    close()
    moveTo(9.2f, 6.2f)
    lineTo(9.2f, 12.4f)
    moveTo(6.5f, 9f)
    lineTo(12f, 9f)
    moveTo(7.1f, 12.4f)
    lineTo(11.3f, 12.4f)
    quadraticTo(11.6f, 14.2f, 13.2f, 16f)
    quadraticTo(15.6f, 19.3f, 12.5f, 20.6f)
    lineTo(5.9f, 20.6f)
    quadraticTo(2.8f, 19.3f, 5.2f, 16f)
    quadraticTo(6.8f, 14.2f, 7.1f, 12.4f)
    close()
    moveTo(12.3f, 10.6f)
    cubicTo(17.5f, 10.6f, 14.9f, 17.6f, 18.5f, 17.6f)
    cubicTo(21.2f, 17.6f, 21f, 14.8f, 20.9f, 8.3f)
    lineTo(20.9f, 6.8f)
}
