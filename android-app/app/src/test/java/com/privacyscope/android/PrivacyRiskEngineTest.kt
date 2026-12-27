package com.privacyscope.android

import com.privacyscope.android.scanner.RiskClassifier
import org.junit.Assert.*
import org.junit.Test

class PrivacyRiskEngineTest {

    @Test
    fun classifiesBackgroundLocationAsSensitiveAndBackgroundCapable() {
        val entry = RiskClassifier.classify("android.permission.ACCESS_BACKGROUND_LOCATION", true)
        assertTrue(entry.isSensitive)
        assertTrue(entry.isBackgroundCapable)
        assertTrue(entry.isGranted)
        assertEquals("location_background", entry.group)
    }

    @Test
    fun classifiesStandardInternetAsNonSensitive() {
        val entry = RiskClassifier.classify("android.permission.INTERNET", true)
        assertFalse(entry.isSensitive)
        assertFalse(entry.isBackgroundCapable)
        assertEquals(0.0, entry.weight, 0.001)
    }

    @Test
    fun emptyPermissionsResultInLowExposure() {
        val score = RiskClassifier.calculatePreliminaryExposure(emptyList())
        assertEquals(0.0, score, 0.001)
        assertEquals("low", RiskClassifier.categoryFor(score))
    }

    @Test
    fun grantedSensitivePermissionsIncreaseScoreOverRequestedOnly() {
        val granted = listOf(RiskClassifier.classify("android.permission.ACCESS_FINE_LOCATION", true))
        val requested = listOf(RiskClassifier.classify("android.permission.ACCESS_FINE_LOCATION", false))
        assertTrue(
            RiskClassifier.calculatePreliminaryExposure(granted) >
                RiskClassifier.calculatePreliminaryExposure(requested)
        )
    }
}
