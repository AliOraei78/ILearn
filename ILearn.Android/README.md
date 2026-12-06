# ILearn برای Android

نسخهٔ ۱.۰.۳ مسیرهای مصاحبه‌محور **C#** و **REST API** (`csharp-core` و `rest-api-core`)، تعیین سطح آغاز دوره، تمرین مرحله‌ای، شبیه‌ساز مصاحبه و مصاحبهٔ آزمایشی کور (Blind Mock) را به‌صورت آفلاین ارائه می‌کند. رابط فارسی و قواعد یادگیری با وب مشترک‌اند. [راهنمای امنیت](../docs/SECURITY.md)

پروفایل، درس‌ها، پاسخ‌های مرجع و پیشرفت روی دستگاه‌اند. ساخت پروفایل به ایمیل، حساب وب، سرور یا PostgreSQL نیاز ندارد. سیو اندروید از حساب وب مستقل است.

داوری، مربی و توضیح پاسخ مرجع به اینترنت و کلید شخصی OpenRouter نیاز دارند. کلید و تست اتصال در بخش «تنظیمات هوش مصنوعی» پروفایل هستند. برنامه از مدل ثابت `nvidia/nemotron-3.5-super-vl:free` با سقف قیمت صفر و fallback غیرفعال استفاده می‌کند. پاسخ‌نامه، بررسی با چک‌لیست و ثبت شخصی آفلاین‌اند. اگر ارتباط قطع شود، نوشتهٔ کاربر باقی می‌ماند.

کلید در APK تعبیه نشده و کلید سرور وب خوانده نمی‌شود. در اندروید با AES/GCM و Android Keystore رمز می‌شود. پشتیبان شامل کلید نیست. نمایش مرورگری برای بررسی، کلید را فقط در sessionStorage نگه می‌دارد.

## نصب و پشتیبان

خروجی نهایی `artifacts/ILearn-offline.apk` است؛ Android 9 یا جدیدتر و Android System WebView به‌روز لازم است. APK امضاشده برای معماری‌های مختلف یکسان است. نسخهٔ `ILearn-offline-qa.apk` فقط برای آزمایش است و خروجی تحویل نیست.

بعد از نصب، نام و کاراکتر را انتخاب کن. پیش از حذف برنامه یا پاک‌کردن داده‌ها، از پروفایل فایل پشتیبان بگیر. بازیابی پس از تأیید کاربر انجام می‌شود و می‌تواند یک سیو خوانده‌نشدنی را هم جایگزین کند. فایل‌گیر استاندارد Android به مجوز عمومی حافظه نیاز ندارد.

اگر در نسخهٔ قبلی برای مسیرها یا فصل‌های حذف‌شدهٔ قدیمی برنامهٔ یادگیری ساخته‌ای، پیش از ارتقا فایل پشتیبان بگیر. آموزشگاه به‌طور خودکار مسیرهای نامعتبر قدیمی را هرس کرده و پیشرفت را با دو مسیر هسته هم‌تراز می‌کند.

## ساخت

رابط WebAssembly از مؤلفه‌های Razor و قواعد یادگیری نسخهٔ وب استفاده می‌کند. اسکریپت ساخت، بستهٔ محتوا را از PostgreSQL می‌گیرد. برنامه در اولین اجرا آن را از دارایی محلی APK وارد IndexedDB می‌کند. اجرای بعدی محتوا و سیو را از IndexedDB می‌خواند. فقط درخواست AI به نشانی ثابت OpenRouter از برنامه خارج می‌شود و پیوند منابع با تأیید در مرورگر دستگاه باز می‌شود.

ساخت به SDK دات‌نت با پشتیبانی از `net10.0`، runtime نسخهٔ 10.0.14، JDK، Android SDK Platform 34 و Build Tools 35.0.0 نیاز دارد. اسکریپت از runtime آمادهٔ WebAssembly استفاده می‌کند و به workload `wasm-tools` نیاز ندارد.

```powershell
./ILearn.Android/build.ps1 -Sdk "$env:LOCALAPPDATA/Android/Sdk"
```

پیش از ساخت، `ConnectionStrings__ILearn` را برای دیتابیس محتوای PostgreSQL تنظیم کن. اسکریپت publish، صدور محتوا، کامپایل Java و DEX، بسته‌بندی، zipalign و امضا را انجام می‌دهد. پوشهٔ محلی `ILearn.Android/keys` را برای امضای به‌روزرسانی‌های بعدی نگه دار. با `-SkipPublish`، فایل‌های `curriculum.pack` و `curriculum.version` باید در `artifacts/offline/wwwroot` آماده باشند.

## بررسی

```powershell
dotnet test ILearn.Tests/ILearn.Tests.csproj -m:1
$env:ILEARN_OFFLINE_ROOT = (Resolve-Path artifacts/offline/wwwroot).Path
node tests/e2e/curriculum-offline.cjs
node tests/e2e/academy-layout.cjs
./ILearn.Android/build.ps1 -SkipPublish -Qa -Sdk "$env:LOCALAPPDATA/Android/Sdk"
```

تست‌ها به Playwright نیاز دارند. مسیر نصب را با `PLAYWRIGHT_MODULE` تعیین کن. برای بررسی چیدمان، برگشت، فایل‌گیر و کنترل‌های امنیتی، APK آزمایشی را با دادهٔ آزمایشی روی شبیه‌ساز اختصاصی `emulator-5556` اجرا کن و شبکهٔ شبیه‌ساز را قطع کن.

```powershell
node tests/e2e/android-offline.cjs
$env:ILEARN_ANDROID_BACKUP = (Resolve-Path artifacts/android-qa/android-backup.json).Path
node tests/e2e/security-android.cjs
```

مبنای میزبانی: [Blazor WebAssembly](https://learn.microsoft.com/en-us/aspnet/core/blazor/host-and-deploy/webassembly/?view=aspnetcore-10.0) و [بارگذاری محتوای داخل برنامه در Android](https://developer.android.com/develop/ui/views/layout/webapps/load-local-content).
