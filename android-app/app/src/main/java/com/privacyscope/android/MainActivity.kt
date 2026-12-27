package com.privacyscope.android

import android.app.Activity
import android.content.Intent
import android.net.VpnService
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ArrowBack
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import com.privacyscope.android.data.LocalDatabaseHelper
import com.privacyscope.android.model.AppScanInfo
import com.privacyscope.android.model.ScanRecord
import com.privacyscope.android.monitoring.PrivacyVpnService
import com.privacyscope.android.network.BackendApiClient
import com.privacyscope.android.scanner.DevicePrivacyScanner
import com.privacyscope.android.ui.*
import com.privacyscope.android.ui.theme.PrivacyScopeTheme
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val db = LocalDatabaseHelper(this)
        val scanner = DevicePrivacyScanner(this)
        val api = BackendApiClient()

        setContent {
            PrivacyScopeTheme {
                PrivacyScopeApp(db = db, scanner = scanner, api = api)
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun PrivacyScopeApp(
    db: LocalDatabaseHelper,
    scanner: DevicePrivacyScanner,
    api: BackendApiClient
) {
    val navController = rememberNavController()
    val scope = rememberCoroutineScope()
    val backStack by navController.currentBackStackEntryAsState()
    val currentRoute = backStack?.destination?.route ?: "splash"

    var scannedApps by remember { mutableStateOf<List<AppScanInfo>>(emptyList()) }
    var selectedApp by remember { mutableStateOf<AppScanInfo?>(null) }
    var history by remember { mutableStateOf(db.getScanHistory()) }
    var isScanning by remember { mutableStateOf(false) }
    var syncMsg by remember { mutableStateOf("") }
    var lastScanRowId by remember { mutableStateOf<Long?>(null) }

    val context = androidx.compose.ui.platform.LocalContext.current
    val vpnLauncher = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.StartActivityForResult()
    ) { result ->
        if (result.resultCode == Activity.RESULT_OK) {
            val intent = Intent(context, PrivacyVpnService::class.java).apply {
                action = PrivacyVpnService.ACTION_START
            }
            context.startService(intent)
        }
    }

    val hideTopBar = currentRoute in setOf("splash", "onboarding", "consent")

    Scaffold(
        topBar = {
            if (!hideTopBar) {
                TopAppBar(
                    title = { Text("PrivacyScope AI") },
                    navigationIcon = {
                        if (currentRoute != "dashboard") {
                            IconButton(onClick = { navController.popBackStack() }) {
                                Icon(Icons.Default.ArrowBack, contentDescription = "Back")
                            }
                        }
                    }
                )
            }
        }
    ) { padding ->
        NavHost(
            navController = navController,
            startDestination = "splash",
            modifier = Modifier.padding(padding)
        ) {
            composable("splash") {
                SplashScreen { navController.navigate("onboarding") { popUpTo("splash") { inclusive = true } } }
            }
            composable("onboarding") {
                OnboardingScreen { navController.navigate("consent") }
            }
            composable("consent") {
                PrivacyConsentScreen {
                    navController.navigate("dashboard") { popUpTo("onboarding") { inclusive = true } }
                }
            }
            composable("dashboard") {
                DeviceDashboardScreen(
                    apps = scannedApps,
                    history = history,
                    isScanning = isScanning,
                    syncMessage = syncMsg,
                    onRunScan = {
                        scope.launch {
                            isScanning = true
                            syncMsg = "Scanning visible installed packages..."
                            val found = withContext(Dispatchers.IO) { scanner.scanInstalledApps(false) }
                            scannedApps = found
                            val avg = if (found.isNotEmpty()) found.map { it.preliminaryExposureScore }.average() else 0.0
                            val rowId = withContext(Dispatchers.IO) {
                                db.insertScan(
                                    ScanRecord(
                                        timestampMillis = System.currentTimeMillis(),
                                        scanType = "full",
                                        appsFound = found.size,
                                        sensitivePermissions = found.sumOf { it.sensitiveCount },
                                        averageExposureScore = ((avg * 10.0).toInt() / 10.0),
                                        syncedToBackend = false
                                    )
                                )
                            }
                            lastScanRowId = rowId
                            history = withContext(Dispatchers.IO) { db.getScanHistory() }
                            isScanning = false
                            syncMsg = "Found ${found.size} apps. Saved locally."
                        }
                    },
                    onUploadScan = {
                        scope.launch {
                            if (api.accessToken == null) {
                                syncMsg = "Sign in on Backend Status screen before syncing."
                                return@launch
                            }
                            syncMsg = "Uploading scan to backend..."
                            api.uploadScan(scannedApps)
                                .onSuccess { scanId ->
                                    lastScanRowId?.let { db.markScanSynced(it) }
                                    history = withContext(Dispatchers.IO) { db.getScanHistory() }
                                    syncMsg = "Uploaded! Backend scan ID: ${scanId.take(8)}..."
                                }
                                .onFailure { syncMsg = "Upload failed: ${it.message}" }
                        }
                    },
                    onNavigate = { route -> navController.navigate(route) }
                )
            }
            composable("apps") {
                InstalledAppsScreen(scannedApps) { app ->
                    selectedApp = app
                    navController.navigate("app_details")
                }
            }
            composable("app_details") {
                selectedApp?.let { app ->
                    AppDetailsScreen(app) { navController.popBackStack() }
                }
            }
            composable("permissions") { PermissionScannerScreen(scannedApps) }
            composable("timeline") { ActivityTimelineScreen(scanner) }
            composable("network") {
                NetworkMonitoringScreen(
                    db = db,
                    onRequestVpnStart = {
                        val prep = VpnService.prepare(context)
                        if (prep != null) {
                            vpnLauncher.launch(prep)
                        } else {
                            context.startService(
                                Intent(context, PrivacyVpnService::class.java).apply {
                                    action = PrivacyVpnService.ACTION_START
                                }
                            )
                        }
                    },
                    onStopVpn = {
                        context.startService(
                            Intent(context, PrivacyVpnService::class.java).apply {
                                action = PrivacyVpnService.ACTION_STOP
                            }
                        )
                    }
                )
            }
            composable("risk") { RiskAssessmentScreen(scannedApps) }
            composable("global_search") { GlobalAppSearchScreen(api) }
            composable("ai") { AiAnalyzerScreen(api) }
            composable("compare") { AppComparisonScreen(api) }
            composable("reports") { ReportsScreen(api) }
            composable("history") { ScanHistoryScreen(history) }
            composable("settings") {
                SettingsScreen(api, db) { history = emptyList() }
            }
            composable("status") { BackendStatusScreen(api) }
        }
    }
}
