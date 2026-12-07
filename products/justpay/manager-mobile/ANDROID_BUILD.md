# JustPay Manager Android

The Android application is built from this Flutter project by the `JustPay Manager Android validation` GitHub Actions workflow.

The workflow runs Flutter tests, builds a release APK, and uploads `app-release.apk` as the `justpay-manager-universal` artifact. The APK connects to the production JustPay API and Supabase project configured in `lib/main.dart`.
