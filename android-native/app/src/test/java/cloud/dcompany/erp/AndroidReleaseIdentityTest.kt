package cloud.dcompany.erp

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Test

/** Guards the installable Android artifact identity against accidental reuse. */
class AndroidReleaseIdentityTest {
    @Test
    fun `release artifact keeps production and isolated audit identities distinct`() {
        assertEquals(91, BuildConfig.VERSION_CODE)
        if (BuildConfig.BUILD_TYPE == "physicalAudit") {
            assertEquals("cloud.dcompany.erp.physicalaudit", BuildConfig.APPLICATION_ID)
            assertEquals("3.1.90-physical-audit", BuildConfig.VERSION_NAME)
            assertEquals("managed", BuildConfig.DISTRIBUTION_CHANNEL)
            assertFalse(BuildConfig.DIRECT_UPDATES_ENABLED)
        } else if (BuildConfig.APPLICATION_ID == "cloud.dcompany.erp.tablettest") {
            assertEquals("debug", BuildConfig.BUILD_TYPE)
            assertEquals("3.1.90", BuildConfig.VERSION_NAME)
            assertFalse(BuildConfig.DIRECT_UPDATES_ENABLED)
        } else {
            assertEquals("cloud.dcompany.erp", BuildConfig.APPLICATION_ID)
            assertEquals("3.1.90", BuildConfig.VERSION_NAME)
        }
    }
}
