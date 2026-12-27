package com.privacyscope.android.ui

import android.content.Intent
import android.provider.Settings
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.privacyscope.android.data.LocalDatabaseHelper
import com.privacyscope.android.model.*
import com.privacyscope.android.monitoring.PrivacyVpnService
import com.privacyscope.android.network.BackendApiClient
import com.privacyscope.android.scanner.DevicePrivacyScanner
import com.privacyscope.android.ui.theme.*
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import java.text.SimpleDateFormat
import java.util.*

@Composable
fun MetricCard(title: String, value: String, subtitle: String, modifier: Modifier = Modifier) {
    Card(
        modifier = modifier,
        colors = CardDefaults.cardColors(containerColor = Slate900),
        shape = RoundedCornerShape(14.dp)
    ) {
        Column(Modifier.padding(14.dp)) {
            Text(title, fontSize = 11.sp, color = Color(0xFF94A3B8))
            Spacer(Modifier.height(4.dp))
            Text(value, fontSize = 24.sp, fontWeight = FontWeight.Bold, color = Color.White)
            Text(subtitle, fontSize = 11.sp, color = Cyan400)
        }
    }
}

fun riskColor(score: Double): Color = when {
    score >= 75 -> Rose400
    score >= 50 -> Color(0xFFFB923C)
    score >= 25 -> Amber400
    else -> Emerald400
}

// 1. Splash Screen
@Composable
fun SplashScreen(onFinished: () -> Unit) {
    LaunchedEffect(Unit) {
        delay(900)
        onFinished()
    }
    Box(
        modifier = Modifier.fillMaxSize().background(Slate950),
        contentAlignment = Alignment.Center
    ) {
        Column(horizontalAlignment = Alignment.CenterHorizontally) {
            Icon(Icons.Default.Shield, contentDescription = null, tint = Cyan400, modifier = Modifier.size(64.dp))
            Spacer(Modifier.height(14.dp))
            Text("PrivacyScope AI", fontSize = 26.sp, fontWeight = FontWeight.Bold, color = Color.White)
            Text("Mobile Privacy Intelligence", fontSize = 13.sp, color = Color(0xFF94A3B8))
        }
    }
}

// 2. Onboarding Screen
@Composable
fun OnboardingScreen(onNext: () -> Unit) {
    Column(
        modifier = Modifier.fillMaxSize().background(Slate950).padding(24.dp),
        verticalArrangement = Arrangement.Center
    ) {
        Icon(Icons.Default.Security, contentDescription = null, tint = Cyan400, modifier = Modifier.size(48.dp))
        Spacer(Modifier.height(16.dp))
        Text("Two Investigation Modes", fontSize = 24.sp, fontWeight = FontWeight.Bold, color = Color.White)
        Spacer(Modifier.height(12.dp))
        Text(
            "• Device Privacy Scanner: Inspects visible installed apps, granted sensitive permissions, background access potential, and local scan history.\n\n" +
                "• Global App Intelligence: Researches privacy policies, SDK trackers, AI training disclosures, and comparative exposure via the FastAPI backend.",
            fontSize = 14.sp,
            color = Color(0xFFCBD5E1),
            lineHeight = 22.sp
        )
        Spacer(Modifier.height(28.dp))
        Button(onClick = onNext, modifier = Modifier.fillMaxWidth()) {
            Text("Continue to Privacy Consent")
        }
    }
}

// 3. Privacy Consent Screen
@Composable
fun PrivacyConsentScreen(onAccept: () -> Unit) {
    var acknowledged by remember { mutableStateOf(false) }
    Column(
        modifier = Modifier.fillMaxSize().background(Slate950).padding(24.dp),
        verticalArrangement = Arrangement.Center
    ) {
        Text("Transparent Privacy Consent", fontSize = 22.sp, fontWeight = FontWeight.Bold, color = Color.White)
        Spacer(Modifier.height(12.dp))
        Card(colors = CardDefaults.cardColors(containerColor = Slate900)) {
            Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text("What PrivacyScope AI does:", fontWeight = FontWeight.SemiBold, color = Cyan400)
                Text("• Reads visible app metadata & requested/granted permissions.", fontSize = 13.sp, color = Color(0xFFCBD5E1))
                Text("• Sends selected scan data to the backend ONLY when you tap Upload.", fontSize = 13.sp, color = Color(0xFFCBD5E1))
                Text("• Uses Android VPNService ONLY when explicitly started by you for metadata.", fontSize = 13.sp, color = Color(0xFFCBD5E1))
                Spacer(Modifier.height(4.dp))
                Text("Strict Limitations:", fontWeight = FontWeight.SemiBold, color = Amber400)
                Text("• Never decrypts HTTPS traffic or reads other apps' private storage.", fontSize = 13.sp, color = Color(0xFFCBD5E1))
                Text("• Never claims permissions prove data collection.", fontSize = 13.sp, color = Color(0xFFCBD5E1))
            }
        }
        Spacer(Modifier.height(16.dp))
        Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.clickable { acknowledged = !acknowledged }) {
            Checkbox(checked = acknowledged, onCheckedChange = { acknowledged = it })
            Text("I understand and consent to local privacy scanning.", fontSize = 13.sp, color = Color.White)
        }
        Spacer(Modifier.height(16.dp))
        Button(onClick = onAccept, enabled = acknowledged, modifier = Modifier.fillMaxWidth()) {
            Text("Enter Device Dashboard")
        }
    }
}

// 4. Device Dashboard
@Composable
fun DeviceDashboardScreen(
    apps: List<AppScanInfo>,
    history: List<ScanRecord>,
    isScanning: Boolean,
    syncMessage: String,
    onRunScan: () -> Unit,
    onUploadScan: () -> Unit,
    onNavigate: (String) -> Unit
) {
    val totalSensitive = apps.sumOf { it.sensitiveCount }
    val avgScore = if (apps.isNotEmpty()) apps.map { it.preliminaryExposureScore }.average() else 0.0
    LazyColumn(
        modifier = Modifier.fillMaxSize().padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        item {
            Text("Device Dashboard", fontSize = 22.sp, fontWeight = FontWeight.Bold, color = Color.White)
            Text("On-device privacy exposure summary", fontSize = 12.sp, color = Color(0xFF94A3B8))
        }
        item {
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) {
                MetricCard("Visible Apps", "${apps.size}", "Discovered", Modifier.weight(1f))
                MetricCard("Sensitive Perms", "$totalSensitive", "Requested", Modifier.weight(1f))
            }
        }
        item {
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) {
                MetricCard("Avg Exposure", String.format("%.1f", avgScore), "Capability score", Modifier.weight(1f))
                MetricCard("Local Scans", "${history.size}", "Saved in SQLite", Modifier.weight(1f))
            }
        }
        item {
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) {
                Button(onClick = onRunScan, enabled = !isScanning, modifier = Modifier.weight(1f)) {
                    Text(if (isScanning) "Scanning..." else "Run Scan")
                }
                OutlinedButton(onClick = onUploadScan, enabled = apps.isNotEmpty(), modifier = Modifier.weight(1f)) {
                    Text("Sync Backend")
                }
            }
            if (syncMessage.isNotBlank()) {
                Spacer(Modifier.height(6.dp))
                Text(syncMessage, fontSize = 12.sp, color = Cyan400)
            }
        }
        item {
            Text("Quick Modules", fontSize = 14.sp, fontWeight = FontWeight.SemiBold, color = Color.White)
            val routes = listOf(
                "apps" to "Installed Apps",
                "permissions" to "Permission Scanner",
                "timeline" to "Activity Timeline",
                "network" to "VPN Network Monitor",
                "risk" to "Risk Assessment",
                "global_search" to "Global App Search",
                "ai" to "AI Policy Analyzer",
                "compare" to "App Comparison",
                "reports" to "Reports",
                "history" to "Scan History",
                "status" to "Backend Status",
                "settings" to "Settings"
            )
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                routes.chunked(2).forEach { pair ->
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                        pair.forEach { (route, label) ->
                            OutlinedButton(onClick = { onNavigate(route) }, modifier = Modifier.weight(1f)) {
                                Text(label, fontSize = 12.sp, maxLines = 1)
                            }
                        }
                    }
                }
            }
        }
    }
}

// 5. Installed Applications
@Composable
fun InstalledAppsScreen(apps: List<AppScanInfo>, onSelectApp: (AppScanInfo) -> Unit) {
    var query by remember { mutableStateOf("") }
    val filtered = apps.filter {
        it.appName.contains(query, true) || it.packageName.contains(query, true)
    }
    Column(Modifier.fillMaxSize().padding(16.dp)) {
        Text("Installed Applications (${filtered.size})", fontSize = 20.sp, fontWeight = FontWeight.Bold, color = Color.White)
        Spacer(Modifier.height(8.dp))
        OutlinedTextField(
            value = query,
            onValueChange = { query = it },
            placeholder = { Text("Filter by name or package ID") },
            modifier = Modifier.fillMaxWidth(),
            singleLine = true
        )
        Spacer(Modifier.height(10.dp))
        LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
            items(filtered) { app ->
                Card(
                    modifier = Modifier.fillMaxWidth().clickable { onSelectApp(app) },
                    colors = CardDefaults.cardColors(containerColor = Slate900)
                ) {
                    Row(
                        Modifier.padding(14.dp).fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Column(Modifier.weight(1f)) {
                            Text(app.appName, fontWeight = FontWeight.SemiBold, color = Color.White)
                            Text(app.packageName, fontSize = 11.sp, fontFamily = FontFamily.Monospace, color = Cyan400)
                            Text(
                                "v${app.versionName} · ${app.grantedSensitiveCount}/${app.sensitiveCount} sensitive granted",
                                fontSize = 11.sp,
                                color = Color(0xFF94A3B8)
                            )
                        }
                        Text(
                            String.format("%.1f", app.preliminaryExposureScore),
                            fontWeight = FontWeight.Bold,
                            fontSize = 16.sp,
                            color = riskColor(app.preliminaryExposureScore)
                        )
                    }
                }
            }
        }
    }
}

// 6. App Details
@Composable
fun AppDetailsScreen(app: AppScanInfo, onBack: () -> Unit) {
    LazyColumn(Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item {
            TextButton(onClick = onBack) { Text("← Back to Apps") }
            Text(app.appName, fontSize = 22.sp, fontWeight = FontWeight.Bold, color = Color.White)
            Text(app.packageName, fontSize = 12.sp, fontFamily = FontFamily.Monospace, color = Cyan400)
            Text("Version ${app.versionName} (code ${app.versionCode})", fontSize = 12.sp, color = Color(0xFF94A3B8))
        }
        item {
            Card(colors = CardDefaults.cardColors(containerColor = Slate900)) {
                Column(Modifier.padding(14.dp)) {
                    Text(
                        "Preliminary Exposure: ${app.preliminaryExposureScore}/100 (${app.riskCategory.uppercase()})",
                        fontWeight = FontWeight.Bold,
                        color = riskColor(app.preliminaryExposureScore)
                    )
                    Text(
                        "Permissions indicate technical capability, NOT proven data collection.",
                        fontSize = 11.sp,
                        color = Color(0xFF94A3B8)
                    )
                }
            }
        }
        item { Text("Permissions (${app.permissions.size})", fontWeight = FontWeight.SemiBold, color = Color.White) }
        items(app.permissions) { p ->
            Card(colors = CardDefaults.cardColors(containerColor = Slate900)) {
                Row(Modifier.padding(12.dp).fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                    Column(Modifier.weight(1f)) {
                        Text(p.permissionName, fontSize = 11.sp, fontFamily = FontFamily.Monospace, color = Color.White)
                        Text(
                            "Group: ${p.group}${if (p.isBackgroundCapable) " · Background capable" else ""}",
                            fontSize = 11.sp,
                            color = if (p.isSensitive) Amber400 else Color(0xFF94A3B8)
                        )
                    }
                    Text(
                        if (p.isGranted) "GRANTED" else "REQUESTED",
                        fontSize = 10.sp,
                        color = if (p.isGranted && p.isSensitive) Rose400 else Color(0xFF94A3B8)
                    )
                }
            }
        }
    }
}

// 7. Permission Scanner
@Composable
fun PermissionScannerScreen(apps: List<AppScanInfo>) {
    val sensitiveGrouped = remember(apps) {
        apps.flatMap { a -> a.permissions.filter { it.isSensitive }.map { a.appName to it } }
            .groupBy { it.second.group }
    }
    LazyColumn(Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item {
            Text("Permission Scanner", fontSize = 20.sp, fontWeight = FontWeight.Bold, color = Color.White)
            Text("Categorized sensitive capabilities across visible apps", fontSize = 12.sp, color = Color(0xFF94A3B8))
        }
        items(sensitiveGrouped.entries.toList()) { (group, entries) ->
            val granted = entries.count { it.second.isGranted }
            Card(colors = CardDefaults.cardColors(containerColor = Slate900)) {
                Column(Modifier.padding(14.dp)) {
                    Text(group.uppercase(), fontWeight = FontWeight.Bold, color = Cyan400)
                    Text("${entries.size} app declarations · $granted granted", fontSize = 12.sp, color = Color.White)
                    Text(
                        entries.take(4).joinToString(", ") { it.first },
                        fontSize = 11.sp,
                        color = Color(0xFF94A3B8)
                    )
                }
            }
        }
    }
}

// 8. Privacy Activity Timeline
@Composable
fun ActivityTimelineScreen(scanner: DevicePrivacyScanner) {
    val context = LocalContext.current
    val hasAccess = remember { scanner.hasUsageStatsPermission() }
    val timeline = remember(hasAccess) { scanner.getRecentUsageTimeline() }

    LazyColumn(Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item {
            Text("Privacy Activity Timeline", fontSize = 20.sp, fontWeight = FontWeight.Bold, color = Color.White)
            Text("Authorized UsageStatsManager foreground activity (last 24h)", fontSize = 12.sp, color = Color(0xFF94A3B8))
        }
        if (!hasAccess) {
            item {
                Card(colors = CardDefaults.cardColors(containerColor = Slate900)) {
                    Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        Text("Usage Access Not Granted", fontWeight = FontWeight.Bold, color = Amber400)
                        Text("Grant optional Usage Access in system settings to view foreground app timeline.", fontSize = 12.sp, color = Color(0xFFCBD5E1))
                        Button(onClick = {
                            context.startActivity(Intent(Settings.ACTION_USAGE_ACCESS_SETTINGS))
                        }) {
                            Text("Open Usage Access Settings")
                        }
                    }
                }
            }
        } else {
            items(timeline) { (pkg, fgMs) ->
                Card(colors = CardDefaults.cardColors(containerColor = Slate900)) {
                    Row(Modifier.padding(12.dp).fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                        Text(pkg, fontSize = 12.sp, fontFamily = FontFamily.Monospace, color = Color.White)
                        Text("${fgMs / 1000}s", fontSize = 12.sp, color = Cyan400)
                    }
                }
            }
        }
    }
}

// 9. Network Monitoring (VPNService)
@Composable
fun NetworkMonitoringScreen(db: LocalDatabaseHelper, onRequestVpnStart: () -> Unit, onStopVpn: () -> Unit) {
    val running by PrivacyVpnService.isRunning.collectAsState()
    val seconds by PrivacyVpnService.sessionSeconds.collectAsState()
    val packets by PrivacyVpnService.packetsObserved.collectAsState()
    val logs = remember(running, packets) { db.getNetworkLogs(50) }

    LazyColumn(Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item {
            Text("Network Metadata Monitor", fontSize = 20.sp, fontWeight = FontWeight.Bold, color = Color.White)
            Text("Consent-based Android VPNService · Encrypted HTTPS payloads are NEVER inspected.", fontSize = 12.sp, color = Color(0xFF94A3B8))
        }
        item {
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) {
                MetricCard("Session", "${seconds}s", if (running) "ACTIVE" else "Stopped", Modifier.weight(1f))
                MetricCard("Packets", "$packets", "Headers only", Modifier.weight(1f))
            }
        }
        item {
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) {
                Button(onClick = onRequestVpnStart, enabled = !running, modifier = Modifier.weight(1f)) {
                    Text("Start Monitor")
                }
                OutlinedButton(onClick = onStopVpn, enabled = running, modifier = Modifier.weight(1f)) {
                    Text("Stop Monitor")
                }
            }
        }
        item { Text("Recent Metadata Logs (${logs.size})", fontWeight = FontWeight.SemiBold, color = Color.White) }
        items(logs) { log ->
            Card(colors = CardDefaults.cardColors(containerColor = Slate900)) {
                Column(Modifier.padding(12.dp)) {
                    Text(log.destination, fontSize = 12.sp, fontFamily = FontFamily.Monospace, color = Cyan400)
                    Text("${log.protocol} · ${log.bytesTransferred}B · attribution: ${log.appAttribution}", fontSize = 11.sp, color = Color(0xFF94A3B8))
                }
            }
        }
    }
}

// 10. App Risk Assessment
@Composable
fun RiskAssessmentScreen(apps: List<AppScanInfo>) {
    LazyColumn(Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item {
            Text("App Risk Assessment", fontSize = 20.sp, fontWeight = FontWeight.Bold, color = Color.White)
            Text("Ranked by sensitive capability exposure (Verified vs Unknown)", fontSize = 12.sp, color = Color(0xFF94A3B8))
        }
        items(apps) { a ->
            Card(colors = CardDefaults.cardColors(containerColor = Slate900)) {
                Column(Modifier.padding(14.dp)) {
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                        Text(a.appName, fontWeight = FontWeight.SemiBold, color = Color.White)
                        Text("${a.preliminaryExposureScore}/100", fontWeight = FontWeight.Bold, color = riskColor(a.preliminaryExposureScore))
                    }
                    Text(
                        "Category: ${a.riskCategory.uppercase()} · Background perms: ${a.backgroundCapableCount} · Policy: Unknown locally",
                        fontSize = 11.sp,
                        color = Color(0xFF94A3B8)
                    )
                }
            }
        }
    }
}

// 11. Global App Search
@Composable
fun GlobalAppSearchScreen(api: BackendApiClient) {
    val scope = rememberCoroutineScope()
    var query by remember { mutableStateOf("") }
    var results by remember { mutableStateOf<List<BackendAppResult>>(emptyList()) }
    var error by remember { mutableStateOf("") }

    Column(Modifier.fillMaxSize().padding(16.dp)) {
        Text("Global App Search", fontSize = 20.sp, fontWeight = FontWeight.Bold, color = Color.White)
        Spacer(Modifier.height(8.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedTextField(
                value = query,
                onValueChange = { query = it },
                placeholder = { Text("App, package, developer...") },
                modifier = Modifier.weight(1f),
                singleLine = true
            )
            Button(onClick = {
                scope.launch {
                    error = ""
                    api.searchGlobalApps(query)
                        .onSuccess { results = it }
                        .onFailure { error = it.message ?: "Request failed" }
                }
            }) { Text("Search") }
        }
        if (error.isNotBlank()) Text(error, color = Rose400, fontSize = 12.sp, modifier = Modifier.padding(top = 6.dp))
        Spacer(Modifier.height(10.dp))
        LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
            items(results) { r ->
                Card(colors = CardDefaults.cardColors(containerColor = Slate900)) {
                    Column(Modifier.padding(14.dp)) {
                        Text(r.appName, fontWeight = FontWeight.Bold, color = Color.White)
                        Text(r.packageName, fontSize = 11.sp, fontFamily = FontFamily.Monospace, color = Cyan400)
                        Text("${r.developer} · Exposure: ${r.riskScore} · AI Training: ${if (r.aiTrainingDisclosed) "Disclosed" else "No"}", fontSize = 11.sp, color = Color(0xFF94A3B8))
                    }
                }
            }
        }
    }
}

// 12. AI Privacy Analyzer
@Composable
fun AiAnalyzerScreen(api: BackendApiClient) {
    val scope = rememberCoroutineScope()
    var text by remember {
        mutableStateOf("We collect precise location, contacts, and email address. We share data with advertising partners and may use prompts to train AI models.")
    }
    var result by remember { mutableStateOf("") }
    Column(Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Text("AI Privacy Analyzer", fontSize = 20.sp, fontWeight = FontWeight.Bold, color = Color.White)
        OutlinedTextField(value = text, onValueChange = { text = it }, modifier = Modifier.fillMaxWidth().height(150.dp))
        Button(onClick = {
            scope.launch {
                result = "Analyzing..."
                api.analyzePolicyText(text)
                    .onSuccess { result = it }
                    .onFailure { result = "Error: ${it.message}" }
            }
        }, modifier = Modifier.fillMaxWidth()) {
            Text("Analyze Policy via Backend AI")
        }
        if (result.isNotBlank()) {
            Card(colors = CardDefaults.cardColors(containerColor = Slate900)) {
                Text(result, modifier = Modifier.padding(14.dp), fontSize = 13.sp, color = Color(0xFFE2E8F0))
            }
        }
    }
}

// 13. App Comparison
@Composable
fun AppComparisonScreen(api: BackendApiClient) {
    val scope = rememberCoroutineScope()
    var apps by remember { mutableStateOf<List<BackendAppResult>>(emptyList()) }
    var selected by remember { mutableStateOf<Set<String>>(emptySet()) }
    var summary by remember { mutableStateOf("") }

    LaunchedEffect(Unit) {
        api.searchGlobalApps("Demo").onSuccess { apps = it }
    }

    LazyColumn(Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        item {
            Text("App Comparison", fontSize = 20.sp, fontWeight = FontWeight.Bold, color = Color.White)
            Text("Select at least 2 apps from global intelligence:", fontSize = 12.sp, color = Color(0xFF94A3B8))
        }
        items(apps) { a ->
            val checked = selected.contains(a.id)
            Card(
                modifier = Modifier.fillMaxWidth().clickable {
                    selected = if (checked) selected - a.id else selected + a.id
                },
                colors = CardDefaults.cardColors(containerColor = if (checked) Color(0xFF0C4A6E) else Slate900)
            ) {
                Row(Modifier.padding(12.dp).fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                    Text(a.appName, color = Color.White)
                    Text("${a.riskScore}/100", color = riskColor(a.riskScore), fontWeight = FontWeight.Bold)
                }
            }
        }
        item {
            Button(
                onClick = {
                    scope.launch {
                        api.compareApps(selected.toList())
                            .onSuccess { summary = it }
                            .onFailure { summary = "Error: ${it.message}" }
                    }
                },
                enabled = selected.size >= 2,
                modifier = Modifier.fillMaxWidth()
            ) { Text("Compare (${selected.size})") }
            if (summary.isNotBlank()) {
                Spacer(Modifier.height(8.dp))
                Card(colors = CardDefaults.cardColors(containerColor = Slate900)) {
                    Text(summary, modifier = Modifier.padding(14.dp), color = Cyan400)
                }
            }
        }
    }
}

// 14. Reports
@Composable
fun ReportsScreen(api: BackendApiClient) {
    val scope = rememberCoroutineScope()
    var reports by remember { mutableStateOf<List<BackendReportItem>>(emptyList()) }
    var msg by remember { mutableStateOf("") }

    LaunchedEffect(Unit) {
        api.listReports()
            .onSuccess { reports = it }
            .onFailure { msg = it.message ?: "Sign in on Backend Status screen first." }
    }

    LazyColumn(Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item {
            Text("Reports", fontSize = 20.sp, fontWeight = FontWeight.Bold, color = Color.White)
            Button(onClick = {
                scope.launch {
                    api.listReports()
                        .onSuccess { reports = it; msg = "" }
                        .onFailure { msg = it.message ?: "Error loading reports" }
                }
            }) { Text("Refresh Reports") }
            if (msg.isNotBlank()) Text(msg, fontSize = 12.sp, color = Amber400)
        }
        items(reports) { r ->
            Card(colors = CardDefaults.cardColors(containerColor = Slate900)) {
                Column(Modifier.padding(14.dp)) {
                    Text(r.title, fontWeight = FontWeight.Bold, color = Color.White)
                    Text("${r.reportType.uppercase()} · ${r.generatedAt}", fontSize = 11.sp, color = Color(0xFF94A3B8))
                }
            }
        }
    }
}

// 15. Scan History
@Composable
fun ScanHistoryScreen(history: List<ScanRecord>) {
    val fmt = remember { SimpleDateFormat("yyyy-MM-dd HH:mm", Locale.getDefault()) }
    LazyColumn(Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        item { Text("Local Scan History (${history.size})", fontSize = 20.sp, fontWeight = FontWeight.Bold, color = Color.White) }
        items(history) { h ->
            Card(colors = CardDefaults.cardColors(containerColor = Slate900)) {
                Column(Modifier.padding(14.dp)) {
                    Text(fmt.format(Date(h.timestampMillis)), fontWeight = FontWeight.SemiBold, color = Color.White)
                    Text(
                        "${h.appsFound} apps · ${h.sensitivePermissions} sensitive perms · Avg ${h.averageExposureScore} · ${if (h.syncedToBackend) "Synced" else "Local only"}",
                        fontSize = 12.sp,
                        color = if (h.syncedToBackend) Emerald400 else Color(0xFF94A3B8)
                    )
                }
            }
        }
    }
}

// 16. Settings
@Composable
fun SettingsScreen(api: BackendApiClient, db: LocalDatabaseHelper, onCleared: () -> Unit) {
    var url by remember { mutableStateOf(api.baseUrl) }
    var status by remember { mutableStateOf("") }
    Column(Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text("Settings", fontSize = 20.sp, fontWeight = FontWeight.Bold, color = Color.White)
        OutlinedTextField(
            value = url,
            onValueChange = { url = it },
            label = { Text("Backend API URL") },
            modifier = Modifier.fillMaxWidth(),
            singleLine = true
        )
        Button(onClick = {
            api.baseUrl = url.trim()
            status = "Updated backend URL to ${api.baseUrl}"
        }, modifier = Modifier.fillMaxWidth()) { Text("Save Backend URL") }
        OutlinedButton(onClick = {
            db.clearAll()
            onCleared()
            status = "Cleared local SQLite scan history & network logs."
        }, modifier = Modifier.fillMaxWidth()) { Text("Clear Local Data") }
        if (status.isNotBlank()) Text(status, fontSize = 12.sp, color = Cyan400)
    }
}

// 17. Backend Connection Status
@Composable
fun BackendStatusScreen(api: BackendApiClient) {
    val scope = rememberCoroutineScope()
    var healthText by remember { mutableStateOf("Not checked") }
    var email by remember { mutableStateOf("demo@privacyscope.ai") }
    var password by remember { mutableStateOf("PrivacyDemo123!") }
    var authStatus by remember { mutableStateOf(if (api.accessToken != null) "Authenticated" else "Not signed in") }

    Column(Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text("Backend Connection Status", fontSize = 20.sp, fontWeight = FontWeight.Bold, color = Color.White)
        Text("Endpoint: ${api.baseUrl}", fontSize = 12.sp, fontFamily = FontFamily.Monospace, color = Cyan400)
        Button(onClick = {
            scope.launch {
                healthText = "Checking..."
                api.checkHealth()
                    .onSuccess { healthText = "CONNECTED: $it" }
                    .onFailure { healthText = "OFFLINE: ${it.message}" }
            }
        }, modifier = Modifier.fillMaxWidth()) { Text("Check /health/ready") }
        Text(healthText, fontSize = 12.sp, color = Emerald400)

        HorizontalDivider(color = Slate800)
        Text("Backend Authentication", fontWeight = FontWeight.SemiBold, color = Color.White)
        OutlinedTextField(value = email, onValueChange = { email = it }, label = { Text("Email") }, modifier = Modifier.fillMaxWidth())
        OutlinedTextField(value = password, onValueChange = { password = it }, label = { Text("Password") }, modifier = Modifier.fillMaxWidth())
        Button(onClick = {
            scope.launch {
                authStatus = "Signing in..."
                api.login(email, password)
                    .onSuccess { authStatus = "Authenticated (JWT active)" }
                    .onFailure { authStatus = "Failed: ${it.message}" }
            }
        }, modifier = Modifier.fillMaxWidth()) { Text("Sign In to Backend") }
        Text(authStatus, fontSize = 12.sp, color = Cyan400)
    }
}
