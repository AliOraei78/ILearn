# ILearn برای Android

نسخهٔ ۱.۰.۲ نمایش فارسی و کد، انتخاب‌گرهای جست‌وجوپذیر، تمرین‌های مرحله‌ای و ارزیابی مطابق پاسخ مرجع را با وب مشترک دارد. محدودسازی شبکه و runtime وصله‌شدهٔ 10.0.14 حفظ شده‌اند. [راهنمای امنیت](../docs/SECURITY.md).

پروفایل، درس‌ها، پاسخ‌های مرجع و پیشرفت روی دستگاه‌اند. ساخت پروفایل به ایمیل، حساب وب، سرور یا PostgreSQL نیاز ندارد. سیو اندروید از حساب وب مستقل است.

هوش مصنوعی حذف نشده است: داوری آموزشگاه، کُد روم و مصاحبه و توضیح ساده‌تر پاسخ مرجع حفظ شده‌اند. برای این کارها اینترنت و کلید شخصی OpenRouter لازم است. کلید را از «پروفایل من، هوش مصنوعی» وارد کن. فقط مدل ثابت `nvidia/nemotron-3.5-super-vl:free` استفاده می‌شود؛ fallback غیرفعال و سقف قیمت هر درخواست صفر است. خطای سرویس یا نبود اینترنت پاسخ نوشته‌شده را حذف نمی‌کند. پاسخ‌نامه و ثبت شخصی بدون اینترنت در دسترس‌اند؛ کد کاربر اجرا نمی‌شود.

کلید در APK تعبیه نشده و کلید سرور وب خوانده نمی‌شود. در اندروید با AES/GCM و Android Keystore رمز می‌شود. پشتیبان شامل کلید نیست. نمایش مرورگری برای بررسی، کلید را فقط در sessionStorage نگه می‌دارد.

## نصب و پشتیبان

خروجی نهایی `artifacts/ILearn-offline.apk` است؛ Android 9 یا جدیدتر و Android System WebView به‌روز لازم است. APK امضاشده برای معماری‌های مختلف یکسان است. نسخهٔ `ILearn-offline-qa.apk` فقط برای آزمایش است و خروجی تحویل نیست.

پس از نصب، نام و کاراکتر را انتخاب کن. پیش از حذف برنامه یا پاک‌کردن داده‌ها، از پروفایل فایل پشتیبان بگیر. بازیابی فایل بعد از تأیید، سیو فعلی را جایگزین می‌کند. انتخاب و ذخیرهٔ فایل با فایل‌گیر استاندارد Android انجام می‌شود؛ مجوز عمومی حافظه لازم نیست.

## ساخت

رابط WebAssembly از مؤلفه‌های Razor و قواعد یادگیری نسخهٔ وب استفاده می‌کند. اسکریپت ساخت، بستهٔ محتوا را از PostgreSQL می‌گیرد. برنامه در اولین اجرا آن را از دارایی محلی APK وارد IndexedDB می‌کند. اجرای بعدی محتوا و سیو را از IndexedDB می‌خواند. فقط درخواست AI به نشانی ثابت OpenRouter از برنامه خارج می‌شود و پیوند منابع با تأیید در مرورگر دستگاه باز می‌شود.

ابزارهای لازم: SDK وصله‌شدهٔ .NET 10 با runtime حداقل 10.0.14 و `wasm-tools`، JDK، Android SDK Platform 34 و Build Tools 35.0.0. Gradle، MAUI و وابستگی Android خارجی استفاده نشده‌اند.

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

تست مرورگر به Playwright نیاز دارد. مسیر نصب را با `PLAYWRIGHT_MODULE` تعیین کن. تست نسخهٔ آفلاین ذخیرهٔ جلسه، پاسخ‌نامه، آزمون مستقل و ادامهٔ یادگیری در حالت قطع دسترسی به بستهٔ محتوا را بررسی می‌کند. اسکریپت `tests/e2e/security-android.cjs` بررسی امنیتی بستهٔ Android را اجرا می‌کند.

مبنای میزبانی: [Blazor WebAssembly](https://learn.microsoft.com/en-us/aspnet/core/blazor/host-and-deploy/webassembly/?view=aspnetcore-10.0) و [بارگذاری محتوای داخل برنامه در Android](https://developer.android.com/develop/ui/views/layout/webapps/load-local-content).
