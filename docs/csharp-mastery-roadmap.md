# نقشهٔ راه تسلط C# و REST API (مسیر هسته)

نسخهٔ سند: ۴.۰ · مبنای فنی: C# 14 و .NET 10

آموزشگاه ILearn بر پایهٔ مهندسی معکوس سؤالات واقعی مصاحبه‌های دات‌نت و بک‌اند طراحی شده است و شامل دو دورهٔ هسته با مجموع **۵۲ فصل** (`CSJ00..CSJ26` و `RAJ00..RAJ24`)، **۱۲۳ جلسهٔ تدریس**، **۱۳۴ آزمایشگاه عملی `PracticalLab`** (تک‌مفهومی و مبتنی بر چرخهٔ کامل ۵‌مرحله‌ای `PRIMM` همراه با مخزن آمادهٔ اجرای `samples/ShopCore`)، **۱۳۶ سناریوی مصاحبه** و مسیر ارزیابی **بسته‌کتاب (Closed-Book)** است.

## مسیر `csharp-core` (`CSJ00..CSJ26` · ۲۷ فصل)

- **فاز ۰ (`CSJ00`)**: شروع از صفر — کنسول، متغیرها، پنج نوع پایه، عملگرها، شرط، حلقه، آرایه، لیست، دیکشنری (`TryGetValue`) و مدل ذهنی `class`/`Stack`/`Heap`.
- **فازهای ۱ تا ۴ (`CSJ01..CSJ26`)**: مدل حافظه (`Value`/`Reference` و `Boxing`)، `class` vs `struct` vs `record`، `[Flags]` و `MemberwiseClone`، تغییرناپذیری `string`/`StringBuilder`/NRT/`ReDoS`، دقت مالی `decimal` و `TimeProvider`، `checked`/`unchecked`، `const` vs `readonly`، `interface`/`abstract`/`Indexer`، DI و `IOptions`/`IOptionsSnapshot`/`IOptionsMonitor`، خطا و `CancellationToken`، `Generic`ها، Lambda و `Predicate`/`Closure`، `LINQ` و اجرای تنبل، `EF Core` (ایندکس `Clustered`/`Non-Clustered`، `RightJoin`، `Named Query Filters`)، همزمانی (`async`/`await`، `ExecutionContext`، `TaskCompletionSource`، `Channel<T>`، `ValueTask`، `Span<T>`، C# 14 `field`/`extension`)، تست‌نویسی حرفه‌ای (`CSJ25`: xUnit، `FakeTimeProvider`، `Moq`/`NSubstitute`، `TDD`) و کدنویسی زنده و الگوهای طراحی (`CSJ26`: `TwoSum`، `Stack`، `PriorityQueue`، `Decorator`، `Factory`، `CQRS`/`MediatR`).

## مسیر `rest-api-core` (`RAJ00..RAJ24` · ۲۵ فصل)

- **فاز ۰ (`RAJ00`)**: مبانی شبکه، کالبد HTTP، Minimal API در .NET 10، `TypedResults`، OpenAPI و تقلب‌نامهٔ نحو C# درون API.
- **فازهای ۱ تا ۴ (`RAJ01..RAJ24`)**: ۶ قید REST و طراحی URI منبع‌محور، کدهای وضعیت و `ProblemDetails` (RFC 9457)، Idempotency و هم‌زمانی خوش‌بینانه (`ETag` / `If-Match`)، صفحه‌بندی Cursor و Keyset، Middleware و ترتیب `UseCors`/`UseAuthentication`/`UseAuthorization`، اعتبارسنجی ورودی، نرخ‌گذاری (`Rate Limiting`)، کش (`OutputCache`/`HybridCache`)، احراز هویت JWT و API Key، نسخه‌بندی، Outbox/Resilience، سلامت سرویس (`HealthChecks`) و طراحی مقیاس‌پذیر بک‌اند.

## معماری Modular v4 و چرخهٔ یادگیری هر فصل

- **تنظیم مسیر آغاز دوره (Self-Check Matrix)**: بدون پرسش‌های چهارگزینه‌ای؛ فراگیر در یک جدول برای هر فصل بین «یادگیری کامل»، «عبور سریع با مصاحبهٔ Test-Out» یا «Skip (بلد هستم)» انتخاب می‌کند و امکان شروع مستقیم از `CSJ00`/`RAJ00` نیز وجود دارد.
- **چرخهٔ ماژولار هر فصل**: معارفهٔ فصل (`ChapterBriefing` با پرسش مرکزی و تصویر بزرگ) -> درس‌های فشردهٔ درهم‌تنیده با آزمایشگاه‌های عملی `PracticalLab` (در سطوح `MicroLab` و `CrisisLab` با دروازهٔ قفل‌شدهٔ `PRIMM Predict`، نمایش مستقیم تست‌های پذیرش در مرحلهٔ `Modify`، راهنمای اجرای محلی روی مخزن `ShopCore` و ذخیرهٔ پیوستهٔ چک‌پوینت) -> شبیه‌ساز مصاحبهٔ **بسته‌کتاب (Closed-Book)** با پرسش‌های پیگیری، Rubric وزن‌دار (آفلاین و AI)، جریمهٔ Red Flag، و بازتوزیع جبرانی دقیق روی بخش و آزمایشگاه معیار ردشده -> مرور فاصله‌دار (`+۳ / +۱۰ / +۲۵ / +۶۰` روز) و مصاحبهٔ آزمایشی کور (Blind Mock).
