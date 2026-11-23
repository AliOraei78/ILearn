# نقشهٔ راه آموزشگاه بک‌اند .NET در ILearn

پیش‌فرض مسیر، ادامهٔ پروژهٔ کتابخانهٔ فصل REST API است. موجودیت‌های کتاب، نسخهٔ فیزیکی، عضو و امانت از فصل SQL شروع می‌شوند. هر فصل یک نسخهٔ قابل اجرا از همین پروژه یا یک تمرین مستقل با دادهٔ مشخص تحویل می‌دهد. شماره‌ها ترتیب تألیف و تحویل را نشان می‌دهند. پیش‌نیازهای یادگیری هر فصل جداگانه ثبت شده‌اند.

## ساخت و تحویل هر فصل

1. پیش‌نیاز، رفتار قابل مشاهده، دادهٔ ورودی و خروجی هر واحد را مشخص کن. هر جلسه یک رفتار را آموزش می‌دهد و چالش همان رفتار را می‌سنجد. ترکیب مباحث در کارگاه واحد یا پروژهٔ پایانی انجام می‌شود.
2. جلسه به ترتیب مسئله، توضیح فارسی، مثال کوچک، خروجی یا رفتار مورد انتظار، خطای رایج، خودسنجی با بازخورد و تمرین مستقل دارد. اصطلاح انگلیسی در اولین کاربرد کنار معنی فارسی می‌آید. گزینه‌های غلط از برداشت‌های رایج می‌آیند و صورت سؤال برای انتخاب پاسخ کافی است.
3. کارگاه ورودی قابل بازسازی، صورت مسئله، معیار قابل مشاهده، راهنمای تدریجی و پاسخ مرجع دارد. پاسخ‌های هم‌رفتار قابل قبول‌اند. نمونه‌ها و پروژهٔ پایانی با نسخهٔ مشخص موتور یا SDK، دستور اجرا و آزمون محلی ارائه می‌شوند.
4. محتوا به فازها و شناسه‌های پایدار تقسیم می‌شود. دادهٔ بسته‌بندی‌شده از منبع تألیف قابل بازتولید است. مسیرهای آموزش، چالش، کارگاه، ذخیره، مرور اشتباه و ادامه در وب و میزبان آفلاین بررسی می‌شوند. معیارهای تمرین و پاسخ مرجع طبق رفتار آموزشگاه نمایش داده می‌شوند. کارگاه‌های فصل‌های جدید فقط در آموزشگاه منتشر می‌شوند.
5. بازبینی هر فصل شامل تطبیق پوشش با نقشه، بازخوانی فارسی، اجرای مثال و پاسخ مرجع، آزمون جواب‌های مرزی و ناموفق، آزمون مسیر کاربر و سازگاری سیوهای قبلی است. موارد قابل بازتولید همراه دستور و نتیجه در گزارش فصل می‌آیند. پس از تحویل هر فصل، تأیید کاربر شرط شروع پیاده‌سازی فصل بعد است.

پیش از تألیف هر فصل، برای شناسه‌های همان فصل جدولی با هدف واحد، پیش‌نیاز مستقیم، جلسه‌ها، چالش هر جلسه و نتیجهٔ قابل اندازه‌گیری کارگاه ثبت می‌شود. پیش از تحویل، هر ردیف جدول با شناسهٔ واقعی محتوای برنامه و نتیجهٔ آزمون تطبیق داده می‌شود. برای فصل ۳، شناسه‌های جدول زیر شناسه‌های واقعی برنامه‌اند.

## ۱. C# و ۲. ASP.NET Core Web API · موجود

مسیر C# پایهٔ زبان، OOP، async، تست واحد و طراحی را پوشش می‌دهد. مسیر REST API قرارداد HTTP، DI، EF Core با SQLite، امنیت مقدماتی، آزمون HTTP و پروژهٔ پایانی کتابخانه را اضافه می‌کند. در فصل‌های بعد برای این مفاهیم از تمرین تکمیلی و ارجاع به واحد موجود استفاده می‌شود.

[نقشهٔ C#](csharp-mastery-roadmap.md) · مسیر REST API از `API001` آغاز می‌شود و در دیتابیس محتوا نگهداری می‌شود.

## ۳. مبانی SQL

پیش‌نیاز آموزشی ندارد. مثال‌ها از زیرمجموعهٔ مشترک SQL استفاده می‌کنند. SQLite محیط سبک اجرای مرجع است و تنظیمات مخصوص آن از خود درس مشخص می‌شوند. نوع‌دهی، ترتیب `NULL`، Collation و عملیات DDL در موتورهای مختلف قواعد اجرایی خودشان را دارند. فصل‌های ۴ و ۵ این تفاوت‌ها را با موتور اصلی تمرین می‌دهند.

| فاز | واحدهای اتمیک و خروجی کارگاه |
| --- | --- |
| مدل و خواندن | SQL001 مدل کتاب و نسخه و خواندن جدول، SQL002 انتخاب ستون و نام مستعار، SQL003 فیلتر و منطق شرط، SQL004 `NULL` و منطق سه‌ارزشی، SQL005 مرتب‌سازی پایدار و `DISTINCT` |
| شکل‌دهی نتیجه | SQL006 `IN` و `BETWEEN`، SQL007 الگو و فرار در `LIKE`، SQL008 `CASE` و `COALESCE`، SQL009 عبارت و تبدیل نوع، SQL010 توابع متنی و قرارداد تاریخ |
| اتصال جدول‌ها | SQL011 `INNER JOIN`، SQL012 `LEFT JOIN`، SQL013 رابطهٔ چندبه‌چند، SQL014 Self Join و Cross Join |
| گزارش | SQL015 `COUNT` و رفتار `NULL`، SQL016 `SUM` و `AVG` و `MIN/MAX`، SQL017 `GROUP BY`، SQL018 `HAVING`، SQL019 جلوگیری از شمارش مضاعف |
| ترکیب پرس‌وجو | SQL020 زیرپرس‌وجو و خروجی تک‌مقداری، SQL021 `EXISTS` و `NOT EXISTS`، SQL022 `UNION` و `INTERSECT` و `EXCEPT`، SQL023 CTE و View، SQL024 توابع پنجره و رتبه‌بندی |
| طراحی و تغییر داده | SQL025 نوع، `CREATE TABLE` و کلید اصلی، SQL026 `NOT NULL` و `CHECK` و `DEFAULT`، SQL027 `UNIQUE` و کلید خارجی، SQL028 رابطه و نرمال‌سازی، SQL029 `INSERT` و `UPDATE` و `DELETE` |
| صحت و کارایی | SQL030 `COMMIT` و `ROLLBACK`، SQL031 `SAVEPOINT` و مفهوم جداسازی، SQL032 ایندکس و مشاهدهٔ پلن، SQL033 پارامتر و مرز مجوز |
| پروژهٔ کتابخانه | SQL034 اسکیمای معتبر و seed، SQL035 گزارش امانت و کنترل ردیف‌های مرزی، SQL036 ثبت اتمیک امانت و اثبات درستی |

**معیار تحویل**

سناریوی تکرارشونده از دیتابیس خالی، کلید خارجی و قید معتبر، گزارش با عضو بدون امانت و امانت باز، ترتیب پایدار، و بازگشت به وضعیت اولیه پس از شکست ثبت امانت. پاسخ‌های مرجع به خروجی، وضعیت داده یا خطای مشخص متصل می‌شوند. [آموزش SQL در PostgreSQL](https://www.postgresql.org/docs/current/tutorial-sql.html) · [زبان SQL](https://www.postgresql.org/docs/current/sql.html) · [SQLite](https://www.sqlite.org/lang.html)

## ۴. PostgreSQL

پیش‌نیاز ۳. کارگاه‌ها با دیتابیس تمرینی و Compose محلی اجرا می‌شوند و محتوای آن‌ها در جدول‌های PostgreSQL ذخیره می‌شود.

| فاز | واحدهای اتمیک |
| --- | --- |
| اتصال و مدل | PG01 اتصال و `psql`، PG02 database/schema و `search_path`، PG03 Identity و Sequence، PG04 `numeric` و `uuid` و `boolean`، PG05 `date` و `timestamptz`، PG06 تغییر سازگار schema |
| پرس‌وجو و نوشتن | PG07 صفحه‌بندی پایدار و keyset، PG08 `RETURNING`، PG09 `ON CONFLICT`، PG10 `DISTINCT ON` و `LATERAL`، PG11 `JSONB`، PG12 آرایه و جست‌وجوی متنی، PG13 CTE بازگشتی |
| هم‌زمانی | PG14 MVCC و snapshot، PG15 isolation و retry، PG16 قفل ردیف و deadlock، PG17 قید یا ایندکس جزئی برای امانت باز |
| کارایی و بهره‌برداری | PG18 خواندن `EXPLAIN (ANALYZE, BUFFERS)` روی دادهٔ تمرینی، PG19 B-tree و ترکیبی و جزئی، PG20 GIN، PG21 آمار و `VACUUM`، PG22 اتصال و pool، PG23 نقش و GRANT و backup/restore |
| برنامه‌نویسی و تحویل | PG24 تابع و رویه، PG25 شرط و مدیریت خطا در PL/pgSQL، PG26 Trigger و پیامدهای پنهان، PG27 تحویل اسکیمای کتابخانه با کاربر کم‌اختیار و آزمون رقابت |

**معیار تحویل**

ساخت از صفر، restore در دیتابیس جدا، دو نشست هم‌زمان، پلن ثبت‌شده پیش و پس از ایندکس، و اثبات رد عملیات خارج از مجوز. [مستندات PostgreSQL](https://www.postgresql.org/docs/current/)

## ۵. SQL Server / T-SQL

پیش‌نیاز ۳. مسیر یادگیری موازی PostgreSQL است. همان داده و چند قرارداد مشترک دوباره استفاده می‌شوند تا تفاوت موتور قابل مشاهده باشد.

| فاز | واحدهای اتمیک |
| --- | --- |
| محیط و مدل | TSQL01 اتصال با ابزار SQL Server، TSQL02 schema و `dbo`، TSQL03 نوع‌ها و Collation، TSQL04 `IDENTITY` و `SEQUENCE`، TSQL05 DDL و قیدها |
| پرس‌وجو و برنامه‌نویسی | TSQL06 `TOP` و صفحه‌بندی، TSQL07 `OUTPUT`، TSQL08 `APPLY`، TSQL09 `#temp` و متغیر جدولی، TSQL10 Batch و متغیر و SQL پارامتری، TSQL11 تابع و رویه، TSQL12 `TRY/CATCH` و `THROW` |
| رفتار موتور | TSQL13 `XACT_STATE` و `XACT_ABORT`، TSQL14 قفل و isolation، TSQL15 clustered/nonclustered و filtered index، TSQL16 پلن اجرا و آمار I/O، TSQL17 نقش و مجوز و پشتیبان |
| تحویل | TSQL18 انتقال schema و گزارش کتابخانه، TSQL19 اثبات صحت رویهٔ امانت با دو نشست |

**معیار تحویل**

دادهٔ مرجع و گزارش هم‌معنا با فصل ۴، rollback پس از خطا، و مقایسهٔ مستند syntax، نوع‌ها و رفتار هم‌زمانی. [مرجع Transact-SQL](https://learn.microsoft.com/en-us/sql/t-sql/language-reference)

## ۶. EF Core، تست داده و Dapper

پیش‌نیاز ۲ و ۴. فصل ۵ امکان تکرار آزمایش با SQL Server را می‌دهد.

- **نگاشت و تغییر طرح.** EF01 `DbContext` و عمر scoped، EF02 provider و تنظیم اتصال، EF03 نگاشت نوع و قید، EF04 رابطه و رفتار حذف، EF05 migration اولیه و seed، EF06 migration تغییر طرح با حفظ داده.
- **پرس‌وجو.** EF07 ترجمهٔ LINQ و SQL تولیدی، EF08 projection و tracking، EF09 بارگذاری رابطه و N+1، EF10 فیلتر و صفحه‌بندی پایدار، EF11 بررسی پلن و هزینه.
- **صحت.** EF12 واحد کار و تراکنش، EF13 concurrency token و حل تعارض، EF14 قید یکتا و نگاشت خطا، EF15 تست واحد قانون دامنه با xUnit و fake، EF16 تست‌اول با چرخهٔ red/green/refactor، EF17 fixture دیتابیس واقعی و `WebApplicationFactory`، EF18 رقابت دو درخواست و بازآزمایی رگرسیون. Moq در تمرین کنترل رفتار یک وابستگی معرفی می‌شود.
- **Dapper.** EF19 اجرای SQL پارامتری و نگاشت DTO، EF20 مدیریت اتصال و تراکنش مشترک، EF21 مقایسه با projection در EF Core روی داده و نتیجهٔ یکسان، EF22 تحویل API کتابخانه با migration و تست.

**معیار تحویل**

migration روی دادهٔ قبلی، صحت در دیتابیس PostgreSQL، تست مالکیت داده و رقابت امانت، و مقایسهٔ مستند دو Query. [آزمون EF Core](https://learn.microsoft.com/en-us/ef/core/testing/) · [کارایی پرس‌وجو](https://learn.microsoft.com/en-us/ef/core/performance/efficient-querying)

## ۷. احراز هویت و مجوز

پیش‌نیاز ۲ و ۶. مثال‌های توسعه با هویت کنترل‌شده و تست محلی پیش می‌روند.

- AUTH01 تفکیک authentication و authorization، AUTH02 Identity و ذخیرهٔ حساب، AUTH03 تفاوت cookie و bearer، AUTH04 OAuth 2.0 و OpenID Connect از دید مصرف‌کنندهٔ API، AUTH05 اعتبارسنجی امضا و issuer و audience و انقضای JWT، AUTH06 چرخش کلید و مدیریت راز، AUTH07 claim و role و policy، AUTH08 مجوز مالکیت امانت، AUTH09 `401/403` و تست مرزی، AUTH10 logout و لغو نشست یا توکن با قرارداد روشن، AUTH11 لاگ امن و تحویل سناریوی عضو و کتابدار.

**معیار تحویل**

آزمون ناشناس، عضو مالک، عضو دیگر، کتابدار و توکن نامعتبر یا منقضی. [امنیت ASP.NET Core](https://learn.microsoft.com/en-us/aspnet/core/security/)

## ۸. Docker، Compose و CI/CD

پیش‌نیاز ۲ و ۶. آشنایی با Compose از فصل ۴ و اجرای خودکار تست از اولین مجموعهٔ تست تکرارپذیر شروع می‌شود.

- OPS01 image/container و build چندمرحله‌ای، OPS02 اجرای non-root و config محیطی، OPS03 Compose و شبکه و حجم داده، OPS04 readiness و health check، OPS05 اجرا و پاکسازی دیتابیس تست، OPS06 CI ساخت و آزمون، OPS07 انتشار image و نسخه‌گذاری، OPS08 مهاجرت schema هنگام تحویل، OPS09 محیط staging و rollout/rollback، OPS10 خروجی استقرار قابل بازیابی. GitHub Actions مسیر نمونه است. GitLab CI نگاشت اختیاری همان مراحل است.

**معیار تحویل**

نصب از محیط خالی، اجرای pipeline، حفظ داده در بازآغاز، توقف انتشار پس از تست ناموفق و بازگشت تمرینی به نسخهٔ قبلی. [Docker Compose](https://docs.docker.com/compose/) · [GitHub Actions](https://docs.github.com/en/actions)

## ۹. معماری، الگوهای طراحی و DI

پیش‌نیاز ۲ و ۶. پروژه از یک برنامهٔ قابل اجرا شروع می‌شود. مرور سه خانوادهٔ GoF و نمونه‌های پایه به واحدهای R116 تا R118 ارجاع دارد. کارگاه این فصل الگوها را در قابلیت رزرو و وابستگی‌های آن به کار می‌برد. [الگوها در مسیر C#](csharp-mastery-roadmap.md)

- ARC01 ترسیم وابستگی و تشخیص تغییر پراکنده، ARC02 مرز ماژول و قرارداد داخلی، ARC03 Clean و قانون جهت وابستگی، ARC04 Onion و جای مدل دامنه، ARC05 Vertical Slice در قابلیت رزرو، ARC06 composition root و lifetime در DI، ARC07 Strategy و Factory در مسئلهٔ واقعی، ARC08 Adapter و Decorator و Observer، ARC09 هزینهٔ abstraction و انتخاب ساده‌تر، ARC10 بازآرایی مرحله‌ای با تست رگرسیون و ثبت تصمیم معماری.

**معیار تحویل**

یک قابلیت رزرو قبل و بعد از بازآرایی قرارداد یکسان داشته باشد، و تغییر یک قاعده به ماژول‌های بی‌ربط سرایت نکند. [معماری برنامه‌های وب .NET](https://learn.microsoft.com/en-us/dotnet/architecture/modern-web-apps-azure/)

## ۱۰. DDD، CQRS و MediatR

پیش‌نیاز ۹. قواعد دامنهٔ امانت و رزرو ورودی تمرین‌اند.

- DOM01 زبان مشترک و مثال قواعد، DOM02 زیردامنه و Bounded Context، DOM03 Entity و Value Object، DOM04 Aggregate و invariant، DOM05 مرز تراکنش و repository دامنه، DOM06 رویداد دامنه و تست، DOM07 جداسازی command/query در یک دیتابیس، DOM08 مدل خواندن و سازگاری با تأخیر در صورت نیاز، DOM09 پیاده‌سازی همان قابلیت با handler ساده و سپس MediatR، DOM10 تحویل رزرو با دو مدل قابل آزمون.

**معیار تحویل**

قواعد با تست واحد مستقل از ASP.NET Core اجرا شوند و اثر انتخاب مدل خواندن روی قرارداد و سازگاری داده قابل مشاهده باشد. [DDD در .NET](https://learn.microsoft.com/en-us/dotnet/architecture/microservices/microservice-ddd-cqrs-patterns/microservice-domain-model) · [CQRS](https://learn.microsoft.com/en-us/azure/architecture/patterns/cqrs)

## ۱۱. Redis و کش

پیش‌نیاز ۶ و ۸.

- RED01 اندازه‌گیری قبل از کش، RED02 نوع داده و کلید، RED03 cache-aside و TTL، RED04 ابطال کش بعد از تغییر، RED05 پاسخ با Redis قطع و مرز timeout، RED06 cache stampede و هم‌زمانی، RED07 حافظه و eviction و سنجش hit rate، RED08 تحویل کش کاتالوگ با دادهٔ تازه پس از تغییر.

**معیار تحویل**

پاسخ کاتالوگ در حالت hit، miss، تغییر کتاب و قطع Redis بررسی شود. [Redis](https://redis.io/docs/latest/)

## ۱۲. پیام‌رسانی با RabbitMQ و Kafka

پیش‌نیاز ۸ و ۱۰. RabbitMQ مسیر اصلی اعلان است. Kafka یک کارگاه جدا برای جریان قابل بازخوانی رویدادها دارد.

- MSG01 قرارداد پیام و نسخه، MSG02 exchange و routing و queue، MSG03 publish confirm و ack، MSG04 retry و dead-letter، MSG05 idempotency و مصرف دوباره، MSG06 outbox و انتشار پس از commit، MSG07 tracing و پایش صف، MSG08 تحویل اعلان امانت با بازپخش خطا، MSG09 topic/partition و offset در Kafka، MSG10 گروه مصرف‌کننده و بازخوانی جریان، MSG11 سیاست نگهداری و آزمون ترتیب در یک partition.

**معیار تحویل**

هیچ اعلان ثبت‌شده‌ای با قطع موقت broker گم نشود و تکرار پیام اثر دوم ایجاد نکند. کارگاه Kafka ترتیب را در محدودهٔ partition می‌سنجد. [RabbitMQ](https://www.rabbitmq.com/docs) · [Apache Kafka](https://kafka.apache.org/documentation/)

## ۱۳. میکروسرویس و ارتباط سرویس‌ها

پیش‌نیاز ۸، ۹ و ۱۲.

- MS01 دلیل و هزینهٔ جداسازی ماژول اعلان، MS02 قرارداد و مالکیت داده، MS03 استخراج و استقرار مستقل، MS04 ارتباط HTTP و deadline، MS05 retry و idempotency در مرز شبکه، MS06 سازگاری نهایی و جبران، MS07 آزمون قرارداد و یکپارچگی، MS08 trace و مشاهدهٔ شکست، MS09 schema و client/server در gRPC، MS10 deadline و streaming و سازگاری قرارداد gRPC، MS11 تحویل سرویس اعلان با خرابی کنترل‌شده.

**معیار تحویل**

دو استقرار مستقل، ثبت امانت هنگام قطع اعلان، بازیابی بعد از بازگشت سرویس، و تشخیص خطا از trace. [معماری میکروسرویس .NET](https://learn.microsoft.com/en-us/dotnet/architecture/microservices/) · [gRPC در .NET](https://learn.microsoft.com/en-us/aspnet/core/grpc/)

## ۱۴. SignalR و ارتباط زنده

پیش‌نیاز ۲ و ۷.

- LIVE01 Hub و پیام تایپ‌شده، LIVE02 اتصال و reconnect، LIVE03 کاربر و گروه و مجوز، LIVE04 بازیابی وضعیت پس از قطع، LIVE05 scale-out و مشاهدهٔ اتصال، LIVE06 تحویل اعلان امانت در صفحهٔ عضو.

**معیار تحویل**

دو کاربر اعلان شخصی همدیگر را دریافت نکنند و وضعیت پس از قطع و اتصال مجدد از API بازیابی شود. [ASP.NET Core SignalR](https://learn.microsoft.com/en-us/aspnet/core/signalr/introduction)

## ۱۵. NoSQL، MongoDB و Elasticsearch

پیش‌نیاز ۳ و ۶. هر کارگاه یک مدل داده و الگوی دسترسی مستقل دارد.

- DATA01 الگوهای document، key-value و search با یک نمونه از هرکدام، DATA02 طراحی سند و انتخاب embed/reference در MongoDB، DATA03 Query و aggregation، DATA04 ایندکس و `explain`، DATA05 قواعد سازگاری و تراکنش، DATA06 نسخهٔ سند و مهاجرت، DATA07 تحویل کاتالوگ سندی.
- SEARCH01 index و mapping، SEARCH02 analyzer و کیفیت جست‌وجوی فارسی، SEARCH03 فیلتر و امتیازدهی، SEARCH04 همگام‌سازی و بازسازی ایندکس، SEARCH05 ارزیابی رتبه و تأخیر داده، SEARCH06 تحویل جست‌وجوی کاتالوگ. تحلیل لاگ در فصل بهره‌برداری تمرین می‌شود.

**معیار تحویل**

تست چند الگوی دسترسی کاتالوگ، query فارسی با نتایج مورد انتظار، و بازسازی ایندکس از دادهٔ مرجع. [MongoDB](https://www.mongodb.com/docs/manual/data-modeling/) · [Elasticsearch](https://www.elastic.co/docs/solutions/search)

## ۱۶. بهره‌برداری پیشرفته

پیش‌نیاز ۸ و ۱۳. لاگ، متریک و Trace از فصل ۲ شروع شده‌اند.

- RUN01 log/metric/trace و correlation، RUN02 SLI/SLO و هشدار قابل اقدام، RUN03 داشبورد و تحلیل یک قطعی، RUN04 Deployment و Service در Kubernetes، RUN05 config و secret و probe، RUN06 rollout و rollback و مقیاس، RUN07 Terraform plan/state و تغییر تکرارپذیر، RUN08 کنترل drift و محیط‌ها، RUN09 سناریوی بازیابی از قطعی با runbook.

**معیار تحویل**

rollout و rollback در محیط تمرینی، بررسی plan قبل از اعمال، و یافتن منشأ قطعی با دادهٔ قابل مشاهده. [Kubernetes](https://kubernetes.io/docs/home/) · [Terraform](https://developer.hashicorp.com/terraform/docs) · [OpenTelemetry](https://opentelemetry.io/docs/)

## ۱۷. همکاری تیمی و مسیرهای انتخابی

- **Scrum/Agile و Jira.** TEAM01 هدف محصول و backlog، TEAM02 برش کار و معیار پذیرش، TEAM03 برنامه‌ریزی و بازبینی، TEAM04 retrospective، TEAM05 گردش کار همان پروژه در Jira. تمرین‌های تیمی می‌توانند از پروژهٔ اول همراه یادگیرنده باشند.
- **Angular.** UI01 اتصال typed به API، UI02 فرم و خطای اعتبارسنجی، UI03 جریان هویت، UI04 کارگاه رابط کتابخانه. پیش‌نیاز ۲ و ۷.
- **Figma.** UX01 جریان رزرو، UX02 نمونهٔ قابل کلیک و بازخورد، UX03 تحویل رفتار صفحه به توسعه‌دهنده. پیش‌نیاز، قرارداد قابلیت در فصل ۲.
- **Stimulsoft / FastReport.** RPT01 مدل دادهٔ گزارش، RPT02 پارامتر و گروه‌بندی، RPT03 خروجی PDF و صحت اعداد و متن فارسی. یکی ابزار کارگاه و دیگری تمرین مقایسه است. پیش‌نیاز ۳ و ۶.

**معیار تحویل**

یک قابلیت با معیار پذیرش روشن در backlog، یک جریان رزرو قابل بررسی، و گزارش خروجی با دادهٔ قابل تطبیق.
