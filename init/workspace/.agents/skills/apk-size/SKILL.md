---
name: apk-size
description: حجم APK اپ اندروید بازار را بعد از هر تغییر در وابستگی‌ها اندازه می‌گیرد و اگر از ۲۵ مگابایت بیشتر شود هشدار می‌دهد. وقتی build.gradle.kts عوض می‌شود به کار می‌رود.
metadata:
  owner: android-team
  version: "2.1"
---

# حجم APK

۱. در پوشهٔ `apps/android` فرمان `./gradlew assembleRelease` را اجرا کن.
۲. حجم فایل‌های پوشهٔ `app/build/outputs/apk/release` را گزارش کن.
۳. اگر حجم از ۲۵ مگابایت بیشتر شد، وابستگی‌های تازه را با حجمشان فهرست کن.
