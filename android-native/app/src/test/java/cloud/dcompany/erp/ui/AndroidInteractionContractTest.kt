package cloud.dcompany.erp.ui

import java.nio.file.Files
import java.nio.file.Path
import java.nio.file.Paths
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class AndroidInteractionContractTest {

    @Test
    fun `activity owns hardware keyboard availability changes`() {
        val manifest = read(projectRoot().resolve("src/main/AndroidManifest.xml"))

        assertTrue(
            "Attaching or removing a hardware keyboard must not recreate an in-progress till form",
            "orientation|screenSize|screenLayout|keyboard|keyboardHidden|uiMode" in manifest,
        )
    }

    @Test
    fun `target 35 workspace stays clear of enforced system bars`() {
        val activity = read(
            projectRoot().resolve("src/main/java/cloud/dcompany/erp/MainActivity.kt"),
        )

        assertTrue(
            "The window must use one edge-to-edge contract on every supported Android release",
            "setDecorFitsSystemWindows(window, false)" in activity,
        )
        assertTrue(
            "The full window, including system-bar regions, must retain the active theme background",
            Regex(
                """Modifier\.fillMaxSize\(\),\s*color\s*=\s*MaterialTheme\.colorScheme\.background""",
            ).containsMatchIn(activity),
        )
        assertTrue(
            "The root must preserve top and horizontal safe insets while the dock paints through bottom",
            "WindowInsets.safeDrawing.only(" in activity &&
                "WindowInsetsSides.Top + WindowInsetsSides.Horizontal" in activity,
        )
        assertTrue(
            "Non-workspace auth and update surfaces must retain the bottom safe inset",
            "WindowInsets.safeDrawing.only(WindowInsetsSides.Bottom)" in activity,
        )
        val navigation = read(
            projectRoot().resolve("src/main/java/cloud/dcompany/erp/ui/Nav.kt"),
        )
        assertTrue(
            "Dock controls must consume the mandatory bottom gesture inset",
            "WindowInsets.mandatorySystemGestures.only(WindowInsetsSides.Bottom)" in navigation,
        )
    }

    @Test
    fun `staff password fields request a password keyboard`() {
        val source = read(
            projectRoot().resolve(
                "src/main/java/cloud/dcompany/erp/ui/screens/staff/StaffScreen.kt",
            ),
        )
        val protectedFields = Regex(
            """visualTransformation\s*=\s*PasswordVisualTransformation\(\),\s*""" +
                """keyboardOptions\s*=\s*KeyboardOptions\(keyboardType\s*=\s*KeyboardType\.Password\)""",
        ).findAll(source).count()

        assertEquals(4, protectedFields)
    }

    @Test
    fun `ticket phone entry uses the phone IME and bounded characters`() {
        val source = read(
            projectRoot().resolve(
                "src/main/java/cloud/dcompany/erp/ui/screens/events/EventsScreen.kt",
            ),
        )
        val sellTickets = source.substringAfter("private fun SellTicketsDialog(")
            .substringBefore("private fun TicketsDialog(")

        assertTrue("Phone input must request the phone IME", "KeyboardType.Phone" in sellTickets)
        assertTrue("Phone input must stay within the API contract", ".take(20)" in sellTickets)
    }

    private fun projectRoot(): Path {
        val candidates = listOf(
            Paths.get("src/main/AndroidManifest.xml") to Paths.get(""),
            Paths.get("app/src/main/AndroidManifest.xml") to Paths.get("app"),
            Paths.get("android-native/app/src/main/AndroidManifest.xml") to Paths.get("android-native/app"),
        )
        return candidates.firstOrNull { Files.isRegularFile(it.first) }?.second
            ?.toAbsolutePath()?.normalize()
            ?: error("Could not locate the Android app module from ${Paths.get("").toAbsolutePath()}")
    }

    private fun read(path: Path): String = Files.newBufferedReader(path).use { it.readText() }
}
