// Rebuild trigger: package the current consumer web bundle into the APK.
package com.justpay.ai

// OS-OCR-FISCAL-01: keep Android's native document picker available for full-resolution receipt photos.

import android.annotation.SuppressLint
import android.app.Activity
import android.app.AlertDialog
import android.graphics.Color
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Matrix
import android.graphics.ImageDecoder
import android.os.Build
import androidx.exifinterface.media.ExifInterface
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.webkit.JavascriptInterface
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebView
import android.webkit.CookieManager
import android.webkit.WebViewClient
import androidx.webkit.WebViewAssetLoader
import android.webkit.PermissionRequest
import android.webkit.GeolocationPermissions
import android.webkit.ValueCallback
import android.content.pm.PackageManager
import android.content.Intent
import android.content.ActivityNotFoundException
import java.io.FileOutputStream
import java.io.PrintWriter
import java.io.StringWriter
import android.net.Uri
import android.util.Base64
import android.provider.MediaStore
import androidx.core.content.FileProvider
import java.io.File
import android.provider.Settings
import android.Manifest
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import android.view.ViewGroup
import android.view.Gravity
import android.view.Window
import android.view.WindowManager
import org.json.JSONObject
import java.net.URI

class MainActivity : Activity() {
    private lateinit var appWebView: WebView
    private var consultationDialog: AlertDialog? = null
    private var consultationWebView: WebView? = null
    private var pendingQrUrl: String? = null
    private var pendingWebPermission: PermissionRequest? = null
    private var pendingGeoCallback: GeolocationPermissions.Callback? = null
    private var pendingGeoOrigin: String? = null
    private var pendingFileChooser: ValueCallback<Array<Uri>>? = null
    private var pendingCaptureUri: Uri? = null
    private var pendingCaptureFile: File? = null
    private var normalizedReceiptFile: File? = null
    private val receiptCapturePrefs by lazy { getSharedPreferences("justpay_receipt_capture", MODE_PRIVATE) }
    private val mediaPermissionRequest = 4101
    private val geoPermissionRequest = 4102
    private val fileChooserRequest = 4103
    private val cameraPermissionRequest = 4104

    private val appOrigin = "https://appassets.androidplatform.net"
    private lateinit var assetLoader: WebViewAssetLoader
    private val autoExtractHandler = Handler(Looper.getMainLooper())
    private var autoExtractAttempts = 0
    private val autoExtractRunnable = object : Runnable {
        override fun run() {
            val web = consultationWebView ?: return
            if (autoExtractAttempts >= 120) return
            autoExtractAttempts += 1
            val script = """
                (function() {
                  const tabs = Array.from(document.querySelectorAll('a,button,[role=tab]'));
                  const itemsTab = tabs.find(el => /produtos|itens/i.test(el.innerText || ''));
                  if (itemsTab && !itemsTab.dataset.justpayOpened) {
                    itemsTab.dataset.justpayOpened = '1';
                    itemsTab.click();
                  }
                  const docs = [document];
                  document.querySelectorAll('iframe').forEach(frame => {
                    try { if (frame.contentDocument) docs.push(frame.contentDocument); } catch (_) {}
                  });
                  const rows = docs.flatMap(doc => Array.from(doc.querySelectorAll('table tr, #tabResult tr, [id*=produto] tr, [id*=item] tr')));
                  return rows.some(row => {
                    const text = (row.innerText || '').trim();
                    const money = (text.match(/\d+[.,]\d{2}/g) || []).length;
                    const description = text.replace(/R\\$\\s*\\d+(?:\\.\\d{3})*,\\d{2}/g, '').trim();
                    return description.length >= 4 && money >= 1;
                  });
                })();
            """.trimIndent()
            web.evaluateJavascript(script) { result ->
                if (result == "true") extractRenderedReceipt()
                else autoExtractHandler.postDelayed(this, 1500L)
            }
        }
    }

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        installCrashDiagnostics()
        val savedCapturePath = savedInstanceState?.getString("pending_capture_file") ?: receiptCapturePrefs.getString("pending_capture_file", null)
        if (!savedCapturePath.isNullOrBlank()) {
            val savedFile = File(savedCapturePath)
            if (savedFile.exists()) {
                pendingCaptureFile = savedFile
                pendingCaptureUri = runCatching { FileProvider.getUriForFile(this, packageName + ".fileprovider", savedFile) }.getOrNull()
            } else {
                receiptCapturePrefs.edit().remove("pending_capture_file").apply()
            }
        }
        window.statusBarColor = Color.rgb(17, 24, 39)
        window.navigationBarColor = Color.BLACK
        assetLoader = WebViewAssetLoader.Builder()
            .addPathHandler("/assets/", WebViewAssetLoader.AssetsPathHandler(this))
            .build()

        appWebView = WebView(this).apply {
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            settings.databaseEnabled = true
            settings.setGeolocationEnabled(true)
            settings.allowFileAccess = false
            settings.allowContentAccess = false
            settings.javaScriptCanOpenWindowsAutomatically = false
            webViewClient = object : WebViewClient() {
                override fun shouldInterceptRequest(view: WebView, request: WebResourceRequest) =
                    assetLoader.shouldInterceptRequest(request.url)

                override fun onRenderProcessGone(view: WebView, detail: android.webkit.RenderProcessGoneDetail): Boolean {
                    runOnUiThread {
                        if (!isFinishing && !isDestroyed) {
                            runCatching { pendingFileChooser?.onReceiveValue(null) }
                            pendingFileChooser = null
                            Toast.makeText(this@MainActivity, "A tela de leitura foi reiniciada com segurança. Tente novamente.", Toast.LENGTH_LONG).show()
                            recreate()
                        }
                    }
                    return true
                }

                override fun onPageFinished(view: WebView, url: String) {
                    super.onPageFinished(view, url)
                    if (view === appWebView && receiptCapturePrefs.getString("pending_photo_path", null) != null) {
                        view.postDelayed({ dispatchPendingReceiptPhoto() }, 350L)
                    }
                }

                override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                    val uri = request.url
                    return uri.scheme != "https" || uri.host != URI(appOrigin).host ||
                        uri.path?.startsWith("/assets/www/") != true
                }
            }
            webChromeClient = object : WebChromeClient() {
                override fun onShowFileChooser(
                    webView: WebView,
                    filePathCallback: ValueCallback<Array<Uri>>,
                    fileChooserParams: FileChooserParams
                ): Boolean {
                    runCatching { pendingFileChooser?.onReceiveValue(null) }
                    pendingFileChooser = filePathCallback
                    return openReceiptPicker(fileChooserParams.isCaptureEnabled)
                }

                override fun onPermissionRequest(request: PermissionRequest) {
                    runOnUiThread {
                        val requested = request.resources
                        val androidPermissions = mutableListOf<String>()
                        if (requested.contains(PermissionRequest.RESOURCE_VIDEO_CAPTURE)) androidPermissions.add(Manifest.permission.CAMERA)
                        if (requested.contains(PermissionRequest.RESOURCE_AUDIO_CAPTURE)) androidPermissions.add(Manifest.permission.RECORD_AUDIO)
                        if (androidPermissions.isEmpty()) {
                            request.deny()
                            return@runOnUiThread
                        }
                        val missing = androidPermissions.distinct().filter {
                            checkSelfPermission(it) != PackageManager.PERMISSION_GRANTED
                        }
                        if (missing.isEmpty()) request.grant(requested)
                        else {
                            pendingWebPermission?.deny()
                            pendingWebPermission = request
                            requestPermissions(missing.toTypedArray(), mediaPermissionRequest)
                        }
                    }
                }

                override fun onGeolocationPermissionsShowPrompt(origin: String, callback: GeolocationPermissions.Callback) {
                    runOnUiThread {
                        if (origin != appOrigin) {
                            callback.invoke(origin, false, false)
                            return@runOnUiThread
                        }
                        val permissions = arrayOf(Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION)
                        if (permissions.any { checkSelfPermission(it) == PackageManager.PERMISSION_GRANTED }) {
                            callback.invoke(origin, true, false)
                        } else {
                            pendingGeoCallback = callback
                            pendingGeoOrigin = origin
                            AlertDialog.Builder(this@MainActivity)
                                .setTitle("Permitir localização no JustPay?")
                                .setMessage("A localização será acessada somente quando você usar uma função que precise dela. O JustPay não rastreia sua localização em segundo plano.")
                                .setNegativeButton("Agora não") { _, _ ->
                                    pendingGeoCallback?.invoke(origin, false, false)
                                    pendingGeoCallback = null
                                    pendingGeoOrigin = null
                                }
                                .setPositiveButton("Continuar") { _, _ ->
                                    requestPermissions(permissions, geoPermissionRequest)
                                }
                                .setOnCancelListener {
                                    pendingGeoCallback?.invoke(origin, false, false)
                                    pendingGeoCallback = null
                                    pendingGeoOrigin = null
                                }
                                .show()
                        }
                    }
                }
            }
            addJavascriptInterface(JustPayBridge(), "JustPayNative")
            val restored = savedInstanceState?.getBundle("webview_state")?.let { restoreState(it) }
            if (restored == null) loadUrl("$appOrigin/assets/www/index.html")
        }
        CookieManager.getInstance().setAcceptCookie(true)
        CookieManager.getInstance().setAcceptThirdPartyCookies(appWebView, true)
        setContentView(appWebView)
    }


    private fun openReceiptPicker(preferCamera: Boolean): Boolean {
        if (preferCamera && Build.VERSION.SDK_INT >= 23 &&
            checkSelfPermission(Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(Manifest.permission.CAMERA), cameraPermissionRequest)
            return true
        }
        return try {
            if (preferCamera) {
                val captureDirectory = File(filesDir, "receipt-captures").apply { mkdirs() }
                val photo = File(captureDirectory, "justpay-cupom-" + System.currentTimeMillis() + ".jpg")
                val captureUri = FileProvider.getUriForFile(this, packageName + ".fileprovider", photo)
                val cameraIntent = Intent(MediaStore.ACTION_IMAGE_CAPTURE).apply {
                    putExtra(MediaStore.EXTRA_OUTPUT, captureUri)
                    addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_WRITE_URI_PERMISSION)
                    clipData = android.content.ClipData.newRawUri("JustPay receipt", captureUri)
                }
                val handlers = packageManager.queryIntentActivities(cameraIntent, PackageManager.MATCH_DEFAULT_ONLY)
                handlers.forEach { info ->
                    val targetPackage = info.activityInfo?.packageName ?: return@forEach
                    grantUriPermission(targetPackage, captureUri, Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_WRITE_URI_PERMISSION)
                }
                pendingCaptureFile = photo
                pendingCaptureUri = captureUri
                receiptCapturePrefs.edit().putString("pending_capture_file", photo.absolutePath).apply()
                try {
                    startActivityForResult(cameraIntent, fileChooserRequest)
                    return true
                } catch (error: ActivityNotFoundException) {
                    photo.delete()
                    pendingCaptureFile = null
                    pendingCaptureUri = null
                    receiptCapturePrefs.edit().remove("pending_capture_file").apply()
                    Toast.makeText(this, "Câmera nativa indisponível. Abrindo a galeria.", Toast.LENGTH_LONG).show()
                }
            }
            val galleryIntent = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
                addCategory(Intent.CATEGORY_OPENABLE)
                type = "image/*"
                putExtra(Intent.EXTRA_ALLOW_MULTIPLE, false)
            }
            startActivityForResult(Intent.createChooser(galleryIntent, "Selecionar imagem do cupom"), fileChooserRequest)
            true
        } catch (error: ActivityNotFoundException) {
            finishFileChooserWithError("Este aparelho não encontrou câmera nem galeria compatível.")
            false
        } catch (error: SecurityException) {
            finishFileChooserWithError("O Android bloqueou a abertura da câmera ou galeria. Verifique as permissões do aplicativo.")
            false
        } catch (error: Exception) {
            finishFileChooserWithError("Não foi possível abrir a câmera ou galeria. Tente selecionar a imagem novamente.")
            false
        }
    }

    private fun finishFileChooserWithError(message: String) {
        pendingCaptureFile?.delete()
        pendingCaptureFile = null
        pendingCaptureUri = null
        receiptCapturePrefs.edit().remove("pending_capture_file").apply()
        runCatching { pendingFileChooser?.onReceiveValue(null) }
        pendingFileChooser = null
        Toast.makeText(this, message, Toast.LENGTH_LONG).show()
    }

    private fun installCrashDiagnostics() {
        val prefs = getSharedPreferences("justpay_native_diagnostics", MODE_PRIVATE)
        if (prefs.getBoolean("previous_crash", false)) {
            Toast.makeText(this, "O JustPay foi recuperado de uma falha anterior. O diagnóstico foi preservado.", Toast.LENGTH_LONG).show()
            prefs.edit().putBoolean("previous_crash", false).apply()
        }
        val previous = Thread.getDefaultUncaughtExceptionHandler()
        Thread.setDefaultUncaughtExceptionHandler { thread, error ->
            runCatching {
                prefs.edit().putBoolean("previous_crash", true).apply()
                val writer = StringWriter()
                error.printStackTrace(PrintWriter(writer))
                File(filesDir, "justpay-last-crash.txt").writeText("thread=" + thread.name + "\n" + writer.toString().take(16000))
            }
            previous?.uncaughtException(thread, error)
        }
    }

    private fun normalizeReceiptImage(sourceUri: Uri): Uri {
        val decoded = if (Build.VERSION.SDK_INT >= 28) {
            val source = ImageDecoder.createSource(contentResolver, sourceUri)
            ImageDecoder.decodeBitmap(source) { decoder, info, _ ->
                val originalWidth = info.size.width
                val originalHeight = info.size.height
                val scale = minOf(1.0, 3072.0 / maxOf(originalWidth, originalHeight))
                decoder.setTargetSize(maxOf(1, (originalWidth * scale).toInt()), maxOf(1, (originalHeight * scale).toInt()))
                decoder.allocator = ImageDecoder.ALLOCATOR_SOFTWARE
                decoder.isMutableRequired = false
            }
        } else {
            val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }
            contentResolver.openInputStream(sourceUri)?.use { BitmapFactory.decodeStream(it, null, bounds) }
            if (bounds.outWidth <= 0 || bounds.outHeight <= 0) throw IllegalArgumentException("O Android não reconheceu o formato desta imagem.")
            var sample = 1
            while (maxOf(bounds.outWidth, bounds.outHeight) / sample > 3072) sample *= 2
            val options = BitmapFactory.Options().apply { inSampleSize = sample; inPreferredConfig = Bitmap.Config.ARGB_8888 }
            val raw = contentResolver.openInputStream(sourceUri)?.use { BitmapFactory.decodeStream(it, null, options) }
                ?: throw IllegalArgumentException("Não foi possível abrir a imagem selecionada.")
            val orientation = runCatching {
                contentResolver.openInputStream(sourceUri)?.use { ExifInterface(it).getAttributeInt(ExifInterface.TAG_ORIENTATION, ExifInterface.ORIENTATION_NORMAL) }
            }.getOrNull() ?: ExifInterface.ORIENTATION_NORMAL
            val degrees = when (orientation) {
                ExifInterface.ORIENTATION_ROTATE_90 -> 90f
                ExifInterface.ORIENTATION_ROTATE_180 -> 180f
                ExifInterface.ORIENTATION_ROTATE_270 -> 270f
                else -> 0f
            }
            if (degrees == 0f) raw else Bitmap.createBitmap(raw, 0, 0, raw.width, raw.height, Matrix().apply { postRotate(degrees) }, true).also { if (it !== raw) raw.recycle() }
        }
        val bitmap = if (decoded.config == Bitmap.Config.HARDWARE) (decoded.copy(Bitmap.Config.ARGB_8888, false) ?: throw IllegalStateException("Não foi possível converter a imagem para memória compatível.")) else decoded
        val captureDirectory = File(filesDir, "receipt-captures").apply { mkdirs() }
        val output = File(captureDirectory, "justpay-normalized-" + System.currentTimeMillis() + ".jpg")
        normalizedReceiptFile = output
        var current = bitmap
        var quality = 88
        try {
            var attempts = 0
            while (attempts < 10) {
                attempts += 1
                FileOutputStream(output, false).use { stream ->
                    if (!current.compress(Bitmap.CompressFormat.JPEG, quality, stream)) {
                        throw IllegalStateException("Não foi possível preparar a foto do cupom.")
                    }
                    stream.flush()
                }
                if (output.length() > 0L && output.length() <= 3_700_000L) break
                if (quality > 70) quality -= 6
                else {
                    val smaller = Bitmap.createScaledBitmap(current, maxOf(1, (current.width * 0.75).toInt()), maxOf(1, (current.height * 0.75).toInt()), true)
                    if (current !== bitmap) current.recycle()
                    current = smaller
                    quality = 82
                }
            }
            if (output.length() <= 0L || output.length() > 3_700_000L) {
                output.delete()
                throw IllegalArgumentException("A imagem ficou grande demais. Capture o cupom em partes.")
            }
            val normalizedUri = FileProvider.getUriForFile(this, packageName + ".fileprovider", output)
            grantUriPermission(packageName, normalizedUri, Intent.FLAG_GRANT_READ_URI_PERMISSION)
            return normalizedUri
        } finally {
            if (current !== bitmap && !current.isRecycled) current.recycle()
            if (bitmap !== decoded && !bitmap.isRecycled) bitmap.recycle()
            if (!decoded.isRecycled) decoded.recycle()
        }
    }

    @Deprecated("Deprecated in Android API; WebView file chooser callback still uses activity result")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode == fileChooserRequest) {
            val callback = pendingFileChooser
            val captureFile = pendingCaptureFile
            val captured = pendingCaptureUri ?: captureFile?.let { runCatching { FileProvider.getUriForFile(this, packageName + ".fileprovider", it) }.getOrNull() }
            val capturedReady = captureFile?.let { it.exists() && it.length() > 0L } == true
            val originalUri = when {
                capturedReady -> captured
                resultCode == RESULT_OK -> data?.data ?: data?.clipData?.getItemAt(0)?.uri
                else -> null
            }
            pendingFileChooser = null
            pendingCaptureUri = null
            pendingCaptureFile = null
            if (callback == null) {
                if (capturedReady && captureFile != null) {
                    Thread {
                        val normalizedUri = runCatching { normalizeReceiptImage(captured!!) }.getOrNull()
                        runOnUiThread {
                            val normalized = normalizedReceiptFile
                            if (normalizedUri != null && normalized?.exists() == true) {
                                receiptCapturePrefs.edit().putString("pending_photo_path", normalized.absolutePath).remove("pending_capture_file").apply()
                                dispatchPendingReceiptPhoto()
                            } else {
                                Toast.makeText(this, "A foto foi preservada, mas não pôde ser preparada. Tente novamente pela galeria.", Toast.LENGTH_LONG).show()
                            }
                            captureFile.delete()
                            pendingCaptureFile = null
                            pendingCaptureUri = null
                        }
                    }.start()
                } else {
                    captureFile?.delete()
                    receiptCapturePrefs.edit().remove("pending_capture_file").apply()
                }
                return
            }
            if (originalUri == null) {
                captureFile?.delete()
                receiptCapturePrefs.edit().remove("pending_capture_file").apply()
                runCatching { callback.onReceiveValue(null) }
            } else {
                Thread {
                    val normalizedUri = try {
                        normalizeReceiptImage(originalUri)
                    } catch (error: OutOfMemoryError) {
                        runCatching { captureFile?.delete() }
                        null
                    } catch (error: Exception) {
                        runCatching { captureFile?.delete() }
                        runOnUiThread {
                            if (!isFinishing && !isDestroyed) Toast.makeText(this, error.message ?: "Não foi possível preparar a imagem.", Toast.LENGTH_LONG).show()
                        }
                        null
                    }
                    runOnUiThread {
                        if (!isFinishing && !isDestroyed) {
                            runCatching { callback.onReceiveValue(normalizedUri?.let { arrayOf(it) }) }
                        } else runCatching { callback.onReceiveValue(null) }
                        captureFile?.delete()
                        receiptCapturePrefs.edit().remove("pending_capture_file").apply()
                        pendingCaptureFile = null
                        pendingCaptureUri = null
                    }
                }.start()
            }
        }
    }

    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<out String>, grantResults: IntArray) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        when (requestCode) {
            cameraPermissionRequest -> {
                val granted = grantResults.isNotEmpty() && grantResults[0] == PackageManager.PERMISSION_GRANTED
                if (granted) {
                    openReceiptPicker(true)
                } else {
                    Toast.makeText(this, "Permissão de câmera não concedida. Você ainda pode selecionar o cupom pela galeria.", Toast.LENGTH_LONG).show()
                    openReceiptPicker(false)
                }
            }
            mediaPermissionRequest -> {
                val request = pendingWebPermission ?: return
                val granted = permissions.isNotEmpty() && grantResults.isNotEmpty() &&
                    permissions.indices.all { grantResults[it] == PackageManager.PERMISSION_GRANTED }
                if (granted) request.grant(request.resources) else request.deny()
                pendingWebPermission = null
            }
            geoPermissionRequest -> {
                val callback = pendingGeoCallback ?: return
                val granted = grantResults.any { it == PackageManager.PERMISSION_GRANTED }
                callback.invoke(pendingGeoOrigin, granted, false)
                pendingGeoCallback = null
                pendingGeoOrigin = null
            }
        }
    }

    inner class JustPayBridge {
        @JavascriptInterface
        fun hasPendingReceiptPhoto(): Boolean = receiptCapturePrefs.getString("pending_photo_path", null)?.let { File(it).exists() } == true

        @JavascriptInterface
        fun readPendingReceiptPhoto(): String {
            val path = receiptCapturePrefs.getString("pending_photo_path", null) ?: return ""
            val file = File(path)
            if (!file.exists() || file.length() <= 0L || file.length() > 3_700_000L) return ""
            return runCatching { "data:image/jpeg;base64," + Base64.encodeToString(file.readBytes(), Base64.NO_WRAP) }.getOrDefault("")
        }

        @JavascriptInterface
        fun acknowledgePendingReceiptPhoto() {
            val path = receiptCapturePrefs.getString("pending_photo_path", null)
            if (!path.isNullOrBlank()) runCatching { File(path).delete() }
            receiptCapturePrefs.edit().remove("pending_photo_path").apply()
        }

        @JavascriptInterface
        fun openAppSettings() {
            runOnUiThread {
                val intent = Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS).apply {
                    data = Uri.fromParts("package", packageName, null)
                }
                startActivity(intent)
            }
        }

        @JavascriptInterface
        fun openNfce(url: String, qrPayload: String) {
            runOnUiThread {
                if (!isAllowedNfceUrl(url) || qrPayload.length !in 10..4096) {
                    Toast.makeText(this@MainActivity, "Endereço de consulta fiscal inválido.", Toast.LENGTH_LONG).show()
                    return@runOnUiThread
                }
                pendingQrUrl = qrPayload
                showNfceConsultation(url)
            }
        }
    }

    private fun dispatchPendingReceiptPhoto() {
        val path = receiptCapturePrefs.getString("pending_photo_path", null) ?: return
        if (!File(path).exists() || !::appWebView.isInitialized) return
        appWebView.evaluateJavascript("window.dispatchEvent(new Event('justpay:native-receipt-ready'));", null)
    }

    override fun onSaveInstanceState(outState: Bundle) {
        super.onSaveInstanceState(outState)
        outState.putBundle("webview_state", Bundle().also { appWebView.saveState(it) })
        pendingCaptureFile?.let { outState.putString("pending_capture_file", it.absolutePath) }
    }

    private fun isAllowedNfceUrl(value: String): Boolean = try {
        val uri = URI(value)
        val labels = (uri.host ?: "").lowercase().split(".")
        uri.scheme == "https" && labels.size >= 3 &&
            labels.dropLast(2).any { it in setOf("fazenda", "sefaz", "nfce", "nfe") } &&
            labels.takeLast(2) == listOf("gov", "br") &&
            uri.rawUserInfo == null && (uri.port == -1 || uri.port == 443)
    } catch (_: Exception) { false }

    @SuppressLint("SetJavaScriptEnabled")
    private fun showNfceConsultation(url: String) {
        val web = WebView(this).apply {
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            settings.allowFileAccess = false
            settings.allowContentAccess = false
            settings.javaScriptCanOpenWindowsAutomatically = false
            webChromeClient = WebChromeClient()
            webViewClient = object : WebViewClient() {
                override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                    return !isAllowedNfceUrl(request.url.toString())
                }
                override fun onPageFinished(view: WebView, finishedUrl: String) {
                    super.onPageFinished(view, finishedUrl)
                    if (isAllowedNfceUrl(finishedUrl)) {
                        autoExtractAttempts = 0
                        autoExtractHandler.removeCallbacks(autoExtractRunnable)
                        autoExtractHandler.postDelayed(autoExtractRunnable, 1800L)
                    }
                }
            }
            loadUrl(url)
        }
        consultationWebView = web

        val title = TextView(this).apply {
            text = "Consulta fiscal oficial · aguardando itens"
            textSize = 18f
            setTextColor(Color.WHITE)
            setPadding(20, 18, 20, 18)
            setBackgroundColor(Color.rgb(17, 24, 39))
        }
        val extract = Button(this).apply {
            text = "IMPORTAR ITENS EXIBIDOS NA SEFAZ"
            setOnClickListener { extractRenderedReceipt() }
        }
        val layout = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            addView(title, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT))
            addView(web, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f))
            addView(extract, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT))
        }
        consultationDialog = AlertDialog.Builder(this)
            .setView(layout)
            .setOnCancelListener { closeConsultation(false) }
            .create()
        consultationDialog?.window?.setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE)
        consultationDialog?.show()
        consultationDialog?.window?.setLayout(
            WindowManager.LayoutParams.MATCH_PARENT,
            WindowManager.LayoutParams.MATCH_PARENT
        )
    }

    private fun extractRenderedReceipt() {
        val web = consultationWebView ?: return
        web.evaluateJavascript(
            """(function(){
                const body = document.body;
                if (!body) return null;
                const frames = Array.from(document.querySelectorAll('iframe')).map(frame => {
                    try {
                        const doc = frame.contentDocument;
                        return doc && doc.body ? {text: doc.body.innerText || "", html: doc.body.innerHTML || ""} : null;
                    } catch (_) { return null; }
                }).filter(Boolean);
                return JSON.stringify({
                    url: location.href,
                    title: document.title || "",
                    text: [body.innerText || "", ...frames.map(x => x.text)].join("\\n"),
                    html: [body.innerHTML || "", ...frames.map(x => x.html)].join("\\n")
                });
            })();"""
        ) { encoded ->
            try {
                if (encoded == null || encoded == "null") {
                    Toast.makeText(this, "A SEFAZ ainda não apresentou o conteúdo da consulta.", Toast.LENGTH_LONG).show()
                    return@evaluateJavascript
                }
                val decoded = org.json.JSONTokener(encoded).nextValue() as? String
                if (decoded.isNullOrBlank()) return@evaluateJavascript
                val data = JSONObject(decoded)
                val sourceUrl = data.optString("url")
                if (!isAllowedNfceUrl(sourceUrl)) {
                    Toast.makeText(this, "A página não corresponde ao portal oficial permitido.", Toast.LENGTH_LONG).show()
                    return@evaluateJavascript
                }
                val body = JSONObject().apply {
                    put("url", sourceUrl)
                    put("title", data.optString("title"))
                    put("text", data.optString("text").take(500000))
                    put("html", data.optString("html").take(1500000))
                }
                val payload = JSONObject.quote(body.toString())
                appWebView.evaluateJavascript(
                    "window.dispatchEvent(new CustomEvent('justpay:nfce-rendered',{detail:JSON.parse($payload)}));",
                    null
                )
                closeConsultation(true)
            } catch (_: Exception) {
                Toast.makeText(this, "Não foi possível ler o conteúdo exibido. Tente novamente.", Toast.LENGTH_LONG).show()
            }
        }
    }

    private fun closeConsultation(imported: Boolean) {
        autoExtractHandler.removeCallbacks(autoExtractRunnable)
        consultationWebView?.stopLoading()
        consultationWebView?.destroy()
        consultationWebView = null
        consultationDialog?.dismiss()
        consultationDialog = null
        if (!imported) pendingQrUrl = null
    }

    override fun onPause() {
        runCatching { appWebView.onPause() }
        super.onPause()
    }

    override fun onResume() {
        super.onResume()
        runCatching { if (::appWebView.isInitialized) appWebView.onResume() }
    }

    override fun onTrimMemory(level: Int) {
        super.onTrimMemory(level)
        if (level >= android.content.ComponentCallbacks2.TRIM_MEMORY_RUNNING_LOW && ::appWebView.isInitialized) {
            runOnUiThread {
                runCatching {
                    appWebView.evaluateJavascript("window.dispatchEvent(new Event('justpay:memory-pressure'))", null)
                }
            }
        }
    }

    override fun onBackPressed() {
        if (consultationDialog?.isShowing == true) {
            closeConsultation(false)
        } else if (appWebView.canGoBack()) {
            appWebView.goBack()
        } else {
            super.onBackPressed()
        }
    }

    override fun onDestroy() {
        pendingWebPermission?.deny()
        pendingWebPermission = null
        runCatching { pendingFileChooser?.onReceiveValue(null) }
        pendingFileChooser = null
        // Do not delete an in-flight camera file here: Android may recreate this Activity while the camera is open.
        pendingGeoCallback?.invoke(pendingGeoOrigin, false, false)
        pendingGeoCallback = null
        closeConsultation(false)
        runCatching { appWebView.stopLoading() }
        runCatching { appWebView.destroy() }
        super.onDestroy()
    }
}
