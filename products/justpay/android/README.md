# JustPay Android shell

This directory contains the Android WebView host for the JustPay consumer web application and the official SEFAZ-SP NFC-e consultation.

## Build

Open this directory in Android Studio with JDK 17 and Android SDK 35 installed, then run the `app` configuration. The resulting package ID is `com.justpay.ai`.

## NFC-e consultation flow

1. The consumer app scans the NFC-e QR code.
2. On Android, the app calls `window.JustPayNative.openNfce(url, qrPayload)`.
3. The native host validates HTTPS and the exact SEFAZ-SP public consultation host before opening a separate WebView.
4. The consumer completes any portal verification manually.
5. The consumer taps **IMPORTAR ITENS EXIBIDOS NA SEFAZ**.
6. The native host reads the rendered page DOM and sends the captured page content back to the first-party app WebView as a `justpay:nfce-rendered` event.
7. The app submits the page content and QR payload to the authenticated JustPay API for parsing and reconciliation.

The SEFAZ WebView does not receive a JavaScript bridge. The bridge is exposed only to the first-party JustPay app page. No CAPTCHA solving or access-control bypass is implemented.

This is an initial Android host implementation. A signed APK/AAB, device testing, and a real NFC-e end-to-end test are still required before production use.


## Automated APK build

Pushing changes to this Android directory on `feature/justpay-android-nfce-webview` runs the GitHub Actions workflow `.github/workflows/justpay-android-apk.yml`. A successful run uploads `app-debug.apk` as the `JustPay-Android-debug` artifact for 30 days. This debug build is for installation/testing and is not a Play Store release or a production-signed package.

Build configuration note: Java compilation and Kotlin compilation both target JVM 17 to keep Gradle task compatibility consistent.
