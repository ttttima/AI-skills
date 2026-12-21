package __NAMESPACE__.update

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class RemoteAssetsTest {
    @Test fun declarationsAreValid() {
        RemoteAssets.ALL.forEach {
            assertTrue("${it.name}: sha256", Regex("[0-9a-f]{64}").matches(it.sha256))
            assertTrue("${it.name}: size", it.size > 0)
            assertTrue("${it.name}: name", Regex("[A-Za-z0-9._-]+").matches(it.name))
        }
    }

    @Test fun aChangedFileGetsANewAddress() {
        val a = RemoteAsset("model.bin", "0123456789ab" + "0".repeat(52), 5)
        val b = a.copy(sha256 = "ba9876543210" + "0".repeat(52))
        assertTrue(a.url.endsWith("/releases/download/asset-0123456789ab/model.bin"))
        assertEquals("asset-ba9876543210", b.tag)
    }
}
