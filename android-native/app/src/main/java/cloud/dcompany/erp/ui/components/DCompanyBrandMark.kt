package cloud.dcompany.erp.ui.components

import androidx.compose.foundation.Image
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.unit.Dp
import cloud.dcompany.erp.R

/**
 * The supplied Build 91 emblem is the same compact gold mark used by the
 * original GTA prototype. Keeping it in one composable avoids slightly
 * different crops in the login card, header and navigation surfaces.
 */
@Composable
internal fun DCompanyBrandMark(
    size: Dp,
    contentDescription: String?,
    modifier: Modifier = Modifier,
) {
    Box(modifier.size(size).clip(CircleShape)) {
        Image(
            painter = painterResource(R.drawable.den_emblem_gold),
            contentDescription = contentDescription,
            contentScale = ContentScale.Fit,
            modifier = Modifier.fillMaxSize(),
        )
    }
}
