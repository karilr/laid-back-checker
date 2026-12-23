package com.laidbackchecker.android

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.ui.Modifier
import com.laidbackchecker.android.ui.CheckerApp
import com.laidbackchecker.android.ui.Palette

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.statusBarColor = android.graphics.Color.rgb(23, 28, 24)
        window.navigationBarColor = android.graphics.Color.rgb(23, 28, 24)
        setContent {
            MaterialTheme(colorScheme = darkColorScheme(
                primary = Palette.Olive,
                background = Palette.Background,
                surface = Palette.Surface,
                onPrimary = Palette.Background,
                onBackground = Palette.Cream,
                onSurface = Palette.Cream
            )) {
                Box(Modifier.fillMaxSize().background(Palette.Background)) { CheckerApp() }
            }
        }
    }
}
