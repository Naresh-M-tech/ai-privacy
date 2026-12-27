package com.privacyscope.android.model

data class PermissionEntry(
    val permissionName: String,
    val group: String,
    val isSensitive: Boolean,
    val isGranted: Boolean,
    val isBackgroundCapable: Boolean,
    val weight: Double
)

data class AppScanInfo(
    val packageName: String,
    val appName: String,
    val versionName: String,
    val versionCode: Long,
    val isSystemApp: Boolean,
    val permissions: List<PermissionEntry>,
    val sensitiveCount: Int,
    val grantedSensitiveCount: Int,
    val backgroundCapableCount: Int,
    val preliminaryExposureScore: Double,
    val riskCategory: String
)

data class ScanRecord(
    val id: Long = 0,
    val timestampMillis: Long,
    val scanType: String,
    val appsFound: Int,
    val sensitivePermissions: Int,
    val averageExposureScore: Double,
    val syncedToBackend: Boolean
)

data class NetworkLogEntry(
    val id: Long = 0,
    val sessionId: String,
    val timestampMillis: Long,
    val destination: String,
    val protocol: String,
    val bytesTransferred: Long,
    val appAttribution: String = "unknown"
)

data class BackendAppResult(
    val id: String,
    val packageName: String,
    val appName: String,
    val developer: String,
    val category: String,
    val riskScore: Double,
    val aiTrainingDisclosed: Boolean
)

data class BackendReportItem(
    val id: String,
    val title: String,
    val reportType: String,
    val generatedAt: String
)
