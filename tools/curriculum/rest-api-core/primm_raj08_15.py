"""PRIMM-compliant PracticalLabs for rest-api-core P2..P3 first half (RAJ08..RAJ15)."""
from __future__ import annotations

import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parents[1]
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from modular_v4_common import make_lab


LABS_RAJ08_15: dict[str, list[dict]] = {
    "RAJ08": [
        make_lab(
            "RAJ08-LAB-01",
            "نحوهٔ خواندن هدر و Query با `[AsParameters]` در `OrderQueryBinding`",
            "MicroLab",
            "TechniqueVsWithout",
            12,
            1,
            "src/ShopCore.Api/Features/Orders/Binding/OrderQueryBinding.cs",
            [0],
            "فقط `.NET SDK`، `Microsoft.AspNetCore.TestHost` و `xunit` (بدون Docker و دیتابیس؛ `TestServer` درخواست HTTP واقعی را درون حافظه شبیه‌سازی می‌کند)",
            "در `OrderSearchQueryParams` فیلد `StoreCode` صفت نگاشت از هدر را ندارد؛ اگر کلاینت `/api/bind/orders?status=Paid` را همراه با هدر `X-Store-Code: TEH-02` بفرستد، خروجی `store` برابر `MAIN` می‌ماند یا مقدار هدر را می‌گیرد؟",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;

namespace ShopCore.Api.Features.Orders.Binding;

public sealed record OrderSearchQueryParams(
    [FromQuery] string? Status,
    string StoreCode = "MAIN");

public static class OrderQueryBinding
{
    public static void MapCompositeOrderBinding(this WebApplication app)
    {
        app.MapGet("/api/bind/orders", ([AsParameters] OrderSearchQueryParams q) =>
            TypedResults.Ok(new { status = q.Status ?? "All", store = q.StoreCode }));
    }
}""",
            "در نبود `[FromHeader(Name = \"X-Store-Code\")]`، مدل‌بایندر دنبال پارامتر Query به نام `storeCode` می‌گردد نه هدر `X-Store-Code`؛ بنابراین هدر نادیده گرفته شده و مقدار پیش‌فرض `MAIN` برمی‌گردد!",
            "",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;

namespace ShopCore.Api.Features.Orders.Binding;

public sealed record OrderSearchQueryParams(
    [FromQuery] string? Status,
    [FromHeader(Name = "X-Store-Code")] string StoreCode = "MAIN");

public static class OrderQueryBinding
{
    public static void MapCompositeOrderBinding(this WebApplication app)
    {
        app.MapGet("/api/bind/orders", ([AsParameters] OrderSearchQueryParams q) =>
            TypedResults.Ok(new { status = q.Status ?? "All", store = q.StoreCode }));
    }
}""",
            """using System.Net.Http.Json;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Binding;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Binding;

public sealed class RAJ08Lab01Tests
{
    private sealed record BindResp(string Status, string Store);

    [Fact]
    public async Task AsParametersBindsQueryAndHeaderTogether()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapCompositeOrderBinding();
        await app.StartAsync();

        var req = new HttpRequestMessage(HttpMethod.Get, "/api/bind/orders?status=Paid");
        req.Headers.Add("X-Store-Code", "TEH-02");
        var resp = await (await app.GetTestClient().SendAsync(req)).Content.ReadFromJsonAsync<BindResp>();
        Assert.Equal("Paid", resp!.Status);
        Assert.Equal("TEH-02", resp.Store);
    }
}""",
            initial_tests="""using System.Net.Http.Json;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Binding;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Binding;

public sealed class RAJ08Lab01InitialTests
{
    private sealed record BindResp(string Status, string Store);

    [Fact]
    public async Task MissingFromHeaderFallsBackToDefaultMainAndIgnoresHeader()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapCompositeOrderBinding();
        await app.StartAsync();

        var req = new HttpRequestMessage(HttpMethod.Get, "/api/bind/orders?status=Paid");
        req.Headers.Add("X-Store-Code", "TEH-02");
        var resp = await (await app.GetTestClient().SendAsync(req)).Content.ReadFromJsonAsync<BindResp>();
        Assert.Equal("MAIN", resp!.Store);
    }
}""",
            investigate_steps=[
                "موقتاً در `RAJ08Lab01InitialTests` هدر `X-Store-Code` را از درخواست حذف کن و پارامتر `?storeCode=SHZ-1` را در URL بفرست؛ چرا مدل‌بایندر پیش‌فرض بدون صفت `FromHeader` دنبال نام فیلد در Query می‌گردد؟",
                "ببین اگر ۶ پارامتر Route، Query و Header را جداگانه در امضای lambda بگذاری در برابر تجمیع در یک record با `[AsParameters]` چه تفاوتی در خوانایی امضای Endpoint ایجاد می‌شود.",
            ],
            modify_task=(
                "در همان `OrderSearchQueryParams` صفت `[FromHeader(Name = \"X-Store-Code\")]` را به `StoreCode` اضافه کن تا مقدار `TEH-02` از هدر خوانده شود و `RAJ08Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Invoices/InvoiceLookupEndpoint.cs` و تست `tests/ShopCore.Tests/Features/Invoices/InvoiceLookupEndpointTests.cs` را با `[AsParameters] InvoiceLookupQuery` بساز تا Route و Query و Header `X-Currency` هم‌زمان Bind شوند و با `dotnet test tests/ShopCore.Tests --filter InvoiceLookupEndpointTests` اجرا کن."
            ),
        ),
        make_lab(
            "RAJ08-LAB-02",
            "تزریق سرویس و تنظیمات با چرخه‌عمر متفاوت در `OrderPricingWorker` (`DI Scopes`)",
            "CrisisLab",
            "BugAndFix",
            18,
            2,
            "src/ShopCore.Api/Features/Orders/Binding/OrderPricingWorker.cs",
            [1],
            "فقط `.NET SDK`، `Microsoft.Extensions.DependencyInjection`، `Microsoft.Extensions.Options` و `xunit` (بدون Docker و دیتابیس)",
            "در `BackgroundPricingHost` سرویس `OrderPricingWorker` به صورت `Singleton` ثبت شده و دو وابستگی `IOptionsSnapshot<OrderPricingOptions>` و `ScopedAuditLedger` را در سازنده می‌گیرد؛ با `ValidateScopes = true` هنگام ساخت Container چه رخ می‌دهد و با `false` آیا `LedgerScope` بین دو فراخوانی تغییر می‌کند؟",
            """using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Options;

namespace ShopCore.Api.Features.Orders.Binding;

public sealed class OrderPricingOptions
{
    public decimal VipDiscountPercent { get; set; } = 10m;
}

public sealed class ScopedAuditLedger
{
    public Guid ScopeId { get; } = Guid.NewGuid();
}

public sealed class OrderPricingWorker(
    IOptionsSnapshot<OrderPricingOptions> snapshot,
    ScopedAuditLedger ledger)
{
    public (decimal Discount, Guid LedgerScope) QuoteForOrder()
        => (snapshot.Value.VipDiscountPercent, ledger.ScopeId);
}

public static class BackgroundPricingHost
{
    public static ServiceProvider BuildContainer(bool validateScopes)
    {
        var sc = new ServiceCollection();
        sc.AddOptions<OrderPricingOptions>();
        sc.AddScoped<ScopedAuditLedger>();
        sc.AddSingleton<OrderPricingWorker>();
        return sc.BuildServiceProvider(new ServiceProviderOptions
        {
            ValidateScopes = validateScopes,
            ValidateOnBuild = validateScopes
        });
    }
}""",
            "تزریق سرویس `Scoped` (`ScopedAuditLedger` یا `DbContext` یا `IOptionsSnapshot<T>`) داخل یک `Singleton` یک **`Captive Dependency`** می‌سازد: با `ValidateScopes = true` اپ سر بوت با `InvalidOperationException` می‌شکند و با `ValidateScopes = false` مقدار اولین اسکوپ برای کل عمر سرور منجمد می‌ماند!",
            "",
            """using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Options;

namespace ShopCore.Api.Features.Orders.Binding;

public sealed class OrderPricingOptions
{
    public decimal VipDiscountPercent { get; set; } = 10m;
}

public sealed class ScopedAuditLedger
{
    public Guid ScopeId { get; } = Guid.NewGuid();
}

public sealed class OrderPricingWorker(
    IOptionsMonitor<OrderPricingOptions> optionsMonitor,
    IServiceScopeFactory scopeFactory)
{
    public (decimal Discount, Guid LedgerScope) QuoteForOrder()
    {
        using var scope = scopeFactory.CreateScope();
        var ledger = scope.ServiceProvider.GetRequiredService<ScopedAuditLedger>();
        return (optionsMonitor.CurrentValue.VipDiscountPercent, ledger.ScopeId);
    }
}

public static class BackgroundPricingHost
{
    public static ServiceProvider BuildContainer(bool validateScopes)
    {
        var sc = new ServiceCollection();
        sc.AddOptions<OrderPricingOptions>();
        sc.AddScoped<ScopedAuditLedger>();
        sc.AddSingleton<OrderPricingWorker>();
        return sc.BuildServiceProvider(new ServiceProviderOptions
        {
            ValidateScopes = validateScopes,
            ValidateOnBuild = validateScopes
        });
    }
}""",
            """using Microsoft.Extensions.DependencyInjection;
using ShopCore.Api.Features.Orders.Binding;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Binding;

public sealed class RAJ08Lab02Tests
{
    [Fact]
    public void OptionsMonitorAndScopeFactoryEliminateCaptiveDependencyUnderValidateScopes()
    {
        using var sp = BackgroundPricingHost.BuildContainer(validateScopes: true);
        var worker = sp.GetRequiredService<OrderPricingWorker>();

        var first = worker.QuoteForOrder();
        var second = worker.QuoteForOrder();

        Assert.Equal(10m, first.Discount);
        Assert.NotEqual(first.LedgerScope, second.LedgerScope);
    }
}""",
            initial_tests="""using Microsoft.Extensions.DependencyInjection;
using ShopCore.Api.Features.Orders.Binding;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Binding;

public sealed class RAJ08Lab02InitialTests
{
    [Fact]
    public void SingletonCapturingScopedLedgerAndOptionsSnapshotTriggersCaptiveDependency()
    {
        var agg = Assert.Throws<AggregateException>(() => BackgroundPricingHost.BuildContainer(validateScopes: true));
        Assert.Contains(agg.InnerExceptions, e => e is InvalidOperationException);

        using var uncheckedSp = BackgroundPricingHost.BuildContainer(validateScopes: false);
        var worker = uncheckedSp.GetRequiredService<OrderPricingWorker>();
        var first = worker.QuoteForOrder();
        var second = worker.QuoteForOrder();

        Assert.Equal(first.LedgerScope, second.LedgerScope);
    }
}""",
            investigate_steps=[
                "در `RAJ08Lab02InitialTests` ببین چطور با `ValidateScopes = true` و `ValidateOnBuild = true` خطای `AggregateException` (حاوی `InvalidOperationException`) همان لحظهٔ `BuildServiceProvider` پرتاب می‌شود، اما با `validateScopes: false` هیچ خطایی نمی‌دهد و `first.LedgerScope == second.LedgerScope` منجمد می‌ماند.",
                "در `OrderPricingWorker` موقتاً تنها `IOptionsMonitor<OrderPricingOptions>` را جایگزین کن (و `ScopedAuditLedger` را نگه دار) و `dotnet test` را بزن تا ببینی چرا برای سرویس `Scoped` خود `IServiceScopeFactory` نیز لازم است.",
            ],
            modify_task=(
                "در همان `OrderPricingWorker` سازنده را به `(IOptionsMonitor<OrderPricingOptions> optionsMonitor, IServiceScopeFactory scopeFactory)` تغییر بده و در `QuoteForOrder()` با `using var scope = scopeFactory.CreateScope();` یک نمونهٔ تازه از `ScopedAuditLedger` بساز تا `RAJ08Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Billing/InvoicePdfJobRunner.cs` و تست `tests/ShopCore.Tests/Features/Billing/InvoicePdfJobRunnerTests.cs` را به صورت `Singleton` دارای `IServiceScopeFactory` و `IOptionsMonitor` بساز و زیر `ValidateScopes = true` با `dotnet test tests/ShopCore.Tests --filter InvoicePdfJobRunnerTests` تستش کن."
            ),
            failure_mode="تزریق مستقیم `DbContext`، `Scoped` Service یا `IOptionsSnapshot<T>` در سازندهٔ یک `Singleton` / `BackgroundService` که در محیط Production قفل و دادهٔ کهنه می‌سازد.",
            tradeoff="استفاده از `IServiceScopeFactory.CreateScope()` برای سرویس‌های `Scoped` و `IOptionsMonitor<T>` برای تنظیمات درون `Singleton` هر دو عمر را جدا و پاک نگه می‌دارد.",
        ),
    ],
    "RAJ09": [
        make_lab(
            "RAJ09-LAB-01",
            "رفتار مرتب‌سازی سفارشی و مقادیر برابر در `OrderCatalogSorter`",
            "MicroLab",
            "BugAndFix",
            12,
            1,
            "src/ShopCore.Api/Features/Orders/Paging/OrderCatalogSorter.cs",
            [0, 1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `OrderCatalogSorter.SortOrNull` هنگام ارسال چند ردیف با تاریخ `PlacedAt` یکسان (`[1, 3, 2]`) و ورودی `\"PasswordHash\"`، خروجی چه ترتیبی می‌گیرد و آیا ورودی ناشناس `null` برمی‌گرداند؟",
            """namespace ShopCore.Api.Features.Orders.Paging;

public sealed record OrderSortRow(long Id, decimal Amount, DateTimeOffset PlacedAt);

public static class OrderCatalogSorter
{
    public static IReadOnlyList<OrderSortRow>? SortOrNull(
        IEnumerable<OrderSortRow> rows,
        string? sortKey)
    {
        return (sortKey ?? "id").ToLowerInvariant() switch
        {
            "amount" => rows.OrderByDescending(r => r.Amount).ToList(),
            "placed_at" => rows.OrderByDescending(r => r.PlacedAt).ToList(),
            _ => rows.OrderBy(r => r.Id).ToList()
        };
    }
}""",
            "در تاریخ‌های مساوی، ترتیب سطرها بدون Tie-Breaker یکتای `Id` غیردترمینستیک می‌شود (`[1, 3, 2]`) و کلید ناشناس یا حساس مثل `\"PasswordHash\"` به جای ردشدن (`null`) با ترتیب پیش‌فرض عبور می‌کند.",
            "",
            """namespace ShopCore.Api.Features.Orders.Paging;

public sealed record OrderSortRow(long Id, decimal Amount, DateTimeOffset PlacedAt);

public static class OrderCatalogSorter
{
    public static IReadOnlyList<OrderSortRow>? SortOrNull(
        IEnumerable<OrderSortRow> rows,
        string? sortKey)
    {
        return (sortKey ?? "id").ToLowerInvariant() switch
        {
            "id" => rows.OrderBy(r => r.Id).ToList(),
            "amount" => rows.OrderByDescending(r => r.Amount).ThenByDescending(r => r.Id).ToList(),
            "placed_at" => rows.OrderByDescending(r => r.PlacedAt).ThenByDescending(r => r.Id).ToList(),
            _ => null
        };
    }
}""",
            """using System.Linq;
using ShopCore.Api.Features.Orders.Paging;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Paging;

public sealed class RAJ09Lab01Tests
{
    [Fact]
    public void WhitelistRejectsUnknownSort_AndTieBreakerOrdersEqualDatesDeterministically()
    {
        Assert.Null(OrderCatalogSorter.SortOrNull([], "PasswordHash"));

        var t = new DateTimeOffset(2026, 12, 1, 10, 0, 0, TimeSpan.Zero);
        var sorted = OrderCatalogSorter.SortOrNull(
            [new(1, 50m, t), new(3, 50m, t), new(2, 50m, t)],
            "placed_at");
        Assert.Equal([3L, 2L, 1L], sorted!.Select(x => x.Id).ToArray());
    }
}""",
            initial_tests="""using System.Linq;
using ShopCore.Api.Features.Orders.Paging;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Paging;

public sealed class RAJ09Lab01InitialTests
{
    [Fact]
    public void MissingWhitelistAndTieBreakerAcceptUnknownSortAndPreserveInputOrder()
    {
        Assert.NotNull(OrderCatalogSorter.SortOrNull([], "PasswordHash"));

        var t = new DateTimeOffset(2026, 12, 1, 10, 0, 0, TimeSpan.Zero);
        var sorted = OrderCatalogSorter.SortOrNull(
            [new(1, 50m, t), new(3, 50m, t), new(2, 50m, t)],
            "placed_at");
        Assert.Equal([1L, 3L, 2L], sorted!.Select(x => x.Id).ToArray());
    }
}""",
            investigate_steps=[
                "در `RAJ09Lab01InitialTests` یک ورودی دارای دو رکورد با `Amount` برابر (`50m`) و کلید `\"amount\"` امتحان کن و `dotnet test tests/ShopCore.Tests --filter RAJ09Lab01InitialTests` را ببین؛ چرا بدون ستون یکتای دوم ترتیب سطرها روی مقادیر برابر پایدار نیست؟",
                "اگر رشتهٔ `?sort=PasswordHash` به جای یک `switch` بسته مستقیم به ابزاری مثل Dynamic LINQ داده شود، چه خطر امنیتی یا کندی کوئری بدون ایندکس ایجاد می‌کند؟",
            ],
            modify_task=(
                "در همان `OrderCatalogSorter.SortOrNull` شاخهٔ پیش‌فرض `_` را به `null` تغییر بده (فقط Whitelist مجاز بماند) و `.ThenByDescending(r => r.Id)` را روی `amount` و `placed_at` اضافه کن تا `RAJ09Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Catalog/ProductCatalogSorter.cs` و تست `tests/ShopCore.Tests/Features/Catalog/ProductCatalogSorterTests.cs` را با لیست مجاز `\"price\"`, `\"stock\"`, `\"id\"` و `.ThenByDescending(p => p.Id)` بساز و رد شدن کلید ناشناس را با `dotnet test tests/ShopCore.Tests --filter ProductCatalogSorterTests` تأیید کن."
            ),
        ),
        make_lab(
            "RAJ09-LAB-02",
            "اثر درج رکورد تازه میان دو صفحه در `OpaqueCursorPager`",
            "CrisisLab",
            "TechniqueVsWithout",
            18,
            2,
            "src/ShopCore.Api/Features/Orders/Paging/OpaqueCursorPager.cs",
            [0, 1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `OpaqueCursorPager.GetKeysetPage` صفحهٔ ۱ دو آیتم اول (`[10, 9]`) را برمی‌گرداند؛ اگر پیش از درخواست صفحهٔ ۲ دو سفارش جدید (`12, 11`) بالای لیست درج شوند و کد با شماره صفحهٔ Offset کار کند، صفحهٔ ۲ شامل رکوردهای تکراری (`[10, 9]`) می‌شود یا ادامهٔ واقعی (`[8, 7]`)؟",
            """using System.Text;

namespace ShopCore.Api.Features.Orders.Paging;

public sealed record CursorPage<T>(IReadOnlyList<T> Items, string? NextCursor, bool HasMore);

public static class OpaqueCursorPager
{
    public static CursorPage<long> GetKeysetPage(IReadOnlyList<long> descSortedIds, string? cursor, int limit)
    {
        int skip = cursor is null ? 0 : int.Parse(cursor);
        var items = descSortedIds.Skip(skip).Take(limit).ToList();
        bool hasMore = skip + items.Count < descSortedIds.Count;
        string? nextCursor = hasMore ? (skip + items.Count).ToString() : null;
        return new CursorPage<long>(items, nextCursor, hasMore);
    }
}""",
            "در مدل `Skip/Take` وقتی ردیف‌های جدید `12` و `11` بالای جدول می‌آیند، `Skip(2)` دوباره ردیف‌های صفحهٔ قبل (`[10, 9]`) را تکرار می‌کند؛ علاوه بر این، خواندن `.Count` کل جدول در دیتابیس میلیونی هزینهٔ `SELECT COUNT(*)` سنگین دارد.",
            "",
            """using System.Text;

namespace ShopCore.Api.Features.Orders.Paging;

public sealed record CursorPage<T>(IReadOnlyList<T> Items, string? NextCursor, bool HasMore);

public static class OpaqueCursorPager
{
    public static string EncodeCursor(long id)
        => Convert.ToBase64String(Encoding.UTF8.GetBytes($"id:{id}")).TrimEnd('=').Replace('+', '-').Replace('/', '_');

    public static long? DecodeCursor(string? token)
    {
        if (string.IsNullOrWhiteSpace(token)) return null;
        string padded = token.Replace('-', '+').Replace('_', '/');
        padded = padded.PadRight(padded.Length + (4 - padded.Length % 4) % 4, '=');
        string raw = Encoding.UTF8.GetString(Convert.FromBase64String(padded));
        return raw.StartsWith("id:") && long.TryParse(raw.AsSpan(3), out long id) ? id : null;
    }

    public static CursorPage<long> GetKeysetPage(IEnumerable<long> descSortedIds, string? cursor, int limit)
    {
        long? lastId = DecodeCursor(cursor);
        var query = descSortedIds;
        if (lastId is { } id)
            query = query.Where(x => x < id);

        var fetched = query.Take(limit + 1).ToList();
        bool hasMore = fetched.Count > limit;
        var pageItems = hasMore ? fetched.Take(limit).ToList() : fetched;
        string? nextCursor = hasMore && pageItems.Count > 0 ? EncodeCursor(pageItems[^1]) : null;
        return new CursorPage<long>(pageItems, nextCursor, hasMore);
    }
}""",
            """using ShopCore.Api.Features.Orders.Paging;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Paging;

public sealed class RAJ09Lab02Tests
{
    [Fact]
    public void KeysetPaginationWithLimitPlusOneSurvivesNewInsertsWithoutDuplicates()
    {
        var tableDesc = new List<long> { 10, 9, 8, 7, 6 };
        var p1 = OpaqueCursorPager.GetKeysetPage(tableDesc, cursor: null, limit: 2);
        Assert.Equal([10L, 9L], p1.Items);
        Assert.True(p1.HasMore);
        Assert.NotNull(p1.NextCursor);

        tableDesc.Insert(0, 11);
        tableDesc.Insert(0, 12);

        var p2 = OpaqueCursorPager.GetKeysetPage(tableDesc, p1.NextCursor, limit: 2);
        Assert.Equal([8L, 7L], p2.Items);
        Assert.True(p2.HasMore);

        var p3 = OpaqueCursorPager.GetKeysetPage(tableDesc, p2.NextCursor, limit: 2);
        Assert.Equal([6L], p3.Items);
        Assert.False(p3.HasMore);
        Assert.Null(p3.NextCursor);
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.Paging;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Paging;

public sealed class RAJ09Lab02InitialTests
{
    [Fact]
    public void OffsetPaginationDuplicatesRow9AfterNewTopInserts()
    {
        var tableDesc = new List<long> { 10, 9, 8, 7, 6 };
        var p1 = OpaqueCursorPager.GetKeysetPage(tableDesc, cursor: null, limit: 2);
        Assert.Equal([10L, 9L], p1.Items);

        tableDesc.Insert(0, 11);
        tableDesc.Insert(0, 12);

        var p2 = OpaqueCursorPager.GetKeysetPage(tableDesc, p1.NextCursor, limit: 2);
        Assert.Equal([10L, 9L], p2.Items);
    }
}""",
            investigate_steps=[
                "در `RAJ09Lab02InitialTests` ببین چرا پس از درج `11` و `12` در بالای `tableDesc` اندیس `skip = 2` دقیقاً روی `10, 9` می‌افتد؛ اگر به جای شمارش اندیس، شناسهٔ `9` را نشانهٔ صفحهٔ بعد بگیری و با `x < 9` بخوانی چه عناصری برمی‌گردند؟",
                "برای فهمیدن وجود صفحهٔ بعدی بدون اجرای `COUNT(*)` روی میلیون‌ها ردیف، اگر به‌جای `limit` تعداد `limit + 1` بخوانی، از چه علامتی بفهمیم `HasMore` درست است؟",
            ],
            modify_task=(
                "در همان `OpaqueCursorPager` مدل Offset را به کرسر `Base64Url` (`EncodeCursor`/`DecodeCursor`) روی آخرین `Id`، شرط `x < id` و خواندن `Take(limit + 1)` بازنویسی کن تا درج ردیف تازه باعث تکرار نشود و `RAJ09Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Audit/AuditLogCursorPager.cs` و تست `tests/ShopCore.Tests/Features/Audit/AuditLogCursorPagerTests.cs` را با ترفند `limit + 1` و کرسر Opaque بساز و تحت درج رکورد تازه با `dotnet test tests/ShopCore.Tests --filter AuditLogCursorPagerTests` تست کن."
            ),
            failure_mode="فراموش کردن ایندکس ترکیبی مطابق ستون کرسر، یا بازگرداندن مقدار خام ستون دیتابیس به جای Opaque Cursor.",
            tradeoff="برای فیدهای پُرتغییر و Infinite Scroll بهترین انتخاب است؛ پرش مستقیم به شماره صفحهٔ دلخواه در پنل ادمین تنها جای موجه Offset است.",
        ),
    ],
    "RAJ10": [
        make_lab(
            "RAJ10-LAB-02",
            "تداخل ویرایش‌های هم‌زمان روی `ConcurrentOrderRow`",
            "CrisisLab",
            "BugAndFix",
            16,
            1,
            "src/ShopCore.Api/Features/Orders/Concurrency/OptimisticConcurrencyEndpoint.cs",
            [0],
            "فقط `.NET SDK`، `Microsoft.AspNetCore.TestHost` و `xunit` (بدون Docker و دیتابیس؛ `TestServer` درخواست HTTP واقعی را درون حافظه شبیه‌سازی می‌کند)",
            "در `ConcurrentOrderRow.TryUpdate` اگر دو اپراتور هم‌زمان از روی نسخهٔ اول تغییرهای `\"first\"` و `\"second\"` را با `ifMatchHeader` برابر `\"v1\"` بفرستند، در نهایت `Note` برابر چه متنی می‌ماند؟",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Concurrency;

public sealed class ConcurrentOrderRow
{
    public string Note { get; private set; } = "initial";
    public int Version { get; private set; } = 1;
    public string LastIfMatchSeen { get; private set; } = "";

    public (bool MissingHeader, bool Conflict, int NewVersion) TryUpdate(string? ifMatchHeader, string newNote)
    {
        LastIfMatchSeen = ifMatchHeader ?? "";
        Note = newNote;
        Version++;
        return (false, false, Version);
    }
}

public static class OptimisticConcurrencyEndpoint
{
    public static void MapOptimisticUpdate(this WebApplication app, ConcurrentOrderRow row)
    {
        app.MapPut("/api/conc/orders/10", (HttpRequest req, HttpResponse res, string note) =>
        {
            var outcome = row.TryUpdate(req.Headers.IfMatch.FirstOrDefault(), note);
            if (outcome.MissingHeader) return TypedResults.StatusCode(StatusCodes.Status428PreconditionRequired);
            if (outcome.Conflict) return TypedResults.StatusCode(StatusCodes.Status412PreconditionFailed);

            res.Headers.ETag = $"\\\"v{outcome.NewVersion}\\\"";
            return (IResult)TypedResults.Ok(new { note = row.Note, version = outcome.NewVersion });
        });
    }
}""",
            "در مدل Last-Writer-Wins، ویرایش اپراتور دوم باوجود داشتن نسخهٔ کهنهٔ `\"v1\"` مقدار `\"first\"` را بی‌سروصدا پاک کرده و `\"second\"` را می‌نشاند (`Lost Update`)؛ همچنین درخواست بدون هدر `If-Match` متوقف نمی‌شود.",
            "",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Concurrency;

public sealed class ConcurrentOrderRow
{
    private readonly object _sync = new();
    public string Note { get; private set; } = "initial";
    public int Version { get; private set; } = 1;

    public (bool MissingHeader, bool Conflict, int NewVersion) TryUpdate(string? ifMatchHeader, string newNote)
    {
        if (string.IsNullOrWhiteSpace(ifMatchHeader)) return (true, false, Version);
        string clean = ifMatchHeader.Trim().Trim('"').TrimStart('v');
        if (!int.TryParse(clean, out int expectedVer)) return (true, false, Version);

        lock (_sync)
        {
            if (expectedVer != Version) return (false, true, Version);
            Note = newNote;
            Version++;
            return (false, false, Version);
        }
    }
}

public static class OptimisticConcurrencyEndpoint
{
    public static void MapOptimisticUpdate(this WebApplication app, ConcurrentOrderRow row)
    {
        app.MapPut("/api/conc/orders/10", (HttpRequest req, HttpResponse res, string note) =>
        {
            var outcome = row.TryUpdate(req.Headers.IfMatch.FirstOrDefault(), note);
            if (outcome.MissingHeader) return TypedResults.StatusCode(StatusCodes.Status428PreconditionRequired);
            if (outcome.Conflict) return TypedResults.StatusCode(StatusCodes.Status412PreconditionFailed);

            res.Headers.ETag = $"\\\"v{outcome.NewVersion}\\\"";
            return (IResult)TypedResults.Ok(new { note = row.Note, version = outcome.NewVersion });
        });
    }
}""",
            """using System.Net;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Concurrency;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Concurrency;

public sealed class RAJ10Lab02Tests
{
    [Fact]
    public async Task StaleIfMatchReturns412WhileMissingHeaderReturns428()
    {
        var row = new ConcurrentOrderRow();
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapOptimisticUpdate(row);
        await app.StartAsync();

        var client = app.GetTestClient();
        Assert.Equal(HttpStatusCode.PreconditionRequired, (await client.PutAsync("/api/conc/orders/10?note=a", null)).StatusCode);

        var op1 = new HttpRequestMessage(HttpMethod.Put, "/api/conc/orders/10?note=first");
        op1.Headers.Add("If-Match", "\\\"v1\\\"");
        var res1 = await client.SendAsync(op1);
        Assert.Equal(HttpStatusCode.OK, res1.StatusCode);

        var op2 = new HttpRequestMessage(HttpMethod.Put, "/api/conc/orders/10?note=second");
        op2.Headers.Add("If-Match", "\\\"v1\\\"");
        Assert.Equal(HttpStatusCode.PreconditionFailed, (await client.SendAsync(op2)).StatusCode);
        Assert.Equal("first", row.Note);
    }
}""",
            initial_tests="""using System.Net;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Concurrency;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Concurrency;

public sealed class RAJ10Lab02InitialTests
{
    [Fact]
    public async Task LastWriterWinsSilentlyOverwritesFirstUpdateWithStaleHeader()
    {
        var row = new ConcurrentOrderRow();
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapOptimisticUpdate(row);
        await app.StartAsync();

        var client = app.GetTestClient();
        var op1 = new HttpRequestMessage(HttpMethod.Put, "/api/conc/orders/10?note=first");
        op1.Headers.Add("If-Match", "\\\"v1\\\"");
        await client.SendAsync(op1);

        var op2 = new HttpRequestMessage(HttpMethod.Put, "/api/conc/orders/10?note=second");
        op2.Headers.Add("If-Match", "\\\"v1\\\"");
        var res2 = await client.SendAsync(op2);

        Assert.Equal(HttpStatusCode.OK, res2.StatusCode);
        Assert.Equal("second", row.Note);
    }
}""",
            investigate_steps=[
                "در `OptimisticConcurrencyEndpoint` ببین خود اندپوینت از پیش دو شرط `MissingHeader` (`428`) و `Conflict` (`412`) را بررسی می‌کند، اما `ConcurrentOrderRow.TryUpdate` چه چیزی را همیشه `(false, false, Version)` برمی‌گرداند؟",
                "در `RAJ10Lab02InitialTests` ارسال `op2` را یک بار هم بدون هیچ هدر `If-Match` اجرا کن تا ببینی در کد اولیه نبود هدر اجباری (`428`) نیز مسدود نشده و پاسخ `200` می‌دهد.",
            ],
            modify_task=(
                "در همان `ConcurrentOrderRow.TryUpdate` پارس هدر `If-Match`، بررسی هم‌خوانی با `Version` زیر قفل `_sync` و حالت‌های `MissingHeader` (`428`) و `Conflict` (`412`) را پیاده کن تا `RAJ10Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Inventory/OptimisticStockEndpoint.cs` و تست `tests/ShopCore.Tests/Features/Inventory/OptimisticStockEndpointTests.cs` را با `Version` و `If-Match` بساز و نبود هدر (`428`) و تداخل نسخه (`412`) را با `dotnet test tests/ShopCore.Tests --filter OptimisticStockEndpointTests` تست کن."
            ),
            failure_mode="فراموش کردن اتصال `RowVersion` (`xmin` در PostgreSQL یا `IsConcurrencyToken`) به شرط `WHERE` کوئری دیتابیس هنگام ذخیره.",
            tradeoff="هم‌زمانی خوش‌بینانه با `ETag`/`If-Match` در محیط بی‌حالت REST بدون قفل انتظار کار می‌کند و فقط هنگام تداخل واقعی `412` می‌دهد.",
        ),
        make_lab(
            "RAJ10-LAB-01",
            "رفتار کش شرطی و هدر `If-None-Match` در `ConditionalGetOrdersEndpoint`",
            "MicroLab",
            "TechniqueVsWithout",
            12,
            2,
            "src/ShopCore.Api/Features/Orders/Concurrency/ConditionalGetOrdersEndpoint.cs",
            [1],
            "فقط `.NET SDK`، `Microsoft.AspNetCore.TestHost` و `xunit` (بدون Docker و دیتابیس؛ `TestServer` درخواست HTTP واقعی را درون حافظه شبیه‌سازی می‌کند)",
            "در `ConditionalGetOrdersEndpoint.MapConditionalOrderGet` پاسخ با هدر `ETag` ساخته می‌شود؛ اگر کلاینت با همان `ETag` قبلی دوباره `GET /api/etag/orders/10` همراه هدر `If-None-Match` بفرستد، خروجی کد فعلی چیست (`200` با JSON یا `304`)؟",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Concurrency;

public static class ConditionalGetOrdersEndpoint
{
    public static void MapConditionalOrderGet(this WebApplication app, Func<int> versionReader)
    {
        app.MapGet("/api/etag/orders/{id:long}", (long id, HttpRequest req, HttpResponse res) =>
        {
            res.Headers.Append("X-Client-ETags", req.Headers.IfNoneMatch.Count.ToString());
            res.Headers.ETag = $"\\\"v{versionReader()}\\\"";
            return TypedResults.Ok(new { id, status = "Paid" });
        });
    }
}""",
            "درخواست دوم باوجود برابر بودن `ETag` با `If-None-Match` دوباره کد `200 OK` و کل بدنهٔ JSON را روی شبکه می‌فرستد، درحالی‌که باید **`304 Not Modified`** با صفر بایت بدنه برگردد.",
            "",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Concurrency;

public static class ConditionalGetOrdersEndpoint
{
    public static void MapConditionalOrderGet(this WebApplication app, Func<int> versionReader)
    {
        app.MapGet("/api/etag/orders/{id:long}", (long id, HttpRequest req, HttpResponse res) =>
        {
            string etag = $"\\\"v{versionReader()}\\\"";
            res.Headers.ETag = etag;
            if (req.Headers.IfNoneMatch.Any(v => string.Equals(v?.Trim(), etag, StringComparison.Ordinal)))
                return TypedResults.StatusCode(StatusCodes.Status304NotModified);

            return (IResult)TypedResults.Ok(new { id, status = "Paid" });
        });
    }
}""",
            """using System.Net;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Concurrency;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Concurrency;

public sealed class RAJ10Lab01Tests
{
    [Fact]
    public async Task MatchingIfNoneMatchReturns304WithoutBody()
    {
        int ver = 3;
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapConditionalOrderGet(() => ver);
        await app.StartAsync();

        var client = app.GetTestClient();
        var first = await client.GetAsync("/api/etag/orders/10");
        Assert.Equal(HttpStatusCode.OK, first.StatusCode);
        string etag = first.Headers.ETag!.ToString();

        var cond = new HttpRequestMessage(HttpMethod.Get, "/api/etag/orders/10");
        cond.Headers.Add("If-None-Match", etag);
        var second = await client.SendAsync(cond);
        Assert.Equal(HttpStatusCode.NotModified, second.StatusCode);
        Assert.Empty(await second.Content.ReadAsByteArrayAsync());
    }
}""",
            initial_tests="""using System.Net;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Concurrency;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Concurrency;

public sealed class RAJ10Lab01InitialTests
{
    [Fact]
    public async Task IgnoredIfNoneMatchResendsFull200JsonBody()
    {
        int ver = 3;
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapConditionalOrderGet(() => ver);
        await app.StartAsync();

        var client = app.GetTestClient();
        var first = await client.GetAsync("/api/etag/orders/10");
        string etag = first.Headers.ETag!.ToString();

        var cond = new HttpRequestMessage(HttpMethod.Get, "/api/etag/orders/10");
        cond.Headers.Add("If-None-Match", etag);
        var second = await client.SendAsync(cond);
        Assert.Equal(HttpStatusCode.OK, second.StatusCode);
        Assert.NotEmpty(await second.Content.ReadAsByteArrayAsync());
    }
}""",
            investigate_steps=[
                "در `ConditionalGetOrdersEndpoint` ببین هدر `ETag` با گیومهٔ دوتایی `\"v3\"` فرستاده می‌شود؛ در مشخصات HTTP RFC چرا گیومهٔ دور مقدار ETag برای خواندن در `first.Headers.ETag` الزامی است؟",
                "اگر مقدار `ver` در سرور از `3` به `4` برود و کلاینت هنوز `If-None-Match: \"v3\"` بفرستد، انتظار داری سرور چه کد و بدنه‌ای بفرستد تا دادهٔ تازه به کلاینت برسد؟",
            ],
            modify_task=(
                "در همان `ConditionalGetOrdersEndpoint.MapConditionalOrderGet` تطابق `req.Headers.IfNoneMatch` با `etag` را بررسی کن و در صورت تساوی `TypedResults.StatusCode(StatusCodes.Status304NotModified)` برگردان تا `RAJ10Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Catalog/ConditionalCatalogEndpoint.cs` و تست `tests/ShopCore.Tests/Features/Catalog/ConditionalCatalogEndpointTests.cs` را با `ETag` و `If-None-Match` بساز و گذار `v1 -> 304` سپس `v2 -> 200` را با `dotnet test tests/ShopCore.Tests --filter ConditionalCatalogEndpointTests` تأیید کن."
            ),
        ),
    ],
    "RAJ11": [
        make_lab(
            "RAJ11-LAB-01",
            "ساخت کوئری خام SQL برای فیلتر وضعیت سفارش در `OrderSearchSqlQuery`",
            "MicroLab",
            "BugAndFix",
            14,
            1,
            "src/ShopCore.Api/Features/Orders/Data/OrderSearchSqlQuery.cs",
            [0],
            "فقط `.NET SDK`، `Npgsql.EntityFrameworkCore.PostgreSQL` و `xunit` (بدون Docker)",
            "در `OrderSearchSqlQuery.BuildStatusSearchSql` وقتی ورودی `status` به مقدار `\"Paid' OR '1'='1\"` داده می‌شود، خروجی `.ToQueryString()` از نظر پارامتردار بودن (@p0) یا قرار گرفتن مستقیم متن OR در بند `WHERE` چه شکل SQLای تولید می‌کند؟",
            r"""using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Store;

namespace ShopCore.Api.Features.Orders.Data;

public static class OrderSearchSqlQuery
{
    public static string BuildStatusSearchSql(StoreDbContext db, string status)
    {
        string sql = $"SELECT * FROM \"Orders\" WHERE \"Status\" = '{status}'";
        return db.Orders.FromSqlRaw(sql).AsNoTracking().ToQueryString();
    }
}""",
            "چون `sql` با الحاق رشته‌ای معمولی ساخته و به `FromSqlRaw` داده شده است، کاراکتر `'` ساختار شرط SQL را می‌شکند و بند جعلی `OR '1'='1'` بدون پارامتر `@p0` مستقیماً وارد کوئری می‌شود (**SQL Injection**).",
            "",
            r"""using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Store;

namespace ShopCore.Api.Features.Orders.Data;

public static class OrderSearchSqlQuery
{
    public static string BuildStatusSearchSql(StoreDbContext db, string status)
        => db.Orders
            .FromSqlInterpolated($"SELECT * FROM \"Orders\" WHERE \"Status\" = {status}")
            .AsNoTracking()
            .ToQueryString();
}""",
            r"""using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Orders.Data;
using ShopCore.Api.Features.Store;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Data;

public sealed class RAJ11Lab01Tests
{
    [Fact]
    public void FromSqlInterpolatedParameterizesInputAndPreventsSqlInjection()
    {
        var opts = new DbContextOptionsBuilder<StoreDbContext>()
            .UseNpgsql("Host=localhost;Database=shopcore_test;Username=postgres;Password=x")
            .Options;
        using var db = new StoreDbContext(opts);

        string sql = OrderSearchSqlQuery.BuildStatusSearchSql(db, "Paid' OR '1'='1");
        Assert.Contains("@p0", sql, StringComparison.Ordinal);
        Assert.DoesNotContain("WHERE \"Status\" = 'Paid' OR '1'='1'", sql, StringComparison.Ordinal);
    }
}""",
            initial_tests="""using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Orders.Data;
using ShopCore.Api.Features.Store;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Data;

public sealed class RAJ11Lab01InitialTests
{
    [Fact]
    public void ConcatenatedFromSqlRawEmbedsUnescapedOrConditionIntoSql()
    {
        var opts = new DbContextOptionsBuilder<StoreDbContext>()
            .UseNpgsql("Host=localhost;Database=shopcore_test;Username=postgres;Password=x")
            .Options;
        using var db = new StoreDbContext(opts);

        string sql = OrderSearchSqlQuery.BuildStatusSearchSql(db, "Paid' OR '1'='1");
        Assert.Contains("OR '1'='1", sql, StringComparison.Ordinal);
        Assert.DoesNotContain("@p0", sql, StringComparison.Ordinal);
    }
}""",
            investigate_steps=[
                "در `RAJ11Lab01InitialTests` به‌جای وضعیت نمونه، رشتهٔ `\"'; DROP TABLE \\\"Orders\\\"; --\"` را به `BuildStatusSearchSql` بده و با `dotnet test tests/ShopCore.Tests --filter RAJ11Lab01InitialTests` ببین چطور کل دستور تزریقی وارد SQL تولیدی `.ToQueryString()` شده است.",
                "اگر موقتاً `FromSqlRaw($\"SELECT * FROM \\\"Orders\\\" WHERE \\\"Status\\\" = '{status}'\")` را مستقیم بنویسی و `ToQueryString()` را مقایسه کنی، ببین چرا اضافه کردن `$` درون `FromSqlRaw` باز هم همان `string` ناامن را می‌فرستد اما `FromSqlInterpolated` به `FormattableString` و `@p0` ترجمه می‌شود.",
            ],
            modify_task=(
                "در همان `OrderSearchSqlQuery.BuildStatusSearchSql` الحاق رشته و `FromSqlRaw(sql)` را با `FromSqlInterpolated($\"SELECT * FROM \\\"Orders\\\" WHERE \\\"Status\\\" = {status}\")` جایگزین کن تا `RAJ11Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Orders/Data/CustomerOrderLookupQuery.cs` و تست `tests/ShopCore.Tests/Features/Orders/Data/CustomerOrderLookupQueryTests.cs` را با `FromSqlInterpolated` برای فیلتر هم‌زمان `UserId` و `Status` بساز و با `dotnet test tests/ShopCore.Tests --filter CustomerOrderLookupQueryTests` پارامتردار بودن `@p0`/`@p1` در خروجی `.ToQueryString()` را تایید کن."
            ),
        ),
        make_lab(
            "RAJ11-LAB-02",
            "درج هم‌زمان کد یکتا با تاخیر پردازش در `OrderNumberStore`",
            "CrisisLab",
            "BugAndFix",
            16,
            2,
            "src/ShopCore.Api/Features/Orders/Data/OrderNumberStore.cs",
            [1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `OrderNumberStore.InsertWithUniqueGuard` چک `Contains` سپس `Thread.Sleep(15)` و بعد درج در لیست انجام می‌شود؛ اگر ۱۰ ترد هم‌زمان کد `\"INV-90\"` را بفرستند، چند پاسخ موفق `201 Created` صادر می‌شود؟",
            """using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Data;

public sealed class OrderNumberStore
{
    private readonly List<string> _codes = [];

    public IResult InsertWithUniqueGuard(string code)
    {
        if (_codes.Contains(code))
            return TypedResults.Conflict(new { title = "Duplicate code", code });

        Thread.Sleep(15);
        _codes.Add(code);
        return TypedResults.Created($"/api/codes/{code}", new { code });
    }
}""",
            "در بازهٔ `Thread.Sleep(15)` هر ۱۰ ترد از شرط `Contains` عبور کرده و همه با هم درج می‌شوند (`Race Condition`)؛ پس به جای ۱ رکورد و ۹ خطای `409`، چندین رکورد تکراری با `201` ساخته می‌شود!",
            "",
            """using System.Collections.Concurrent;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Data;

public sealed class UniqueOrderCodeException(string code) : Exception($"Duplicate code {code}");

public sealed class OrderNumberStore
{
    private readonly ConcurrentDictionary<string, byte> _uniqueIndex = new(StringComparer.Ordinal);

    public IResult InsertWithUniqueGuard(string code)
    {
        try
        {
            if (!_uniqueIndex.TryAdd(code, 1))
                throw new UniqueOrderCodeException(code);
            return TypedResults.Created($"/api/codes/{code}", new { code });
        }
        catch (UniqueOrderCodeException)
        {
            return TypedResults.Conflict(new { title = "Duplicate code", code });
        }
    }
}""",
            """using System.Linq;
using System.Threading;
using Microsoft.AspNetCore.Http;
using ShopCore.Api.Features.Orders.Data;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Data;

public sealed class RAJ11Lab02Tests
{
    [Fact]
    public void AtomicUniqueConstraintAllowsExactlyOne201AndMaps9DuplicatesTo409()
    {
        var store = new OrderNumberStore();
        var results = new IResult[10];
        using var ready = new CountdownEvent(10);
        using var go = new ManualResetEventSlim(false);
        var threads = Enumerable.Range(0, 10).Select(i => new Thread(() =>
        {
            ready.Signal();
            go.Wait();
            results[i] = store.InsertWithUniqueGuard("INV-90");
        })).ToArray();

        foreach (var th in threads) th.Start();
        ready.Wait();
        go.Set();
        foreach (var th in threads) th.Join();

        Assert.Single(results, r => r.GetType().Name.StartsWith("Created"));
        Assert.Equal(9, results.Count(r => r.GetType().Name.StartsWith("Conflict")));
    }
}""",
            initial_tests="""using System.Linq;
using System.Threading;
using Microsoft.AspNetCore.Http;
using ShopCore.Api.Features.Orders.Data;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Data;

public sealed class RAJ11Lab02InitialTests
{
    [Fact]
    public void CheckThenInsertRaceProducesMultipleCreatedResponsesUnderConcurrency()
    {
        var store = new OrderNumberStore();
        var results = new IResult[10];
        using var ready = new CountdownEvent(10);
        using var go = new ManualResetEventSlim(false);
        var threads = Enumerable.Range(0, 10).Select(i => new Thread(() =>
        {
            ready.Signal();
            go.Wait();
            results[i] = store.InsertWithUniqueGuard("INV-90");
        })).ToArray();

        foreach (var th in threads) th.Start();
        ready.Wait();
        go.Set();
        foreach (var th in threads) th.Join();

        int createdCount = results.Count(r => r.GetType().Name.StartsWith("Created"));
        Assert.True(createdCount > 1, $"Expected concurrent race duplicates (>1), got {createdCount}");
    }
}""",
            investigate_steps=[
                "در `OrderNumberStore.InsertWithUniqueGuard` موقتاً تاخیر را بیشتر یا کمتر کن و `dotnet test tests/ShopCore.Tests --filter RAJ11Lab02InitialTests` را بزن؛ چرا هیچ تعداد تستی با چک `Contains` پیش از `Add` جلوی تداخل ۱۰ ترد هم‌زمان را نمی‌گیرد؟",
                "در لایهٔ دیتابیس PostgreSQL هم چک `if (!await db.Orders.AnyAsync(...))` همان پنجرهٔ Race را دارد؛ در صورت برخورد با `UNIQUE INDEX` چه کد SQLState (`23505`) باید گرفته و به چه کد HTTP تبدیل شود؟",
            ],
            modify_task=(
                "در همان `OrderNumberStore` چک `List.Contains` + `Thread.Sleep` را حذف کن و درج اتمیک با `ConcurrentDictionary.TryAdd` و نگاشت خطای تکراری به `409 Conflict` بنویس تا `RAJ11Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Coupons/AtomicCouponCodeRegistry.cs` و تست `tests/ShopCore.Tests/Features/Coupons/AtomicCouponCodeRegistryTests.cs` را طوری بساز که زیر ۲۰ ترد هم‌زمان دقیقاً یک `201` و ۱۹ پاسخ `409` بدهد و با `dotnet test tests/ShopCore.Tests --filter AtomicCouponCodeRegistryTests` اجرا کن."
            ),
            failure_mode="تکیه صرف به چک پیشینی `AnyAsync()` بدون `UNIQUE INDEX` روی ستون دیتابیس.",
            tradeoff="`AnyAsync()` تجربهٔ کاربری سریع می‌دهد و قید `UNIQUE INDEX` + مدیریت خطای `23505 -> 409` اتمیسیتی کامل زیر بار هم‌زمان را تضمین می‌کند.",
        ),
        make_lab(
            "RAJ11-LAB-03",
            "واکنش اندپوینت به قطع اتصال کلاینت (`RequestAborted`) در `ClientAbortStatusEndpoint`",
            "MicroLab",
            "BugAndFix",
            12,
            3,
            "src/ShopCore.Api/Features/Orders/Data/ClientAbortStatusEndpoint.cs",
            [2],
            "فقط `.NET SDK` (ASP.NET Core) و `xunit` (بدون Docker و دیتابیس)",
            "در `ClientAbortStatusEndpoint.ExecuteSearch` استثنای `OperationCanceledException` بدون شرط در `catch` عام گرفته می‌شود؛ اگر کاربر تب را ببندد (`requestAborted` لغو شود)، خروجی چه کد وضعیتی برمی‌گرداند (`499` یا `500`)؟",
            """using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Data;

public static class ClientAbortStatusEndpoint
{
    public static IResult ExecuteSearch(CancellationToken requestAborted)
    {
        try
        {
            requestAborted.ThrowIfCancellationRequested();
            return TypedResults.Ok("done");
        }
        catch (Exception)
        {
            return TypedResults.StatusCode(StatusCodes.Status500InternalServerError);
        }
    }
}""",
            "گرفتن `OperationCanceledException` درون `catch (Exception)` لغو طبیعی کاربر (`RequestAborted`) را به عنوان خرابی سرور (`500 Internal Server Error`) ثبت و گزارش می‌کند و داشبورد هشدار خطا را آلوده می‌سازد!",
            "",
            """using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Data;

public static class ClientAbortStatusEndpoint
{
    public static IResult ExecuteSearch(CancellationToken requestAborted)
    {
        try
        {
            requestAborted.ThrowIfCancellationRequested();
            return TypedResults.Ok("done");
        }
        catch (OperationCanceledException) when (requestAborted.IsCancellationRequested)
        {
            return TypedResults.StatusCode(499);
        }
        catch (Exception)
        {
            return TypedResults.StatusCode(StatusCodes.Status500InternalServerError);
        }
    }
}""",
            """using Microsoft.AspNetCore.Http.HttpResults;
using ShopCore.Api.Features.Orders.Data;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Data;

public sealed class RAJ11Lab03Tests
{
    [Fact]
    public void ClientAbortMapsTo499WithoutTriggeringFalse500Alarm()
    {
        using var cts = new CancellationTokenSource();
        cts.Cancel();

        var aborted = Assert.IsType<StatusCodeHttpResult>(ClientAbortStatusEndpoint.ExecuteSearch(cts.Token));
        Assert.Equal(499, aborted.StatusCode);
    }
}""",
            initial_tests="""using Microsoft.AspNetCore.Http.HttpResults;
using ShopCore.Api.Features.Orders.Data;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Data;

public sealed class RAJ11Lab03InitialTests
{
    [Fact]
    public void UnfilteredCatchMisclassifiesClientDisconnectAs500ServerError()
    {
        using var cts = new CancellationTokenSource();
        cts.Cancel();

        var err = Assert.IsType<StatusCodeHttpResult>(ClientAbortStatusEndpoint.ExecuteSearch(cts.Token));
        Assert.Equal(500, err.StatusCode);
    }
}""",
            investigate_steps=[
                "در `ClientAbortStatusEndpoint.ExecuteSearch` موقتاً بدون بررسی `cts.Token` خط `throw new OperationCanceledException();` را با ورودی `CancellationToken.None` اضافه کن و `dotnet test tests/ShopCore.Tests --filter RAJ11Lab03InitialTests` را بزن تا ببینی چرا حذف شرط `when (requestAborted.IsCancellationRequested)` تایم‌اوت سرور/دیتابیس را با قطع اتصال کلاینت قاطی می‌کند.",
                "در بلوک `catch (Exception)` یک شمارندهٔ خطا (`alertCount++`) بگذار و `RAJ11Lab03InitialTests` را با `cts.Cancel()` اجرا کن تا ببینی ناهمخوانی کنترل `OperationCanceledException` چگونه با هر بستن تب کاربر هشدار دروغین `500` (`Alert Fatigue`) تولید می‌کند.",
            ],
            modify_task=(
                "در همان `ClientAbortStatusEndpoint.ExecuteSearch` بلوک `catch (OperationCanceledException) when (requestAborted.IsCancellationRequested)` با خروجی `499` را پیش از `catch (Exception)` اضافه کن تا `RAJ11Lab03Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Reports/ReportCancellationGuard.cs` و تست `tests/ShopCore.Tests/Features/Reports/ReportCancellationGuardTests.cs` را بنویس تا لغو کلاینت `499` و خطای تایم‌اوت سرور `500` بدهد و با `dotnet test tests/ShopCore.Tests --filter ReportCancellationGuardTests` بررسی کن."
            ),
        ),
    ],
    "RAJ12": [
        make_lab(
            "RAJ12-LAB-01",
            "پاسخ‌های نسخهٔ منقضی‌شده و نسخهٔ جدید در `VersionedOrderEndpoints`",
            "MicroLab",
            "ComparisonXY",
            14,
            1,
            "src/ShopCore.Api/Features/Orders/Versioning/VersionedOrderEndpoints.cs",
            [0],
            "فقط `.NET SDK`، `Asp.Versioning.Http`، `Microsoft.AspNetCore.TestHost` و `xunit` (بدون Docker و دیتابیس؛ `TestServer` درخواست HTTP واقعی را درون حافظه شبیه‌سازی می‌کند)",
            "در `VersionedOrderEndpoints.MapVersionedOrderGroups` نسخهٔ اول با `HasDeprecatedApiVersion` تعریف شده اما پاسخ آن هیچ هدر `Deprecation` یا `Sunset` اضافه نمی‌کند؛ هنگام فراخوانی `/api/v1/orders/5` آیا کلاینت تاریخ حذف نهایی (`Sunset`) را دریافت می‌کند؟",
            """using Asp.Versioning;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.Versioning;

public static class VersionedOrderEndpoints
{
    public static void AddOrderApiVersioning(this IServiceCollection services)
    {
        services.AddApiVersioning(options =>
        {
            options.AssumeDefaultVersionWhenUnspecified = false;
            options.ReportApiVersions = true;
            options.ApiVersionReader = new UrlSegmentApiVersionReader();
        });
    }

    public static void MapVersionedOrderGroups(this WebApplication app)
    {
        var versionSet = app.NewApiVersionSet()
            .HasDeprecatedApiVersion(new ApiVersion(1, 0))
            .HasApiVersion(new ApiVersion(2, 0))
            .ReportApiVersions()
            .Build();

        app.MapGet("/api/v{version:apiVersion}/orders/{id:long}", (long id) =>
            TypedResults.Ok(new { id, total = 100m }))
            .WithApiVersionSet(versionSet).MapToApiVersion(new ApiVersion(1, 0));

        app.MapGet("/api/v{version:apiVersion}/orders/{id:long}", (long id) =>
            TypedResults.Ok(new { id, total = 100m, currency = "IRR" }))
            .WithApiVersionSet(versionSet).MapToApiVersion(new ApiVersion(2, 0));
    }
}""",
            "نسخهٔ `v1` صرفاً `api-deprecated-versions` کلی را می‌فرستد و هدرهای استاندارد RFC (`Deprecation: true` و `Sunset`) که زمان دقیق بازنشستگی نسخه را به مصرف‌کنندگان اطلاع می‌دهد غایب‌اند.",
            "",
            """using Asp.Versioning;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.Versioning;

public static class VersionedOrderEndpoints
{
    public static void AddOrderApiVersioning(this IServiceCollection services)
    {
        services.AddApiVersioning(options =>
        {
            options.AssumeDefaultVersionWhenUnspecified = false;
            options.ReportApiVersions = true;
            options.ApiVersionReader = new UrlSegmentApiVersionReader();
        });
    }

    public static void MapVersionedOrderGroups(this WebApplication app)
    {
        var versionSet = app.NewApiVersionSet()
            .HasDeprecatedApiVersion(new ApiVersion(1, 0))
            .HasApiVersion(new ApiVersion(2, 0))
            .ReportApiVersions()
            .Build();

        app.MapGet("/api/v{version:apiVersion}/orders/{id:long}", (long id, HttpResponse res) =>
        {
            res.Headers["Deprecation"] = "true";
            res.Headers["Sunset"] = "Wed, 30 Dec 2026 23:59:59 GMT";
            return TypedResults.Ok(new { id, total = 100m });
        }).WithApiVersionSet(versionSet).MapToApiVersion(new ApiVersion(1, 0));

        app.MapGet("/api/v{version:apiVersion}/orders/{id:long}", (long id) =>
            TypedResults.Ok(new { id, total = 100m, currency = "IRR" }))
            .WithApiVersionSet(versionSet).MapToApiVersion(new ApiVersion(2, 0));
    }
}""",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Versioning;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Versioning;

public sealed class RAJ12Lab01Tests
{
    [Fact]
    public async Task V1EmitsDeprecationAndSunsetHeadersWhileV2AddsNonBreakingCurrency()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        builder.Services.AddOrderApiVersioning();
        await using var app = builder.Build();
        app.MapVersionedOrderGroups();
        await app.StartAsync();

        var client = app.GetTestClient();
        var v1 = await client.GetAsync("/api/v1/orders/5");
        Assert.Equal("true", v1.Headers.GetValues("Deprecation").Single());
        Assert.True(v1.Headers.Contains("Sunset"));
        Assert.Contains("1.0", v1.Headers.GetValues("api-deprecated-versions").Single());

        string v2Body = await client.GetStringAsync("/api/v2/orders/5");
        Assert.Contains("\\\"currency\\\":\\\"IRR\\\"", v2Body);
    }
}""",
            initial_tests="""using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Versioning;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Versioning;

public sealed class RAJ12Lab01InitialTests
{
    [Fact]
    public async Task DeprecatedV1LacksExplicitDeprecationAndSunsetHeaders()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        builder.Services.AddOrderApiVersioning();
        await using var app = builder.Build();
        app.MapVersionedOrderGroups();
        await app.StartAsync();

        var v1 = await app.GetTestClient().GetAsync("/api/v1/orders/5");
        Assert.False(v1.Headers.Contains("Deprecation"));
        Assert.False(v1.Headers.Contains("Sunset"));
    }
}""",
            investigate_steps=[
                "در `VersionedOrderEndpoints` ببین اگر به جای URL (`/api/v1/...`) نسخه با هدر `X-Api-Version` ارسال شود، چه هدری باید در پاسخ (`Vary: X-Api-Version`) بیاید تا کش CDN پاسخ `v1` و `v2` را قاطی نکند؟",
                "در `RAJ12Lab01Tests` یک فیلد اختیاری به خروجی JSON نسخهٔ `v2` اضافه کن و بار دیگر نوع فیلد `total` را از عدد به رشته برگردان تا ببینی کدام تغییر کلاینت قدیمی را هنگام Deserialization می‌شکند.",
            ],
            modify_task=(
                "در همان `VersionedOrderEndpoints` روی هندلر نسخهٔ `v1` هدرهای `Deprecation: true` و `Sunset` را به `HttpResponse` اضافه کن تا `RAJ12Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Invoices/VersionedInvoiceEndpoints.cs` و تست `tests/ShopCore.Tests/Features/Invoices/VersionedInvoiceEndpointsTests.cs` را با `v1` منقضی (`Deprecation` + `Sunset`) و `v2` فعال بساز و با `dotnet test tests/ShopCore.Tests --filter VersionedInvoiceEndpointsTests` تأیید کن."
            ),
        ),
        make_lab(
            "RAJ12-LAB-02",
            "دسترس‌پذیری مسیرهای مستندات API در محیط‌های مختلف در `OpenApiDocsConfig`",
            "CrisisLab",
            "TechniqueVsWithout",
            15,
            2,
            "src/ShopCore.Api/Features/Orders/Versioning/OpenApiDocsConfig.cs",
            [1],
            "فقط `.NET SDK`، `Microsoft.AspNetCore.OpenApi`، `Scalar.AspNetCore`، `Microsoft.AspNetCore.TestHost` و `xunit` (بدون Docker و دیتابیس؛ `TestServer` درخواست HTTP واقعی را درون حافظه شبیه‌سازی می‌کند)",
            "در `OpenApiDocsConfig.BuildAppForEnvironment` دستورهای `app.MapOpenApi()` و `app.MapScalarApiReference()` در پیکربندی برنامه ثبت شده‌اند؛ اگر متد را با نام محیط تولید (Production) صدا بزنی، آدرس `/openapi/v1.json` چه کد وضعیتی می‌دهد (`200` یا `404`)؟",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Scalar.AspNetCore;

namespace ShopCore.Api.Features.Orders.Versioning;

public static class OpenApiDocsConfig
{
    public static WebApplication BuildAppForEnvironment(string environmentName)
    {
        var builder = WebApplication.CreateBuilder(new WebApplicationOptions { EnvironmentName = environmentName });
        builder.WebHost.UseTestServer();
        builder.Services.AddOpenApi();

        var app = builder.Build();
        app.MapGet("/api/orders/ping", () => TypedResults.Ok(new { ok = true }));
        app.MapOpenApi();
        app.MapScalarApiReference();
        return app;
    }
}""",
            "باز بودن OpenAPI و Scalar در `Production` کل مسیرهای داخلی، مدل‌های DTO و Endpointهای ادمین را روی اینترنت عمومی افشا کرده (`200 OK`) و به ربات‌های اسکنر نقشهٔ حمله می‌دهد!",
            "",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Scalar.AspNetCore;

namespace ShopCore.Api.Features.Orders.Versioning;

public static class OpenApiDocsConfig
{
    public static WebApplication BuildAppForEnvironment(string environmentName)
    {
        var builder = WebApplication.CreateBuilder(new WebApplicationOptions { EnvironmentName = environmentName });
        builder.WebHost.UseTestServer();
        builder.Services.AddOpenApi();

        var app = builder.Build();
        app.MapGet("/api/orders/ping", () => TypedResults.Ok(new { ok = true }));
        if (app.Environment.IsDevelopment())
        {
            app.MapOpenApi();
            app.MapScalarApiReference();
        }
        return app;
    }
}""",
            """using System.Net;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.Hosting;
using ShopCore.Api.Features.Orders.Versioning;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Versioning;

public sealed class RAJ12Lab02Tests
{
    [Fact]
    public async Task OpenApiAndScalarEndpointsAreAccessibleInDevelopmentAndHidden404InProduction()
    {
        await using var devApp = OpenApiDocsConfig.BuildAppForEnvironment(Environments.Development);
        await devApp.StartAsync();
        var devClient = devApp.GetTestClient();
        Assert.Equal(HttpStatusCode.OK, (await devClient.GetAsync("/openapi/v1.json")).StatusCode);
        Assert.Equal(HttpStatusCode.OK, (await devClient.GetAsync("/scalar/v1")).StatusCode);

        await using var prodApp = OpenApiDocsConfig.BuildAppForEnvironment(Environments.Production);
        await prodApp.StartAsync();
        var prodClient = prodApp.GetTestClient();
        Assert.Equal(HttpStatusCode.NotFound, (await prodClient.GetAsync("/openapi/v1.json")).StatusCode);
        Assert.Equal(HttpStatusCode.NotFound, (await prodClient.GetAsync("/scalar/v1")).StatusCode);
    }
}""",
            initial_tests="""using System.Net;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.Hosting;
using ShopCore.Api.Features.Orders.Versioning;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Versioning;

public sealed class RAJ12Lab02InitialTests
{
    [Fact]
    public async Task UnconditionalOpenApiMappingExposesDocsInProductionWith200()
    {
        await using var prodApp = OpenApiDocsConfig.BuildAppForEnvironment(Environments.Production);
        await prodApp.StartAsync();
        var prodClient = prodApp.GetTestClient();
        Assert.Equal(HttpStatusCode.OK, (await prodClient.GetAsync("/openapi/v1.json")).StatusCode);
    }
}""",
            investigate_steps=[
                "موقتاً در `RAJ12Lab02InitialTests` نام محیط را به `Environments.Staging` عوض کن و ببین آیا `MapOpenApi()` در محیط‌های غیرتوسعه (`Staging` و `Production`) هم بدون شرط محیطی همچنان `200 OK` برمی‌گرداند؟",
                "اگر یک سرویس داخلی را بخواهی حتی در محیط `Development` نیز از مستندات عمومی OpenAPI بیرون بگذاری، کدام متد زنجیره‌ای روی Endpoint (مثل `.ExcludeFromDescription()`) به کار می‌آید؟",
            ],
            modify_task=(
                "در همان `OpenApiDocsConfig.BuildAppForEnvironment` فراخوانی‌های `app.MapOpenApi()` و `app.MapScalarApiReference()` را فقط درون `if (app.Environment.IsDevelopment())` قرار بده تا در `Production` کد `404` برگردد و `RAJ12Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Admin/AdminDocsSafetyConfig.cs` و تست `tests/ShopCore.Tests/Features/Admin/AdminDocsSafetyConfigTests.cs` را بساز تا OpenAPI و Scalar در `Development` کد `200` و در `Staging`/`Production` کد `404` بدهند و با `dotnet test tests/ShopCore.Tests --filter AdminDocsSafetyConfigTests` پاس کن."
            ),
            failure_mode="باز گذاشتن `SwaggerUI` یا `Scalar` در محیط `Production` یا `Staging` روی اینترنت عمومی.",
            tradeoff="قراردادن مستندسازی پویا فقط زیر شرط `IsDevelopment()` سطح حمله را کاهش داده و فایل‌های استاتیک OpenAPI در CI برای مصرف تیم تولید و آرشیو می‌شوند.",
        ),
    ],
    "RAJ13": [
        make_lab(
            "RAJ13-LAB-01",
            "رفتار اندپوینت خروجی فایل سنگین در `AsyncExportJobEndpoint`",
            "MicroLab",
            "TechniqueVsWithout",
            14,
            1,
            "src/ShopCore.Api/Features/Orders/Streaming/AsyncExportJobEndpoint.cs",
            [0, 1],
            "فقط `.NET SDK`، `Microsoft.AspNetCore.TestHost` و `xunit` (بدون Docker و دیتابیس؛ `TestServer` درخواست HTTP واقعی را درون حافظه شبیه‌سازی می‌کند)",
            "در `AsyncExportJobEndpoint.MapOrderExports` هنگام درخواست POST روی `/api/exports/orders` خروجی `TypedResults.Ok` برگردانده شده است؛ کد وضعیت پاسخ چه می‌شود و آیا کلاینت هدر `Location` می‌گیرد؟",
            """using System.Collections.Concurrent;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Streaming;

public sealed record ExportStatusDto(string JobId, string State, string? DownloadUrl);

public static class AsyncExportJobEndpoint
{
    public static void MapOrderExports(this WebApplication app, ConcurrentDictionary<string, string> jobs)
    {
        app.MapPost("/api/exports/orders", () =>
        {
            string jobId = Guid.NewGuid().ToString("N")[..8];
            jobs[jobId] = "Completed";
            return TypedResults.Ok(new { jobId });
        });
    }
}""",
            "کار سنگین همگام روی درخواست POST به `504 Gateway Timeout` می‌خورد؛ همچنین کلاینت با `200 OK` نه آدرس پیگیری (`Location`) می‌گیرد و نه امکان Polling همراه با `Retry-After` دارد.",
            "",
            """using System.Collections.Concurrent;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Streaming;

public sealed record ExportStatusDto(string JobId, string State, string? DownloadUrl);

public static class AsyncExportJobEndpoint
{
    public static void MapOrderExports(this WebApplication app, ConcurrentDictionary<string, string> jobs)
    {
        app.MapPost("/api/exports/orders", () =>
        {
            string jobId = Guid.NewGuid().ToString("N")[..8];
            jobs[jobId] = "Processing";
            return TypedResults.Accepted($"/api/exports/{jobId}", new { jobId, pollAt = $"/api/exports/{jobId}" });
        });

        app.MapGet("/api/exports/{jobId}", (string jobId, HttpResponse res) =>
        {
            if (!jobs.TryGetValue(jobId, out string? status))
                return TypedResults.NotFound();
            if (status != "Completed")
                res.Headers.RetryAfter = "2";
            return (IResult)TypedResults.Ok(new ExportStatusDto(jobId, status, status == "Completed" ? "/dl/report.csv" : null));
        });
    }
}""",
            """using System.Collections.Concurrent;
using System.Net;
using System.Net.Http.Json;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Streaming;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Streaming;

public sealed class RAJ13Lab01Tests
{
    [Fact]
    public async Task AsyncExportReturns202WithLocationAndRetryAfterWhileProcessing()
    {
        var jobs = new ConcurrentDictionary<string, string>();
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapOrderExports(jobs);
        await app.StartAsync();

        var client = app.GetTestClient();
        var start = await client.PostAsync("/api/exports/orders", null);
        Assert.Equal(HttpStatusCode.Accepted, start.StatusCode);
        string pollUrl = start.Headers.Location!.ToString();

        var poll = await client.GetAsync(pollUrl);
        Assert.Equal(HttpStatusCode.OK, poll.StatusCode);
        Assert.Equal("2", poll.Headers.RetryAfter?.Delta?.TotalSeconds.ToString());
        var dto = await poll.Content.ReadFromJsonAsync<ExportStatusDto>();
        Assert.Equal("Processing", dto!.State);
    }
}""",
            initial_tests="""using System.Collections.Concurrent;
using System.Net;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Streaming;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Streaming;

public sealed class RAJ13Lab01InitialTests
{
    [Fact]
    public async Task SynchronousExportEndpointReturns200WithoutLocationHeader()
    {
        var jobs = new ConcurrentDictionary<string, string>();
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapOrderExports(jobs);
        await app.StartAsync();

        var resp = await app.GetTestClient().PostAsync("/api/exports/orders", null);
        Assert.Equal(HttpStatusCode.OK, resp.StatusCode);
        Assert.Null(resp.Headers.Location);
    }
}""",
            investigate_steps=[
                "در `AsyncExportJobEndpoint.MapOrderExports` یک تاخیر کوچک در پردازش بگذار و `RAJ13Lab01InitialTests` را با نسخهٔ `202 Accepted` + `Location` آزمایش کن تا اثر انتظار طولانی روی Timeout و نگهداری حافظه را ببینی.",
                "در الگوی Polling با `202 Accepted` و `Location` وجود هدر `Retry-After: 2` در پاسخ وضعیت `Processing` چه اثری بر فرکانس درخواست‌های کلاینت می‌گذارد؟",
            ],
            modify_task=(
                "در همان `AsyncExportJobEndpoint.MapOrderExports` درخواست POST را با `TypedResults.Accepted($\"/api/exports/{jobId}\", ...)` پاسخ بده و مسیر `GET /api/exports/{jobId}` را همراه با هدر `Retry-After: 2` بساز تا `RAJ13Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Catalog/AsyncCatalogImportEndpoint.cs` و تست `tests/ShopCore.Tests/Features/Catalog/AsyncCatalogImportEndpointTests.cs` را با `POST -> 202 + Location` و `GET -> Retry-After` بساز و با `dotnet test tests/ShopCore.Tests --filter AsyncCatalogImportEndpointTests` تأیید کن."
            ),
        ),
        make_lab(
            "RAJ13-LAB-02",
            "بررسی امضای وب‌هوک در برابر پیام قدیمی یا تکراری در `WebhookSignatureVerifier`",
            "CrisisLab",
            "BugAndFix",
            18,
            2,
            "src/ShopCore.Api/Features/Orders/Streaming/WebhookSignatureVerifier.cs",
            [1],
            "فقط `.NET SDK` (`System.Security.Cryptography`) و `xunit` (بدون Docker و دیتابیس)",
            "در `WebhookSignatureVerifier.Verify` اگر یک پیام دزدیده‌شده با `unixTimestampSeconds` مال ۱۰ دقیقه پیش دو بار پیاپی با همان `eventId` به سرور برسد، متد چه خروجی برمی‌گرداند؟",
            """using System.Security.Cryptography;
using System.Text;

namespace ShopCore.Api.Features.Orders.Streaming;

public sealed class WebhookSignatureVerifier
{
    public bool Verify(
        string eventId,
        long unixTimestampSeconds,
        string rawBody,
        string signatureHex,
        string secret,
        DateTimeOffset utcNow)
    {
        if (eventId.Length == 0 || utcNow == default)
            return false;
        byte[] key = Encoding.UTF8.GetBytes(secret);
        byte[] message = Encoding.UTF8.GetBytes($"{unixTimestampSeconds}.{rawBody}");
        string computed = Convert.ToHexString(HMACSHA256.HashData(key, message));
        return computed == signatureHex;
    }

    public static string Sign(long unixTs, string rawBody, string secret)
        => Convert.ToHexString(HMACSHA256.HashData(
            Encoding.UTF8.GetBytes(secret),
            Encoding.UTF8.GetBytes($"{unixTs}.{rawBody}")));
}""",
            "اولاً `==` حساس به Side-channel Timing Attack است؛ ثانیاً نبودِ کنترل `skewSeconds <= 300` و ثبت نکردن `eventId` باعث می‌شود مهاجم یک پیام قدیمی امضاشده را بارها بازپخش (`Replay Attack`) کند!",
            "",
            """using System.Collections.Concurrent;
using System.Security.Cryptography;
using System.Text;

namespace ShopCore.Api.Features.Orders.Streaming;

public sealed class WebhookSignatureVerifier
{
    private readonly ConcurrentDictionary<string, byte> _seenEventIds = new();

    public bool Verify(
        string eventId,
        long unixTimestampSeconds,
        string rawBody,
        string signatureHex,
        string secret,
        DateTimeOffset utcNow)
    {
        long skewSeconds = Math.Abs(utcNow.ToUnixTimeSeconds() - unixTimestampSeconds);
        if (skewSeconds > 300) return false;

        byte[] key = Encoding.UTF8.GetBytes(secret);
        byte[] message = Encoding.UTF8.GetBytes($"{unixTimestampSeconds}.{rawBody}");
        byte[] computed = HMACSHA256.HashData(key, message);
        byte[] provided;
        try
        {
            provided = Convert.FromHexString(signatureHex);
        }
        catch (FormatException)
        {
            return false;
        }

        if (computed.Length != provided.Length ||
            !CryptographicOperations.FixedTimeEquals(computed, provided))
            return false;

        return _seenEventIds.TryAdd(eventId, 1);
    }

    public static string Sign(long unixTs, string rawBody, string secret)
        => Convert.ToHexString(HMACSHA256.HashData(
            Encoding.UTF8.GetBytes(secret),
            Encoding.UTF8.GetBytes($"{unixTs}.{rawBody}")));
}""",
            """using ShopCore.Api.Features.Orders.Streaming;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Streaming;

public sealed class RAJ13Lab02Tests
{
    [Fact]
    public void WebhookRejectsStaleTimestampBadSignatureAndDuplicateReplay()
    {
        const string secret = "whsec_shopcore_prod_secret";
        const string body = "{\\\"orderId\\\":99,\\\"event\\\":\\\"paid\\\"}";
        var now = new DateTimeOffset(2026, 12, 1, 12, 0, 0, TimeSpan.Zero);
        long tsNow = now.ToUnixTimeSeconds();
        string sigNow = WebhookSignatureVerifier.Sign(tsNow, body, secret);

        var verifier = new WebhookSignatureVerifier();
        Assert.True(verifier.Verify("evt-1", tsNow, body, sigNow, secret, now));
        Assert.False(verifier.Verify("evt-1", tsNow, body, sigNow, secret, now));

        long tsStale = now.AddMinutes(-10).ToUnixTimeSeconds();
        string sigStale = WebhookSignatureVerifier.Sign(tsStale, body, secret);
        Assert.False(verifier.Verify("evt-2", tsStale, body, sigStale, secret, now));
        Assert.False(verifier.Verify("evt-3", tsNow, body, "00".PadRight(64, '0'), secret, now));
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.Streaming;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Streaming;

public sealed class RAJ13Lab02InitialTests
{
    [Fact]
    public void MissingTimestampWindowAndEventCachePermitsReplayAndStaleWebhooks()
    {
        const string secret = "whsec_shopcore_prod_secret";
        const string body = "{\\\"orderId\\\":99,\\\"event\\\":\\\"paid\\\"}";
        var now = new DateTimeOffset(2026, 12, 1, 12, 0, 0, TimeSpan.Zero);
        long tsStale = now.AddMinutes(-10).ToUnixTimeSeconds();
        string sigStale = WebhookSignatureVerifier.Sign(tsStale, body, secret);

        var verifier = new WebhookSignatureVerifier();
        Assert.True(verifier.Verify("evt-1", tsStale, body, sigStale, secret, now));
        Assert.True(verifier.Verify("evt-1", tsStale, body, sigStale, secret, now));
    }
}""",
            investigate_steps=[
                "در `WebhookSignatureVerifier.Sign` ببین چه چیزی امضا می‌شود (`\"{unixTs}.{rawBody}\"`): اگر فقط `rawBody` امضا می‌شد و `unixTs` بیرون امضا بود، مهاجم چطور می‌توانست یک پیام پارسال را با تاریخ امروز بفرستد؟",
                "در تست زمان `tsStale` را به ۶ دقیقه قبل تغییر بده تا ببینی محدودهٔ ۳۰۰ ثانیه چطور رشد `_seenEventIds` را محدود می‌کند؛ همچنین رفتار مقایسهٔ `==` با `CryptographicOperations.FixedTimeEquals` را روی خط اول امضا آزمایش کن.",
            ],
            modify_task=(
                "در همان `WebhookSignatureVerifier.Verify` کنترل فاصلهٔ زمانی (`<= 300` ثانیه)، مقایسهٔ ثابت‌زمان `CryptographicOperations.FixedTimeEquals` و ثبت ضدتکرار `_seenEventIds.TryAdd(eventId, 1)` را اضافه کن تا `RAJ13Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Shipping/ShippingWebhookAuthenticator.cs` و تست `tests/ShopCore.Tests/Features/Shipping/ShippingWebhookAuthenticatorTests.cs` را با پنجرهٔ `180` ثانیه، `FixedTimeEquals` و مسدودسازی `DeliveryId` تکراری بساز و با `dotnet test tests/ShopCore.Tests --filter ShippingWebhookAuthenticatorTests` اجرا کن."
            ),
            failure_mode="مقایسهٔ رشته‌ای امضا با `==` یا چک نکردن ربط بین Timestamp و بدنه هنگام محاسبهٔ HMAC.",
            tradeoff="استفاده از `FixedTimeEquals` + پنجرهٔ ۵ دقیقه‌ای و کش ضدتکرار یک‌پاسه هزینهٔ CPU ناچیزی دارد اما تمام حملات Replay و Timing را می‌بندد.",
        ),
    ],
    "RAJ14": [
        make_lab(
            "RAJ14-LAB-01",
            "بررسی ساختار و هدر توکن JWT در `JwtHeaderGuard`",
            "MicroLab",
            "BugAndFix",
            14,
            1,
            "src/ShopCore.Api/Features/Auth/JwtHeaderGuard.cs",
            [0, 1],
            "فقط `.NET SDK` (`System.Text.Json`) و `xunit` (بدون Docker و دیتابیس)",
            "در `JwtHeaderGuard.IsStrictHeaderValid` اگر مهاجم یک توکن جعلی با هدر alg از نوع none و بخش امضای خالی بفرستد، خروجی کد فعلی چیست (`true` یا `false`)؟",
            """using System.Text;
using System.Text.Json;

namespace ShopCore.Api.Features.Auth;

public static class JwtHeaderGuard
{
    public static string DecodeUnencryptedPayload(string jwt)
    {
        string payloadPart = jwt.Split('.')[1];
        string base64 = payloadPart.Replace('-', '+').Replace('_', '/');
        base64 = base64.PadRight(base64.Length + (4 - base64.Length % 4) % 4, '=');
        return Encoding.UTF8.GetString(Convert.FromBase64String(base64));
    }

    public static bool IsStrictHeaderValid(string jwt, IReadOnlySet<string> allowedAlgs)
    {
        return allowedAlgs.Count >= 0 && jwt.Split('.').Length == 3;
    }
}""",
            "بررسی صرف سه‌بخشی بودن JWT هم توکنِ بدون امضا با `alg: none` و هم تغییر الگوریتم به `HS256` (`Key Confusion`) را به عنوان معتبر می‌پذیرد!",
            "",
            """using System.Text;
using System.Text.Json;

namespace ShopCore.Api.Features.Auth;

public static class JwtHeaderGuard
{
    public static string DecodeUnencryptedPayload(string jwt)
    {
        string payloadPart = jwt.Split('.')[1];
        string base64 = payloadPart.Replace('-', '+').Replace('_', '/');
        base64 = base64.PadRight(base64.Length + (4 - base64.Length % 4) % 4, '=');
        return Encoding.UTF8.GetString(Convert.FromBase64String(base64));
    }

    public static bool IsStrictHeaderValid(string jwt, IReadOnlySet<string> allowedAlgs)
    {
        string[] parts = jwt.Split('.');
        if (parts.Length != 3 || string.IsNullOrEmpty(parts[2])) return false;

        string b64 = parts[0].Replace('-', '+').Replace('_', '/');
        b64 = b64.PadRight(b64.Length + (4 - b64.Length % 4) % 4, '=');
        using var doc = JsonDocument.Parse(Encoding.UTF8.GetBytes(Encoding.UTF8.GetString(Convert.FromBase64String(b64))));
        if (!doc.RootElement.TryGetProperty("alg", out var algProp)) return false;
        string? alg = algProp.GetString();
        return alg is not null && !string.Equals(alg, "none", StringComparison.OrdinalIgnoreCase) && allowedAlgs.Contains(alg);
    }
}""",
            """using System.Text;
using ShopCore.Api.Features.Auth;
using Xunit;

namespace ShopCore.Tests.Features.Auth;

public sealed class RAJ14Lab01Tests
{
    private static string ToB64Url(string text)
        => Convert.ToBase64String(Encoding.UTF8.GetBytes(text)).TrimEnd('=').Replace('+', '-').Replace('/', '_');

    [Fact]
    public void JwtPayloadIsPlainBase64_AndAlgNoneIsStrictlyRejected()
    {
        string forgedHeader = ToB64Url("{\\\"alg\\\":\\\"none\\\",\\\"typ\\\":\\\"JWT\\\"}");
        string payload = ToB64Url("{\\\"sub\\\":\\\"user-1\\\",\\\"role\\\":\\\"Admin\\\"}");
        string decoded = JwtHeaderGuard.DecodeUnencryptedPayload($"{forgedHeader}.{payload}.sig");
        Assert.Contains("Admin", decoded);

        var allowed = new HashSet<string>(StringComparer.Ordinal) { "RS256" };
        Assert.False(JwtHeaderGuard.IsStrictHeaderValid($"{forgedHeader}.{payload}.", allowed));
        Assert.False(JwtHeaderGuard.IsStrictHeaderValid($"{ToB64Url("{\\\"alg\\\":\\\"HS256\\\"}")}.{payload}.sig", allowed));
        Assert.True(JwtHeaderGuard.IsStrictHeaderValid($"{ToB64Url("{\\\"alg\\\":\\\"RS256\\\"}")}.{payload}.sig", allowed));
    }
}""",
            initial_tests="""using System.Text;
using ShopCore.Api.Features.Auth;
using Xunit;

namespace ShopCore.Tests.Features.Auth;

public sealed class RAJ14Lab01InitialTests
{
    private static string ToB64Url(string text)
        => Convert.ToBase64String(Encoding.UTF8.GetBytes(text)).TrimEnd('=').Replace('+', '-').Replace('/', '_');

    [Fact]
    public void NaiveThreePartCheckAcceptsForgedAlgNoneWithoutSignature()
    {
        string forgedHeader = ToB64Url("{\\\"alg\\\":\\\"none\\\",\\\"typ\\\":\\\"JWT\\\"}");
        string payload = ToB64Url("{\\\"sub\\\":\\\"user-1\\\",\\\"role\\\":\\\"Admin\\\"}");
        var allowed = new HashSet<string>(StringComparer.Ordinal) { "RS256" };

        Assert.True(JwtHeaderGuard.IsStrictHeaderValid($"{forgedHeader}.{payload}.", allowed));
    }
}""",
            investigate_steps=[
                "متد `DecodeUnencryptedPayload` را در `JwtHeaderGuard` بخوان؛ آیا برای بازکردن بخش وسط توکن هیچ کلید رمزی (`secret`) پاس داده شد؟ این نشان می‌دهد JWT استاندارد فقط امضاست (`JWS`) یا رمزنگاری؟",
                "اگر سرور با کلید عمومی `RSA` توکن را بررسی کند ولی در تنظیمات `TokenValidationParameters` گزینهٔ `ValidAlgorithms` را باز بگذارد، مهاجم با تغییر هدر به `HS256` و امضا با همان کلید عمومی (`Key Confusion`) چه کار می‌تواند بکند؟",
            ],
            modify_task=(
                "در همان `JwtHeaderGuard.IsStrictHeaderValid` خالی بودن بخش امضا (`parts[2]`)، مقدار `alg == \"none\"` و هر الگوریتم خارج از `allowedAlgs` را رد کن تا `RAJ14Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Auth/JwtTypAndAlgPolicy.cs` و تست `tests/ShopCore.Tests/Features/Auth/JwtTypAndAlgPolicyTests.cs` را طوری بساز که فقط `RS256` و `ES256` همراه با `kid` غیرخالی پذیرفته شوند و با `dotnet test tests/ShopCore.Tests --filter JwtTypAndAlgPolicyTests` پاس کن."
            ),
        ),
        make_lab(
            "RAJ14-LAB-02",
            "انقضا و ابطال توکن در `JwtPolicyAndRevocation`",
            "CrisisLab",
            "TechniqueVsWithout",
            16,
            2,
            "src/ShopCore.Api/Features/Auth/JwtPolicyAndRevocation.cs",
            [1, 2],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `JwtPolicyAndRevocation.Validate` اگر یک توکن در ساعت `10:02` منقضی شده و اکنون ساعت `10:03` باشد (با `clockSkew: null`) و یا `RevokeToken` برایش صدا زده شده باشد، خروجی متد فعلی چه می‌شود (`true` یا `false`)؟",
            """using System.Collections.Concurrent;

namespace ShopCore.Api.Features.Auth;

public sealed record ParsedJwtClaims(string Sub, string Jti, string Issuer, string Audience, DateTimeOffset ExpiresAtUtc);

public sealed class JwtPolicyAndRevocation(string expectedIssuer, string expectedAudience)
{
    private readonly ConcurrentDictionary<string, byte> _revokedJtis = new();

    public void RevokeToken(string jti) => _revokedJtis[jti] = 1;

    public bool Validate(ParsedJwtClaims claims, DateTimeOffset utcNow, TimeSpan? clockSkew = null)
    {
        TimeSpan skew = clockSkew ?? TimeSpan.FromMinutes(5);
        if (!string.Equals(claims.Issuer, expectedIssuer, StringComparison.Ordinal)) return false;
        if (!string.Equals(claims.Audience, expectedAudience, StringComparison.Ordinal)) return false;
        return utcNow <= claims.ExpiresAtUtc + skew;
    }
}""",
            "در ASP.NET Core پیش‌فرض `ClockSkew = 5m` است؛ بنابراین توکن منقضی‌شده ۱ دقیقه پس از انقضا هنوز معتبر است و علاوه بر آن فراخوانی `RevokeToken(\"jti-abc\")` هیچ اثری بر مسدود کردن توکن کاربر اخراج‌شده ندارد!",
            "",
            """using System.Collections.Concurrent;

namespace ShopCore.Api.Features.Auth;

public sealed record ParsedJwtClaims(string Sub, string Jti, string Issuer, string Audience, DateTimeOffset ExpiresAtUtc);

public sealed class JwtPolicyAndRevocation(string expectedIssuer, string expectedAudience)
{
    private readonly ConcurrentDictionary<string, byte> _revokedJtis = new();

    public void RevokeToken(string jti) => _revokedJtis[jti] = 1;

    public bool Validate(ParsedJwtClaims claims, DateTimeOffset utcNow, TimeSpan? clockSkew = null)
    {
        TimeSpan skew = clockSkew ?? TimeSpan.Zero;
        if (!string.Equals(claims.Issuer, expectedIssuer, StringComparison.Ordinal)) return false;
        if (!string.Equals(claims.Audience, expectedAudience, StringComparison.Ordinal)) return false;
        if (utcNow > claims.ExpiresAtUtc + skew) return false;
        return !_revokedJtis.ContainsKey(claims.Jti);
    }
}""",
            """using ShopCore.Api.Features.Auth;
using Xunit;

namespace ShopCore.Tests.Features.Auth;

public sealed class RAJ14Lab02Tests
{
    [Fact]
    public void ZeroClockSkewAndJtiRevocationBlockExpiredAndLoggedOutTokensImmediately()
    {
        var now = new DateTimeOffset(2026, 12, 1, 10, 0, 0, TimeSpan.Zero);
        var claims = new ParsedJwtClaims("u-1", "jti-abc", "auth.shopcore", "api.shopcore", ExpiresAtUtc: now.AddMinutes(2));

        var strict = new JwtPolicyAndRevocation("auth.shopcore", "api.shopcore");
        Assert.True(strict.Validate(claims, now.AddMinutes(3), TimeSpan.FromMinutes(5)));
        Assert.True(strict.Validate(claims, now));
        Assert.False(strict.Validate(claims, now.AddMinutes(3)));

        strict.RevokeToken("jti-abc");
        Assert.False(strict.Validate(claims, now));
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Auth;
using Xunit;

namespace ShopCore.Tests.Features.Auth;

public sealed class RAJ14Lab02InitialTests
{
    [Fact]
    public void DefaultFiveMinuteSkewAndIgnoredRevocationKeepExpiredRevokedTokenValid()
    {
        var now = new DateTimeOffset(2026, 12, 1, 10, 0, 0, TimeSpan.Zero);
        var claims = new ParsedJwtClaims("u-1", "jti-abc", "auth.shopcore", "api.shopcore", ExpiresAtUtc: now.AddMinutes(2));

        var policy = new JwtPolicyAndRevocation("auth.shopcore", "api.shopcore");
        policy.RevokeToken("jti-abc");

        Assert.True(policy.Validate(claims, now.AddMinutes(3)));
    }
}""",
            investigate_steps=[
                "موقتاً در `RAJ14Lab02InitialTests` زمان تست را به `now.AddMinutes(8)` تغییر بده و `dotnet test tests/ShopCore.Tests --filter RAJ14Lab02InitialTests` را ببین؛ چرا با پیش‌فرض ۵ دقیقه تست انقضای توکن تا ۵ دقیقه بعد از انقضا همچنان `true` می‌دهد؟",
                "اگر هنگام اخراج یک کاربر، به جای نگه‌داشتن تمام سشن‌ها در دیتابیس، فقط `jti` Access Tokenهای فعال را با TTL برابر باقیماندهٔ عمر توکن در Redis بگذاری، چه توازنی بین سرعت بدون کوئری و امنیت خروج آنی برقرار می‌شود؟",
            ],
            modify_task=(
                "در همان `JwtPolicyAndRevocation.Validate` مقدار پیش‌فرض `clockSkew` را به `TimeSpan.Zero` تغییر بده و بررسی `!_revokedJtis.ContainsKey(claims.Jti)` را برگردان تا `RAJ14Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Auth/AdminSessionRevoker.cs` و تست `tests/ShopCore.Tests/Features/Auth/AdminSessionRevokerTests.cs` را با ابطال `RevokeAllBeforeUtc` و `ClockSkew = TimeSpan.Zero` بساز و با `dotnet test tests/ShopCore.Tests --filter AdminSessionRevokerTests` بررسی کن."
            ),
            failure_mode="رهاکردن `ClockSkew` پیش‌فرض ۵ دقیقه‌ای در `JwtBearerOptions` یا فراموش کردن چک `ValidateAudience` میان چند سرویس.",
            tradeoff="Access Token کوتاه‌عمر + فهرست سیاه کم‌حجمِ `jti` در کش مشترک بهترین توازن سرعت و کنترل امنیتی خروج آنی است.",
        ),
    ],
    "RAJ15": [
        make_lab(
            "RAJ15-LAB-01",
            "پیکربندی کوکی و اعتبارسنجی `PKCE` در `PkceAndSecureCookie`",
            "MicroLab",
            "TechniqueVsWithout",
            14,
            1,
            "src/ShopCore.Api/Features/Auth/PkceAndSecureCookie.cs",
            [0, 1],
            "فقط `.NET SDK`، `Microsoft.AspNetCore.Http` و `xunit` (بدون Docker و دیتابیس)",
            "در `PkceAndSecureCookie.BuildStrictRefreshCookieOptions` پرچم‌های کوکی روی `HttpOnly = false` و `SameSiteMode.Lax` گذاشته شده‌اند؛ وضعیت دسترسی جاوااسکریپت صفحه (document.cookie) به این کوکی چگونه است؟ آیا اسکریپت مخرب می‌تواند آن را بخواند و روی `SameSite` چه تغییری لازم است؟",
            """using System.Security.Cryptography;
using System.Text;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Auth;

public static class PkceAndSecureCookie
{
    public static string ComputeS256Challenge(string codeVerifier)
    {
        byte[] hash = SHA256.HashData(Encoding.ASCII.GetBytes(codeVerifier));
        return Convert.ToBase64String(hash).TrimEnd('=').Replace('+', '-').Replace('/', '_');
    }

    public static bool VerifyPkce(string codeVerifier, string expectedChallenge)
        => ComputeS256Challenge(codeVerifier) == expectedChallenge;

    public static CookieOptions BuildStrictRefreshCookieOptions(TimeSpan lifetime) => new()
    {
        HttpOnly = false,
        Secure = false,
        SameSite = SameSiteMode.Lax,
        MaxAge = lifetime
    };
}""",
            "با `HttpOnly = false` اسکریپت‌های مخرب XSS درون صفحه می‌توانند از `document.cookie` توکن Refresh را بدزدند؛ همچنین `Secure = true`، `SameSite = SameSiteMode.Strict` و محدودکردن مسیر به `/api/auth/refresh` ضروری است.",
            "",
            """using System.Security.Cryptography;
using System.Text;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Auth;

public static class PkceAndSecureCookie
{
    public static string ComputeS256Challenge(string codeVerifier)
    {
        byte[] hash = SHA256.HashData(Encoding.ASCII.GetBytes(codeVerifier));
        return Convert.ToBase64String(hash).TrimEnd('=').Replace('+', '-').Replace('/', '_');
    }

    public static bool VerifyPkce(string codeVerifier, string expectedChallenge)
    {
        string computed = ComputeS256Challenge(codeVerifier);
        byte[] left = Encoding.ASCII.GetBytes(computed);
        byte[] right = Encoding.ASCII.GetBytes(expectedChallenge);
        return left.Length == right.Length && CryptographicOperations.FixedTimeEquals(left, right);
    }

    public static CookieOptions BuildStrictRefreshCookieOptions(TimeSpan lifetime) => new()
    {
        HttpOnly = true,
        Secure = true,
        SameSite = SameSiteMode.Strict,
        Path = "/api/auth/refresh",
        MaxAge = lifetime
    };
}""",
            """using Microsoft.AspNetCore.Http;
using ShopCore.Api.Features.Auth;
using Xunit;

namespace ShopCore.Tests.Features.Auth;

public sealed class RAJ15Lab01Tests
{
    [Fact]
    public void PkceChallengeAndStrictHttpOnlyCookieAreConfiguredCorrectly()
    {
        const string verifier = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk";
        string challenge = PkceAndSecureCookie.ComputeS256Challenge(verifier);
        Assert.Equal("E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM", challenge);
        Assert.True(PkceAndSecureCookie.VerifyPkce(verifier, challenge));
        Assert.False(PkceAndSecureCookie.VerifyPkce(verifier, "short"));

        var opts = PkceAndSecureCookie.BuildStrictRefreshCookieOptions(TimeSpan.FromDays(7));
        Assert.True(opts.HttpOnly);
        Assert.True(opts.Secure);
        Assert.Equal(SameSiteMode.Strict, opts.SameSite);
        Assert.Equal("/api/auth/refresh", opts.Path);
    }
}""",
            initial_tests="""using Microsoft.AspNetCore.Http;
using ShopCore.Api.Features.Auth;
using Xunit;

namespace ShopCore.Tests.Features.Auth;

public sealed class RAJ15Lab01InitialTests
{
    [Fact]
    public void PermissiveCookieOptionsExposeTokenToJsAndCrossSitePost()
    {
        var opts = PkceAndSecureCookie.BuildStrictRefreshCookieOptions(TimeSpan.FromDays(7));
        Assert.False(opts.HttpOnly);
        Assert.False(opts.Secure);
        Assert.Equal(SameSiteMode.Lax, opts.SameSite);
    }
}""",
            investigate_steps=[
                "در `PkceAndSecureCookie` مقدار `code_challenge = S256(verifier)` را با یک رشتهٔ اشتباه آزمایش کن و ببین چطور `PKCE` جلوی سرقت توکن در URL Fragment و تاریخچهٔ مرورگر (`Referer`) را می‌گیرد.",
                "ببین ست کردن `Path = \"/api/auth/refresh\"` روی کوکی چطور جلوی ارسال بی‌مورد Refresh Token روی صدها درخواست عادی `/api/orders` را می‌گیرد.",
            ],
            modify_task=(
                "در همان `PkceAndSecureCookie` تنظیمات `HttpOnly = true`، `Secure = true`، `SameSite = SameSiteMode.Strict` و `Path = \"/api/auth/refresh\"` را اعمال کن و مقایسهٔ PKCE را به `CryptographicOperations.FixedTimeEquals` تبدیل کن تا `RAJ15Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Auth/AdminCookieAndPkcePolicy.cs` و تست `tests/ShopCore.Tests/Features/Auth/AdminCookieAndPkcePolicyTests.cs` را با کنترل حداقل طول `codeVerifier >= 43` و کوکی امن بساز و با `dotnet test tests/ShopCore.Tests --filter AdminCookieAndPkcePolicyTests` تست کن."
            ),
        ),
        make_lab(
            "RAJ15-LAB-02",
            "مصرف تکراری Refresh Token در `RefreshTokenRotationStore`",
            "CrisisLab",
            "TechniqueVsWithout",
            18,
            2,
            "src/ShopCore.Api/Features/Auth/RefreshTokenRotationStore.cs",
            [1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `RefreshTokenRotationStore.Rotate` توکن پس از مصرف علامت `Used` نمی‌گیرد؛ اگر سارق توکن قدیمی اول را پس از چرخش کاربر دوباره بفرستد، نتیجهٔ `ReuseDetected` و وضعیت توکن جدید چه می‌شوند؟",
            """namespace ShopCore.Api.Features.Auth;

public sealed record StoredRefreshToken(string Token, string FamilyId, bool Used);

public sealed class RefreshTokenRotationStore
{
    private readonly Dictionary<string, StoredRefreshToken> _tokens = new(StringComparer.Ordinal);

    public string SeedFamily(string familyId)
    {
        string first = $"{familyId}-t1";
        _tokens[first] = new StoredRefreshToken(first, familyId, Used: false);
        return first;
    }

    public (bool Success, string? NextToken, bool ReuseDetected) Rotate(string presentedToken)
    {
        if (!_tokens.TryGetValue(presentedToken, out var entry))
            return (false, null, false);

        string next = $"{entry.FamilyId}-t{_tokens.Count + 1}";
        _tokens[next] = new StoredRefreshToken(next, entry.FamilyId, Used: false);
        return (true, next, false);
    }
}""",
            "بدون `Used = true` و کنترل خانواده، سارق می‌تواند با `t1` دزدیده‌شده بارها توکن جدید بسازد (`Success == true, ReuseDetected == false`) و هرگز هم نشست کاربر مسدود نمی‌شود!",
            "",
            """namespace ShopCore.Api.Features.Auth;

public sealed record StoredRefreshToken(string Token, string FamilyId, bool Used);

public sealed class RefreshTokenRotationStore
{
    private readonly Dictionary<string, StoredRefreshToken> _tokens = new(StringComparer.Ordinal);
    private readonly HashSet<string> _revokedFamilies = new(StringComparer.Ordinal);

    public string SeedFamily(string familyId)
    {
        string first = $"{familyId}-t1";
        _tokens[first] = new StoredRefreshToken(first, familyId, Used: false);
        return first;
    }

    public (bool Success, string? NextToken, bool ReuseDetected) Rotate(string presentedToken)
    {
        if (!_tokens.TryGetValue(presentedToken, out var entry))
            return (false, null, false);

        if (_revokedFamilies.Contains(entry.FamilyId))
            return (false, null, false);

        if (entry.Used)
        {
            _revokedFamilies.Add(entry.FamilyId);
            return (false, null, true);
        }

        _tokens[presentedToken] = entry with { Used = true };
        string next = $"{entry.FamilyId}-t{_tokens.Count + 1}";
        _tokens[next] = new StoredRefreshToken(next, entry.FamilyId, Used: false);
        return (true, next, false);
    }
}""",
            """using ShopCore.Api.Features.Auth;
using Xunit;

namespace ShopCore.Tests.Features.Auth;

public sealed class RAJ15Lab02Tests
{
    [Fact]
    public void ReusingSpentRefreshTokenTriggersReuseDetectionAndRevokesWholeFamily()
    {
        var store = new RefreshTokenRotationStore();
        string t1 = store.SeedFamily("fam-1");

        var r1 = store.Rotate(t1);
        Assert.True(r1.Success);
        string t2 = r1.NextToken!;

        var theftAttempt = store.Rotate(t1);
        Assert.False(theftAttempt.Success);
        Assert.True(theftAttempt.ReuseDetected);

        var afterTheft = store.Rotate(t2);
        Assert.False(afterTheft.Success);
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Auth;
using Xunit;

namespace ShopCore.Tests.Features.Auth;

public sealed class RAJ15Lab02InitialTests
{
    [Fact]
    public void UnmarkedRefreshTokenAllowsReplayedTokenToMintNewTokensIndefinitely()
    {
        var store = new RefreshTokenRotationStore();
        string t1 = store.SeedFamily("fam-1");

        var firstUse = store.Rotate(t1);
        Assert.True(firstUse.Success);

        var replayAttempt = store.Rotate(t1);
        Assert.True(replayAttempt.Success);
        Assert.False(replayAttempt.ReuseDetected);
    }
}""",
            investigate_steps=[
                "در `RefreshTokenRotationStore.Rotate` ببین با چه سناریویی یک توکن مصرف‌شده (`t1`) دوباره ارسال می‌شود؛ اگر فقط خود `t1` را رد کنی ولی `FamilyId` را باطل نکنی، چرا سارق یا دارندهٔ `t2` همچنان می‌تواند نشست سرقتی را ادامه دهد؟",
                "در `RAJ15Lab02Tests` دو فراخوانی پیاپی `store.Rotate(t1)` را به‌شکل هم‌زمان آزمایش کن تا ببینی در تب‌های دوقلوی مرورگر چه تفاوتی بین Grace Period دو ثانیه‌ای و بازپخش پس از چند دقیقه وجود دارد.",
            ],
            modify_task=(
                "در همان `RefreshTokenRotationStore.Rotate` پس از اولین چرخش `Used = true` بگذار و اگر توکن قبلاً مصرف‌شده دوباره برسد کل `FamilyId` را در `_revokedFamilies` باطل و `(false, null, true)` برگردان تا `RAJ15Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Auth/ConcurrentRefreshFamilyStore.cs` و تست `tests/ShopCore.Tests/Features/Auth/ConcurrentRefreshFamilyStoreTests.cs` را با قفل اتمیک per-family بساز و زیر ۲ درخواست هم‌زمان روی `t1` با `dotnet test tests/ShopCore.Tests --filter ConcurrentRefreshFamilyStoreTests` دقیقاً یک موفقیت را تأیید کن."
            ),
            failure_mode="نگه نداشتن سابقهٔ `Used` یا فقط باطل‌کردن خود توکنِ تکراری بدون ابطالِ خانوادهٔ فعال.",
            tradeoff="تشخیص Reuse سرقت توکنِ درازمدت را حتی در کلاینت‌های موبایل به‌سرعت آشکار و نشست سرقتی را متوقف می‌کند.",
        ),
    ],
}
