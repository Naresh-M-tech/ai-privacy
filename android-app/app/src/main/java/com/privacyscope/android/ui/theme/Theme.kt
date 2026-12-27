package com.privacyscope.android.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

val Slate950 = Color(0xFF020617)
val Slate900 = Color(0xFF0F172A)
val Slate800 = Color(0xFF1E293B)
val Cyan400 = Color(0xFF22D3EE)
val Emerald400 = Color(0xFF34D399)
val Amber400 = Color(0xFFFBBF24)
val Rose400 = Color(0xFFFB7185)

private val PrivacyScopeDarkColors = darkColorScheme(
    primary = Cyan400,
    onPrimary = Slate950,
    secondary = Emerald400,
    background = Slate950,
    onBackground = Color(0xFFF1F5F9),
    surface = Slate900,
    onSurface = Color(0xFFF1F5F9),
    surfaceVariant = Slate800,
    onSurfaceVariant = Color(0xFFCBD5E1),
    error = Rose400
)

@Composable
fun PrivacyScopeTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = PrivacyScopeDarkColors,
        content = content
    )
}
