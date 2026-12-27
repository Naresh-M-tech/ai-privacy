# APK Installation Guide

## Debug APK Location
`android-app/app/build/outputs/apk/debug/app-debug.apk`

## Install via ADB (Emulator or USB Device)
```bash
adb devices
adb install -r android-app/app/build/outputs/apk/debug/app-debug.apk
adb shell am start -n com.privacyscope.android/.MainActivity
```

## Notes
- For an Android Emulator reaching a locally running backend, use `http://10.0.2.2:8000` (default).
- For a physical phone on the same LAN, configure the Settings screen to `http://<PC-LAN-IP>:8000` or your deployed HTTPS backend URL.
- Android `VpnService` monitoring prompts for explicit system VPN permission every time it is first enabled.
