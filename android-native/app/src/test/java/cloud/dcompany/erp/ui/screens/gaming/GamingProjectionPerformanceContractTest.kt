package cloud.dcompany.erp.ui.screens.gaming

import java.nio.file.Files
import java.nio.file.Path
import java.nio.file.Paths
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** Guards the dispatcher and indexing contract of the Room-backed Gaming projection. */
class GamingProjectionPerformanceContractTest {

    @Test
    fun `station clock updates the elapsed and billing values without recomposing static detail`() {
        val source = Files.newBufferedReader(
            projectRoot().resolve("src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingScreen.kt"),
        ).use { it.readText() }
        val card = source.between("internal fun GamingStationCard(", "internal fun OrphanPackageExtensionBanner(")
        val body = source.between("private fun StationBody(", "private fun StationElapsedValue(")
        val elapsed = source.between("private fun StationElapsedValue(", "private fun StationBillingValues(")
        val billing = source.between("private fun StationBillingValues(", "internal fun stationPresentation(")

        assertTrue("Outer status must retain structural equality", "derivedStateOf(structuralEqualityPolicy())" in card)
        assertFalse("Do not read each tick into the entire action card", "val nowMillis =" in card)
        assertFalse("Do not read each tick into the static station body", "wallClock.value" in body)
        assertTrue("The body must render both dynamic values", "StationElapsedValue(" in body && "StationBillingValues(" in body)
        assertTrue("Elapsed display retains the active or frozen time", "if (shouldTick) wallClock.value else frozenMillis" in elapsed)
        assertTrue("Timer text must continue rendering actual elapsed time", "value = formatElapsed(elapsed)" in elapsed)
        assertTrue("A fixed package does not observe time", "if (shouldTick && !packageBilling) wallClock.value else frozenMillis" in billing)
        assertTrue("Only changes to the estimate invalidate billing", "derivedStateOf(structuralEqualityPolicy())" in billing)
        assertTrue("Keep the shared billing estimate", "estimatedCurrentAmountMinor(session, nowMillis)" in billing)
        assertTrue("Static date parsing must be keyed to source fields", "remember(session?.startAt, session?.timerMinutes)" in body)
    }

    @Test
    fun `Gaming projection mapping is dispatched away from Main`() {
        val projection = readGamingViewModel().between(
            "val state: StateFlow<GamingUiState>",
            "\n\n    init {",
        )

        val mapping = projection.indexOf("GamingUiState(")
        val defaultDispatcher = projection.indexOf(".flowOn(Dispatchers.Default)")
        val sharedState = projection.indexOf(".stateIn(viewModelScope")

        assertTrue("The Gaming UI mapping must remain in the projection", mapping >= 0)
        assertTrue(
            "The Gaming UI projection must cross a Default dispatcher boundary after mapping",
            defaultDispatcher > mapping,
        )
        assertTrue(
            "The dispatcher boundary must be applied before Main-owned StateFlow sharing",
            sharedState > defaultDispatcher,
        )
    }

    @Test
    fun `Gaming addon categories are indexed once per projection`() {
        val projection = readGamingViewModel().between(
            "val state: StateFlow<GamingUiState>",
            "\n\n    init {",
        )

        assertTrue(
            "Categories must have exactly one indexed lookup before filtering Gaming add-ons",
            Regex("val categoriesById = references\\.categories\\.associateBy \\{ it\\.id \\}")
                .findAll(projection)
                .count() == 1,
        )
        assertTrue(
            "The add-on policy must use the category index",
            "val category = categoriesById[item.categoryId]" in projection,
        )
        assertTrue(
            "The indexed category must supply its display name",
            "categoryName = category?.name" in projection,
        )
        assertTrue(
            "The indexed category must supply its stable Gaming classification",
            "isGamingCentreCatalog = category?.isGamingCentreCatalog" in projection,
        )
        assertFalse(
            "Do not scan every category again for every menu item",
            Regex("references\\.categories\\s*\\.firstOrNull\\s*\\{")
                .containsMatchIn(projection),
        )
    }

    private fun readGamingViewModel(): String = Files.newBufferedReader(
        projectRoot().resolve("src/main/java/cloud/dcompany/erp/ui/screens/gaming/GamingViewModel.kt"),
    ).use { it.readText() }

    private fun String.between(startMarker: String, endMarker: String): String {
        val start = indexOf(startMarker)
        require(start >= 0) { "Missing source marker: $startMarker" }
        val end = indexOf(endMarker, start + startMarker.length)
        require(end >= 0) { "Missing source marker: $endMarker" }
        return substring(start, end)
    }

    private fun projectRoot(): Path {
        val candidates = listOf(
            Paths.get("src/main/AndroidManifest.xml") to Paths.get(""),
            Paths.get("app/src/main/AndroidManifest.xml") to Paths.get("app"),
            Paths.get("android-native/app/src/main/AndroidManifest.xml") to
                Paths.get("android-native/app"),
        )
        return candidates.firstOrNull { Files.isRegularFile(it.first) }?.second
            ?.toAbsolutePath()?.normalize()
            ?: error("Could not locate the Android app module from ${Paths.get("").toAbsolutePath()}")
    }
}
