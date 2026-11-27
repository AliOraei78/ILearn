# نقشهٔ راه آموزشگاه بک‌اند .NET در ILearn

پیش‌فرض مسیر، ادامهٔ پروژهٔ کتابخانهٔ فصل REST API است. موجودیت‌های کتاب، نسخهٔ فیزیکی، عضو و امانت از فصل SQL شروع می‌شوند. هر فصل یک نسخهٔ قابل اجرا از همین پروژه یا یک تمرین مستقل با دادهٔ مشخص تحویل می‌دهد. شماره‌ها ترتیب تألیف و تحویل را نشان می‌دهند و پیش‌نیازهای یادگیری در گراف DAG بین فصل‌ها ثبت شده‌اند.

## نقشهٔ راه کلان ۲۵گانهٔ بک‌اند .NET

| گام | دوره / مهارت | وضعیت | پیش‌نیاز اصلی در DAG |
| :---: | --- | :---: | --- |
| ۱ | C# جامع (مبانی، OOP، Async/Await، CLR و اصول طراحی) | ✅ موجود (`R001..R123` · ۱۲۳ فصل) | ندارد |
| ۲ | Git و GitHub حرفه‌ای (معماری DAG، Merge/Rebase، Reflog، Bisect و امنیت .NET) | ✅ تکمیل (`GIT01..GIT20` · ۲۰ فصل) | ندارد |
| ۳ | مبانی SQL | ✅ موجود (`SQL001..SQL036` · ۴۰ فصل) | ندارد |
| ۴ | REST API (ASP.NET Core Web API) | ✅ موجود (`API001..API042` · ۴۶ فصل) | مسیر C# (`R020`) |
| ۵ | PostgreSQL | ✅ موجود (`PG01..PG27` · ۳۲ فصل) | `SQL036` |
| ۶ | SQL Server و T-SQL | ✅ تکمیل (`TSQL01..TSQL30` · ۳۴ فصل) | `SQL036` (موازی با PostgreSQL) |
| ۷ | Entity Framework Core | ✅ تکمیل (`EF01..EF30` · ۳۳ فصل) | `API042` و `SQL036` (آزمون هم‌زمان روی PostgreSQL و SQL Server) |
| ۸ | Dapper و انتخاب ابزار داده (EF Core در برابر Dapper) | ✅ تکمیل (`DAP01..DAP18` · ۲۰ فصل) | `SQL036` و `API042` (`EF30` برای فصل‌های ترکیب با EF) |
| ۹ | Docker و Docker Compose | ✅ تکمیل (`DOC01..DOC20` · ۲۰ فصل) | گام ۴ (`API042`) و ۷ (`EF30`) |
| ۱۰ | احراز هویت و مجوز (Identity + JWT + Policy + OAuth2/OIDC) | ✅ تکمیل (`AUTH01..AUTH22` · ۲۵ فصل) | گام ۴ (`API042`) و ۷ (`EF30`) |
| ۱۱ | DI پیشرفته، تست‌نویسی جامع (xUnit، Moq/Fake، Integration/Testcontainers) و TDD | ✅ تکمیل (`TST01..TST20` · ۲۰ فصل) | گام ۷ (`EF30`) و ۹ (`DOC20`) |
| ۱۲ | الگوهای طراحی کاربردی .NET و معماری (Clean، Onion، Vertical Slice، Modular Monolith) | ✅ تکمیل (`ARC01..ARC20` · ۲۰ فصل) | گام ۱۱ (`TST20`) |
| ۱۳ | CQRS (خالص و با MediatR + Pipeline Behaviors) | ⏳ در صف | گام ۱۲ |
| ۱۴ | Domain-Driven Design (DDD) | ⏳ در صف | گام ۱۲ و ۱۳ |
| ۱۵ | Redis و استراتژی‌های کشینگ (Cache-Aside، HybridCache، Stampede، Rate Limit) | ⏳ در صف | گام ۷ و ۹ |
| ۱۶ | پیام‌رسانی و معماری رویدادمحور (RabbitMQ + Kafka + Outbox + Idempotency) | ⏳ در صف | گام ۹ و ۱۴ |
| ۱۷ | معماری میکروسرویس (Resilience/Polly، Saga، Contract Testing، OpenTelemetry) | ⏳ در صف | گام ۹، ۱۲ و ۱۶ |
| ۱۸ | gRPC | ⏳ در صف | گام ۱۷ |
| ۱۹ | SignalR و ارتباط زنده (WebSockets + Redis Backplane) | ⏳ در صف | گام ۴، ۱۰ و ۱۵ |
| ۲۰ | CI/CD (GitHub Actions و معادل GitLab CI) | ⏳ در صف | گام ۲، ۹ و ۱۱ |
| ۲۱ | مبانی NoSQL و MongoDB | ⏳ در صف | گام ۳ و ۷ |
| ۲۲ | Elasticsearch (جست‌وجوی فارسی، Analyzer و همگام‌سازی) | ⏳ در صف | گام ۳ و ۹ |
| ۲۳ | DevOps و Observability پیشرفته (Kubernetes، Terraform، Monitoring/SLO) | ⏳ در صف | گام ۱۷ و ۲۰ |
| ۲۴ | همکاری تیمی (Scrum/Agile + Git Flow + Jira) | ⏳ در صف | گام ۲ (`GIT20`) |
| ۲۵ | مسیرهای انتخابی (Angular / Figma / Stimulsoft & FastReport) | ⏳ اختیاری | وابسته به شاخه |

## ساخت و تحویل هر فصل

1. پیش‌نیاز، رفتار قابل مشاهده، دادهٔ ورودی و خروجی هر واحد را مشخص کن. هر جلسه یک رفتار را آموزش می‌دهد و چالش همان رفتار را می‌سنجد. ترکیب مباحث در کارگاه واحد یا پروژهٔ پایانی انجام می‌شود.
2. جلسه به ترتیب مسئله، توضیح فارسی، مثال کوچک، خروجی یا رفتار مورد انتظار، خطای رایج، خودسنجی با بازخورد و تمرین مستقل دارد. اصطلاح انگلیسی در اولین کاربرد کنار معنی فارسی می‌آید. گزینه‌های غلط از برداشت‌های رایج می‌آیند و صورت سؤال برای انتخاب پاسخ کافی است.
3. کارگاه ورودی قابل بازسازی، صورت مسئله، معیار قابل مشاهده، راهنمای تدریجی و پاسخ مرجع دارد. پاسخ‌های هم‌رفتار قابل قبول‌اند. نمونه‌ها و پروژهٔ پایانی با نسخهٔ مشخص موتور یا SDK، دستور اجرا و آزمون محلی ارائه می‌شوند.
4. محتوا به فازها و شناسه‌های پایدار تقسیم می‌شود. دادهٔ بسته‌بندی‌شده از منبع تألیف قابل بازتولید است. مسیرهای آموزش، چالش، کارگاه، ذخیره، مرور اشتباه و ادامه در وب و میزبان آفلاین بررسی می‌شوند. معیارهای تمرین و پاسخ مرجع طبق رفتار آموزشگاه نمایش داده می‌شوند. کارگاه‌های فصل‌های جدید فقط در آموزشگاه منتشر می‌شوند و تمرین‌های مکمل در کُد روم و بانک مصاحبه اضافه می‌شوند.
5. بازبینی هر فصل شامل تطبیق پوشش با نقشه، بازخوانی فارسی، اجرای زندهٔ مثال‌ها و پاسخ‌های مرجع روی موتور/SDK واقعی، آزمون جواب‌های مرزی و ناموفق، آزمون مسیر کاربر و سازگاری سیوهای قبلی است. پس از تحویل هر فصل، تأیید کاربر شرط شروع پیاده‌سازی فصل بعد است.

## ۱. C# و ۲. ASP.NET Core Web API · موجود

مسیر C# پایهٔ زبان، OOP، async، تست واحد و طراحی را پوشش می‌دهد. مسیر REST API (`API001..API046`) قرارداد HTTP، DI، EF Core با SQLite و PostgreSQL، آپلود امن فایل و JSON Patch عملی، مدیریت خطا با `IExceptionHandler`، `FluentValidation` و `Asp.Versioning`، سخت‌سازی و `HybridCache`، `Scalar`، تاب‌آوری Polly v8، SSE بومی `.NET 10`، آزمون HTTP و پروژهٔ پایانی کتابخانه را پوشش می‌دهد. در فصل‌های بعد برای این مفاهیم از تمرین تکمیلی و ارجاع به واحد موجود استفاده می‌شود.

[نقشهٔ C#](csharp-mastery-roadmap.md) · مسیر REST API از `API001` آغاز می‌شود و در دیتابیس محتوا نگهداری می‌شود.

## ۲. Git و GitHub حرفه‌ای (۲۰ فصل) · تکمیل

بدون پیش‌نیاز اجباری. ۴۰ نشست آموزشی با مثال‌ها و خروجی‌های راستی‌آزمایی‌شده در ۱۶ سناریوی زندهٔ `git 2.45.1`، ۲۲۰ پرسش ارزیابی در ۸ گونهٔ تعاملی، ۸ تمرین چندالگویی در اتاق کد و ۳۰ پرسش مصاحبهٔ فنی.

| فاز | واحدهای اتمیک |
| --- | --- |
| ۱. معماری درونی Git، ناحیهٔ Staging و تاریخچهٔ اتمیک | GIT01 اشیای DAG (`blob`/`tree`/`commit`/`tag`) و `HEAD`/`Detached HEAD`، GIT02 چرخهٔ سه‌ناحیه‌ای، `diff --staged` و `add -p`، GIT03 Atomic Commits و `Conventional Commits 1.0`، GIT04 کاوش با `log --graph`، `-S/-G` و `blame -w` |
| ۲. شاخه‌سازی مدرن، ادغام، حل تعارض و Rebase تمیز | GIT05 `switch` و نام‌گذاری/حذف `-d/-D`، GIT06 `merge` (`--ff-only`، `--no-ff`، 3-Way، `--squash`) و `revert -m 1`، GIT07 `zdiff3`، `diff --check` و `git rerere`، GIT08 `rebase`، `--onto`، `rebase -i` و `--fixup --autosquash` |
| ۳. مخازن دور، جریان کار تیمی، Pull Request و انتشار نسخه | GIT09 `fetch --prune`، `pull --rebase` و حفاظت `--force-with-lease`، GIT10 مقایسهٔ `GitHub Flow`، `TBD` و `Git Flow`، GIT11 PR حرفه‌ای، `Merge Queue` و برچسب‌های `[Blocker]`/`[Nit]`، GIT12 تگ `Annotated`، `SemVer` و `CHANGELOG` |
| ۴. بازیابی ایمن، نجات با Reflog، Stash و شکار باگ با Bisect | GIT13 `restore --staged`/`--source`، `reset` و `revert`، GIT14 نجات با `git reflog` و `fsck --lost-found`، GIT15 `git stash -u -m` و `cherry-pick -x`، GIT16 شکار دودویی با `git bisect run` |
| ۵. مهندسی Git در پروژه‌های .NET، امنیت مخزن، Worktree و دروازهٔ پایانی | GIT17 `.gitignore` در .NET 10 و `git rm --cached`، GIT18 `.gitattributes` (`eol=lf`)، `SSH signing` و واکنش نشت راز (`Rotate` + `git filter-repo`)، GIT19 کار موازی `git worktree` و `.githooks`، GIT20 پروژه و دروازهٔ پایانی Pre-Ship Git Workflow Gate |

## ۳. مبانی SQL · موجود

پیش‌نیاز آموزشی ندارد. مثال‌ها از زیرمجموعهٔ مشترک SQL استفاده می‌کنند. SQLite محیط سبک اجرای مرجع است و تنظیمات مخصوص آن از خود درس مشخص می‌شوند. نوع‌دهی، ترتیب `NULL`، Collation و عملیات DDL در موتورهای مختلف قواعد اجرایی خودشان را دارند. فصل‌های ۴ و ۵ این تفاوت‌ها را با موتور اصلی تمرین می‌دهند.

| فاز | واحدهای اتمیک و خروجی کارگاه |
| --- | --- |
| مدل و خواندن | SQL001 مدل کتاب و نسخه و خواندن جدول، SQL002 انتخاب ستون و نام مستعار، SQL003 فیلتر و منطق شرط، SQL004 `NULL` و منطق سه‌ارزشی، SQL005 مرتب‌سازی پایدار و `DISTINCT` |
| شکل‌دهی نتیجه | SQL006 `IN` و `BETWEEN`، SQL007 الگو و فرار در `LIKE`، SQL008 `CASE` و `COALESCE`، SQL009 عبارت و تبدیل نوع، SQL010 توابع متنی و قرارداد تاریخ |
| اتصال جدول‌ها | SQL011 `INNER JOIN`، SQL012 `LEFT JOIN`، SQL013 رابطهٔ چندبه‌چند، SQL014 Self Join و Cross Join |
| گزارش | SQL015 `COUNT` و رفتار `NULL`، SQL016 `SUM` و `AVG` و `MIN/MAX`، SQL017 `GROUP BY`، SQL018 `HAVING`، SQL019 جلوگیری از شمارش مضاعف |
| ترکیب پرس‌وجو | SQL020 زیرپرس‌وجو و خروجی تک‌مقداری، SQL021 `EXISTS` و `NOT EXISTS`، SQL022 `UNION` و `INTERSECT` و `EXCEPT`، SQL023 CTE و View، SQL024 توابع پنجره و رتبه‌بندی، SQL037 توابع پنجرهٔ تحلیلی (`LAG`/`LEAD`/`FIRST_VALUE`/`LAST_VALUE`/`NTILE`)، SQL038 `FULL OUTER JOIN`، `ROLLUP/GROUPING SETS`، CTE بازگشتی و `UPSERT` |
| طراحی و تغییر داده | SQL025 نوع، `CREATE TABLE` و کلید اصلی، SQL026 `NOT NULL` و `CHECK` و `DEFAULT`، SQL027 `UNIQUE` و کلید خارجی، SQL028 رابطه و نرمال‌سازی، SQL029 `INSERT` و `UPDATE` و `DELETE`، SQL039 قواعد ارجاعی `ON DELETE CASCADE/SET NULL`، `BCNF` و غیرنرمال‌سازی |
| صحت و کارایی | SQL030 `COMMIT` و `ROLLBACK`، SQL031 `SAVEPOINT` و مفهوم جداسازی، SQL032 ایندکس و مشاهدهٔ پلن، SQL033 پارامتر و مرز مجوز، SQL040 ناهنجاری‌های هم‌زمانی (Isolation Levels) و نگارش SARGable |
| پروژهٔ کتابخانه | SQL034 اسکیمای معتبر و seed، SQL035 گزارش امانت و کنترل ردیف‌های مرزی، SQL036 ثبت اتمیک امانت و اثبات درستی |

**معیار تحویل**

سناریوی تکرارشونده از دیتابیس خالی، کلید خارجی و قید معتبر، گزارش با عضو بدون امانت و امانت باز، ترتیب پایدار، و بازگشت به وضعیت اولیه پس از شکست ثبت امانت. پاسخ‌های مرجع به خروجی، وضعیت داده یا خطای مشخص متصل می‌شوند. [آموزش SQL در PostgreSQL](https://www.postgresql.org/docs/current/tutorial-sql.html) · [زبان SQL](https://www.postgresql.org/docs/current/sql.html) · [SQLite](https://www.sqlite.org/lang.html)

## ۴. PostgreSQL · موجود

پیش‌نیاز ۳. کارگاه‌ها با دیتابیس تمرینی و Compose محلی اجرا می‌شوند و محتوای آن‌ها در جدول‌های PostgreSQL ذخیره می‌شود.

| فاز | واحدهای اتمیک |
| --- | --- |
| اتصال و مدل | PG01 اتصال و `psql`، PG02 database/schema و `search_path`، PG03 Identity و Sequence، PG04 `numeric` و `uuid` و `boolean`، PG05 `date` و `timestamptz`، PG06 تغییر سازگار schema |
| پرس‌وجو و نوشتن | PG07 صفحه‌بندی پایدار و keyset، PG08 `RETURNING`، PG09 `ON CONFLICT`، PG10 `DISTINCT ON` و `LATERAL`، PG11 `JSONB`، PG12 آرایه و جست‌وجوی متنی، PG13 CTE بازگشتی |
| هم‌زمانی | PG14 MVCC و snapshot، PG15 isolation و retry، PG16 قفل ردیف و deadlock، PG17 قید یا ایندکس جزئی برای امانت باز |
| کارایی و بهره‌برداری | PG18 خواندن `EXPLAIN (ANALYZE, BUFFERS)` روی دادهٔ تمرینی، PG19 B-tree و ترکیبی و جزئی، PG20 GIN، PG21 آمار و `VACUUM`، PG22 اتصال و pool، PG23 نقش و GRANT و backup/restore، PG28 پارتیشن‌بندی اعلانی و Partition Pruning، PG29 `INDEX CONCURRENTLY`، `Covering`، `BRIN`، `Exclusion Constraints` و `pg_trgm`، PG30 Join در `EXPLAIN`، Materialized View، `pg_stat_statements` و `COPY`، PG31 `RLS` و Advisory Locks، PG32 معماری WAL، `pg_basebackup`، PITR و Replication |
| برنامه‌نویسی و تحویل | PG24 تابع و رویه، PG25 شرط و مدیریت خطا در PL/pgSQL، PG26 Trigger و پیامدهای پنهان، PG27 تحویل اسکیمای کتابخانه با کاربر کم‌اختیار و آزمون رقابت |

**معیار تحویل**

ساخت از صفر، restore در دیتابیس جدا، دو نشست هم‌زمان، پلن ثبت‌شده پیش و پس از ایندکس، و اثبات رد عملیات خارج از مجوز. [مستندات PostgreSQL](https://www.postgresql.org/docs/current/)

## ۵. SQL Server و T-SQL

پیش‌نیاز ۳ (`SQL036`). مسیر یادگیری موازی PostgreSQL است. همان دادهٔ کتابخانه و قراردادهای مشترک دوباره استفاده می‌شوند تا تفاوت‌های واقعی موتور SQL Server (نوع‌دهی و Collation فارسی، پیش‌فرض قفل‌گذاری و RCSI، `OUTPUT`، `APPLY`، `JSON`، `XACT_ABORT`، ایندکس‌های Clustered/Covering/Filtered و رویه‌های T-SQL) در عمل دیده شوند.

| فاز | واحدهای اتمیک |
| --- | --- |
| محیط، اسکیما و مدل داده | TSQL01 اتصال با `sqlcmd` و SSMS و Docker، TSQL02 دیتابیس و اسکیما (`dbo` و `library`)، TSQL03 رشته، `NVARCHAR`، `Collation` فارسی، نرمال‌سازی حروف و `Implicit Conversion`، TSQL04 دقت عددی `DECIMAL` در برابر `MONEY/FLOAT`، `TRY_CAST` و ستون محاسباتی `PERSISTED`، TSQL05 تاریخ و زمان دقیق (`DATE` و `DATETIME2` و `DATETIMEOFFSET`)، TSQL06 تولید شناسه با `IDENTITY` و `SEQUENCE`، TSQL07 `DDL`، قیدها و رفتار `UNIQUE` روی `NULL`، TSQL08 تغییر ایمن اسکیما (`Online DDL`، `LOCK_TIMEOUT` و `WITH NOCHECK`) |
| پرس‌وجو، تحلیل و نوشتن پیشرفته | TSQL09 `TOP` و `OFFSET/FETCH` و Keyset، TSQL10 بازگرداندن تغییرات با `OUTPUT`، TSQL11 به‌روزرسانی پیوندی (`UPDATE ... FROM`) و حذف دسته‌ای (`Chunked DELETE TOP`)، TSQL12 Upsert امن و دام‌های `MERGE`، TSQL13 پیوند همبسته با `CROSS/OUTER APPLY`، TSQL14 تحلیل پیشرفته (`ROWS` در برابر `RANGE`، `LAG/LEAD`، `STRING_AGG`، `PIVOT`، `GROUPING SETS`)، TSQL15 جدول موقت (`#temp`) در برابر متغیر جدولی (`@table`)، TSQL16 `JSON` و `CTE` بازگشتی |
| برنامه‌نویسی سمت سرور و خطا | TSQL17 `Batch`، `GO`، متغیرها و `sp_executesql`، TSQL18 رویه‌های ذخیره‌شده و توابع (`Scalar`/`Inline TVF`)، TSQL19 ارسال لیست از .NET با `TVP` و جایگزین `CURSOR`، TSQL20 مدیریت خطا با `TRY/CATCH` و `THROW`، TSQL21 `Trigger` چندردیفی روی `inserted` و `deleted` |
| تراکنش، هم‌زمانی و کارایی | TSQL22 `XACT_ABORT` و `XACT_STATE()` و `SAVE TRANSACTION`، TSQL23 قفل‌گذاری، `RCSI/SNAPSHOT`، دام `NOLOCK` و Deadlock، TSQL24 `Heap`، `Clustered Index` و دام `NEWID()`، TSQL25 `Covering Index`، `Filtered Index` و `Indexed View (SCHEMABINDING / NOEXPAND)`، TSQL26 `Execution Plan`، آمار I/O، `SARGable` و `Parameter Sniffing`، TSQL31 `Wait Stats`، `Extended Events`، Memory Spill و `READPAST`، TSQL32 Table Partitioning، Columnstore Index و Temporal Tables |
| نگهداری، امنیت و تحویل نهایی | TSQL27 آمارها (`Statistics`)، `REORGANIZE/REBUILD`، `Query Store`، DMVهای Blocking و `Connection Pooling`، TSQL28 امنیت (`Login`/`User`/Role)، الگوی بازیابی و بازیابی نقطه‌ای (`PITR`)، TSQL33 RLS، Dynamic Data Masking، TDE و Always Encrypted، TSQL34 قابلیت‌های SQL Server 2025 (`json`/`REGEXP_LIKE`)، Full-Text، CDC و Always On AG، TSQL29 انتقال اسکیما و گزارش‌های مرزی کتابخانه و مقایسه با PostgreSQL، TSQL30 تحویل رویهٔ اتمیک و کم‌اختیار `usp_BorrowCopy` با آزمون رقابت دو نشست |

**معیار تحویل**

اجرای زندهٔ ۶۸ نشست و ۳۴ کارگاه روی SQL Server 2025، داده‌های مرجع و گزارش‌های هم‌معنا با فصل ۴، ۳۵۰ سؤال ارزیابی، ۸ تمرین اتاق کد، ۴۱ پرسش مصاحبه، ۱۳ کارگاه دارای فایل‌های مرجع، مدیریت Set-based تریگرها و تراکنش با `XACT_ABORT ON` و `TRY/CATCH`، اثبات دسترسی کم‌اختیار و آزمون رقابت دو نشست هم‌زمان روی `Filtered Unique Index`. [مرجع Transact-SQL](https://learn.microsoft.com/en-us/sql/t-sql/language-reference)

## ۶. Entity Framework Core

پیش‌نیاز ۲ (`API042`) و ۳ (`SQL036`). فصل‌های ۴ و ۵ امکان آزمایش و مقایسهٔ رفتار EF Core 10 روی هر دو موتور **PostgreSQL 18** و **SQL Server 2025** را فراهم می‌کنند. همان دامنهٔ کتابخانه (`Title`، `Author`، `Branch`، `Member`، `Copy`، `Loan` و `LoanEvent`) با مدل‌سازی پیشرفته، کوئری‌های EF Core 10، Change Tracker، هم‌زمانی، کارایی و تست یکپارچه‌سازی واقعی پیاده‌سازی می‌شود.

| فاز | واحدهای اتمیک |
| --- | --- |
| معماری `DbContext`، مدل‌سازی و نگاشت پیشرفته | EF01 معماری EF Core، چرخهٔ عمر `DbContext` و `IDbContextFactory`، EF02 تنظیم Providerها و مقایسهٔ عملی SQL Server و PostgreSQL (`LogTo` و `ToQueryString`)، EF03 پیکربندی Fluent API و `IEntityTypeConfiguration` و `ConfigureConventions`، EF04 روابط (1:N، 1:1، M:N) و `DeleteBehavior`، EF05 `ValueConverter`/`ValueComparer`، Shadow Properties و Backing Fields، EF06 انواع پیچیده (`ComplexProperty`)، `Owned Types` و ستون‌های JSON بومی (EF Core 10)، EF07 نگاشت ارث‌بری (`TPH`/`TPT`/`TPC`) و `Keyless Entity Types` |
| مایگریشن، Seed و تکامل ایمن اسکیما | EF08 مایگریشن Code-First، `ModelSnapshot`، `IDesignTimeDbContextFactory` و `Scaffold-DbContext`، EF09 مقداردهی داده با `UseSeeding`/`UseAsyncSeeding` (EF Core 9/10) در برابر `HasData`، EF10 تغییر اسکیما بدون ازدست‌رفتن داده (`migrationBuilder.Sql`، Expand-Contract و `Migration Bundles`)، EF31 `ComplexCollection` (EF Core 10)، Table/Entity Splitting و مایگریشن چندموتوره |
| کوئری‌زنی، ترجمهٔ LINQ و بارگذاری داده | EF11 `IQueryable` در برابر `IEnumerable` و مرز ارزیابی سرور/کلاینت، EF12 Projection به DTO، `AsNoTracking` و `AsNoTrackingWithIdentityResolution`، EF13 بارگذاری روابط (`Include`/Explicit/Lazy)، دام `N+1`، انفجار دکارتی و `AsSplitQuery`، EF14 کوئری‌های پیشرفتهٔ EF Core 10 (`LeftJoin`/`RightJoin`، `GroupBy`، `EF.Functions` و پارامتری‌سازی `Contains`)، EF15 فیلترهای سراسری و Named Query Filters (EF Core 10) و دام Required Navigation، EF16 فیلتر پویا، مرتب‌سازی امن و صفحه‌بندی Keyset |
| Change Tracker، نوشتن داده، تراکنش و هم‌زمانی | EF17 کالبدشکافی `ChangeTracker` (`EntityState`، `FindAsync`، `Attach` در برابر `Update` و `Clear`)، EF18 ذخیره‌سازی دسته‌ای و عملیات مستقیم `ExecuteUpdateAsync`/`ExecuteDeleteAsync` (EF Core 10 JSON و لامبدا)، EF19 واحد کار، تراکنش صریح، `Savepoint` و اشتراک تراکنش با SQL/Dapper، EF20 تاب‌آوری اتصال (`EnableRetryOnFailure`) و `CreateExecutionStrategy`، EF21 هم‌زمانی خوش‌بینانه (`IsRowVersion` و `xmin`) و حل تعارض `DbUpdateConcurrencyException`، EF22 نگاشت خطاهای یکتا و FK (`2601`/`2627`/`23505`) به `ProblemDetails`، EF23 SQL خام امن (`FromSql`، `SqlQuery<T>`) و فراخوانی Stored Procedure |
| کارایی، Interceptorها، تست‌پذیری و تحویل نهایی | EF24 `SaveChangesInterceptor` و `DbCommandInterceptor` (ممیزی، Soft-Delete و کندی کوئری)، EF25 تشخیص کارایی (`TagWith`، پلن اجرا و جلوگیری از آلودگی Plan Cache)، EF26 `DbContext Pooling` (و دام حالت مشترک)، `Compiled Queries` و `Compiled Models`، EF27 الگوهای دسترسی به داده (آیا به `Repository`/`UnitOfWork` روی `DbContext` نیاز است؟)، EF28 تست‌پذیری EF Core (خطرات `UseInMemoryDatabase`، SQLite و تست روی دیتابیس واقعی)، EF29 جریان داده و بار سنگین (`AsAsyncEnumerable`، Streaming و Batch)، EF32 مشاهده‌پذیری با OpenTelemetry، Temporal Tables و گذرگاه Bulk Insert، EF33 جست‌وجوی برداری (`Vector Search`) و مکانی (`Spatial`) در EF Core 10، EF30 پروژهٔ تحویل نهایی API امانت کتابخانه با EF Core 10، Migration، Concurrency و آزمون ضد N+1 |

**معیار تحویل**

اجرای زندهٔ ۶۶ نشست و ۳۳ کارگاه روی `.NET 10` با EF Core 10 روی هر دو موتور SQL Server 2025 و PostgreSQL 18، ۳۴۰ سؤال ارزیابی، ۸ تمرین اتاق کد، ۳۹ پرسش مصاحبه، ۱۲ کارگاه دارای فایل‌های مرجع، اثبات Migration بدون ازدست‌رفتن داده، مدیریت تعارض هم‌زمانی (`rowversion`/`xmin`) و نقض یکتایی (`409 Conflict`) و جلوگیری از `N+1` در گزارش امانت. [مستندات EF Core](https://learn.microsoft.com/en-us/ef/core/) · [آزمون EF Core](https://learn.microsoft.com/en-us/ef/core/testing/) · [کارایی پرس‌وجو](https://learn.microsoft.com/en-us/ef/core/performance/efficient-querying)

## ۷. Dapper و انتخاب ابزار داده

پیش‌نیاز ۳ (`SQL036`) و ۲ (`API042`) و برای فصل‌های ترکیبی ۶ (`EF30`). دورهٔ جامع **Dapper 2.1 و `Dapper.AOT`** روی `.NET 10` با مقایسهٔ زنده و عملی روی هر دو موتور **SQL Server 2025** و **PostgreSQL 18** بر پایهٔ همان دامنهٔ کتابخانه (`Title`، `Copy`، `Member`، `Loan` و `LoanAudit`).

| فاز | واحدهای اتمیک |
| --- | --- |
| معماری Dapper، ADO.NET زیربنایی و مدیریت اتصال | DAP01 معماری Dapper، رابطه با ADO.NET و مدل `IDbConnection`، DAP02 مدیریت اتصال، `IDbConnectionFactory` و `DbDataSource` (`NpgsqlDataSource`) و دام MARS، DAP03 خانوادهٔ متدهای خواندن و نوشتن (`QueryAsync`/`Single`/`First`/`Scalar`/`Execute`) و مدل‌های `record` و `init`، DAP04 ساختار `CommandDefinition`، `CancellationToken`، `Timeout` و دام `CommandFlags.NoCache` بدون `Buffered` |
| پارامترگذاری ایمن، نگاشت پیشرفته و روابط | DAP05 پارامترگذاری، `DynamicParameters`، `DbString` و حذف `CONVERT_IMPLICIT` و مقایسهٔ `IN @Ids` با `ANY(@Ids)`، DAP06 نگاشت `snake_case` با `MatchNamesWithUnderscores`، `ITypeMap` و `SqlMapper.TypeHandler` برای Value Object و JSON، DAP07 نگاشت چندجدولی (`Multi-Mapping` و `splitOn`)، تجمیع `1:N` با `Dictionary` و محافظ `LEFT JOIN`، DAP08 چند مجموعه نتیجه در یک رفت‌وبرگشت با `QueryMultipleAsync` و `GridReader`، DAP09 کوئری پویا بدون SQL Injection، Allowlist ستون‌ها و صفحه‌بندی Keyset، DAP20 صفحه‌بندی با `TotalCount`، `DateOnly`/`TimeOnly` TypeHandler، `Dapper.SqlBuilder` و نگاشت بیش از ۷ جدول |
| نوشتن پیشرفته، تراکنش و کارایی ویژهٔ دو موتور | DAP10 فراخوانی `Stored Procedure` (پارامترهای `OUTPUT`/`ReturnValue` در SQL Server) در برابر `FUNCTION`/`PROCEDURE` در PostgreSQL، DAP11 درج و Upsert حجیم: دام `ExecuteAsync(sql, list)` در برابر TVP/`SqlBulkCopy` و PostgreSQL `unnest` + `ON CONFLICT` و Binary `COPY`، DAP12 تراکنش صریح، `TransactionScope` و اشتراک تراکنش اتمیک میان EF Core 10 و Dapper (`GetDbConnection`/`GetDbTransaction` و دام `ChangeTracker`)، DAP13 جریان داده با حافظهٔ ثابت (`QueryUnbufferedAsync` و `[EnumeratorCancellation]`)، سلامت کش `SqlMapper` و `NpgsqlBatch`، DAP19 مشاهده‌پذیری، لاگینگ کوئری‌ها و تاب‌آوری مستقل (`Polly v8`) در Dapper |
| `Dapper.AOT`، تست‌پذیری و انتخاب ابزار داده | DAP14 `Dapper.AOT`، C# Interceptors، Source Generators و تحلیلگرهای `DAP*` در `.NET 10`، DAP15 تست‌پذیری واقعی Dapper (چرایی ناکارآمدی `Moq.Dapper`، تست قرارداد نگاشت، هم‌ارزی و نقاط کور SQLite)، DAP16 بنچمارک علمی و افسانه‌زدایی کارایی: EF Core 10 `AsNoTracking` Projection در برابر Dapper و `DbDataReader`، DAP17 معماری ترکیبی (CQRS-lite) و ماتریس انتخاب ۵ ابزار دسترسی به داده در `.NET 10`، DAP18 پروژهٔ تحویل نهایی ماژول ترکیبی `Library.Hybrid` (داشبورد `QueryMultiple`، Multi-Mapping، استریم `QueryUnbufferedAsync` و تراکنش مشترک EF+Dapper) |

**معیار تحویل**

اجرای زندهٔ ۴۰ نشست و ۲۰ کارگاه روی `.NET 10` + `Dapper 2.1.66` + `Dapper.AOT 1.0.48` روی هر دو موتور SQL Server 2025 و PostgreSQL 18، ۲۲۰ سؤال ارزیابی تطبیقی در هر ۸ نوع، ۸ تمرین مستقل اتاق کد، ۳۰ پرسش مصاحبهٔ فنی، ۹ کارگاه دارای فایل‌های مرجع، اثبات تساوی مطلق خروجی EF Core و Dapper با `SequenceEqual` و اثبات اتمیک‌بودن Rollback تراکنش مشترک. [مستندات Dapper](https://github.com/DapperLib/Dapper) · [Dapper.AOT](https://aot.dapperlib.dev/) · [Npgsql DataSource](https://www.npgsql.org/doc/basic-usage.html)

## ۸. احراز هویت و مجوز

پیش‌نیاز ۲ (`API042`) و ۶ (`EF30`). دورهٔ جامع **احراز هویت و مجوز در ASP.NET Core 10** بر پایهٔ همان سامانهٔ کتابخانه با پوشش عملی ASP.NET Core Identity، Cookie/BFF، `JsonWebTokenHandler`، امضای نامتقارن `RS256`/`ES256`، چرخش کلید `kid`، Refresh Token Rotation و کشف Reuse، OAuth 2.1 + OIDC + PKCE، مجوزدهی پویا (`IAuthorizationPolicyProvider`) و ضد-BOLA (`IAuthorizationService`)، `FallbackPolicy`، خروج واقعی (`jti` Denylist + `SecurityStamp`)، RFC 9457 `ProblemDetails`، Rate Limiting، Data Protection در Docker، لاگینگ امن و آزمون ۶پرسونایی با `WebApplicationFactory` و `FakeTimeProvider`.

| فاز | واحدهای اتمیک |
| --- | --- |
| مبانی هویت، ASP.NET Core Identity و نشست Cookie | AUTH01 تفکیک Authentication و Authorization، خط لولهٔ Middleware و `ClaimsPrincipal`، AUTH02 ASP.NET Core Identity با EF Core (`AddIdentityCore`، `PasswordHasher` PBKDF2 و `SecurityStamp`)، AUTH03 قفل حساب (Lockout)، دفاع ضد User Enumeration، TOTP و Passkeys بومی `.NET 10` و مرز `MapIdentityApi`، AUTH04 احراز هویت با Cookie (`__Host-`، `HttpOnly`، `Secure`، `SameSite`، ضد-CSRF، اصلاح ریدایرکت ۳۰۲ در API و `ITicketStore`)، AUTH05 Cookie در برابر Bearer JWT، الگوی BFF برای SPAها و ترکیب چنداسکیم با `AddPolicyScheme`، AUTH23 تأیید ایمیل، بازیابی امن رمز عبور و کد عملی Passkeys در `.NET 10` |
| JWT مدرن، امضا، چرخش کلید و Refresh Token | AUTH06 کالبدشکافی JWT و صدور کم‌تخصیص با `JsonWebTokenHandler` در `.NET 10`، AUTH07 اعتبارسنجی سخت‌گیرانهٔ `TokenValidationParameters`، دفاع ضد Algorithm Confusion و دام `MapInboundClaims`، AUTH08 امضای نامتقارن (`RS256`/`ES256`)، چرخش کلید بدون قطعی (`kid` / `IssuerSigningKeyResolver` / JWKS) و مدیریت راز، AUTH09 الگوی Refresh Token Rotation، تولید ۶۴بایتی CSPRNG، ذخیرهٔ هش SHA-256 و کشف حملهٔ Reuse با ابطال کل خانواده (`FamilyId`)، AUTH10 OAuth 2.0/2.1 و OIDC + PKCE (`S256`) و مصرف توکن IdP بیرونی با `Authority` و `scope`، AUTH24 احراز هویت سرویس‌به‌سرویس (`API Key`، `HMAC`، `mTLS`) و ورود خارجی (`AddOpenIdConnect` / BFF) |
| مجوزدهی پیشرفته: Role، Claim، Policy و Resource-Based | AUTH11 تفکیک Role، Claim و Policy و طراحی Permissionهای `resource:action`، AUTH12 `IAuthorizationRequirement` و `AuthorizationHandler` (تفاوت `Succeed`/سکوت/`Fail` و خطر Captive Dependency)، AUTH13 مجوزدهی مبتنی بر منبع (`IAuthorizationService` و `OperationAuthorizationRequirement`) و دفاع عمیق در برابر IDOR/BOLA و تفکیک ۴۰۳/۴۰۴، AUTH14 سیاست‌های پویا (`IAuthorizationPolicyProvider`) و تبدیل Idempotent ادعاها (`IClaimsTransformation`)، AUTH15 معماری Secure-by-Default با `FallbackPolicy`، ترکیب منطقی چند Authorize (AND) و اولویت قطعی `AllowAnonymous` |
| لغو نشست، قرارداد ۴۰۱/۴۰۳ و سخت‌سازی تولیدی | AUTH16 Logout واقعی، فهرست ابطال `jti` با TTL محدود در `OnTokenValidated` و قطع یکجای دستگاه‌ها با `SecurityStamp`/`token_version`، AUTH17 قرارداد دقیق ۴۰۱ در برابر ۴۰۳، استاندارد RFC 9457 `ProblemDetails` با `IAuthorizationMiddlewareResultHandler` و `AuthorizationFailureReason`، AUTH18 سخت‌سازی مرزها: Rate Limiting (`429` و `QueueLimit = 0`)، CORS با فهرست سفید و پایدارسازی کلیدهای `Data Protection` در Docker، AUTH19 لاگینگ امن و ممیزی هویت (`ShowPII = false`، Audit Trail بدون راز/PII، ضد Log Forging و همبستگی `TraceId`)، AUTH25 هدرهای امنیتی HTTP (`HSTS`/`CSP`/`nosniff`/`X-Frame`) و جداسازی چندمستأجری (`Multi-Tenant Claim Isolation`) |
| آزمون‌پذیری امنیتی و پروژهٔ تحویل نهایی | AUTH20 ماتریس آزمون مرزی ۶پرسونایی روی `WebApplicationFactory`/`TestServer` و آزمون قطعی انقضا و Lockout با `TimeProvider`/`FakeTimeProvider`، AUTH21 تست خودکار Refresh Rotation، ابطال کل خانواده هنگام Reuse، چرخش کلید `kid` (`200/200` سپس `401/200`) و آستانهٔ `429`، AUTH22 پروژهٔ تحویل نهایی دروازهٔ امنیتی یکپارچهٔ سامانهٔ کتابخانه و چک‌لیست Pre-Ship Security Gate |

**معیار تحویل**

اجرای زندهٔ ۵۰ نشست و ۲۵ کارگاه روی `.NET 10` (`AuthVerify`: ۱۳/۱۳ سناریوی زنده)، ۲۷۰ سؤال ارزیابی تطبیقی در هر ۸ نوع، ۸ تمرین مستقل اتاق کد، ۳۴ پرسش مصاحبهٔ فنی، ۱۰ کارگاه دارای فایل‌های مرجع، اثبات ماتریس ۶پرسونایی (۴۰۱، ۴۰۳، ۲۰۰) با RFC 9457 `ProblemDetails`، چرخش بدون قطعی کلید `kid`، ابطال کل خانواده هنگام Reuse و محدودیت نرخ `429`. [امنیت ASP.NET Core](https://learn.microsoft.com/en-us/aspnet/core/security/) · [OWASP API Top 10](https://owasp.org/API-Security/editions/2023/en/0x11-t10/) · [RFC 9457](https://datatracker.ietf.org/doc/html/rfc9457)

## ۹. Docker و Docker Compose

پیش‌نیاز: گام ۲ (`API042`) و گام ۶ (`EF30`). آشنایی اولیه با Compose از فصل‌های ۴ و ۵ شروع شده و در این دوره از مبانی هستهٔ لینوکس تا استقرار و آزمون یکپارچه‌سازی کامل پیش می‌رود.

| فاز | دامنهٔ محتوایی | واحدهای درسی (`DOC01..DOC20`) |
| :---: | --- | --- |
| ۱ | مبانی کانتینر، لایه‌های Image و Multi-Stage برای `.NET 10` | `DOC01` Namespaces/cgroups و OverlayFS، `DOC02` کش `.csproj` و `.dockerignore` امن، `DOC03` Multi-Stage Build و تلهٔ `fa-IR` ICU در `-extra`/`Chiseled`، `DOC04` BuildKit cache/secret و `/t:PublishContainer`، `DOC05` اجرای غیرریشه (`$APP_UID`) و شکل Exec در `ENTRYPOINT` با `SIGTERM` |
| ۲ | پیکربندی، ذخیره‌سازی پایدار (Volumes) و سخت‌سازی امنیتی کانتینر | `DOC06` پیکربندی ۱۲-فاکتوری (`__`، `.env`، Compose `secrets:` و `AddKeyPerFile`)، `DOC07` `Named Volume`/`Bind Mount`/`tmpfs` و کلیدهای `Data Protection`، `DOC08` سخت‌سازی سه‌لایه (`read_only`، `cap_drop: [ALL]`، `no-new-privileges`، `@sha256` Digest)، `DOC09` اسکن CVE/SBOM با Trivy/Scout و Container-Aware GC با `137`/`143` |
| ۳ | شبکه‌سازی Docker و طراحی استک چندسرویسه با Docker Compose | `DOC10` DNS داخلی، دام `localhost` و جداسازی شبکهٔ `backend (internal: true)` و `edge`، `DOC11` Compose مدرن بدون `version:`، `x-*` Anchors، Override `-f` و `profiles`، `DOC12` `HEALTHCHECK`، `service_healthy` و Init Container (`restart: "no"` + `service_completed_successfully`)، `DOC13` سیاست‌های `restart`، مرز `down`/`down -v` و `efbundle` بدون Race Condition |
| ۴ | توسعهٔ سریع، Reverse Proxy، لاگینگ و عیب‌یابی عملی | `DOC14` الگوی ترکیبی Hybrid Dev و `docker compose watch` (`sync`/`sync+restart`/`rebuild`)، `DOC15` Nginx/Caddy جلوتر از `.NET 10` و `UseForwardedHeaders` با `KnownIPNetworks`، `DOC16` لاگ چرخشی `stdout` (`max-size`/`max-file`) و دیباگ `Chiseled` با `--network container:...`، `DOC17` ساخت چندمعماری `buildx` و پاک‌سازی ایمن بدون `--volumes` |
| ۵ | کانتینرها در آزمون یکپارچه‌سازی و پروژهٔ تحویل نهایی استک کتابخانه | `DOC18` ایزوله‌سازی تست موازی با `-p`، پورت پویا، `tmpfs` در Postgres 18 و `Testcontainers` در `xUnit`، `DOC19` توپولوژی ۵سرویسهٔ کتابخانه و آزمون تاب‌آوری خرابی (`live` در برابر `ready`)، `DOC20` تحویل نهایی و دروازهٔ `Pre-Ship Container Gate` |

**معیار تحویل**

اجرای زندهٔ `Live Docker & Compose verification: 12 passed, 0 failed` روی کانتینرهای واقعی `.NET 10` و `postgres:17-alpine`/`redis:alpine` (`Size=224.9 MB`، `.env` و `secret.key` مسدود، `uid=1654`، `PID 1=dotnet`، `ExitCode=0` در `SIGTERM`، ماندگاری داده در Postgres پس از `down`/`up -d`، سخت‌سازی `read_only=true`/`cap_drop=[ALL]`/`max-size=10m`)؛ ۴۰ نشست آموزشی (`min >= 2056`, `avg >= 2550` کاراکتر)، ۶۰ فعالیت و ۲۰ کارگاه (شامل ۷ کارگاه دارای فایل‌های مرجع)، ۲۲۰ سؤال ارزیابی تطبیقی در هر ۸ نوع، ۸ تمرین مستقل اتاق کد در هر ۸ الگو و ۳۰ پرسش مصاحبهٔ فنی. [مستندات رسمی Docker](https://docs.docker.com/get-started/docker-overview/) · [مشخصات Docker Compose](https://docs.docker.com/reference/compose-file/) · [کانتینرسازی .NET](https://learn.microsoft.com/en-us/dotnet/core/docker/build-container) · [OWASP Docker Security](https://cheatsheetseries.owasp.org/cheatsheets/Docker_Security_Cheat_Sheet.html)

## ۱۰. DI پیشرفته، تست‌نویسی جامع و TDD

پیش‌نیاز گام ۶ (`EF30`) و گام ۹ (`DOC20`). این دوره (`di-testing-tdd`) به‌عنوان پل مستقیم پیش از ورود به `Clean Architecture`، مهندسی کامل تزریق وابستگی در `.NET 10`، آزمون واحد ایزوله، آزمون یکپارچهٔ واقعی با کانتینر PostgreSQL، رقابت هم‌زمانی، TDD دوحلقه‌ای و Mutation Testing را در ۲۰ فصل (`TST01..TST20`)، ۴۰ درس‌نامه (حداقل ۲۳۱۹ و میانگین ۲۸۵۵ کاراکتر)، ۶۰ فعالیت (شامل ۷ کارگاه چندفایلی)، ۲۲۰ ارزیابی تطبیقی ۵حالته، ۸ تمرین اتاق کد و ۳۰ پرسش مصاحبه پیاده‌سازی و با یک سوئیت زندهٔ `.NET 10` + `Testcontainers.PostgreSql` (۱۶/۱۶ پاس در ۲ ثانیه) راستی‌آزمایی می‌کند.

| فاز | بازهٔ فصول | محورهای کلیدی و خروجی عملی |
| :---: | :---: | --- |
| ۱ | `TST01..TST04` | کالبدشکافی `ServiceDescriptor`، مالکیت `Dispose` و `Transient` روی Root، شکار ضدالگوی `Service Locator` و `ActivatorUtilities`، تشخیص `Captive Dependency` با `ValidateScopes`/`ValidateOnBuild` و `CreateAsyncScope` در Worker و `InvokeAsync` در Middleware، `Keyed Services` و `TryAddEnumerable` و `Decorator`، ماتریس `IOptions`/`Snapshot`/`Monitor` با `ValidateOnStart` و طراحی `Composition Root` |
| ۲ | `TST05..TST08` | هرم آزمون در برابر `Testing Trophy`، اصول `FIRST`، چرخهٔ نمونه در xUnit و `ICollectionFixture` و `TheoryData<T>` و `xUnit v3`، جایگزینی `DateTime.UtcNow` با `TimeProvider` و `FakeLogger<T>` و `HttpMessageHandler`، ۵ نوع `Test Double` (`Dummy`/`Stub`/`Spy`/`Fake`/`Mock`) و پرهیز از Mockهای شکننده با `MockBehavior.Strict`/`It.Is`/`VerifyNoOtherCalls`، `Test Data Builder` در برابر `Object Mother` و قفل محلی `.UseSeed(42)` در `Bogus` و ۶ بوی بد تست |
| ۳ | `TST09..TST13` | `WebApplicationFactory<Program>` (`TestServer` vs `UseKestrel` و `ConfigureTestServices` + `RemoveAll` و `AllowAutoRedirect = false`)، اتصال `Testcontainers.PostgreSql` و مقایسهٔ سه راهبرد ایزولاسیون (`Respawn`/`TRUNCATE`، `Transaction Rollback` و `Unique IDs`)، قرارداد کامل REST و `RFC 9457 ProblemDetails` با `TestBearerAuthHandler`، شبیه‌سازی قطعی `Race Condition` با `TaskCompletionSource` + قفل اتمیک PostgreSQL و پروتکل `Bug-First Test`، آزمون `BackgroundService`/`Channel`/`PeriodicTimer` بدون `Task.Delay` |
| ۴ | `TST14..TST17` | چرخهٔ `Red -> Green -> Refactor` و `Triangulation` و مرز `Spike-First`، معماری `Double-Loop TDD` (ادغام حلقهٔ بیرونی یکپارچه با حلقه‌های درونی واحد)، کارگاه ۷چرخه‌ای طراحی `FineCalculator` و `LoanPolicyEngine` از روی نیازمندی کتابخانه، شکستن بن‌بست کدهای قدیمی بدون تست با `Seam` (`Extract & Override` / سازندهٔ ارجاعی) و `Characterization Test` |
| ۵ | `TST18..TST20` | خطای نمایشی `Line Coverage 100%` در برابر `Branch Coverage`، آزمون جهشی با `Stryker.NET` (`Killed` vs `Survived Mutant`) و نامتغیرهای `Property-Based`، ریشه‌کن‌کردن ۵ منشأ `Flaky Tests` و جداسازی سریع لوپ محلی با `[Trait]` + `--filter` به‌علاوه `Container Smoke Test`، جمع‌بندی و آزمون سرتاسری با دروازهٔ ۱۰بندی تحویل پروژه (`LibraryTestingApi`) |

## ۱۱. الگوهای طراحی کاربردی و معماری (.NET)

پیش‌نیاز: گام ۱۰ (`TST20`). پروژه روی یک راه‌حل ۵پروژه‌ای قابل اجرا (`Library.Reservations.Contracts`, `Domain`, `Application`, `Infrastructure`, `Library.Architecture.Tests`) پیش می‌رود و مرور سه خانوادهٔ GoF به واحدهای `R116..R118` در [مسیر C#](csharp-mastery-roadmap.md) ارجاع دارد.

| فاز | دامنهٔ فصل‌ها | محورهای کلیدی |
| :---: | :---: | :--- |
| ۱ | `ARC01..ARC04` | Coupling/Cohesion/Connascence، کپسوله‌سازی `internal`/`sealed`/`*.Contracts`، Clean Architecture و قانون جهت وابستگی، مقایسهٔ Clean/Onion/Hexagonal (Ports & Adapters) |
| ۲ | `ARC05..ARC08` | Composition Root و Anti-Locator، الگوی Strategy + `AddKeyedSingleton` + Factory، Adapter/Facade/Anti-Corruption Layer (`ACL`)، Decorator (دستی + `Scrutor 7.0.0`) و ماشین وضعیت/Specification |
| ۳ | `ARC09..ARC12` | الگوی `Result<T, DomainError>` و نگاشت متمرکز `RFC 9457 ProblemDetails`، حقیقت Repository و Unit of Work در `.NET 10`، Vertical Slice Architecture (VSA) و مقایسهٔ سبک‌های معماری |
| ۴ | `ARC13..ARC16` | Modular Monolith با مرز کپسوله (`*.Contracts`)، مالکیت داده و جداسازی اسکیما در PostgreSQL، ارتباط رویدادی میان‌ماژولی (`Channel<T>` آماده برای Outbox) و `Architecture Fitness Tests` (`Reflection` + `.csproj` `XDocument` در برابر `NetArchTest`/`ArchUnitNET`) |
| ۵ | `ARC17..ARC20` | هزینهٔ انتزاع (`AHA`، `Rule of Three`)، بازآرایی مرحله‌ای `Strangler Fig` با تست هم‌ارزی دوگانه، مستندسازی زندهٔ `ADR` + `C4` به شکل Mermaid و جمع‌بندی دروازهٔ ۱۰بندی `Pre-Ship Architecture Gate` |

**معیار تحویل**

قرارداد قابلیت رزرو کتابخانه پیش و پس از بازآرایی یکسان بماند، ماژول با مجموعه تست‌های معماری بومی `.NET 10` قفل شود (`Library.Architecture.Tests`: **`22/22 passed` در `840 ms`**) و تغییر یک قاعده به ماژول‌های بی‌ربط سرایت نکند. [معماری برنامه‌های وب .NET](https://learn.microsoft.com/en-us/dotnet/architecture/modern-web-apps-azure/)

## ۱۲. CQRS و MediatR

پیش‌نیاز ۱۱.

- CQRS01 جداسازی Command/Query در یک دیتابیس، CQRS02 پیاده‌سازی Handler ساده و مستقل از کتابخانه، CQRS03 مدل خواندن بهینه و سازگاری، CQRS04 معرفی MediatR و Pipeline Behaviors (اعتبارسنجی و لاگ)، CQRS05 سنجش هزینه و جلوگیری از اضافه‌کاری در قابلیت‌های ساده.

## ۱۳. Domain-Driven Design (DDD)

پیش‌نیاز ۱۱ و ۱۲. قواعد دامنهٔ امانت و رزرو ورودی تمرین‌اند.

- DOM01 زبان مشترک و مثال قواعد، DOM02 زیردامنه و Bounded Context، DOM03 Entity و Value Object، DOM04 Aggregate و Invariant، DOM05 مرز تراکنش و Repository دامنه، DOM06 Domain Events و تست واحد خالص، DOM07 تحویل دامنهٔ رزرو و امانت مستقل از ASP.NET Core.

**معیار تحویل**

قواعد با تست واحد مستقل از فریم‌ورک اجرا شوند و مرز Aggregate از تغییر ناسازگار جلوگیری کند. [DDD در .NET](https://learn.microsoft.com/en-us/dotnet/architecture/microservices/microservice-ddd-cqrs-patterns/microservice-domain-model) · [CQRS](https://learn.microsoft.com/en-us/azure/architecture/patterns/cqrs)

## ۱۴. Redis و کشینگ

پیش‌نیاز ۶ و ۹.

- RED01 اندازه‌گیری قبل از کش، RED02 نوع داده و کلید، RED03 cache-aside و `HybridCache` و TTL، RED04 ابطال کش بعد از تغییر، RED05 پاسخ با Redis قطع و مرز timeout، RED06 cache stampede و هم‌زمانی و Rate Limiting، RED07 حافظه و eviction و سنجش hit rate، RED08 تحویل کش کاتالوگ با دادهٔ تازه پس از تغییر.

**معیار تحویل**

پاسخ کاتالوگ در حالت hit، miss، تغییر کتاب و قطع Redis بررسی شود. [Redis](https://redis.io/docs/latest/)

## ۱۵. پیام‌رسانی و معماری رویدادمحور (RabbitMQ و Kafka)

پیش‌نیاز ۹ و ۱۳. RabbitMQ مسیر اصلی اعلان است. Kafka یک کارگاه جدا برای جریان قابل بازخوانی رویدادها دارد.

- MSG01 قرارداد پیام و نسخه، MSG02 exchange و routing و queue، MSG03 publish confirm و ack، MSG04 retry و dead-letter، MSG05 idempotency و مصرف دوباره، MSG06 outbox و انتشار پس از commit، MSG07 tracing و پایش صف، MSG08 تحویل اعلان امانت با بازپخش خطا، MSG09 topic/partition و offset در Kafka، MSG10 گروه مصرف‌کننده و بازخوانی جریان، MSG11 سیاست نگهداری و آزمون ترتیب در یک partition.

**معیار تحویل**

هیچ اعلان ثبت‌شده‌ای با قطع موقت broker گم نشود و تکرار پیام اثر دوم ایجاد نکند. [RabbitMQ](https://www.rabbitmq.com/docs) · [Apache Kafka](https://kafka.apache.org/documentation/)

## ۱۶. معماری میکروسرویس

پیش‌نیاز ۹، ۱۱ و ۱۵.

- MS01 دلیل و هزینهٔ جداسازی ماژول اعلان، MS02 قرارداد و مالکیت داده، MS03 استخراج و استقرار مستقل، MS04 ارتباط HTTP، Resilience با Polly و deadline، MS05 retry و idempotency در مرز شبکه، MS06 سازگاری نهایی و Saga/جبران، MS07 آزمون قرارداد و یکپارچگی توزیع‌شده، MS08 OpenTelemetry (Trace و Correlation بین سرویس‌ها)، MS09 تحویل سرویس اعلان با خرابی کنترل‌شده.

**معیار تحویل**

دو استقرار مستقل، ثبت امانت هنگام قطع اعلان، بازیابی بعد از بازگشت سرویس، و تشخیص خطا از trace. [معماری میکروسرویس .NET](https://learn.microsoft.com/en-us/dotnet/architecture/microservices/)

## ۱۷. gRPC

پیش‌نیاز ۱۶.

- GRPC01 schema و Protobuf و قرارداد، GRPC02 Client/Server در .NET، GRPC03 Deadline، Streaming و سازگاری نسخهٔ قرارداد بین سرویس‌ها. [gRPC در .NET](https://learn.microsoft.com/en-us/aspnet/core/grpc/)

## ۱۸. SignalR و ارتباط زنده

پیش‌نیاز ۲، ۸ و ۱۴.

- LIVE01 Hub و پیام تایپ‌شده، LIVE02 اتصال و reconnect، LIVE03 کاربر و گروه و مجوز، LIVE04 بازیابی وضعیت پس از قطع، LIVE05 scale-out با Redis Backplane و مشاهدهٔ اتصال، LIVE06 تحویل اعلان امانت در صفحهٔ عضو.

**معیار تحویل**

دو کاربر اعلان شخصی همدیگر را دریافت نکنند و وضعیت پس از قطع و اتصال مجدد از API بازیابی شود. [ASP.NET Core SignalR](https://learn.microsoft.com/en-us/aspnet/core/signalr/introduction)

## ۱۹. CI/CD

پیش‌نیاز ۹ و ۱۰. GitHub Actions مسیر نمونه است و GitLab CI نگاشت اختیاری همان مراحل است.

- CICD01 Pipeline ساخت و آزمون خودکار، CICD02 اسکن وابستگی و نسخه‌گذاری Image، CICD03 مهاجرت ایمن schema هنگام تحویل، CICD04 محیط staging، rollout/rollback و خروجی استقرار قابل بازیابی. [GitHub Actions](https://docs.github.com/en/actions)

## ۲۰. مبانی NoSQL و MongoDB

پیش‌نیاز ۳ و ۶.

- DATA01 الگوهای Document، Key-Value، Columnar و Search و معیار انتخاب در برابر SQL، DATA02 طراحی سند و انتخاب embed/reference در MongoDB، DATA03 Query و aggregation، DATA04 ایندکس و `explain`، DATA05 قواعد سازگاری و تراکنش، DATA06 نسخهٔ سند و مهاجرت، DATA07 تحویل کاتالوگ سندی. [MongoDB](https://www.mongodb.com/docs/manual/data-modeling/)

## ۲۱. Elasticsearch

پیش‌نیاز ۳ و ۹.

- SEARCH01 index و mapping، SEARCH02 analyzer و کیفیت جست‌وجوی فارسی، SEARCH03 فیلتر و امتیازدهی، SEARCH04 همگام‌سازی و بازسازی ایندکس، SEARCH05 ارزیابی رتبه و تأخیر داده، SEARCH06 تحویل جست‌وجوی کاتالوگ. [Elasticsearch](https://www.elastic.co/docs/solutions/search)

## ۲۲. DevOps و Observability پیشرفته

پیش‌نیاز ۱۶ و ۱۹.

- RUN01 OpenTelemetry پیشرفته (log/metric/trace و correlation)، RUN02 SLI/SLO و هشدار قابل اقدام، RUN03 داشبورد و تحلیل یک قطعی، RUN04 Deployment و Service در Kubernetes، RUN05 config و secret و probe، RUN06 rollout و rollback و مقیاس، RUN07 Terraform plan/state و تغییر تکرارپذیر، RUN08 کنترل drift و محیط‌ها، RUN09 سناریوی بازیابی از قطعی با runbook.

**معیار تحویل**

rollout و rollback در محیط تمرینی، بررسی plan قبل از اعمال، و یافتن منشأ قطعی با دادهٔ قابل مشاهده. [Kubernetes](https://kubernetes.io/docs/home/) · [Terraform](https://developer.hashicorp.com/terraform/docs) · [OpenTelemetry](https://opentelemetry.io/docs/)

## ۲۳. همکاری تیمی (Scrum/Agile و Jira)

- TEAM01 هدف محصول و backlog، TEAM02 برش کار و معیار پذیرش، TEAM03 برنامه‌ریزی و بازبینی، TEAM04 retrospective، TEAM05 گردش کار همان پروژه در Jira و Git Flow.

## ۲۴. مسیرهای انتخابی

- **Angular.** UI01 اتصال typed به API، UI02 فرم و خطای اعتبارسنجی، UI03 جریان هویت، UI04 کارگاه رابط کتابخانه. پیش‌نیاز ۲ و ۸.
- **Figma.** UX01 جریان رزرو، UX02 نمونهٔ قابل کلیک و بازخورد، UX03 تحویل رفتار صفحه به توسعه‌دهنده. پیش‌نیاز، قرارداد قابلیت در فصل ۲.
- **Stimulsoft / FastReport.** RPT01 مدل دادهٔ گزارش، RPT02 پارامتر و گروه‌بندی، RPT03 خروجی PDF و صحت اعداد و متن فارسی. پیش‌نیاز ۳ و ۶.
