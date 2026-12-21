package __NAMESPACE__.update

import android.content.Context
import android.util.Log
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.animateContentSize
import androidx.compose.animation.expandVertically
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.shrinkVertically
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import __NAMESPACE__.BuildConfig
import __NAMESPACE__.R
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.ensureActive
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.launch
import java.io.File
import java.io.IOException
import java.io.InputStream
import java.io.OutputStream
import java.net.HttpURLConnection
import java.security.MessageDigest

/**
 * A big file the app needs but that rarely changes (a model, a database, a sound bank). It is
 * not in the APK, so updates stay small: the app downloads it once, checks its SHA-256 and
 * keeps it across updates. `scripts/host-asset.sh FILE` uploads it and prints its declaration.
 *
 * @param legacyPath where an older version of the app, which still shipped the file, had copied
 *   it (relative to filesDir). It is moved instead of downloaded again.
 */
data class RemoteAsset(val name: String, val sha256: String, val size: Long, val legacyPath: String? = null) {
    /** The GitHub pre-release holding the file; a changed file gets a new tag. */
    val tag get() = "asset-${sha256.take(12)}"
    val url get() = "https://github.com/${BuildConfig.UPDATE_REPO}/releases/download/$tag/$name"
}

/** Every big file of the app, one line each: scripts/release.sh checks that all are hosted. */
object RemoteAssets {
    val ALL: List<RemoteAsset> = listOf(
    )
}

sealed interface AssetState {
    data object Checking : AssetState
    data object Ready : AssetState
    data class Downloading(val progress: Float) : AssetState
    data object Failed : AssetState
}

/** Downloads one [RemoteAsset] once and keeps it. Use [file] only after [awaitReady] is true. */
class AssetStore private constructor(context: Context, val asset: RemoteAsset) {
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)
    private val root = File(context.filesDir, DIR)
    private val legacy = asset.legacyPath?.let { File(context.filesDir, it) }
    private var job: Job? = null

    val file = File(File(root, asset.sha256.take(12)), asset.name)

    private val _state = MutableStateFlow(if (isReady()) AssetState.Ready else AssetState.Checking)
    val state: StateFlow<AssetState> = _state.asStateFlow()

    /** Cheap; the full hash was checked when the file was saved. */
    fun isReady(): Boolean = file.isFile && file.length() == asset.size

    /** Starts the download unless the file is already here or on its way. */
    @Synchronized
    fun ensure() {
        if (isReady()) { _state.value = AssetState.Ready; return }
        if (job?.isActive == true) return
        _state.value = AssetState.Checking
        job = scope.launch {
            _state.value = try {
                if (!adoptLegacy()) download()
                // Files of older versions are no longer used.
                val current = RemoteAssets.ALL.map { it.sha256.take(12) } + asset.sha256.take(12)
                root.listFiles()?.filter { it.name !in current }?.forEach { it.deleteRecursively() }
                AssetState.Ready
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                Log.w(TAG, "${asset.name} failed", e)
                AssetState.Failed
            }
        }
    }

    /** Waits until the file is usable; false if the download failed. */
    suspend fun awaitReady(): Boolean {
        ensure()
        return state.first { it is AssetState.Ready || it is AssetState.Failed } is AssetState.Ready
    }

    private suspend fun adoptLegacy(): Boolean {
        val old = legacy?.takeIf { it.isFile && it.length() == asset.size } ?: return false
        val hash = old.inputStream().use { copyHashing(it, null) }
        file.parentFile?.mkdirs()
        return hash.equals(asset.sha256, ignoreCase = true) && old.renameTo(file)
    }

    private suspend fun download() {
        file.parentFile?.mkdirs()
        val part = File(file.parentFile, asset.name + ".part")
        val conn = Http.open(asset.url)
        try {
            if (conn.responseCode != HttpURLConnection.HTTP_OK) throw IOException("HTTP ${conn.responseCode}")
            val hash = conn.inputStream.use { input -> part.outputStream().use { copyHashing(input, it) } }
            if (part.length() != asset.size || !hash.equals(asset.sha256, ignoreCase = true)) {
                part.delete()
                throw IOException("the downloaded file failed its SHA-256 check")
            }
            if (!part.renameTo(file)) throw IOException("could not save the download")
        } finally {
            conn.disconnect()
        }
    }

    /** Hashes [input], copying it to [out] with progress if given. */
    private suspend fun copyHashing(input: InputStream, out: OutputStream?): String {
        val md = MessageDigest.getInstance("SHA-256")
        val buf = ByteArray(64 * 1024)
        var done = 0L
        var lastPct = -1
        while (true) {
            currentCoroutineContext().ensureActive()
            val n = input.read(buf)
            if (n < 0) break
            md.update(buf, 0, n)
            if (out == null) continue
            out.write(buf, 0, n)
            done += n
            val pct = (done * 100 / asset.size).toInt()
            if (pct != lastPct) {
                lastPct = pct
                _state.value = AssetState.Downloading((done.toFloat() / asset.size).coerceAtMost(1f))
            }
        }
        return md.digest().joinToString("") { "%02x".format(it) }
    }

    companion object {
        private const val TAG = "AssetStore"
        /** Under filesDir; exclude it from backups, it can always be downloaded again. */
        const val DIR = "remote-assets"
        private val stores = HashMap<String, AssetStore>()

        fun get(context: Context, asset: RemoteAsset): AssetStore = synchronized(stores) {
            stores.getOrPut(asset.sha256) { AssetStore(context.applicationContext, asset) }
        }
    }
}

/**
 * Downloads [asset] and shows the progress; draws nothing once it is there. Keep whatever needs
 * the file disabled until [AssetStore.state] is [AssetState.Ready].
 */
@Composable
fun RemoteAssetCard(asset: RemoteAsset, modifier: Modifier = Modifier) {
    val store = AssetStore.get(LocalContext.current, asset)
    val state by store.state.collectAsStateWithLifecycle()
    LaunchedEffect(store) { store.ensure() }
    AnimatedVisibility(
        visible = state !is AssetState.Ready,
        modifier = modifier,
        enter = fadeIn() + expandVertically(),
        exit = fadeOut() + shrinkVertically(),
    ) {
        Card(Modifier.fillMaxWidth().animateContentSize()) {
            Column(Modifier.padding(16.dp)) {
                Text(stringResource(R.string.asset_title), style = MaterialTheme.typography.titleMedium)
                Spacer(Modifier.height(4.dp))
                if (state is AssetState.Failed) {
                    Text(stringResource(R.string.asset_failed), style = MaterialTheme.typography.bodyMedium)
                    Spacer(Modifier.height(8.dp))
                    Button(onClick = store::ensure) { Text(stringResource(R.string.update_retry)) }
                } else {
                    Text(stringResource(R.string.asset_body, sizeText(asset.size)), style = MaterialTheme.typography.bodyMedium)
                    Spacer(Modifier.height(12.dp))
                    DownloadProgress((state as? AssetState.Downloading)?.progress, asset.size)
                }
            }
        }
    }
}
