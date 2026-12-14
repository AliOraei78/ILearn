"""Modular v4 Pilot Chapter Transformation for CSJ18 (LINQ Deferred Execution & EF Core Query Performance)."""
import sys
from pathlib import Path

_TOOLS_ROOT = str(Path(__file__).resolve().parents[1])
if _TOOLS_ROOT not in sys.path:
    sys.path.insert(0, _TOOLS_ROOT)
from modular_v4_common import make_lab


def apply(csj18: dict, assess_map: dict) -> None:
    """Upgrade CSJ18 to modular v4 (ChapterBriefing -> Lessons -> PRIMM ShopCore Labs -> Interview/Test-Out)."""
    csj18["Title"] = "اجرای تنبل، دام N+1 و بهینه‌سازی کوئری EF Core (ShopCore)"
    csj18["Topics"] = (
        "اجرای تنبل (`IEnumerable` vs `IQueryable`)، پیمایش چندباره، `CountBy`/`AggregateBy`؛ "
        "دام N+1 و انفجار کارتزین (`AsSplitQuery` + `RepeatableRead` و Covering Index در `ShopCore`)"
    )
    csj18["Objective"] = (
        "تشخیص دقیق زمان اجرای کوئری‌های LINQ، حذف پیمایش‌های تکراری و حذف کوئری‌های N+1 و سربار حافظه در EF Core بدون ایجاد عدم سازگاری داده."
    )
    csj18["Summary"] = (
        "در این فصل با تفکیک دقیق اجرای تنبل روی `IEnumerable<T>` و ترجمهٔ SQL روی `IQueryable<T>`، "
        "جلوگیری از پیمایش چندباره، به‌کارگیری `Select` برای Projection و حذف کوئری‌های N+1 و انفجار کارتزین در پروژهٔ `ShopCore` آشنا می‌شوی."
    )

    csj18["Example"] = (
        "using System;\n"
        "using System.Collections.Generic;\n"
        "using System.Linq;\n"
        "\n"
        "int evalCount = 0;\n"
        "IEnumerable<int> ReadOrders()\n"
        "{\n"
        "    foreach (var id in new[] { 10, 20, 30, 40, 50 })\n"
        "    {\n"
        "        evalCount++;\n"
        "        yield return id;\n"
        "    }\n"
        "}\n"
        "\n"
        "var topTwo = ReadOrders().Where(id => id > 10).Take(2).ToList();\n"
        "Console.WriteLine($\"Taken={string.Join(',', topTwo)}, Evals={evalCount}\");\n"
        "evalCount = 0;\n"
        "var once = ReadOrders().ToList();\n"
        "Console.WriteLine($\"Count={once.Count}, Sum={once.Sum()}, Evals={evalCount}\");"
    )
    csj18["ExampleOutput"] = "Taken=20,30, Evals=3\nCount=5, Sum=150, Evals=5"

    # Zero MCQs / legacy practice in modular v4 chapter
    csj18["Activities"] = []
    assess_map["CSJ18"] = []

    csj18["Sessions"] = [
        {
            "Title": "اجرای تنبل، پیمایش چندباره و خلاصه‌سازی (CountBy و AggregateBy)",
            "Goal": "تشخیص دقیق لحظهٔ اجرای `yield`/`IEnumerable` در برابر `IQueryable`، حذف پیمایش دوباره و استفادهٔ ایمن از Projection و `CountBy`.",
            "Text": (
                "### اجرای تنبل (`Deferred Execution`) و لحظهٔ واقعی اجرا\n\n"
                "متدهای زنجیره‌ای مانند `Where` و `Select` هنگام تعریف هیچ حلقه‌ای را اجرا نمی‌کنند و در `IQueryable<T>` هم هیچ کوئری SQL به دیتابیس نمی‌فرستند. "
                "اجرا دقیقاً زمانی آغاز می‌شود که نتیجه را با `foreach`، `ToList()`، `Count()` یا `FirstOrDefault()` مصرف کنی.\n\n"
                "- **پیمایش چندباره (Multiple Enumeration):** اگر یک `IEnumerable<T>` حاصل از `yield return` یا یک `IQueryable<T>` را یک‌بار با `Count()` بشماری و دوباره در `foreach` یا `Sum()` بخوانی، کل مسیر از ابتدا اجرا می‌شود.\n"
                "- **مرز خطرناک `IEnumerable` در برابر `IQueryable`:** تغییر نوع به `IEnumerable<Order>` پیش از `.Where(...)` یعنی کل جدول از دیتابیس به رم می‌آید و فیلتر درون .NET اجرا می‌شود.\n\n"
                "```csharp\n"
                "using System;\n"
                "using System.Collections.Generic;\n"
                "using System.Linq;\n"
                "\n"
                "int evalCount = 0;\n"
                "IEnumerable<int> StreamPendingOrderIds()\n"
                "{\n"
                "    int[] ids = [101, 102, 103];\n"
                "    foreach (var id in ids)\n"
                "    {\n"
                "        evalCount++;\n"
                "        yield return id;\n"
                "    }\n"
                "}\n"
                "\n"
                "var stream = StreamPendingOrderIds();\n"
                "int countFirst = stream.Count();\n"
                "int sumSecond = stream.Sum();\n"
                "Console.WriteLine($\"DoublePass: count={countFirst}, sum={sumSecond}, evals={evalCount}\");\n"
                "\n"
                "evalCount = 0;\n"
                "var materialized = StreamPendingOrderIds().ToList();\n"
                "Console.WriteLine($\"SinglePass: count={materialized.Count}, sum={materialized.Sum()}, evals={evalCount}\");\n"
                "\n"
                "var orders = new[]\n"
                "{\n"
                "    new OrderSummary(\"Paid\", 120m),\n"
                "    new OrderSummary(\"Pending\", 80m),\n"
                "    new OrderSummary(\"Paid\", 200m),\n"
                "};\n"
                "foreach (var pair in orders.CountBy(o => o.Status))\n"
                "    Console.WriteLine($\"CountBy {pair.Key}={pair.Value}\");\n"
                "foreach (var total in orders.AggregateBy(o => o.Status, 0m, (acc, o) => acc + o.Amount))\n"
                "    Console.WriteLine($\"TotalBy {total.Key}={total.Value}\");\n"
                "\n"
                "record OrderSummary(string Status, decimal Amount);\n"
                "```\n"
                "```output\n"
                "DoublePass: count=3, sum=306, evals=6\n"
                "SinglePass: count=3, sum=306, evals=3\n"
                "CountBy Paid=2\n"
                "CountBy Pending=1\n"
                "TotalBy Paid=320\n"
                "TotalBy Pending=80\n"
                "```\n\n"
                "### Projection دقیق و خلاصه‌سازی مدرن در دات‌نت ۱۰\n\n"
                "برای گزارش‌های خواندنی در `ShopCore` به‌جای کشیدن کل موجودیت `Order`، پیش از `ToListAsync()` با `.AsNoTracking().Select(...)` فقط ستون‌های لازم را از SQL بخوان. "
                "اگر داده‌های گزارش قبلاً در حافظه Materialize شده‌اند و فقط شمارش یا جمع کلیدمحور می‌خواهی، در .NET 9 و .NET 10 به‌جای ساخت گروه‌های موقت `GroupBy(...).Select(...)` از `CountBy` و `AggregateBy` استفاده کن تا Allocation کمتری بسازی.\n\n"
                "- **نکتهٔ مهم SQL:** متدهای `CountBy` و `AggregateBy` برای `IEnumerable<T>` در حافظه طراحی شده‌اند؛ برای ترجمه به SQL روی دیتابیس همچنان از `GroupBy` پیش از Materialization استفاده کن."
            ),
            "CommonMistake": (
                "دام رایج مصاحبه: صدا زدن `Any()` یا `Count()` روی یک `IEnumerable` یا `IQueryable` و سپس `foreach`/`ToList()` روی همان متغیر، یا برگرداندن `IQueryable` از متد پس از `Dispose` شدن `StoreDbContext`."
            ),
            "ResumeIndex": 0,
            "SessionType": "Lesson",
            "EstimatedMinutes": 14,
            "ActivityIds": [],
        },
        {
            "Title": "دام N+1، انفجار کارتزین (AsSplitQuery + RepeatableRead) و ایندکس پوششی",
            "Goal": "شناسایی و حذف کوئری‌های N+1، جلوگیری از انفجار کارتزین با `AsSplitQuery` و `RepeatableRead`، و هم‌ترازی `Select` با Covering Index.",
            "Text": (
                "### ریشهٔ دام N+1 و سربار `ChangeTracker`\n\n"
                "وقتی ۴۰۰ سفارش را بدون Projection می‌خوانی و درون حلقه برای هر سفارش `Items` یا `User` را جداگانه از دیتابیس می‌پرسی، ۱ کوئری اول به علاوهٔ ۴۰۰ کوئری بعدی یعنی **۴۰۱ رفت‌وبرگشت SQL** ایجاد می‌شود.\n\n"
                "- **چرا `AsNoTracking()` در کنار `Select` مهم است؟** بارگذاری کامل گراف `Order -> Items -> Product` درون `ChangeTracker` علاوه بر پهنای باند زیاد، Snapshotهای حافظه می‌سازد؛ در حالی که Projection مستقیم با `Select(o => new ...)` خودکار بدون Tracking و در یک کوئری اجرا می‌شود.\n\n"
                "### انفجار کارتزین، `AsSplitQuery()` و قید `RepeatableRead`\n\n"
                "اگر روی یک موجودیت دو کلکسیون موازی را با `Include` بخوانی (مثلاً `Orders -> Items` و `Orders -> Payments`)، SQL محصول دکارتی ردیف‌ها را برمی‌گرداند و داده تکراری از شبکه عبور می‌کند. "
                "استفاده از `.AsSplitQuery()` کوئری را به چند `SELECT` تمیز می‌شکند، اما یک ریسک مهم دارد.\n\n"
                "| روش اجرا | تعداد کوئری SQL | ریسک اصلی و زمان استفاده |\n"
                "| :--- | :--- | :--- |\n"
                "| Single `JOIN` با دو `Include` | ۱ کوئری | انفجار کارتزین وقتی هر دو کلکسیون چند ردیف دارند |\n"
                "| `AsSplitQuery()` تنها | ۲+ کوئری | نبود ثبات بین کوئری ۱ و ۲ هنگام تغییر هم‌زمان داده |\n"
                "| `AsSplitQuery()` + `RepeatableRead` | ۲+ کوئری | ایزولاسیون امن؛ برای گزارش حساس یا چاپ فاکتور |\n"
                "| Projection + Covering Index (`INCLUDE`) | ۱ کوئری | سریع‌ترین و کم‌مصرف‌ترین حالت برای APIهای لیستی |\n\n"
                "### ایندکس پوششی (Covering Index) همراه با Projection\n\n"
                "وقتی اندپوینت گزارش `ShopCore` فقط به `(Id, Status, PlacedAt, TotalAmount)` نیاز دارد و کوئری با `Select` فقط همان ستون‌ها را می‌خواهد، تعریف یک ایندکس ترکیبی روی `(PlacedAt DESC)` با `INCLUDE (Id, Status, TotalAmount)` و ایندکس روی `OrderItems(OrderId)` باعث می‌شود گزارش هم کم‌حجم باشد و هم بدون Key Lookup اجرا شود.\n\n"
                "### پیکربندی `OnModelCreating` و Migration بدون قطعی (`Expand-Contract`)\n\n"
                "در `OnModelCreating` محدودیت فیلدها را رها نکن: طول رشته (`HasMaxLength`) و دقت مالی (`HasPrecision(18, 2)`) را قفل کن، کلید مرکب را با `HasIndex(o => new { o.Status, o.PlacedAt })` بساز، و روی کلیدهای خارجی حساس مثل `User` به `Order` یا `Product` به `OrderItems` به‌جای پیش‌فرض مخرب `DeleteBehavior.Cascade` از `DeleteBehavior.Restrict` استفاده کن تا حذف یک موجودیت، سوابق مالی را نابود نکند.\n\n"
                "در تولید هرگز `EnsureCreated()` نزن؛ همیشه با `dotnet ef migrations add` نسخه بساز و با `dotnet ef migrations script --idempotent` (کنار جدول `__EFMigrationsHistory`) اعمال کن. برای حذف یا تغییر نام ستون (`DropColumn` / `RenameColumn`) حین اجرای هم‌زمان پادهای قدیمی و جدید، الگوی `Expand-Contract` را بزن: اول ستون جدید Nullable را اضافه و دوگانه پر کن، و تنها در Deploy بعدی ستون قدیمی را پاک کن.\n\n"
                "```csharp\n"
                "using System;\n"
                "using System.Collections.Generic;\n"
                "using System.Data;\n"
                "using System.Linq;\n"
                "using System.Threading;\n"
                "using System.Threading.Tasks;\n"
                "using Microsoft.EntityFrameworkCore;\n"
                "using ShopCore.Api.Features.Store;\n"
                "\n"
                "namespace ShopCore.Api.Features.Orders.ReportSample;\n"
                "\n"
                "public sealed record OrderReportItemDto(long Id, string Status, decimal TotalAmount, int ItemCount);\n"
                "\n"
                "public static class ReportQueries\n"
                "{\n"
                "    public static async Task<List<OrderReportItemDto>> GetLatestReportAsync(StoreDbContext db, CancellationToken ct)\n"
                "        => await db.Orders\n"
                "            .AsNoTracking()\n"
                "            .OrderByDescending(o => o.PlacedAt)\n"
                "            .Select(o => new OrderReportItemDto(o.Id, o.Status, o.TotalAmount, o.Items.Count))\n"
                "            .Take(400)\n"
                "            .ToListAsync(ct);\n"
                "\n"
                "    public static async Task<List<Order>> GetOrdersWithItemsAndPaymentsSafeAsync(StoreDbContext db, CancellationToken ct)\n"
                "    {\n"
                "        await using var tx = await db.Database.BeginTransactionAsync(IsolationLevel.RepeatableRead, ct);\n"
                "        var orders = await db.Orders\n"
                "            .AsNoTracking()\n"
                "            .AsSplitQuery()\n"
                "            .Include(o => o.Items)\n"
                "            .Include(o => o.Payments)\n"
                "            .OrderByDescending(o => o.PlacedAt)\n"
                "            .Take(100)\n"
                "            .ToListAsync(ct);\n"
                "        await tx.CommitAsync(ct);\n"
                "        return orders;\n"
                "    }\n"
                "}\n"
                "```\n\n"
                "```csharp\n"
                "using System;\n"
                "using System.Collections.Generic;\n"
                "using System.Linq;\n"
                "\n"
                "var orders = new[]\n"
                "{\n"
                "    (OrderId: 1L, Status: \"Paid\", Items: 3),\n"
                "    (OrderId: 2L, Status: \"Paid\", Items: 2),\n"
                "    (OrderId: 3L, Status: \"Pending\", Items: 4)\n"
                "};\n"
                "\n"
                "int nPlusOneQueries = 1 + orders.Length;\n"
                "var perStatus = orders.AggregateBy(o => o.Status, 0, (sum, o) => sum + o.Items);\n"
                "Console.WriteLine($\"SlowQueries={nPlusOneQueries}, FastQueries=1\");\n"
                "foreach (var item in perStatus)\n"
                "    Console.WriteLine($\"{item.Key}:Items={item.Value}\");\n"
                "```\n"
                "```output\n"
                "SlowQueries=4, FastQueries=1\n"
                "Paid:Items=5\n"
                "Pending:Items=4\n"
                "```"
            ),
            "CommonMistake": (
                "دام رایج مصاحبه: استفادهٔ کورکورانه از `AsSplitQuery()` در تراکنش‌های پیش‌فرض `ReadCommitted` بدون توجه به احتمال اضافه/حذف شدن `OrderItem` بین دو `SELECT`، یا گذاشتن `AsNoTracking()` روی سرویسی که قرار است همان Entity را ویرایش و `SaveChangesAsync()` کند."
            ),
            "ResumeIndex": 1,
            "SessionType": "Lesson",
            "EstimatedMinutes": 16,
            "ActivityIds": [],
        },
    ]

    csj18["PracticalLabs"] = [
        make_lab(
            "CSJ18-LAB-01",
            "واکشی بستهٔ شناسهٔ سفارش‌های فعال در `EnumerationTrapEndpoints`",
            "MicroLab",
            "BugAndFix",
            15,
            1,
            "src/ShopCore.Api/Features/Orders/EnumerationTrap/EnumerationTrapEndpoints.cs",
            [0],
            "فقط `.NET SDK` و `xunit` و `Microsoft.EntityFrameworkCore.Sqlite` (اجرای آنی بدون Docker؛ نکته: برای کارکرد SQLite `:memory:` باید `OpenConnectionAsync()` باز نگه داشته شود و `EnsureCreatedAsync()` جداول را بسازد)",
            "در `EnumerationTrapEndpoints.GetActiveOrderBatchAsync` وقتی ۳۰ سفارش با وضعیت `Status != \"Cancelled\"` وجود داشته باشد و `batchSize` برابر `10` باشد، پس از اجرای `stream.Count()` و سپس `stream.Take(batchSize).ToList()` مقدار `EvalCount` چند می‌شود و چرا؟",
            """using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Routing;
using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Store;

namespace ShopCore.Api.Features.Orders.EnumerationTrap;

public sealed record ActiveOrderBatchResult(int Total, int BatchCount, int EvalCount, string Sql);

public static class EnumerationTrapEndpoints
{
    public static async Task<ActiveOrderBatchResult> GetActiveOrderBatchAsync(
        StoreDbContext db,
        int batchSize = 10,
        CancellationToken ct = default)
    {
        int evalCount = 0;
        var activeFromDb = await db.Orders
            .Where(o => o.Status != "Cancelled")
            .OrderByDescending(o => o.Id)
            .ToListAsync(ct);

        IEnumerable<long> StreamActiveOrderIds()
        {
            foreach (var o in activeFromDb)
            {
                evalCount++;
                yield return o.Id;
            }
        }

        var stream = StreamActiveOrderIds();
        int total = stream.Count();
        var firstBatch = stream.Take(batchSize).ToList();
        return new ActiveOrderBatchResult(total, firstBatch.Count, evalCount, "MATERIALIZED_ALL_ROWS");
    }

    public static IEndpointRouteBuilder MapEnumerationTrapLab(this IEndpointRouteBuilder app)
    {
        app.MapGet("/labs/csj18/enumeration", async (StoreDbContext db, CancellationToken ct) =>
            Results.Ok(await GetActiveOrderBatchAsync(db, 2500, ct)));
        return app;
    }
}""",
            "`stream.Count()` کل ۳۰ سفارش را می‌شمارد و سپس `stream.Take(10).ToList()` دوباره ۱۰ عنصر اول همان جریان `yield` را از ابتدا پیمایش می‌کند؛ پس `EvalCount == 40` ثبت می‌شود و علاوه بر آن کل ردیف‌های `Orders` بدون `Select` در `ChangeTracker` بارگذاری شده‌اند.",
            "",
            """using System;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Routing;
using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Store;

namespace ShopCore.Api.Features.Orders.EnumerationTrap;

public sealed record ActiveOrderBatchResult(int Total, int BatchCount, int EvalCount, string Sql);

public static class EnumerationTrapEndpoints
{
    public static IQueryable<long> BuildActiveOrderIdsQuery(StoreDbContext db, int batchSize) =>
        db.Orders
            .AsNoTracking()
            .Where(o => o.Status != "Cancelled")
            .OrderByDescending(o => o.Id)
            .Select(o => o.Id)
            .Take(batchSize);

    public static async Task<ActiveOrderBatchResult> GetActiveOrderBatchAsync(
        StoreDbContext db,
        int batchSize = 10,
        CancellationToken ct = default)
    {
        var baseQuery = db.Orders
            .AsNoTracking()
            .Where(o => o.Status != "Cancelled");

        int total = await baseQuery.CountAsync(ct);
        var batchQuery = BuildActiveOrderIdsQuery(db, batchSize);
        string sql = batchQuery.ToQueryString();
        var batchIds = await batchQuery.ToListAsync(ct);
        return new ActiveOrderBatchResult(total, batchIds.Count, 0, sql);
    }

    public static IEndpointRouteBuilder MapEnumerationTrapLab(this IEndpointRouteBuilder app)
    {
        app.MapGet("/labs/csj18/enumeration", async (StoreDbContext db, CancellationToken ct) =>
            Results.Ok(await GetActiveOrderBatchAsync(db, 2500, ct)));
        return app;
    }
}""",
            """using System;
using System.Threading.Tasks;
using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Orders.EnumerationTrap;
using ShopCore.Api.Features.Store;
using Xunit;

namespace ShopCore.Tests.Features.Orders.EnumerationTrap;

public sealed class CSJ18Lab01Tests
{
    [Fact]
    public async Task SingleSqlProjectionEliminatesMultipleEnumerationAndFullEntityMaterialization()
    {
        var opt = new DbContextOptionsBuilder<StoreDbContext>()
            .UseSqlite("DataSource=:memory:")
            .Options;
        await using var db = new StoreDbContext(opt);
        await db.Database.OpenConnectionAsync();
        await db.Database.EnsureCreatedAsync();

        var user = new User { FullName = "Ali", Email = "ali@shopcore.local", CreatedAt = DateTimeOffset.UtcNow };
        db.Users.Add(user);
        await db.SaveChangesAsync();

        for (int i = 0; i < 30; i++)
            db.Orders.Add(new Order { UserId = user.Id, Status = "Paid", TotalAmount = 100m, PlacedAt = DateTimeOffset.UtcNow.AddMinutes(-i) });
        await db.SaveChangesAsync();

        var result = await EnumerationTrapEndpoints.GetActiveOrderBatchAsync(db, 10);
        Assert.Equal(30, result.Total);
        Assert.Equal(10, result.BatchCount);
        Assert.Equal(0, result.EvalCount);
        Assert.Contains("LIMIT", result.Sql, StringComparison.OrdinalIgnoreCase);
        Assert.DoesNotContain("TotalAmount", result.Sql, StringComparison.OrdinalIgnoreCase);
    }
}""",
            initial_tests="""using System;
using System.Threading.Tasks;
using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Orders.EnumerationTrap;
using ShopCore.Api.Features.Store;
using Xunit;

namespace ShopCore.Tests.Features.Orders.EnumerationTrap;

public sealed class CSJ18Lab01InitialTests
{
    [Fact]
    public async Task DoublePassOverYieldStreamAndFullMaterializationRevealsWaste()
    {
        var opt = new DbContextOptionsBuilder<StoreDbContext>()
            .UseSqlite("DataSource=:memory:")
            .Options;
        await using var db = new StoreDbContext(opt);
        await db.Database.OpenConnectionAsync();
        await db.Database.EnsureCreatedAsync();

        var user = new User { FullName = "Ali", Email = "ali@shopcore.local", CreatedAt = DateTimeOffset.UtcNow };
        db.Users.Add(user);
        await db.SaveChangesAsync();

        for (int i = 0; i < 30; i++)
            db.Orders.Add(new Order { UserId = user.Id, Status = "Paid", TotalAmount = 100m, PlacedAt = DateTimeOffset.UtcNow.AddMinutes(-i) });
        await db.SaveChangesAsync();

        var result = await EnumerationTrapEndpoints.GetActiveOrderBatchAsync(db, 10);
        Assert.Equal(30, result.Total);
        Assert.Equal(10, result.BatchCount);
        Assert.Equal(40, result.EvalCount);
        Assert.Equal("MATERIALIZED_ALL_ROWS", result.Sql);
    }
}""",
            investigate_steps=[
                "در کد اولیه پیش از `stream.Count()`، دستور `var cached = StreamActiveOrderIds().ToList();` بگذار و تست را بزن تا ببینی `EvalCount` از `40` به `30` افت می‌کند، اما هنوز کل ستون‌های `Orders` در `ChangeTracker` لود شده‌اند.",
                "در تست اولیه خط `int total = stream.Count();` را کامنت کن و فقط `firstBatch` را بخوان؛ ببین چطور با همان تغییرِ مصرف‌کننده، `EvalCount` تغییر می‌کند.",
            ],
            modify_task=(
                "در همان کلاس `EnumerationTrapEndpoints` متد `GetActiveOrderBatchAsync` را طوری اصلاح کن که با `.AsNoTracking()`، شمارش سمت SQL (`CountAsync()`) و Projection تک‌ستونه (`Select(o => o.Id).Take(batchSize)`) کار کند تا `EvalCount == 0` شود و `Sql` فقط شامل ستون `Id` و `LIMIT` باشد (فایل را اصلاح کن و `CSJ18Lab01Tests` را سبز کن)."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/PaymentBatch/OrderPaymentBatchReader.cs` و تست `tests/ShopCore.Tests/Features/Orders/PaymentBatch/OrderPaymentBatchReaderTests.cs` | "
                "در `ShopCore` سرویس `OrderPaymentBatchReader` را بساز که بدون واکشی موجودیت‌های `Payment`، تعداد کل و ۲۰ شناسهٔ آخر پرداخت‌های بالای ۵۰۰ را با `AsNoTracking` + `Select` برگرداند و با `dotnet test tests/ShopCore.Tests --filter OrderPaymentBatchReaderTests` سبز شود."
            ),
        ),
        make_lab(
            "CSJ18-LAB-02",
            "شمارش کوئری‌های SQL در گزارش سفارش‌های `DailyReportEndpoints`",
            "CrisisLab",
            "PerformanceBenchmark",
            45,
            2,
            "src/ShopCore.Api/Features/Orders/DailyReport/DailyReportEndpoints.cs",
            [1],
            "فقط `.NET SDK` و `xunit` و `Microsoft.EntityFrameworkCore.Sqlite` برای شبیه‌سازی فوری (یا `Postgres 18` اختیاری؛ نکته: `Volatile.Read` شمارندهٔ کوئری بین نخ‌ها را بدون کش قدیمی رجیستر می‌خواند)",
            "در `DailyReportEndpoints.GetDailyReportAsync` وقتی ۲۰ سفارش وجود دارد و داخل حلقه برای هر سفارش `db.OrderItems.CountAsync(...)` اجرا می‌شود، چند دستور SQL در `SqlCounterInterceptor.QueryCount` شمرده می‌شود؟",
            """using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Routing;
using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Store;

namespace ShopCore.Api.Features.Orders.DailyReport;

public sealed record DailyReportRow(long Id, string Status, decimal TotalAmount, int ItemCount);
public sealed record DailyReportResult(int Queries, double ElapsedMs, long AllocatedBytes, int Count);

public static class DailyReportEndpoints
{
    public static async Task<DailyReportResult> GetDailyReportAsync(
        StoreDbContext db,
        SqlCounterInterceptor sqlCounter,
        int limit = 400,
        CancellationToken ct = default)
    {
        sqlCounter.Reset();
        var startTs = Stopwatch.GetTimestamp();
        var allocBefore = GC.GetTotalAllocatedBytes(precise: true);

        var orders = await db.Orders
            .OrderByDescending(o => o.Id)
            .Take(limit)
            .ToListAsync(ct);

        var rows = new List<DailyReportRow>(orders.Count);
        foreach (var order in orders)
        {
            var itemCount = await db.OrderItems.CountAsync(i => i.OrderId == order.Id, ct);
            rows.Add(new DailyReportRow(order.Id, order.Status, order.TotalAmount, itemCount));
        }

        var elapsedMs = Stopwatch.GetElapsedTime(startTs).TotalMilliseconds;
        var allocatedBytes = GC.GetTotalAllocatedBytes(precise: true) - allocBefore;
        var queries = Volatile.Read(ref sqlCounter.QueryCount);
        return new DailyReportResult(queries, elapsedMs, allocatedBytes, rows.Count);
    }

    public static IEndpointRouteBuilder MapDailyReportEndpoints(this IEndpointRouteBuilder app)
    {
        app.MapGet("/labs/csj18/report", async (StoreDbContext db, SqlCounterInterceptor sqlCounter, CancellationToken ct) =>
            Results.Ok(await GetDailyReportAsync(db, sqlCounter, 400, ct)));
        return app;
    }
}""",
            "تست `CSJ18Lab02InitialTests` برای ۲۰ سفارش دقیقاً `Queries == 21` (۱ کوئری سفارش + ۲۰ کوئری `COUNT` تکی در حلقه) و در ۴۰۰ سفارش زنده دقیقاً ۴۰۱ کوئری با Tracking کامل را ثبت می‌کند.",
            "",
            """using System;
using System.Collections.Generic;
using System.Data;
using System.Diagnostics;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Routing;
using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Store;

namespace ShopCore.Api.Features.Orders.DailyReport;

public sealed record DailyReportRow(long Id, string Status, decimal TotalAmount, int ItemCount);
public sealed record DailyReportResult(int Queries, double ElapsedMs, long AllocatedBytes, int Count);

public static class DailyReportEndpoints
{
    public static IQueryable<DailyReportRow> BuildFastReportQuery(StoreDbContext db, int limit = 400) =>
        db.Orders
            .AsNoTracking()
            .OrderByDescending(o => o.Id)
            .Select(o => new DailyReportRow(o.Id, o.Status, o.TotalAmount, o.Items.Count))
            .Take(limit);

    public static async Task<DailyReportResult> GetDailyReportAsync(
        StoreDbContext db,
        SqlCounterInterceptor sqlCounter,
        int limit = 400,
        CancellationToken ct = default)
    {
        sqlCounter.Reset();
        var startTs = Stopwatch.GetTimestamp();
        var allocBefore = GC.GetTotalAllocatedBytes(precise: true);

        var rows = await BuildFastReportQuery(db, limit).ToListAsync(ct);

        var elapsedMs = Stopwatch.GetElapsedTime(startTs).TotalMilliseconds;
        var allocatedBytes = GC.GetTotalAllocatedBytes(precise: true) - allocBefore;
        var queries = Volatile.Read(ref sqlCounter.QueryCount);
        return new DailyReportResult(queries, elapsedMs, allocatedBytes, rows.Count);
    }

    public static async Task<int> ExecuteSplitSafeSummaryAsync(
        StoreDbContext db,
        SqlCounterInterceptor sqlCounter,
        int limit = 100,
        CancellationToken ct = default)
    {
        sqlCounter.Reset();
        await using var tx = await db.Database.BeginTransactionAsync(IsolationLevel.RepeatableRead, ct);
        var orders = await db.Orders
            .AsNoTracking()
            .AsSplitQuery()
            .Include(o => o.Items)
            .Include(o => o.Payments)
            .OrderByDescending(o => o.Id)
            .Take(limit)
            .ToListAsync(ct);
        await tx.CommitAsync(ct);
        return orders.Count;
    }

    public static IEndpointRouteBuilder MapDailyReportEndpoints(this IEndpointRouteBuilder app)
    {
        app.MapGet("/labs/csj18/report", async (StoreDbContext db, SqlCounterInterceptor sqlCounter, CancellationToken ct) =>
            Results.Ok(await GetDailyReportAsync(db, sqlCounter, 400, ct)));
        return app;
    }
}""",
            """using System;
using System.Threading;
using System.Threading.Tasks;
using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Orders.DailyReport;
using ShopCore.Api.Features.Store;
using Xunit;

namespace ShopCore.Tests.Features.Orders.DailyReport;

public sealed class CSJ18Lab02Tests
{
    [Fact]
    public async Task SingleQueryProjectionReduces21SqlRoundTripsTo1()
    {
        var counter = new SqlCounterInterceptor();
        var options = new DbContextOptionsBuilder<StoreDbContext>()
            .UseSqlite("DataSource=:memory:")
            .AddInterceptors(counter)
            .Options;

        await using var db = new StoreDbContext(options);
        await db.Database.OpenConnectionAsync();
        await db.Database.EnsureCreatedAsync();

        var user = new User { FullName = "Sara", Email = "sara@shopcore.local", CreatedAt = DateTimeOffset.UtcNow };
        db.Users.Add(user);
        await db.SaveChangesAsync();

        for (int i = 0; i < 20; i++)
        {
            var order = new Order { UserId = user.Id, Status = "Paid", TotalAmount = 50m, PlacedAt = DateTimeOffset.UtcNow.AddMinutes(-i) };
            order.Items.Add(new OrderItem { Product = new Product { Sku = $"SKU-{i}", Title = "Item", Price = 50m, Stock = 5 }, Quantity = 1, UnitPrice = 50m });
            db.Orders.Add(order);
        }
        await db.SaveChangesAsync();

        var result = await DailyReportEndpoints.GetDailyReportAsync(db, counter, 20);
        Assert.Equal(20, result.Count);
        Assert.Equal(1, result.Queries);

        var npgsqlOptions = new DbContextOptionsBuilder<StoreDbContext>()
            .UseNpgsql("Host=localhost;Port=5432;Database=shopcore;Username=postgres;Password=DevPassword!123")
            .Options;
        await using var pgDb = new StoreDbContext(npgsqlOptions);
        string sql = DailyReportEndpoints.BuildFastReportQuery(pgDb, 400).ToQueryString();
        Assert.Contains("LIMIT", sql, StringComparison.OrdinalIgnoreCase);
        Assert.Contains("OrderItems", sql, StringComparison.OrdinalIgnoreCase);
    }
}""",
            setup_files=(
                "```csharp\n"
                "// src/ShopCore.Api/Features/Orders/DailyReport/SqlCounterInterceptor.cs\n"
                "using System.Data.Common;\n"
                "using System.Threading;\n"
                "using System.Threading.Tasks;\n"
                "using Microsoft.EntityFrameworkCore.Diagnostics;\n\n"
                "namespace ShopCore.Api.Features.Orders.DailyReport;\n\n"
                "public sealed class SqlCounterInterceptor : DbCommandInterceptor\n"
                "{\n"
                "    public int QueryCount;\n"
                "    public void Reset() => Interlocked.Exchange(ref QueryCount, 0);\n\n"
                "    public override InterceptionResult<DbDataReader> ReaderExecuting(\n"
                "        DbCommand command, CommandEventData eventData, InterceptionResult<DbDataReader> result)\n"
                "    {\n"
                "        Interlocked.Increment(ref QueryCount);\n"
                "        return base.ReaderExecuting(command, eventData, result);\n"
                "    }\n\n"
                "    public override ValueTask<InterceptionResult<DbDataReader>> ReaderExecutingAsync(\n"
                "        DbCommand command, CommandEventData eventData, InterceptionResult<DbDataReader> result, CancellationToken ct = default)\n"
                "    {\n"
                "        Interlocked.Increment(ref QueryCount);\n"
                "        return base.ReaderExecutingAsync(command, eventData, result, ct);\n"
                "    }\n\n"
                "    public override InterceptionResult<object> ScalarExecuting(\n"
                "        DbCommand command, CommandEventData eventData, InterceptionResult<object> result)\n"
                "    {\n"
                "        Interlocked.Increment(ref QueryCount);\n"
                "        return base.ScalarExecuting(command, eventData, result);\n"
                "    }\n\n"
                "    public override ValueTask<InterceptionResult<object>> ScalarExecutingAsync(\n"
                "        DbCommand command, CommandEventData eventData, InterceptionResult<object> result, CancellationToken ct = default)\n"
                "    {\n"
                "        Interlocked.Increment(ref QueryCount);\n"
                "        return base.ScalarExecutingAsync(command, eventData, result, ct);\n"
                "    }\n"
                "}\n"
                "```"
            ),
            initial_tests="""using System;
using System.Threading.Tasks;
using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Orders.DailyReport;
using ShopCore.Api.Features.Store;
using Xunit;

namespace ShopCore.Tests.Features.Orders.DailyReport;

public sealed class CSJ18Lab02InitialTests
{
    [Fact]
    public async Task LoopCountCausesNPlusOneSqlRoundTrips()
    {
        var counter = new SqlCounterInterceptor();
        var options = new DbContextOptionsBuilder<StoreDbContext>()
            .UseSqlite("DataSource=:memory:")
            .AddInterceptors(counter)
            .Options;

        await using var db = new StoreDbContext(options);
        await db.Database.OpenConnectionAsync();
        await db.Database.EnsureCreatedAsync();

        var user = new User { FullName = "Sara", Email = "sara@shopcore.local", CreatedAt = DateTimeOffset.UtcNow };
        db.Users.Add(user);
        await db.SaveChangesAsync();

        for (int i = 0; i < 20; i++)
            db.Orders.Add(new Order { UserId = user.Id, Status = "Paid", TotalAmount = 50m, PlacedAt = DateTimeOffset.UtcNow.AddMinutes(-i) });
        await db.SaveChangesAsync();

        var result = await DailyReportEndpoints.GetDailyReportAsync(db, counter, 20);
        Assert.Equal(20, result.Count);
        Assert.Equal(21, result.Queries);
    }
}""",
            investigate_steps=[
                "در کد اولیه به‌جای حلقهٔ `CountAsync` موقتاً `.Include(o => o.Items).Include(o => o.Payments)` بگذار و `.ToQueryString()` را چاپ کن تا ضرب ردیف‌ها (انفجار کارتزین) در `JOIN` یگانه را ببینی.",
                "در همان آزمایش یک کوئری با `.AsSplitQuery()` بنویس و ببین `sqlCounter.QueryCount` چگونه به جای ۱ یا ۲۱ عدد به تعداد کلکسیون‌ها (۳ یا بیشتر) تغییر می‌کند و چرا برای هماهنگی نیاز به `RepeatableRead` دارد.",
                "خروجی `ToQueryString()` روی `Npgsql` را چاپ کن و ببین یک ایندکس `Orders(\"PlacedAt\" DESC) INCLUDE (\"Id\", \"Status\", \"TotalAmount\")` چه ستون‌هایی را بدون Key Lookup می‌پوشاند.",
            ],
            modify_task=(
                "در همان فایل `DailyReportEndpoints.cs`، متد `GetDailyReportAsync` را با `.AsNoTracking()` و Projection تک‌کوئری (`BuildFastReportQuery`) اصلاح کن تا `Queries == 1` شود و متد `ExecuteSplitSafeSummaryAsync` را با `AsSplitQuery()` درون تراکنش `RepeatableRead` بیفزا تا `CSJ18Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/UserSpendReport/UserOrderSpendReport.cs` و تست `tests/ShopCore.Tests/Features/Orders/UserSpendReport/UserOrderSpendReportTests.cs` | "
                "در `ShopCore` گزارش `UserOrderSpendReport` بساز که مجموع پرداخت‌ها و تعداد سفارش‌های ۲۰ کاربر اخیر را در دقیقاً ۱ کوئری SQL برگرداند و با `dotnet test tests/ShopCore.Tests --filter UserOrderSpendReportTests` و `Assert.Equal(1, queries)` روی SQLite `:memory:` سبز شود."
            ),
            requires_docker_db=True,
            failure_mode="در کوئری چندکلکسیونی بدون `AsSplitQuery` انفجار کارتزین رخ می‌دهد و با `AsSplitQuery` بدون `RepeatableRead` احتمال Data Drift میان `SELECT`های جداگانه هست.",
            tradeoff="استفاده از `SqlCounterInterceptor` در CI بازگشت N+1 را مسدود می‌کند و ایندکس پوششی (`INCLUDE`) خواندن گزارش را در ازای هزینهٔ جزئی نوشتن سریع‌تر می‌کند.",
        ),
        make_lab(
            "CSJ18-LAB-03",
            "تولید کوئری `JOIN` میان `Users` و `Orders` در EF Core 10 (`OrderJoinQueries`)",
            "MicroLab",
            "TechniqueVsWithout",
            10,
            3,
            "src/ShopCore.Api/Features/Orders/JoinQueries/OrderJoinQueries.cs",
            [1],
            "فقط `.NET SDK`، `Npgsql.EntityFrameworkCore.PostgreSQL` (بدون نیاز به سرور Postgres زنده — تولید SQL با `ToQueryString`) و `xunit`",
            "در `OrderJoinQueries.BuildOrderUserJoinSql` وقتی از `SelectMany(..., DefaultIfEmpty())` برای الحاق `Users` به `Orders` استفاده می‌شود، در رشتهٔ SQL تولیدی کلیدواژهٔ `LEFT JOIN` می‌بینیم یا `RIGHT JOIN`؟",
            """using System.Linq;
using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Store;

namespace ShopCore.Api.Features.Orders.JoinQueries;

public static class OrderJoinQueries
{
    public static string BuildOrderUserJoinSql(StoreDbContext db)
    {
        var query = db.Orders
            .AsNoTracking()
            .SelectMany(
                o => db.Users.Where(u => u.Id == o.UserId).DefaultIfEmpty(),
                (o, u) => o.Status + ":" + (u != null ? u.Email : "guest"));
        return query.ToQueryString();
    }
}""",
            "ترجمهٔ الگوی قدیمی `SelectMany` + `DefaultIfEmpty()` روی Postgres یک `LEFT JOIN` پیچیده‌تر تولید می‌کند و از عملگر بومی `RIGHT JOIN` EF Core 10 استفاده نمی‌کند.",
            "",
            """using System.Linq;
using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Store;

namespace ShopCore.Api.Features.Orders.JoinQueries;

public static class OrderJoinQueries
{
    public static string BuildOrderUserJoinSql(StoreDbContext db)
    {
        var query = db.Users
            .AsNoTracking()
            .RightJoin(
                db.Orders.AsNoTracking(),
                u => u.Id,
                o => o.UserId,
                (u, o) => o.Status + ":" + (u != null ? u.Email : "guest"));
        return query.ToQueryString();
    }
}""",
            """using System;
using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Orders.JoinQueries;
using ShopCore.Api.Features.Store;
using Xunit;

namespace ShopCore.Tests.Features.Orders.JoinQueries;

public sealed class CSJ18Lab03Tests
{
    [Fact]
    public void EfCore10RightJoinTranslatesToSqlRightJoin()
    {
        var options = new DbContextOptionsBuilder<StoreDbContext>()
            .UseNpgsql("Host=localhost;Port=5432;Database=shopcore;Username=postgres;Password=DevPassword!123")
            .Options;
        using var db = new StoreDbContext(options);
        string sql = OrderJoinQueries.BuildOrderUserJoinSql(db);
        Assert.Contains("RIGHT JOIN", sql, StringComparison.OrdinalIgnoreCase);
    }
}""",
            initial_tests="""using System;
using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Orders.JoinQueries;
using ShopCore.Api.Features.Store;
using Xunit;

namespace ShopCore.Tests.Features.Orders.JoinQueries;

public sealed class CSJ18Lab03InitialTests
{
    [Fact]
    public void LegacySelectManyProducesLeftJoinInsteadOfRightJoin()
    {
        var options = new DbContextOptionsBuilder<StoreDbContext>()
            .UseNpgsql("Host=localhost;Port=5432;Database=shopcore;Username=postgres;Password=DevPassword!123")
            .Options;
        using var db = new StoreDbContext(options);
        string sql = OrderJoinQueries.BuildOrderUserJoinSql(db);
        Assert.DoesNotContain("RIGHT JOIN", sql, StringComparison.OrdinalIgnoreCase);
        Assert.Contains("LEFT JOIN", sql, StringComparison.OrdinalIgnoreCase);
    }
}""",
            investigate_steps=[
                "در کد اولیه `AsNoTracking()` را بردار و نوع خروجی `(o, u) => o.Status + ...` را به برگرداندن خود موجودیت‌های `o` و `u` تغییر بده؛ چرا هنگام بازگشت فقط ستون/رشته نیازی به `ChangeTracker` نیست؟",
                "در `SelectMany` اولیه `.DefaultIfEmpty()` را موقتاً پاک کن و SQL جدید (`ToQueryString()`) را ببین تا تبدیل شدن کوئری از `LEFT JOIN` به `INNER JOIN` و حذف سفارش‌های بدون کاربر را مشاهده کنی.",
            ],
            modify_task=(
                "در همان متد `OrderJoinQueries.BuildOrderUserJoinSql`، کوئری را با متد بومی EF Core 10 `.RightJoin(...)` بازنویسی کن تا `CSJ18Lab03Tests` وجود `RIGHT JOIN` واقعی را در SQL تأیید کند."
            ),
            make_challenge=(
                "مسیر فایل: `src/ShopCore.Api/Features/Orders/PaymentJoin/PaymentJoinQueries.cs` و تست `tests/ShopCore.Tests/Features/Orders/PaymentJoin/PaymentJoinQueriesTests.cs` | "
                "در `ShopCore` متدی برای گزارش سفارش‌ها و پرداخت‌ها با `.LeftJoin(...)` بساز تا سفارش‌های بدون پرداخت نیز نگه داشته شوند و با `dotnet test tests/ShopCore.Tests --filter PaymentJoinQueriesTests` و `ToQueryString()` وجود `LEFT JOIN` سبز شود."
            ),
        ),
    ]

    csj18["JobReady"] = {
        "IsFoundationPrimer": False,
        "UsesModularFlow": True,
        "BriefingEstimatedMinutes": 7,
        "InterviewEstimatedMinutes": 20,
        "CoreQuestion": (
            "چرا یک کوئری ظاهراً ساده در LINQ یا EF Core ناگهان کل جدول را پیمایش چندباره می‌کند یا صدها کوئری N+1 می‌زند، و چگونه بین Projection، `AsSplitQuery` و Tracking تصمیم درست بگیریم؟"
        ),
        "BigPicture": (
            "در معماری بک‌اند فروشگاه **ShopCore**، کوئری‌های LINQ تا پیش از فراخوانی عملگرهای مصرف‌کننده فقط درخت عبارت (`Expression Tree`) یا جریان تنبل (`yield`) هستند. "
            "فهم مرز بین `IEnumerable<T>` (در حافظه) و `IQueryable<T>` (ترجمه به SQL) همراه با `Select` Projection، `AsNoTracking` و ایندکس پوششی مستقیم‌ترین اثر را بر P99 Latency و مصرف حافظه دارد."
        ),
        "ProblemSolved": (
            "توقف اجرای ناخواستهٔ چندباره روی داده‌های جریانی، پیشگیری از بارگذاری کل ردیف‌ها و ستون‌های غیرضروری در گزارش‌های پرتکرار، و حذف کوئری‌های N+1 و انفجار کارتزین در EF Core."
        ),
        "WhenNotToUse": (
            "روی کوئری‌هایی که بلافاصله برای ویرایش موجودیت و فراخوانی `SaveChangesAsync()` استفاده می‌شوند نباید `AsNoTracking()` گذاشت؛ و `AsSplitQuery()` را در تراکنش‌های پیش‌فرض بدون `RepeatableRead` روی داده‌های پرتغییر به کار نبر."
        ),
        "EssentialPrerequisitesNote": (
            "آشنایی با تفاوت `IEnumerable<T>` و `IQueryable<T>`، کلکسیون‌های پایه (`List<T>`) و ساختار مدل‌های `Order` / `OrderItem` در EF Core."
        ),
        "ReviewDeepSummary": (
            "کوئری‌های `Where`/`Select` تنبل هستند و فقط با Materialize شدن اجرا می‌شوند. تغییر نوع به `IEnumerable` پیش از `Where` فیلتر را به رم می‌کشاند. "
            "پیمایش دوگانه با `Count()` و سپس `foreach` کار را دو برابر می‌کند (`evalCount`). "
            "برای گزارش فقط-خواندنی از `.AsNoTracking().Select(...)` تک‌کوئری و برای خلاصه‌سازی حافظه‌ای در دات‌نت ۱۰ از `CountBy`/`AggregateBy` استفاده کن؛ برای چندین `Include` هم‌زمان `.AsSplitQuery()` درون تراکنش `RepeatableRead` جلوی انفجار کارتزین و ناهماهنگی داده را می‌گیرد."
        ),
        "RedFlags": [
            "فراخوانی `ToList()` روی کل جدول پیش از اعمال `Where` یا `Take`",
            "پیمایش دوبارهٔ جریان واحد با `.Count()` یا `.Any()` و سپس `foreach`/`ToList()`",
            "برگرداندن `IQueryable<T>` از لایهٔ Repository پس از بسته شدن `DbContext`",
            "استفادهٔ کورکورانه از `.AsSplitQuery()` در کنار نوشتن‌های هم‌زمان بدون `RepeatableRead`",
        ],
        "ProjectChecklist": [],
        "Interview": {
            "ScenarioTitle": "گزارش کند سفارش‌ها و پیمایش چندباره در اندپوینت ShopCore",
            "MainQuestion": (
                "در یک اندپوینت گزارش‌گیری **ShopCore**، کد زیر هنگام واکشی آخرین سفارش‌های `Pending` با افت شدید سرعت و مصرف بالای حافظه روبه‌رو شده است. "
                "سه ایراد بنیادین این کد از نظر اجرای LINQ و رفتار EF Core چیست و چگونه با کمترین کوئری SQL و بدون تغییر کنترل هم‌زمانی آن را اصلاح می‌کنی؟"
            ),
            "Code": (
                "public async Task<object> GetPendingSummary(StoreDbContext db)\n"
                "{\n"
                "    IEnumerable<Order> all = await db.Orders.Include(o => o.Items).ToListAsync();\n"
                "    var pending = all.Where(o => o.Status == \"Pending\");\n"
                "    int total = pending.Count();\n"
                "    var top = pending.Take(20).Select(o => new { o.Id, Items = o.Items.Count }).ToList();\n"
                "    return new { total, top };\n"
                "}"
            ),
            "FollowUps": [
                "اگر همین گزارش دو کلکسیون موازی `Items` و `Payments` را با `AsSplitQuery()` واکشی کند، بدون چه سطح ایزولاسیونی احتمال ناهماهنگی داده وجود دارد؟",
                "چه تفاوتی بین خلاصه‌سازی داده‌های Materializeشده با `CountBy`/`AggregateBy` در دات‌نت ۱۰ و `GroupBy` در `IQueryable` وجود دارد؟",
            ],
            "ModelAnswer": (
                "ایراد اول **بارگذاری کل جدول در حافظه** است (`ToListAsync()` پیش از `Where` کل ردیف‌ها و ستون‌های `Orders` و `OrderItems` را می‌کشد و در ChangeTracker نگه می‌دارد). "
                "ایراد دوم **پیمایش چندباره روی جریان تنبل `IEnumerable`** است: `pending` یک بار برای `Count()` و یک بار برای `Take(20).ToList()` فیلتر و اسکن می‌شود. "
                "ایراد سوم **نبود Projection در SQL (`Select`) و نبود فیلتر/ایندکس در دیتابیس** است که ترافیک و GC Allocation را بالا می‌برد. "
                "راه‌حل تمیز نوشتن فیلتر و `Select` روی `IQueryable` با `.AsNoTracking()` پیش از Materialize شدن و تعریف Covering Index روی `(Status, PlacedAt)` است. "
                "در سناریوی دو کلکسیون موازی، `.AsSplitQuery()` جلوی انفجار کارتزین را می‌گیرد اما باید درون تراکنش `RepeatableRead` اجرا شود تا تغییر هم‌زمان ردیف‌ها بین کوئری اول و دوم Snapshot را خراب نکند؛ همچنین `CountBy`/`AggregateBy` فقط روی داده‌های داخل حافظه اجرا می‌شوند در حالی که `GroupBy` روی `IQueryable` به `GROUP BY` سمت SQL ترجمه می‌شود."
            ),
            "Rubric": [
                {
                    "Criterion": "تشخیص بارگذاری زودهنگام کل جدول در حافظه (`ToListAsync` پیش از `Where`) و سربار `ChangeTracker`",
                    "Weight": 30,
                    "RedFlagHint": "پیشنهاد تغییر ترتیب فقط با اضافه کردن `AsNoTracking` بدون بردن `Where` به SQL",
                    "LinkedLessonResumeIndex": 0,
                    "LinkedLabId": "CSJ18-LAB-01",
                },
                {
                    "Criterion": "توضیح دقیق پیمایش چندباره (`pending.Count()` + `pending.Take(20).ToList()`) و مرز `IEnumerable`/`IQueryable` و `CountBy`",
                    "Weight": 20,
                    "RedFlagHint": "تصور این‌که متغیر `var pending` پس از `Where` یک لیست کش‌شده در حافظه است",
                    "LinkedLessonResumeIndex": 0,
                    "LinkedLabId": "CSJ18-LAB-01",
                },
                {
                    "Criterion": "طراحی Projection تک‌کوئری (`AsNoTracking` + `Select`) برای حذف N+1 و کاهش شبکه و Allocation",
                    "Weight": 30,
                    "RedFlagHint": "حذف N+1 با `ToList()` روی کل جدول یا استفاده از `AsNoTracking` برای موجودیتی که قرار است ویرایش شود",
                    "LinkedLessonResumeIndex": 1,
                    "LinkedLabId": "CSJ18-LAB-02",
                },
                {
                    "Criterion": "تبیین موازنهٔ `AsSplitQuery()` + `IsolationLevel.RepeatableRead` در برابر انفجار کارتزین و کاربرد Covering Index",
                    "Weight": 20,
                    "RedFlagHint": "استفاده از `AsSplitQuery` برای گزارش‌های پرتغییر بدون تراکنش با سطح ایزولاسیون مناسب",
                    "LinkedLessonResumeIndex": 1,
                    "LinkedLabId": "CSJ18-LAB-02",
                },
            ],
        },
        "AdditionalInterviews": [
            {
                "ScenarioTitle": "حذف زنجیره‌ای با DeleteBehavior.Cascade و Migration مخرب بدون Expand-Contract",
                "MainQuestion": (
                    "در **ShopCore**، حذف یک `User` یا `Product` ناگهان کل سفارش‌ها و `OrderItems` مالی مرتبط را با پیش‌فرض `DeleteBehavior.Cascade` پاک کرده و اجرای `DropColumn` حین استقرار، نسخهٔ قبلی API را با خطا انداخته است. "
                    "چطور در `OnModelCreating` قیدهای ایمن (`DeleteBehavior.Restrict`، `HasPrecision(18, 2)`، `HasIndex`) می‌گذاری و با الگوی `Expand-Contract` و `dotnet ef migrations script --idempotent` آپدیت بدون قطعی می‌دهی؟"
                ),
                "Code": (
                    "// خطرناک در OnModelCreating و Migration تک‌مرحله‌ای:\n"
                    "modelBuilder.Entity<Order>().HasOne(o => o.User).WithMany(u => u.Orders)\n"
                    "    .OnDelete(DeleteBehavior.Cascade);\n"
                    "migrationBuilder.DropColumn(name: \"LegacyCode\", table: \"Orders\");"
                ),
                "FollowUps": [
                    "چرا فراخوانی `EnsureCreated()` در محیط تولید به‌جای زنجیرهٔ `dotnet ef migrations add` خطرناک است و جدول `__EFMigrationsHistory` چه نقشی دارد؟",
                    "اگر حین استقرار غلتان (Rolling Deploy) بخواهیم ستون `LegacyCode` را بدون خطای نسخهٔ قدیمی API در جدول `Orders` حذف کنیم، دو مرحلهٔ دقیق `Expand-Contract` چیست؟",
                ],
                "ModelAnswer": (
                    "در رابطه‌های الزامی، EF Core پیش‌فرض `DeleteBehavior.Cascade` می‌گذارد که با حذف کاربر یا محصول می‌تواند سوابق مالی سفارش‌ها را پاک کند؛ در `OnModelCreating` باید صریحاً `.OnDelete(DeleteBehavior.Restrict)` بگذاریم، فیلدهای مالی و متنی را با `HasPrecision(18, 2)` و `HasMaxLength` مقید کنیم و برای کوئری‌های پرتکرار ایندکس ترکیبی `HasIndex(o => new { o.Status, o.PlacedAt })` بسازیم.\n\n"
                    "برای تغییر اسکیما بدون قطعی (`Zero-Downtime`) در استقرار غلتان، حذف یا تغییر نام مستقیم (`DropColumn`/`RenameColumn`) ممنوع است چون پادهای نسخهٔ قبلی هنوز ستون را در `SELECT` می‌خوانند؛ باید با الگوی `Expand-Contract` پیش برویم و SQL استقرار را با `dotnet ef migrations script --idempotent` بسازیم. در محیط تولید هم هرگز از `EnsureCreated()` استفاده نمی‌شود چون جدول `__EFMigrationsHistory` را مدیریت نمی‌کند و امکان اجرای Migrationهای بعدی را می‌بندد."
                ),
                "Rubric": [
                    {
                        "Criterion": "جلوگیری از حذف زنجیره‌ای با `DeleteBehavior.Restrict` و تنظیم `HasPrecision(18, 2)` / `HasIndex` در `OnModelCreating`",
                        "Weight": 35,
                        "RedFlagHint": "رها کردن `DeleteBehavior.Cascade` روی روابط مالی سفارش و کاربر",
                        "LinkedLessonResumeIndex": 1,
                        "LinkedLabId": "CSJ18-LAB-02",
                    },
                    {
                        "Criterion": "طراحی دو مرحلهٔ `Expand-Contract` برای پرهیز از خرابی پادهای قبلی حین `DropColumn` / `RenameColumn`",
                        "Weight": 35,
                        "RedFlagHint": "پیشنهاد تغییر نام یا حذف ستون درون یک Deploy هم‌زمان با تغییر کد API",
                        "LinkedLessonResumeIndex": 1,
                        "LinkedLabId": "CSJ18-LAB-02",
                    },
                    {
                        "Criterion": "تمایز `EnsureCreated()` با `dotnet ef migrations add` / `dotnet ef migrations script --idempotent` و نقش `__EFMigrationsHistory`",
                        "Weight": 30,
                        "RedFlagHint": "توصیه به اجرای `EnsureCreated()` در استارتاپ سرویس Production",
                        "LinkedLessonResumeIndex": 1,
                        "LinkedLabId": "CSJ18-LAB-02",
                    },
                ],
            },
            {
                "ScenarioTitle": "انفجار کارتزین دو Include هم‌زمان و دام AsSplitQuery بدون تراکنش",
                "MainQuestion": (
                    "در **ShopCore** کوئری سفارش با `.Include(o => o.Items).Include(o => o.Payments)` بعد از رشد داده به ۱۲ برابر حجم جدول رسیده است. "
                    "چرا این اتفاق می‌افتد و اگر صرفاً `.AsSplitQuery()` اضافه کنی چه ریسک هم‌زمانی ایجاد می‌شود؟"
                ),
                "Code": (
                    "var orders = await db.Orders\n"
                    "    .Include(o => o.Items)\n"
                    "    .Include(o => o.Payments)\n"
                    "    .Take(200)\n"
                    "    .ToListAsync(ct);"
                ),
                "FollowUps": [
                    "چگونه هم جلوی انفجار کارتزین را بگیری و هم بین دو کوئریِ SplitQuery ثبات Snapshot حفظ کنی؟",
                ],
                "ModelAnswer": (
                    "در تک‌کوئری `JOIN` بین دو کلکسیون هم‌سطح، دیتابیس **محصول دکارتی (Cartesian Product)** می‌سازد و مثلاً برای هر سفارش با ۴ قلم و ۳ پرداخت (`Payments`)، ۱۲ ردیف با تکرار کامل ستون‌های `Order` برمی‌گرداند. "
                    "افزودن `.AsSplitQuery()` هر کلکسیون را در یک `SELECT` مجزا می‌خواند، اما بدون تراکنش `IsolationLevel.RepeatableRead` اگر بین `SELECT` اول و دوم ردیفی درج یا ویرایش شود داده ناسازگار می‌شود. "
                    "بنابراین یا از Projection مجزا روی ستون‌های موردنیاز استفاده کن، یا `.AsSplitQuery()` را درون تراکنش `RepeatableRead` اجرا کن."
                ),
                "Rubric": [
                    {
                        "Criterion": "تشخیص انفجار کارتزین (`M × K` ردیف تکراری) بر اثر دو `Include` هم‌سطح روی کلکسیون",
                        "Weight": 35,
                        "RedFlagHint": "تصور این‌که اضافه کردن `Include` دوم فقط ردیف‌های همان زیرجدول را می‌فرستد",
                        "LinkedLessonResumeIndex": 1,
                        "LinkedLabId": "CSJ18-LAB-02",
                    },
                    {
                        "Criterion": "تبیین ریسک ناهماهنگی داده میان `SELECT`های `.AsSplitQuery()` در نبود ایزولاسیون کافی",
                        "Weight": 35,
                        "RedFlagHint": "فعال‌سازی سراسری `AsSplitQuery` برای همهٔ کوئری‌ها بدون بررسی نیاز به ثبات Snapshot",
                        "LinkedLessonResumeIndex": 1,
                        "LinkedLabId": "CSJ18-LAB-02",
                    },
                    {
                        "Criterion": "انتخاب درست بین `BeginTransactionAsync(IsolationLevel.RepeatableRead)` یا `Select` Projection تک‌کوئری",
                        "Weight": 30,
                        "RedFlagHint": "تغییر وضعیت `SaveChanges` یا رها کردن `ChangeTracker` روی گراف چندمجموعه‌ای بدون نیاز به ویرایش",
                        "LinkedLessonResumeIndex": 1,
                        "LinkedLabId": "CSJ18-LAB-02",
                    },
                ],
            },
            {
                "ScenarioTitle": "انتخاب اشتباه بین CountBy/AggregateBy در حافظه و GroupBy در SQL",
                "MainQuestion": (
                    "توسعه‌دهنده‌ای برای گرفتن مجموع فروش هر وضعیت در **ShopCore** جدول سفارش‌ها را به `.AsEnumerable()` می‌برد تا از `AggregateBy` استفاده کند. "
                    "چه ایرادی رخ می‌دهد و جای درست `GroupBy` در برابر `CountBy`/`AggregateBy` و ایندکس پوششی کجاست؟"
                ),
                "Code": (
                    "var totals = db.Orders\n"
                    "    .AsNoTracking()\n"
                    "    .AsEnumerable()\n"
                    "    .AggregateBy(o => o.Status, 0m, (sum, o) => sum + o.TotalAmount);"
                ),
                "FollowUps": [
                    "چطور یک Covering Index با `INCLUDE` کوئری گزارش وضعیت سفارش را بدون مراجعه به Heap جدول سریع‌تر می‌کند؟",
                ],
                "ModelAnswer": (
                    "متد `.AsEnumerable()` ترجمه به SQL را قطع می‌کند و کل سطرها و ستون‌های جدول `Orders` را به حافظهٔ سرویس می‌آورد؛ `CountBy` و `AggregateBy` در دات‌نت ۱۰ برای کار روی مجموعه‌های از پیش Materializeشده در رم عالی هستند، "
                    "اما روی جدول دیتابیس باید `GroupBy(o => o.Status).Select(...)` سمت `IQueryable` اجرا شود تا فقط چند سطر خلاصه برگردد. "
                    "اگر هم یک گزارش لیستی فقط به چند ستون مشخص نیاز دارد، تعریف ایندکس ترکیبی روی ستون مرتب‌سازی یا فیلتر با `INCLUDE (Id, Status, TotalAmount)` همراه با `Select` اجازهٔ Index-Only Scan را می‌دهد."
                ),
                "Rubric": [
                    {
                        "Criterion": "تشخیص قطع ترجمه به SQL با `.AsEnumerable()` و کشیدن کل جدول به حافظهٔ برنامه",
                        "Weight": 40,
                        "RedFlagHint": "گمان این‌که `AsEnumerable().AggregateBy(...)` به `GROUP BY` در SQL ترجمه می‌شود",
                        "LinkedLessonResumeIndex": 0,
                        "LinkedLabId": "CSJ18-LAB-01",
                    },
                    {
                        "Criterion": "تفکیک صحیح کاربرد `GroupBy` (سمت `IQueryable`/SQL) از `CountBy`/`AggregateBy` (درون حافظه)",
                        "Weight": 30,
                        "RedFlagHint": "بارگذاری کامل Entity برای خلاصه‌سازی عددی ساده روی دیتابیس",
                        "LinkedLessonResumeIndex": 0,
                        "LinkedLabId": "CSJ18-LAB-01",
                    },
                    {
                        "Criterion": "توضیح نقش Covering Index (`INCLUDE`) همراه Projection (`Select`) برای حذف Key Lookup",
                        "Weight": 30,
                        "RedFlagHint": "ایندکس‌گذاری روی همهٔ ستون‌ها بدون توجه به هزینهٔ Write یا بدون هم‌راستایی با ستون‌های `Select`",
                        "LinkedLessonResumeIndex": 1,
                        "LinkedLabId": "CSJ18-LAB-02",
                    },
                ],
            },
        ],
    }
    from followups_v4 import apply_followups_to_lesson
    apply_followups_to_lesson("CSJ18", csj18)
