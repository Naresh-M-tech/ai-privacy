package com.privacyscope.android.data

import android.content.ContentValues
import android.content.Context
import android.database.sqlite.SQLiteDatabase
import android.database.sqlite.SQLiteOpenHelper
import com.privacyscope.android.model.NetworkLogEntry
import com.privacyscope.android.model.ScanRecord

class LocalDatabaseHelper(context: Context) :
    SQLiteOpenHelper(context, "privacyscope_local.db", null, 1) {

    override fun onCreate(db: SQLiteDatabase) {
        db.execSQL(
            """
            CREATE TABLE scan_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp_ms INTEGER NOT NULL,
                scan_type TEXT NOT NULL,
                apps_found INTEGER NOT NULL,
                sensitive_permissions INTEGER NOT NULL,
                avg_score REAL NOT NULL,
                synced INTEGER NOT NULL DEFAULT 0
            )
            """.trimIndent()
        )
        db.execSQL(
            """
            CREATE TABLE network_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                timestamp_ms INTEGER NOT NULL,
                destination TEXT NOT NULL,
                protocol TEXT NOT NULL,
                bytes_transferred INTEGER NOT NULL,
                app_attribution TEXT NOT NULL
            )
            """.trimIndent()
        )
    }

    override fun onUpgrade(db: SQLiteDatabase, oldVersion: Int, newVersion: Int) {
        db.execSQL("DROP TABLE IF EXISTS scan_history")
        db.execSQL("DROP TABLE IF EXISTS network_logs")
        onCreate(db)
    }

    fun insertScan(record: ScanRecord): Long {
        val values = ContentValues().apply {
            put("timestamp_ms", record.timestampMillis)
            put("scan_type", record.scanType)
            put("apps_found", record.appsFound)
            put("sensitive_permissions", record.sensitivePermissions)
            put("avg_score", record.averageExposureScore)
            put("synced", if (record.syncedToBackend) 1 else 0)
        }
        return writableDatabase.insert("scan_history", null, values)
    }

    fun markScanSynced(id: Long) {
        val values = ContentValues().apply { put("synced", 1) }
        writableDatabase.update("scan_history", values, "id = ?", arrayOf(id.toString()))
    }

    fun getScanHistory(limit: Int = 50): List<ScanRecord> {
        val list = mutableListOf<ScanRecord>()
        readableDatabase.rawQuery(
            "SELECT id, timestamp_ms, scan_type, apps_found, sensitive_permissions, avg_score, synced " +
                "FROM scan_history ORDER BY timestamp_ms DESC LIMIT ?",
            arrayOf(limit.toString())
        ).use { c ->
            while (c.moveToNext()) {
                list.add(
                    ScanRecord(
                        id = c.getLong(0),
                        timestampMillis = c.getLong(1),
                        scanType = c.getString(2),
                        appsFound = c.getInt(3),
                        sensitivePermissions = c.getInt(4),
                        averageExposureScore = c.getDouble(5),
                        syncedToBackend = c.getInt(6) == 1
                    )
                )
            }
        }
        return list
    }

    fun insertNetworkLog(entry: NetworkLogEntry): Long {
        val values = ContentValues().apply {
            put("session_id", entry.sessionId)
            put("timestamp_ms", entry.timestampMillis)
            put("destination", entry.destination)
            put("protocol", entry.protocol)
            put("bytes_transferred", entry.bytesTransferred)
            put("app_attribution", entry.appAttribution)
        }
        return writableDatabase.insert("network_logs", null, values)
    }

    fun getNetworkLogs(limit: Int = 100): List<NetworkLogEntry> {
        val list = mutableListOf<NetworkLogEntry>()
        readableDatabase.rawQuery(
            "SELECT id, session_id, timestamp_ms, destination, protocol, bytes_transferred, app_attribution " +
                "FROM network_logs ORDER BY timestamp_ms DESC LIMIT ?",
            arrayOf(limit.toString())
        ).use { c ->
            while (c.moveToNext()) {
                list.add(
                    NetworkLogEntry(
                        id = c.getLong(0),
                        sessionId = c.getString(1),
                        timestampMillis = c.getLong(2),
                        destination = c.getString(3),
                        protocol = c.getString(4),
                        bytesTransferred = c.getLong(5),
                        appAttribution = c.getString(6)
                    )
                )
            }
        }
        return list
    }

    fun clearAll() {
        writableDatabase.delete("scan_history", null, null)
        writableDatabase.delete("network_logs", null, null)
    }
}
