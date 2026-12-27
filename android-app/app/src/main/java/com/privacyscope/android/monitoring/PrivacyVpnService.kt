package com.privacyscope.android.monitoring

import android.content.Intent
import android.net.VpnService
import android.os.ParcelFileDescriptor
import com.privacyscope.android.data.LocalDatabaseHelper
import com.privacyscope.android.model.NetworkLogEntry
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.cancel
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.launch
import java.io.FileInputStream
import java.nio.ByteBuffer
import java.util.UUID

/**
 * Consent-based local metadata monitoring VPNService.
 *
 * Security guarantees:
 * - Only runs when explicitly started by the user and approved via system VPN consent dialog.
 * - Reads ONLY IP header metadata (destination IP, port, protocol, packet length).
 * - NEVER decrypts or inspects encrypted HTTPS/TLS payloads.
 * - Marks app attribution as "unknown" unless reliable evidence is available.
 */
class PrivacyVpnService : VpnService() {

    private var vpnInterface: ParcelFileDescriptor? = null
    private val serviceScope = CoroutineScope(Dispatchers.IO)
    private var monitorJob: Job? = null
    private var timerJob: Job? = null
    private lateinit var db: LocalDatabaseHelper

    override fun onCreate() {
        super.onCreate()
        db = LocalDatabaseHelper(this)
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == ACTION_STOP) {
            stopMonitoring()
            stopSelf()
            return START_NOT_STICKY
        }
        startMonitoring()
        return START_STICKY
    }

    private fun startMonitoring() {
        if (_isRunning.value) return
        val sessionId = UUID.randomUUID().toString()
        _activeSessionId.value = sessionId
        _sessionSeconds.value = 0L
        _packetsObserved.value = 0L

        try {
            val builder = Builder()
                .setSession("PrivacyScope AI Monitor")
                .addAddress("10.111.222.1", 32)
                .addDnsServer("8.8.8.8")
                .setMtu(1500)
            vpnInterface = builder.establish()
            _isRunning.value = true

            timerJob = serviceScope.launch {
                while (_isRunning.value) {
                    delay(1000L)
                    _sessionSeconds.value += 1L
                }
            }

            // Record session start metadata entry clearly labeled
            db.insertNetworkLog(
                NetworkLogEntry(
                    sessionId = sessionId,
                    timestampMillis = System.currentTimeMillis(),
                    destination = "session-started (metadata only; HTTPS not inspected)",
                    protocol = "VPN",
                    bytesTransferred = 0L,
                    appAttribution = "unknown"
                )
            )

            val fd = vpnInterface ?: return
            monitorJob = serviceScope.launch {
                val input = FileInputStream(fd.fileDescriptor)
                val packet = ByteBuffer.allocate(32767)
                try {
                    while (_isRunning.value) {
                        val len = input.read(packet.array())
                        if (len > 20) {
                            _packetsObserved.value += 1L
                            val destIp = extractIpv4Destination(packet.array())
                            val protoNum = packet.array()[9].toInt() and 0xFF
                            val proto = when (protoNum) {
                                6 -> "TCP"
                                17 -> "UDP"
                                1 -> "ICMP"
                                else -> "IP/$protoNum"
                            }
                            if (_packetsObserved.value % 5L == 1L) {
                                db.insertNetworkLog(
                                    NetworkLogEntry(
                                        sessionId = sessionId,
                                        timestampMillis = System.currentTimeMillis(),
                                        destination = destIp,
                                        protocol = proto,
                                        bytesTransferred = len.toLong(),
                                        appAttribution = "unknown"
                                    )
                                )
                            }
                        } else {
                            delay(100L)
                        }
                        packet.clear()
                    }
                } catch (_: Exception) {
                    // Closed cleanly on stop
                }
            }
        } catch (_: Exception) {
            _isRunning.value = false
        }
    }

    private fun extractIpv4Destination(bytes: ByteArray): String {
        return "${bytes[16].toInt() and 0xFF}.${bytes[17].toInt() and 0xFF}." +
            "${bytes[18].toInt() and 0xFF}.${bytes[19].toInt() and 0xFF}"
    }

    private fun stopMonitoring() {
        _isRunning.value = false
        timerJob?.cancel()
        monitorJob?.cancel()
        try {
            vpnInterface?.close()
        } catch (_: Exception) {
        }
        vpnInterface = null
    }

    override fun onDestroy() {
        stopMonitoring()
        serviceScope.cancel()
        super.onDestroy()
    }

    companion object {
        const val ACTION_START = "com.privacyscope.android.VPN_START"
        const val ACTION_STOP = "com.privacyscope.android.VPN_STOP"

        private val _isRunning = MutableStateFlow(false)
        val isRunning: StateFlow<Boolean> = _isRunning

        private val _sessionSeconds = MutableStateFlow(0L)
        val sessionSeconds: StateFlow<Long> = _sessionSeconds

        private val _packetsObserved = MutableStateFlow(0L)
        val packetsObserved: StateFlow<Long> = _packetsObserved

        private val _activeSessionId = MutableStateFlow("")
        val activeSessionId: StateFlow<String> = _activeSessionId
    }
}
