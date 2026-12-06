# نقشهٔ راه تسلط C# و REST API (مسیر هسته)

نسخهٔ سند: ۳.۰ · مبنای فنی: C# 14 و .NET 10

آموزشگاه ILearn بر پایهٔ مهندسی معکوس سؤالات واقعی مصاحبه‌های دات‌نت و بک‌اند طراحی شده است و شامل دو دورهٔ هسته با مجموع **۵۰ فصل** (`CSJ00..CSJ24` و `RAJ00..RAJ24`)، **۱۱۹ جلسهٔ آموزشی**، **۱۳۰ سناریوی مصاحبه**، **۲۴ پرسش تعیین سطح** و **۵۰۰ پرسش ارزیابی** است.

## مسیر `csharp-core` (`CSJ00..CSJ24` · ۲۵ فصل)

- **فاز ۰ (`CSJ00`)**: شروع از صفر — کنسول، متغیرها، پنج نوع پایه، عملگرها، شرط، حلقه، آرایه، لیست، دیکشنری (`TryGetValue`) و مدل ذهنی `class`/`Stack`/`Heap`.
- **فازهای ۱ تا ۴ (`CSJ01..CSJ24`)**: مدل حافظه (`Value`/`Reference` و `Boxing`)، `class` vs `struct` vs `record` و قرارداد `Equals`/`GetHashCode`، تغییرناپذیری `string`/`StringBuilder`/NRT، دقت مالی `decimal` و `DateTimeOffset`/`TimeProvider`، `const` vs `readonly` و `static ctor`، پارامترها و پیاده‌سازی متدها، DI و طول عمر سرویس‌ها (`Singleton`/`Scoped`/`Transient` و `Captive Dependency`)، خطا و `CancellationToken`، `Generic`ها و `Covariance`/`Contravariance`، Lambda و `Closure`، `LINQ` و اجرای تنبل (`IEnumerable` vs `IQueryable`)، سریال‌سازی `System.Text.Json`، رخدادها و نشت حافظه، همزمانی (`async`/`await`، `SemaphoreSlim`، `Channel<T>`، `ValueTask`، `Span<T>`)، الگوریتم‌ها و پرفرمنس.

## مسیر `rest-api-core` (`RAJ00..RAJ24` · ۲۵ فصل)

- **فاز ۰ (`RAJ00`)**: مبانی شبکه، کالبد HTTP، Minimal API در .NET 10، `TypedResults`، OpenAPI و تقلب‌نامهٔ نحو C# درون API.
- **فازهای ۱ تا ۴ (`RAJ01..RAJ24`)**: ۶ قید REST و طراحی URI منبع‌محور، کدهای وضعیت و `ProblemDetails` (RFC 9457)، Idempotency و هم‌زمانی خوش‌بینانه (`ETag` / `If-Match`)، صفحه‌بندی Cursor و Keyset، Middleware و ترتیب `UseCors`/`UseAuthentication`/`UseAuthorization`، اعتبارسنجی ورودی، نرخ‌گذاری (`Rate Limiting`)، کش (`OutputCache`/`HybridCache`)، احراز هویت JWT و API Key، نسخه‌بندی، Outbox/Resilience، سلامت سرویس (`HealthChecks`) و طراحی مقیاس‌پذیر بک‌اند.

هر فصل دارای آزمون تعیین سطح آغاز دوره (۱۲ سؤال با گزینهٔ «نمی‌دانم» و امکان شروع مستقیم از `CSJ00`/`RAJ00`)، آموزش مفهومی و کد قابل اجرا، تمرین هدایت‌شدهٔ ۸گانه، شبیه‌ساز مصاحبهٔ کتاب‌باز با Follow-up و Rubric (آفلاین و آنلاین) و مصاحبهٔ آزمایشی کور (Blind Mock) است.
