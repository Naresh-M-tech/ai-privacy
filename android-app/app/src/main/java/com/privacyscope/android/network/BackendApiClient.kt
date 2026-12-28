package com.privacyscope.android.network

import android.os.Build
import com.privacyscope.android.BuildConfig
import com.privacyscope.android.model.AppScanInfo
import com.privacyscope.android.model.BackendAppResult
import com.privacyscope.android.model.BackendReportItem
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONArray
import org.json.JSONObject
import java.util.concurrent.TimeUnit

class BackendApiClient {
    var baseUrl: String = BuildConfig.DEFAULT_API_URL
    var accessToken: String? = null
    var deviceId: String = "android-${Build.MODEL.replace(" ", "-").lowercase()}"

    private val jsonType = "application/json; charset=utf-8".toMediaType()
    private val client = OkHttpClient.Builder()
        .connectTimeout(30, TimeUnit.SECONDS)
        .readTimeout(60, TimeUnit.SECONDS)
        .writeTimeout(60, TimeUnit.SECONDS)
        .build()

    private fun cleanUrl(path: String): String =
        "${baseUrl.trimEnd('/')}$path"

    private fun Request.Builder.withAuth(): Request.Builder {
        accessToken?.let { addHeader("Authorization", "Bearer $it") }
        return this
    }

    suspend fun checkHealth(): Result<String> = withContext(Dispatchers.IO) {
        runCatching {
            val req = Request.Builder().url(cleanUrl("/health/ready")).get().build()
            client.newCall(req).execute().use { resp ->
                if (!resp.isSuccessful) error("HTTP ${resp.code}")
                resp.body?.string() ?: "{\"status\":\"ok\"}"
            }
        }
    }

    suspend fun login(email: String, password: String): Result<String> = withContext(Dispatchers.IO) {
        runCatching {
            val payload = JSONObject().put("email", email).put("password", password)
            val req = Request.Builder()
                .url(cleanUrl("/api/v1/auth/login"))
                .post(payload.toString().toRequestBody(jsonType))
                .build()
            client.newCall(req).execute().use { resp ->
                val body = resp.body?.string() ?: ""
                if (!resp.isSuccessful) error("Login failed (${resp.code}): $body")
                val token = JSONObject(body).getString("access_token")
                accessToken = token
                token
            }
        }
    }

    suspend fun registerDevice(): Result<String> = withContext(Dispatchers.IO) {
        runCatching {
            val payload = JSONObject()
                .put("device_id", deviceId)
                .put("device_name", "${Build.MANUFACTURER} ${Build.MODEL}")
                .put("os_version", "Android ${Build.VERSION.RELEASE}")
                .put("sdk_version", Build.VERSION.SDK_INT)
                .put("manufacturer", Build.MANUFACTURER)
                .put("model", Build.MODEL)
            val req = Request.Builder()
                .url(cleanUrl("/api/v1/devices/register"))
                .withAuth()
                .post(payload.toString().toRequestBody(jsonType))
                .build()
            client.newCall(req).execute().use { resp ->
                val body = resp.body?.string() ?: ""
                if (!resp.isSuccessful) error("Device register failed (${resp.code}): $body")
                deviceId
            }
        }
    }

    suspend fun uploadScan(apps: List<AppScanInfo>): Result<String> = withContext(Dispatchers.IO) {
        runCatching {
            registerDevice().getOrThrow()
            val appsArr = JSONArray()
            for (app in apps.take(40)) {
                val permsArr = JSONArray()
                for (p in app.permissions) {
                    permsArr.put(
                        JSONObject()
                            .put("permission_name", p.permissionName)
                            .put("is_granted", p.isGranted)
                            .put("is_sensitive", p.isSensitive)
                            .put("permission_group", p.group)
                    )
                }
                appsArr.put(
                    JSONObject()
                        .put("package_name", app.packageName)
                        .put("app_name", app.appName)
                        .put("version_name", app.versionName)
                        .put("version_code", app.versionCode)
                        .put("permissions", permsArr)
                )
            }
            val payload = JSONObject()
                .put("device_id", deviceId)
                .put("scan_type", "full")
                .put("apps", appsArr)
            val req = Request.Builder()
                .url(cleanUrl("/api/v1/scans"))
                .withAuth()
                .post(payload.toString().toRequestBody(jsonType))
                .build()
            client.newCall(req).execute().use { resp ->
                val body = resp.body?.string() ?: ""
                if (!resp.isSuccessful) error("Scan upload failed (${resp.code}): $body")
                JSONObject(body).getString("id")
            }
        }
    }

    suspend fun searchGlobalApps(query: String): Result<List<BackendAppResult>> =
        withContext(Dispatchers.IO) {
            runCatching {
                val encoded = java.net.URLEncoder.encode(query, "UTF-8")
                val req = Request.Builder()
                    .url(cleanUrl("/api/v1/apps/search?q=$encoded"))
                    .get()
                    .build()
                client.newCall(req).execute().use { resp ->
                    val body = resp.body?.string() ?: "[]"
                    if (!resp.isSuccessful) error("Search failed (${resp.code})")
                    val arr = JSONArray(body)
                    (0 until arr.length()).map { i ->
                        val o = arr.getJSONObject(i)
                        BackendAppResult(
                            id = o.getString("id"),
                            packageName = o.getString("package_name"),
                            appName = o.optString("app_name", o.getString("package_name")),
                            developer = o.optString("developer", "Unknown"),
                            category = o.optString("category", "General"),
                            riskScore = o.optDouble("risk_score", 0.0),
                            aiTrainingDisclosed = o.optBoolean("ai_training_disclosed", false)
                        )
                    }
                }
            }
        }

    suspend fun analyzePolicyText(text: String): Result<String> = withContext(Dispatchers.IO) {
        runCatching {
            val payload = JSONObject().put("policy_text", text)
            val req = Request.Builder()
                .url(cleanUrl("/api/v1/ai/policy-analysis"))
                .post(payload.toString().toRequestBody(jsonType))
                .build()
            client.newCall(req).execute().use { resp ->
                val body = resp.body?.string() ?: ""
                if (!resp.isSuccessful) error("AI analysis failed (${resp.code}): $body")
                val o = JSONObject(body)
                val cats = o.optJSONArray("data_categories")?.let { arr ->
                    (0 until arr.length()).joinToString(", ") { arr.getString(it) }
                } ?: "none"
                val ai = o.optJSONObject("ai_training")?.optString("explanation") ?: "unknown"
                "Summary:\n${o.optString("summary")}\n\nCategories: $cats\n\nAI Training:\n$ai"
            }
        }
    }

    suspend fun compareApps(appIds: List<String>): Result<String> = withContext(Dispatchers.IO) {
        runCatching {
            val idsArr = JSONArray(appIds)
            val payload = JSONObject().put("app_ids", idsArr)
            val req = Request.Builder()
                .url(cleanUrl("/api/v1/ai/compare-apps"))
                .post(payload.toString().toRequestBody(jsonType))
                .build()
            client.newCall(req).execute().use { resp ->
                val body = resp.body?.string() ?: ""
                if (!resp.isSuccessful) error("Comparison failed (${resp.code}): $body")
                JSONObject(body).optString("summary", "Comparison completed.")
            }
        }
    }

    suspend fun listReports(): Result<List<BackendReportItem>> = withContext(Dispatchers.IO) {
        runCatching {
            val req = Request.Builder()
                .url(cleanUrl("/api/v1/reports"))
                .withAuth()
                .get()
                .build()
            client.newCall(req).execute().use { resp ->
                val body = resp.body?.string() ?: "[]"
                if (!resp.isSuccessful) error("Reports failed (${resp.code}): Sign in required.")
                val arr = JSONArray(body)
                (0 until arr.length()).map { i ->
                    val o = arr.getJSONObject(i)
                    BackendReportItem(
                        id = o.getString("id"),
                        title = o.optString("title", "Report"),
                        reportType = o.optString("report_type", "privacy"),
                        generatedAt = o.optString("generated_at", "")
                    )
                }
            }
        }
    }
}
