package com.privacyscope.android.scanner

import android.app.AppOpsManager
import android.app.usage.UsageStatsManager
import android.content.Context
import android.content.pm.ApplicationInfo
import android.content.pm.PackageInfo
import android.content.pm.PackageManager
import android.os.Build
import android.os.Process
import com.privacyscope.android.model.AppScanInfo
import com.privacyscope.android.model.PermissionEntry
import kotlin.math.min

object RiskClassifier {
    private val sensitiveMap: Map<String, Triple<String, Double, Boolean>> = mapOf(
        "android.permission.ACCESS_FINE_LOCATION" to Triple("location", 4.5, false),
        "android.permission.ACCESS_COARSE_LOCATION" to Triple("location", 2.5, false),
        "android.permission.ACCESS_BACKGROUND_LOCATION" to Triple("location_background", 6.0, true),
        "android.permission.CAMERA" to Triple("camera", 3.5, false),
        "android.permission.RECORD_AUDIO" to Triple("microphone", 4.5, false),
        "android.permission.READ_CONTACTS" to Triple("contacts", 4.0, false),
        "android.permission.WRITE_CONTACTS" to Triple("contacts", 4.0, false),
        "android.permission.READ_CALL_LOG" to Triple("call_log", 5.5, false),
        "android.permission.READ_SMS" to Triple("sms", 5.5, true),
        "android.permission.RECEIVE_SMS" to Triple("sms", 5.0, true),
        "android.permission.READ_PHONE_STATE" to Triple("phone_state", 3.0, false),
        "android.permission.BODY_SENSORS" to Triple("health", 4.0, false),
        "android.permission.ACTIVITY_RECOGNITION" to Triple("activity", 2.5, false),
        "android.permission.READ_MEDIA_IMAGES" to Triple("media", 2.5, false),
        "android.permission.READ_MEDIA_VIDEO" to Triple("media", 2.5, false),
        "android.permission.READ_MEDIA_AUDIO" to Triple("media", 2.5, false),
        "android.permission.SYSTEM_ALERT_WINDOW" to Triple("special_overlay", 5.0, true),
        "android.permission.PACKAGE_USAGE_STATS" to Triple("special_usage", 4.5, true),
        "android.permission.BIND_ACCESSIBILITY_SERVICE" to Triple("special_accessibility", 6.5, true),
        "android.permission.POST_NOTIFICATIONS" to Triple("notifications", 1.0, false),
        "android.permission.BLUETOOTH_SCAN" to Triple("bluetooth", 2.0, false),
        "android.permission.BLUETOOTH_CONNECT" to Triple("bluetooth", 2.0, false),
        "com.google.android.gms.permission.AD_ID" to Triple("advertising_id", 2.5, false),
    )

    fun classify(permissionName: String, isGranted: Boolean): PermissionEntry {
        val meta = sensitiveMap[permissionName]
        return if (meta != null) {
            PermissionEntry(
                permissionName = permissionName,
                group = meta.first,
                isSensitive = true,
                isGranted = isGranted,
                isBackgroundCapable = meta.third,
                weight = meta.second
            )
        } else {
            PermissionEntry(
                permissionName = permissionName,
                group = "standard",
                isSensitive = false,
                isGranted = isGranted,
                isBackgroundCapable = false,
                weight = 0.0
            )
        }
    }

    /**
     * Preliminary exposure score from permission capabilities alone (0-100).
     * Note: Permissions indicate technical capability, NOT proven data collection.
     */
    fun calculatePreliminaryExposure(permissions: List<PermissionEntry>): Double {
        var score = 0.0
        for (p in permissions) {
            if (p.isSensitive) {
                score += if (p.isGranted) p.weight else p.weight * 0.45
            }
        }
        return ((min(100.0, score * 3.0)) * 10.0).toInt() / 10.0
    }

    fun categoryFor(score: Double): String = when {
        score >= 75.0 -> "critical"
        score >= 50.0 -> "high"
        score >= 25.0 -> "medium"
        else -> "low"
    }
}

class DevicePrivacyScanner(private val context: Context) {

    @Suppress("DEPRECATION")
    fun scanInstalledApps(includeSystemApps: Boolean = false): List<AppScanInfo> {
        val pm = context.packageManager
        val packages: List<PackageInfo> = try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                pm.getInstalledPackages(
                    PackageManager.PackageInfoFlags.of(PackageManager.GET_PERMISSIONS.toLong())
                )
            } else {
                pm.getInstalledPackages(PackageManager.GET_PERMISSIONS)
            }
        } catch (_: Exception) {
            emptyList()
        }

        val results = mutableListOf<AppScanInfo>()
        for (pkg in packages) {
            val appInfo = pkg.applicationInfo ?: continue
            val isSystem = (appInfo.flags and ApplicationInfo.FLAG_SYSTEM) != 0
            if (isSystem && !includeSystemApps) continue

            val label = try {
                pm.getApplicationLabel(appInfo).toString()
            } catch (_: Exception) {
                pkg.packageName
            }

            val reqPerms = pkg.requestedPermissions ?: emptyArray()
            val reqFlags = pkg.requestedPermissionsFlags ?: IntArray(0)
            val entries = reqPerms.mapIndexed { idx, permName ->
                val granted = idx < reqFlags.size &&
                    (reqFlags[idx] and PackageInfo.REQUESTED_PERMISSION_GRANTED) != 0
                RiskClassifier.classify(permName, granted)
            }

            val score = RiskClassifier.calculatePreliminaryExposure(entries)
            val vCode = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
                pkg.longVersionCode
            } else {
                pkg.versionCode.toLong()
            }

            results.add(
                AppScanInfo(
                    packageName = pkg.packageName,
                    appName = label,
                    versionName = pkg.versionName ?: "unknown",
                    versionCode = vCode,
                    isSystemApp = isSystem,
                    permissions = entries,
                    sensitiveCount = entries.count { it.isSensitive },
                    grantedSensitiveCount = entries.count { it.isSensitive && it.isGranted },
                    backgroundCapableCount = entries.count { it.isBackgroundCapable },
                    preliminaryExposureScore = score,
                    riskCategory = RiskClassifier.categoryFor(score)
                )
            )
        }
        return results.sortedByDescending { it.preliminaryExposureScore }
    }

    fun hasUsageStatsPermission(): Boolean {
        val appOps = context.getSystemService(Context.APP_OPS_SERVICE) as? AppOpsManager ?: return false
        val mode = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            appOps.unsafeCheckOpNoThrow(
                AppOpsManager.OPSTR_GET_USAGE_STATS,
                Process.myUid(),
                context.packageName
            )
        } else {
            @Suppress("DEPRECATION")
            appOps.checkOpNoThrow(
                AppOpsManager.OPSTR_GET_USAGE_STATS,
                Process.myUid(),
                context.packageName
            )
        }
        return mode == AppOpsManager.MODE_ALLOWED
    }

    fun getRecentUsageTimeline(): List<Pair<String, Long>> {
        if (!hasUsageStatsPermission()) return emptyList()
        val usm = context.getSystemService(Context.USAGE_STATS_SERVICE) as? UsageStatsManager ?: return emptyList()
        val end = System.currentTimeMillis()
        val start = end - 24L * 60L * 60L * 1000L
        return try {
            usm.queryUsageStats(UsageStatsManager.INTERVAL_DAILY, start, end)
                ?.filter { it.totalTimeInForeground > 0 }
                ?.sortedByDescending { it.lastTimeUsed }
                ?.take(25)
                ?.map { it.packageName to it.totalTimeInForeground }
                ?: emptyList()
        } catch (_: Exception) {
            emptyList()
        }
    }
}
