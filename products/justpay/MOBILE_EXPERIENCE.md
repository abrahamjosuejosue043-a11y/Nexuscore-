# JustPay Mobile — premium experience and APK budget

## Experience direction

- Native-feeling Material 3 interface with a restrained navy/teal visual identity.
- Motion communicates state: list completion, cart count, budget threshold, receipt analysis and screen transitions.
- Haptics and short system click sounds are opt-in and respect Android sound/vibration settings.
- Accessibility: large tap targets, scalable text, screen-reader labels, contrast, reduced-motion preference and no information communicated by color alone.
- No autoplay sound, flashing animation, or motion that blocks task completion.

## 64 MB target

64 MB is a target, not a guaranteed final APK size. Flutter's universal APK includes multiple CPU architectures; build split APKs per ABI for sideload distribution and prefer an Android App Bundle (.aab) for Google Play so Play can deliver device-specific binaries.

Initial size budget (planning estimate, to be verified):
- Flutter/runtime and app code: 20–30 MB
- UI assets, icons and illustrations: 2–5 MB
- Short compressed sound assets: under 1 MB
- Camera/OCR/barcode dependencies: 8–18 MB
- Safety margin: 10–15 MB

Size controls:
- Do not bundle large language models or image-generation models.
- Use server-side Gemini/Groq for generative tasks and on-device lightweight OCR/barcode recognition where appropriate.
- Compress WebP/AVIF images and audio; avoid video backgrounds and oversized animations.
- Use vector icons/illustrations; limit custom font families.
- Remove unused assets and run Flutter's release size analysis.
- Test split-per-ABI APKs and AAB download size on representative Android devices.

## Google Play readiness

Before publication: privacy policy URL, Data safety declaration, account deletion workflow, permission rationale, app signing, target API compliance, content rating, store listing, screenshots, testing track and review. All claims about receipt processing and tax-credit handling must match implemented behavior and legal review.

## Release commands

From `products/justpay/mobile` after installing the Flutter stable SDK:

```bash
flutter pub get
flutter analyze
flutter test
flutter build apk --release --split-per-abi
flutter build appbundle --release
```

The split APKs are for direct device testing. The AAB is the preferred Google Play upload artifact. Record the actual artifact sizes from the release build before claiming the 64 MB target has been met.
