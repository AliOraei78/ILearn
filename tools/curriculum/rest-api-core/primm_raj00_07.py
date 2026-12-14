"""PRIMM-compliant PracticalLabs for rest-api-core P0..P1 (RAJ00..RAJ07)."""
from __future__ import annotations

import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parents[1]
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from modular_v4_common import make_lab


LABS_RAJ00_07: dict[str, list[dict]] = {
    "RAJ00": [
        make_lab(
            "RAJ00-LAB-01",
            "بررسی کد وضعیت و هدر پاسخ ساخت سفارش در `CreateOrderEndpoint`",
            "MicroLab",
            "ComparisonXY",
            12,
            1,
            "src/ShopCore.Api/Features/Orders/Minimal/CreateOrderEndpoint.cs",
            [0, 1],
            "فقط `.NET SDK` (ASP.NET Core Minimal API) و `xunit` (بدون Docker و دیتابیس؛ `DefaultHttpContext` شیء سبک شبیه‌ساز یک درخواست HTTP در حافظه است)",
            "در `CreateOrderEndpoint.Handle(101, \"LAPTOP-1\", 450m)` از `Results.Ok` استفاده شده است؛ پس از اجرا کد وضعیت HTTP و مقدار هدر `Location` در `DefaultHttpContext` چه می‌شوند؟",
            """using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Minimal;

public sealed record OrderCreatedDto(long Id, string Sku, decimal TotalAmount);

public static class CreateOrderEndpoint
{
    public static IResult Handle(long id, string sku, decimal total)
    {
        var dto = new OrderCreatedDto(id, sku.Trim(), total);
        return Results.Ok(dto);
    }
}""",
            "`Results.Ok` کد `200` بدون هدر `Location` برمی‌گرداند؛ علاوه بر این، ورودی نامعتبر مثل `total = -5m` را رد نمی‌کند و امضای `IResult` خروجی را در OpenAPI مخفی می‌گذارد.",
            "",
            """using System.Text.Encodings.Web;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Http.HttpResults;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.Minimal;

public sealed record OrderCreatedDto(long Id, string Sku, decimal TotalAmount);

public static class CreateOrderEndpoint
{
    public static Results<Created<OrderCreatedDto>, BadRequest<string>> Handle(long id, string sku, decimal total)
    {
        if (total <= 0m || string.IsNullOrWhiteSpace(sku))
            return TypedResults.BadRequest("مبلغ یا کد کالا نامعتبر است.");

        var dto = new OrderCreatedDto(id, sku.Trim(), total);
        return TypedResults.Created($"/api/orders/{id}", dto);
    }

    public static ServiceProvider BuildHttpJsonServices() =>
        new ServiceCollection()
            .AddLogging()
            .ConfigureHttpJsonOptions(o => o.SerializerOptions.Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping)
            .BuildServiceProvider();
}""",
            """using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Http.HttpResults;
using Microsoft.Extensions.DependencyInjection;
using ShopCore.Api.Features.Orders.Minimal;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Minimal;

public sealed class RAJ00Lab01Tests
{
    [Fact]
    public async Task TypedResultsCreatedReturns201AndLocationHeader()
    {
        using var sp = CreateOrderEndpoint.BuildHttpJsonServices();
        var ctx = new DefaultHttpContext { RequestServices = sp };
        ctx.Response.Body = new MemoryStream();

        var result = CreateOrderEndpoint.Handle(101, "LAPTOP-1", 450m);
        var created = Assert.IsType<Created<OrderCreatedDto>>(result.Result);
        await created.ExecuteAsync(ctx);

        ctx.Response.Body.Position = 0;
        string json = await new StreamReader(ctx.Response.Body).ReadToEndAsync();
        Assert.Equal(201, ctx.Response.StatusCode);
        Assert.Equal("/api/orders/101", ctx.Response.Headers.Location.ToString());
        Assert.Contains("\\\"id\\\":101", json);
        Assert.IsType<BadRequest<string>>(CreateOrderEndpoint.Handle(102, "X", -5m).Result);
    }
}""",
            initial_tests="""using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.DependencyInjection;
using ShopCore.Api.Features.Orders.Minimal;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Minimal;

public sealed class RAJ00Lab01InitialTests
{
    [Fact]
    public async Task UntypedResultsOkEmits200WithoutLocationHeader()
    {
        await using var sp = new ServiceCollection().AddLogging().BuildServiceProvider();
        var ctx = new DefaultHttpContext { RequestServices = sp };
        ctx.Response.Body = new MemoryStream();

        IResult result = CreateOrderEndpoint.Handle(101, "LAPTOP-1", 450m);
        await result.ExecuteAsync(ctx);

        Assert.Equal(200, ctx.Response.StatusCode);
        Assert.True(string.IsNullOrEmpty(ctx.Response.Headers.Location));
    }
}""",
            investigate_steps=[
                "موقتاً در `CreateOrderEndpoint.Handle` مقدار `total: -5m` و `sku: \" \"` را بفرست و نتیجه را با `dotnet test tests/ShopCore.Tests --filter RAJ00Lab01InitialTests` بررسی کن؛ نسخهٔ فعلی به اشتباه چه کدی برمی‌گرداند؟",
                "خروجی `CreateOrderEndpoint.Handle` را در IDE روی حالت شناور ببین؛ چرا نوع کلی `IResult` باعث می‌شود ابزار `OpenAPI` نداند این مسیر دقیقاً `201` و `400` دارد؟",
            ],
            modify_task=(
                "در همان `CreateOrderEndpoint` نوع بازگشتی `Handle` را به `Results<Created<OrderCreatedDto>, BadRequest<string>>` تغییر بده، برای `total <= 0m` کد `400` برگردان و با `TypedResults.Created($\"/api/orders/{id}\", dto)` هدر `Location` را ثبت کن تا `RAJ00Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Coupons/ReserveCouponEndpoint.cs` و تست `tests/ShopCore.Tests/Features/Coupons/ReserveCouponEndpointTests.cs` را بساز، نوع بازگشتی `Results<Created<CouponDto>, BadRequest<string>>` را با `DefaultHttpContext` تست کن و با `dotnet test tests/ShopCore.Tests --filter ReserveCouponEndpointTests` پاس کن."
            ),
        ),
        make_lab(
            "RAJ00-LAB-02",
            "رفتار پارامتر `[AsParameters]` و قید مسیر `{id:int}` در `OrderFilterApi`",
            "MicroLab",
            "TechniqueVsWithout",
            14,
            2,
            "src/ShopCore.Api/Features/Orders/Minimal/OrderFilterApi.cs",
            [1, 2],
            "فقط `.NET SDK`، `Microsoft.AspNetCore.TestHost` و `xunit` (بدون Docker و دیتابیس؛ `TestServer` سرور HTTP واقعی را درون حافظه شبیه‌سازی می‌کند)",
            "در `OrderFilterApi.MapOrderMinimalRoutes` مسیر `/api/v0/orders` مدل `[AsParameters] OrderLookupQuery` را مستقیم برمی‌گرداند؛ اگر کلاینت `/api/v0/orders?status=Paid&take=120` بفرستد، مقدار `Take` چه می‌شود (`50` یا `120`)؟",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Http.HttpResults;

namespace ShopCore.Api.Features.Orders.Minimal;

public sealed record OrderLookupQuery(string? Status, int Take = 10);

public static class OrderFilterApi
{
    public static void MapOrderMinimalRoutes(this WebApplication app)
    {
        app.MapGet("/api/v0/orders/{id:int}", Ok<object> (int id) =>
            TypedResults.Ok<object>(new { orderId = id, valid = id > 0 }));

        app.MapGet("/api/v0/orders", Ok<OrderLookupQuery> ([AsParameters] OrderLookupQuery q) =>
            TypedResults.Ok(q));
    }
}""",
            "بدون `Math.Clamp(q.Take, 1, 50)` هر کلاینتی می‌تواند `take=120` یا `take=1000000` بفرستد و کل جدول را درخواست کند (`120` بدون محدودیت برمی‌گردد)؛ ضمناً مسیر `{id:int}` برای `/api/v0/orders/not-int` در مرحلهٔ Routing کد `404` می‌دهد.",
            "",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Http.HttpResults;

namespace ShopCore.Api.Features.Orders.Minimal;

public sealed record OrderLookupQuery(string? Status, int Take = 10);

public static class OrderFilterApi
{
    public static void MapOrderMinimalRoutes(this WebApplication app)
    {
        app.MapGet("/api/v0/orders/{id:int}", Ok<object> (int id) =>
            TypedResults.Ok<object>(new { orderId = id, valid = id > 0 }));

        app.MapGet("/api/v0/orders", Ok<OrderLookupQuery> ([AsParameters] OrderLookupQuery q) =>
            TypedResults.Ok(q with { Take = Math.Clamp(q.Take, 1, 50) }));
    }
}""",
            """using System.Net;
using System.Net.Http.Json;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Minimal;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Minimal;

public sealed class RAJ00Lab02Tests
{
    [Fact]
    public async Task MinimalApiWithTestServerRoutesConstraintAndClampsAsParameters()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapOrderMinimalRoutes();
        await app.StartAsync();

        var client = app.GetTestClient();
        var badConstraint = await client.GetAsync("/api/v0/orders/not-int");
        Assert.Equal(HttpStatusCode.NotFound, badConstraint.StatusCode);

        var ok = await client.GetFromJsonAsync<OrderLookupQuery>("/api/v0/orders?status=Paid&take=120");
        Assert.NotNull(ok);
        Assert.Equal("Paid", ok!.Status);
        Assert.Equal(50, ok.Take);
    }
}""",
            initial_tests="""using System.Net;
using System.Net.Http.Json;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Minimal;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Minimal;

public sealed class RAJ00Lab02InitialTests
{
    [Fact]
    public async Task UnclampedAsParametersAcceptsArbitraryTake120()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapOrderMinimalRoutes();
        await app.StartAsync();

        var client = app.GetTestClient();
        var badConstraint = await client.GetAsync("/api/v0/orders/not-int");
        Assert.Equal(HttpStatusCode.NotFound, badConstraint.StatusCode);

        var raw = await client.GetFromJsonAsync<OrderLookupQuery>("/api/v0/orders?status=Paid&take=120");
        Assert.Equal(120, raw!.Take);
    }
}""",
            investigate_steps=[
                "موقتاً در `RAJ00Lab02InitialTests` مسیر `/api/v0/orders?status=Paid&take=-5` را بفرست و با `dotnet test tests/ShopCore.Tests --filter RAJ00Lab02InitialTests` ببین عدد منفی بدون محدودیت چه خروجی‌ای می‌سازد.",
                "در `OrderFilterApi.MapOrderMinimalRoutes` ببین چرا `[AsParameters]` دو فیلد Query را توی یک `OrderLookupQuery` جمع کرده و در خط بالایی `{id:int}` برای `/api/v0/orders/not-int` چه کد وضعیتی برگردانده است.",
            ],
            modify_task=(
                "در همان `OrderFilterApi.MapOrderMinimalRoutes` مقدار `Take` را پیش از بازگشت با `q with { Take = Math.Clamp(q.Take, 1, 50) }` (`with` یک کپی از رکورد با تغییر فقط همان یک فیلد می‌سازد) مهار کن تا `RAJ00Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Catalog/ProductSearchEndpoint.cs` و تست `tests/ShopCore.Tests/Features/Catalog/ProductSearchEndpointTests.cs` را با `[AsParameters] ProductSearchQuery(string? Category, int Page = 1, int PageSize = 20)` بساز و محدودیت `Page >= 1` و `PageSize` بین `1..100` را با `dotnet test tests/ShopCore.Tests --filter ProductSearchEndpointTests` تأیید کن."
            ),
        ),
    ],
    "RAJ01": [
        make_lab(
            "RAJ01-LAB-01",
            "رفتار وضعیت سفارش میان دو نود متوازن‌شده در `StatelessOrderNode`",
            "MicroLab",
            "TechniqueVsWithout",
            14,
            1,
            "src/ShopCore.Api/Features/Orders/Rest/StatelessOrderStore.cs",
            [0],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `StatelessOrderNode` فیلد `_nodeLocalCart` داده را در حافظهٔ لوکال خود نود نگه می‌دارد؛ اگر نمونهٔ اول با `PutTotal(42, 300m)` بنویسد و درخواست بعدی به نمونهٔ دوم برسد، خروجی `ReadTotal(42)` در نمونهٔ دوم چیست؟",
            """namespace ShopCore.Api.Features.Orders.Rest;

public interface ISharedResourceStore
{
    void SaveOrderDraft(long orderId, decimal total);
    decimal? LoadOrderDraft(long orderId);
}

public sealed class SharedDbResourceStore : ISharedResourceStore
{
    private readonly System.Collections.Concurrent.ConcurrentDictionary<long, decimal> _db = new();
    public void SaveOrderDraft(long orderId, decimal total) => _db[orderId] = total;
    public decimal? LoadOrderDraft(long orderId) => _db.TryGetValue(orderId, out var v) ? v : null;
}

public sealed class StatelessOrderNode(ISharedResourceStore sharedDb)
{
    private readonly Dictionary<long, decimal> _nodeLocalCart = new();
    public string StoreName => sharedDb.GetType().Name;

    public void PutTotal(long orderId, decimal total) => _nodeLocalCart[orderId] = total;
    public decimal? ReadTotal(long orderId) => _nodeLocalCart.TryGetValue(orderId, out var v) ? v : null;
}""",
            "درخواست دوم در `node2` به `null` می‌خورد؛ چون `Session State` درون RAM محلی هر نود حبس شده و پشت Load Balancer از بین می‌رود (`REST Statelessness` نقض شده است).",
            "",
            """using System.Collections.Concurrent;

namespace ShopCore.Api.Features.Orders.Rest;

public interface ISharedResourceStore
{
    void SaveOrderDraft(long orderId, decimal total);
    decimal? LoadOrderDraft(long orderId);
}

public sealed class SharedDbResourceStore : ISharedResourceStore
{
    private readonly ConcurrentDictionary<long, decimal> _db = new();
    public void SaveOrderDraft(long orderId, decimal total) => _db[orderId] = total;
    public decimal? LoadOrderDraft(long orderId) => _db.TryGetValue(orderId, out var v) ? v : null;
}

public sealed class StatelessOrderNode(ISharedResourceStore sharedDb)
{
    public string StoreName => sharedDb.GetType().Name;

    public void PutTotal(long orderId, decimal total) => sharedDb.SaveOrderDraft(orderId, total);
    public decimal? ReadTotal(long orderId) => sharedDb.LoadOrderDraft(orderId);
}""",
            """using ShopCore.Api.Features.Orders.Rest;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Rest;

public sealed class RAJ01Lab01Tests
{
    [Fact]
    public void SharedResourceStoreAllowsAnyStatelessNodeToServeRequest()
    {
        var sharedDb = new SharedDbResourceStore();
        var node1 = new StatelessOrderNode(sharedDb);
        var node2 = new StatelessOrderNode(sharedDb);

        node1.PutTotal(42, 300m);

        Assert.Equal(300m, node2.ReadTotal(42));
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.Rest;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Rest;

public sealed class RAJ01Lab01InitialTests
{
    [Fact]
    public void NodeLocalCartFailsWhenSecondLoadBalancedNodeHandlesRead()
    {
        var sharedDb = new SharedDbResourceStore();
        var node1 = new StatelessOrderNode(sharedDb);
        var node2 = new StatelessOrderNode(sharedDb);

        node1.PutTotal(42, 300m);

        Assert.Null(node2.ReadTotal(42));
    }
}""",
            investigate_steps=[
                "در `StatelessOrderNode` ببین فیلد `sharedDb` در سازنده تزریق شده ولی عملاً استفاده نشده است؛ اگر درخواست `ReadTotal(42)` روی همان `node1` صدا زده شود در برابر `node2` چه تفاوتی در خروجی رخ می‌دهد؟",
                "در `RAJ01Lab01InitialTests` یک نود سوم (`var node3 = new StatelessOrderNode(sharedDb);`) بساز یا `node1` را تازه کن تا ببینی چرا تکیه بر Sticky Session با ریست شدن یک نود تمام وضعیت سبد کاربر را نابود می‌کند.",
            ],
            modify_task=(
                "در همان کلاس `StatelessOrderNode` دیکشنری لوکال `_nodeLocalCart` را حذف کن و متدهای `PutTotal` و `ReadTotal` را مستقیم به `sharedDb` متصل کن تا `RAJ01Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Coupons/StatelessCouponNode.cs` و تست `tests/ShopCore.Tests/Features/Coupons/StatelessCouponNodeTests.cs` را با `ISharedCouponUsageStore` بساز و با `dotnet test tests/ShopCore.Tests --filter StatelessCouponNodeTests` اثبات کن ابطال کوپن روی نود ۱ بلافاصله روی نود ۲ دیده می‌شود."
            ),
        ),
        make_lab(
            "RAJ01-LAB-02",
            "ساختار مسیرها و کدهای پاسخ سفارش در `ResourceOrientedOrderRoutes`",
            "CrisisLab",
            "ComparisonXY",
            18,
            2,
            "src/ShopCore.Api/Features/Orders/Rest/ResourceOrientedOrderRoutes.cs",
            [1],
            "فقط `.NET SDK`، `Microsoft.AspNetCore.TestHost` و `xunit` (بدون Docker و دیتابیس؛ `TestServer` درخواست HTTP واقعی را بدون پورت شبکه شبیه‌سازی می‌کند)",
            "در `ResourceOrientedOrderRoutes.MapRestLevel2Orders` مسیرها به شکل RPC روی `POST /api/rest/orders/create` و `/delete` تعریف شده‌اند؛ اگر کلاینت استاندارد درخواست `POST /api/rest/orders` بفرستد چه کدی می‌گیرد؟",
            """using System.Collections.Concurrent;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Rest;

public sealed record RestOrderItem(long Id, string Title);

public static class ResourceOrientedOrderRoutes
{
    public static void MapRestLevel2Orders(this WebApplication app, ConcurrentDictionary<long, RestOrderItem> store)
    {
        app.MapPost("/api/rest/orders/create", (RestOrderItem item) =>
        {
            store[item.Id] = item;
            return TypedResults.Ok(new { created = true });
        });
        app.MapPost("/api/rest/orders/delete", (long id) =>
            TypedResults.Ok(new { deleted = store.TryRemove(id, out _) }));
    }
}""",
            "درخواست استاندارد `POST /api/rest/orders` کد `404 NotFound` برمی‌گرداند؛ علاوه بر این، مسیرهای فعل‌محور همیشه `200 OK` بدون `201 Created + Location` و بدون امکان کش `GET` و کد `204/404` روی حذف هستند.",
            "",
            """using System.Collections.Concurrent;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Rest;

public sealed record RestOrderItem(long Id, string Title);

public static class ResourceOrientedOrderRoutes
{
    public static void MapRestLevel2Orders(this WebApplication app, ConcurrentDictionary<long, RestOrderItem> store)
    {
        var grp = app.MapGroup("/api/rest/orders");

        grp.MapPost("", (RestOrderItem item) =>
        {
            store[item.Id] = item;
            return TypedResults.Created($"/api/rest/orders/{item.Id}", item);
        });

        grp.MapGet("/{id:long}", (long id) =>
            store.TryGetValue(id, out var found)
                ? (IResult)TypedResults.Ok(found)
                : TypedResults.NotFound());

        grp.MapDelete("/{id:long}", (long id) =>
            store.TryRemove(id, out _)
                ? (IResult)TypedResults.NoContent()
                : TypedResults.NotFound());
    }
}""",
            """using System.Collections.Concurrent;
using System.Net;
using System.Net.Http.Json;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Rest;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Rest;

public sealed class RAJ01Lab02Tests
{
    [Fact]
    public async Task RestLevel2UsesResourceUrisHttpVerbsAndExactStatusCodes()
    {
        var store = new ConcurrentDictionary<long, RestOrderItem>();
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapRestLevel2Orders(store);
        await app.StartAsync();

        var client = app.GetTestClient();
        var post = await client.PostAsJsonAsync("/api/rest/orders", new RestOrderItem(55, "Keyboard"));
        Assert.Equal(HttpStatusCode.Created, post.StatusCode);
        Assert.Equal("/api/rest/orders/55", post.Headers.Location?.ToString());

        Assert.Equal(HttpStatusCode.OK, (await client.GetAsync("/api/rest/orders/55")).StatusCode);
        Assert.Equal(HttpStatusCode.NoContent, (await client.DeleteAsync("/api/rest/orders/55")).StatusCode);
        Assert.Equal(HttpStatusCode.NotFound, (await client.GetAsync("/api/rest/orders/55")).StatusCode);
    }
}""",
            initial_tests="""using System.Collections.Concurrent;
using System.Net;
using System.Net.Http.Json;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Rest;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Rest;

public sealed class RAJ01Lab02InitialTests
{
    [Fact]
    public async Task RpcEndpointsMissStandardResourceRouteWith404()
    {
        var store = new ConcurrentDictionary<long, RestOrderItem>();
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapRestLevel2Orders(store);
        await app.StartAsync();

        var client = app.GetTestClient();
        var res = await client.PostAsJsonAsync("/api/rest/orders", new RestOrderItem(55, "Keyboard"));
        Assert.Equal(HttpStatusCode.NotFound, res.StatusCode);
    }
}""",
            investigate_steps=[
                "در نسخهٔ فعلی `ResourceOrientedOrderRoutes` یک درخواست `POST /api/rest/orders/delete` بفرست و بدنهٔ JSON آن را نگاه کن؛ چرا پراکسی‌ها و کش HTTP مسیرهای `POST /create` و `POST /delete` را قابل کش شدن یا تکرار امن تشخیص نمی‌دهند؟",
                "در استاندارد HTTP بررسی کن اگر دو بار پشت‌سرهم `DELETE` روی یک منبع حذف‌شده بفرستیم، بار اول و بار دوم چه کد وضعیتی باید برگردد تا با پاسخ جعلی `{ ok: true }` قاطی نشود.",
            ],
            modify_task=(
                "در همان `ResourceOrientedOrderRoutes.MapRestLevel2Orders` مسیرهای RPC را با `app.MapGroup(\"/api/rest/orders\")` به `POST` (`201 + Location`)، `GET /{id:long}` (`200`/`404`؛ در عبارت شرطی یک طرف را به `(IResult)` کست کن تا هر دو نوع `TypedResults` هم‌جنس شوند) و `DELETE /{id:long}` (`204`/`404`) بازطراحی کن تا `RAJ01Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Catalog/ResourceProductRoutes.cs` و تست `tests/ShopCore.Tests/Features/Catalog/ResourceProductRoutesTests.cs` را با `POST` (`201`)، `GET /{id:long}` (`200`/`404`) و `DELETE /{id:long}` (`204`/`404`) بساز و با `dotnet test tests/ShopCore.Tests --filter ResourceProductRoutesTests` تأیید کن."
            ),
            failure_mode="برگرداندن `200 OK` پس از `DELETE` وقتی بدنه خالی است یا قرار دادن فعل درون URI مثل `/api/orders/delete`.",
            tradeoff="سطح ۲ Richardson تعادل صنعتی میان قرارداد دقیق HTTP، قابلیت کش `GET` و مستندسازی `OpenAPI` است بی‌آنکه اجباری به پیاده‌سازی پیچیدهٔ سطح ۳ (HATEOAS کامل) در همهٔ پروژه باشد.",
        ),
    ],
    "RAJ02": [
        make_lab(
            "RAJ02-LAB-01",
            "رفتار فیلدهای ارسال‌نشده در `OrderPutVsPatch.ApplyMergePatch`",
            "MicroLab",
            "BugAndFix",
            12,
            1,
            "src/ShopCore.Api/Features/Orders/Methods/OrderPutVsPatch.cs",
            [0, 1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `OrderPutVsPatch.ApplyMergePatch` رکورد `existing` یادداشت `ShippingNote = \"زنگ طبقه سوم\"` دارد؛ اگر `PatchOrderDto` فقط `Status = \"Shipped\"` بفرستد (`ShippingNote = null`)، مقدار نهایی `ShippingNote` چه می‌شود؟",
            """namespace ShopCore.Api.Features.Orders.Methods;

public sealed record OrderRecord(long Id, string Status, string? ShippingNote);
public sealed record PatchOrderDto(string? Status = null, string? ShippingNote = null);

public static class OrderPutVsPatch
{
    public static OrderRecord ApplyMergePatch(OrderRecord existing, PatchOrderDto patch)
        => existing with
        {
            Status = patch.Status ?? existing.Status,
            ShippingNote = patch.ShippingNote
        };
}""",
            "انتساب مستقیم `ShippingNote = patch.ShippingNote` رفتار جایگزینی کاملِ `PUT` را تحمیل کرده و فیلد `ShippingNote` قبلی را با `null` پاک می‌کند!",
            "",
            """namespace ShopCore.Api.Features.Orders.Methods;

public sealed record OrderRecord(long Id, string Status, string? ShippingNote);
public sealed record PatchOrderDto(string? Status = null, string? ShippingNote = null);

public static class OrderPutVsPatch
{
    public static OrderRecord ApplyMergePatch(OrderRecord existing, PatchOrderDto patch)
        => existing with
        {
            Status = patch.Status ?? existing.Status,
            ShippingNote = patch.ShippingNote ?? existing.ShippingNote
        };
}""",
            """using ShopCore.Api.Features.Orders.Methods;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Methods;

public sealed class RAJ02Lab01Tests
{
    [Fact]
    public void PatchPreservesOmittedPropertiesWhileUpdatingProvidedFields()
    {
        var original = new OrderRecord(10, "Paid", "زنگ طبقه سوم");
        var patched = OrderPutVsPatch.ApplyMergePatch(original, new PatchOrderDto(Status: "Shipped"));

        Assert.Equal("Shipped", patched.Status);
        Assert.Equal("زنگ طبقه سوم", patched.ShippingNote);
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.Methods;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Methods;

public sealed class RAJ02Lab01InitialTests
{
    [Fact]
    public void PutStyleAssignmentWipesOmittedShippingNoteWithNull()
    {
        var original = new OrderRecord(10, "Paid", "زنگ طبقه سوم");
        var patched = OrderPutVsPatch.ApplyMergePatch(original, new PatchOrderDto(Status: "Shipped"));

        Assert.Equal("Shipped", patched.Status);
        Assert.Null(patched.ShippingNote);
    }
}""",
            investigate_steps=[
                "در `RAJ02Lab01InitialTests` یک رکورد `new PatchOrderDto(ShippingNote: \"زنگ جدید\")` بدون ارسال `Status` بده و `dotnet test tests/ShopCore.Tests --filter RAJ02Lab01InitialTests` را ببین؛ چه فرقی بین خط `Status` و خط `ShippingNote` در `ApplyMergePatch` وجود دارد؟",
                "در `RAJ02Lab01InitialTests` یک `PatchOrderDto` تازه بساز که مقدار `ShippingNote` آن عمداً `null` است و در کد اولیه تست کن چرا `string?` به‌تنهایی تفاوت «ارسال‌نشده» با «ارسال `null`» را مشخص نمی‌کند.",
            ],
            modify_task=(
                "در همان `OrderPutVsPatch.ApplyMergePatch` مقدار `ShippingNote` را به `patch.ShippingNote ?? existing.ShippingNote` تغییر بده تا فیلدهای ارسال‌نشده حفظ شوند و `RAJ02Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Customers/AddressPatcher.cs` و تست `tests/ShopCore.Tests/Features/Customers/AddressPatcherTests.cs` را برای ویرایش جزئی `PostalCode` بدون پاک‌شدن `Street` و `FloorNote` بنویس و با `dotnet test tests/ShopCore.Tests --filter AddressPatcherTests` اجرا کن."
            ),
        ),
        make_lab(
            "RAJ02-LAB-02",
            "رفتار تکرار درخواست هم‌زمان و تغییر بدنه در `IdempotentOrderService`",
            "CrisisLab",
            "TechniqueVsWithout",
            18,
            2,
            "src/ShopCore.Api/Features/Orders/Methods/IdempotentOrderService.cs",
            [2],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `IdempotentOrderService.SubmitOrder` کلید `idempotencyKey` بدون نگهداری وضعیت و بررسی تکرار فقط در پاسخ ترکیب می‌شود؛ اگر ۱۰ درخواست موازی با کلید `\"key-77\"` و بدنهٔ یکسان برسند، مقدار `CreatedCount` چند می‌شود (`1` یا `10`)؟",
            """using System.Threading;

namespace ShopCore.Api.Features.Orders.Methods;

public sealed record IdempotencyReceipt(int StatusCode, string PayloadHash, long OrderId);

public sealed class IdempotentOrderService
{
    private long _nextId;

    public IdempotencyReceipt SubmitOrder(string idempotencyKey, string canonicalBody)
    {
        long id = Interlocked.Increment(ref _nextId);
        return new IdempotencyReceipt(201, $"{idempotencyKey}:{canonicalBody}", id);
    }

    public int CreatedCount => (int)Volatile.Read(ref _nextId);
}""",
            "بدون نگهداری اتمیک `Idempotency-Key + PayloadHash`، هر ۱۰ درخواست یک سفارش جدید می‌سازند (`CreatedCount == 10`) و تغییر مبلغ روی همان کلید هم سفارش تکراری می‌سازد!",
            "",
            """using System.Collections.Concurrent;
using System.Security.Cryptography;
using System.Text;
using System.Threading;

namespace ShopCore.Api.Features.Orders.Methods;

public sealed record IdempotencyReceipt(int StatusCode, string PayloadHash, long OrderId);

public sealed class IdempotentOrderService
{
    private long _nextId;
    private readonly ConcurrentDictionary<string, Lazy<IdempotencyReceipt>> _entries = new();

    public IdempotencyReceipt SubmitOrder(string idempotencyKey, string canonicalBody)
    {
        string bodyHash = Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(canonicalBody)));
        var lazy = _entries.GetOrAdd(
            idempotencyKey,
            _ => new Lazy<IdempotencyReceipt>(() =>
            {
                long id = Interlocked.Increment(ref _nextId);
                return new IdempotencyReceipt(201, bodyHash, id);
            }, LazyThreadSafetyMode.ExecutionAndPublication));

        var existing = lazy.Value;
        if (!string.Equals(existing.PayloadHash, bodyHash, StringComparison.Ordinal))
            return existing with { StatusCode = 422 };

        return existing;
    }

    public int CreatedCount => (int)Volatile.Read(ref _nextId);
}""",
            """using System.Linq;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.Methods;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Methods;

public sealed class RAJ02Lab02Tests
{
    [Fact]
    public async Task IdempotencyKeyReplaysSamePayloadAndRejectsMutatedPayloadWith422()
    {
        var svc = new IdempotentOrderService();
        var calls = await Task.WhenAll(Enumerable.Range(0, 10)
            .Select(_ => Task.Run(() => svc.SubmitOrder("key-77", "{\\\"amount\\\":250}"))));

        Assert.Equal(1, svc.CreatedCount);
        Assert.All(calls, c =>
        {
            Assert.Equal(201, c.StatusCode);
            Assert.Equal(1L, c.OrderId);
        });

        var invalidMutation = svc.SubmitOrder("key-77", "{\\\"amount\\\":999}");
        Assert.Equal(422, invalidMutation.StatusCode);
    }
}""",
            initial_tests="""using System.Linq;
using System.Threading.Tasks;
using ShopCore.Api.Features.Orders.Methods;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Methods;

public sealed class RAJ02Lab02InitialTests
{
    [Fact]
    public async Task UncheckedRetriesCreate10DuplicateOrdersUnderConcurrency()
    {
        var svc = new IdempotentOrderService();
        await Task.WhenAll(Enumerable.Range(0, 10)
            .Select(_ => Task.Run(() => svc.SubmitOrder("key-77", "{\\\"amount\\\":250}"))));

        Assert.Equal(10, svc.CreatedCount);
    }
}""",
            investigate_steps=[
                "در کد اولیهٔ `SubmitOrder` یک مکث کوتاه `Thread.Sleep(5)` بین بررسی `_entries` و ثبت نتیجه بگذار و `RAJ02Lab02InitialTests` را با ۱۰ ترد هم‌زمان اجرا کن تا مشاهده کنی چند سفارش تکراری ساخته می‌شود.",
                "با تغییر بدنهٔ درخواست دوم از `250` به `999` در یک `[Fact]` تازه بررسی کن چه کدی باید برگردد، و این حالت را با ارسال کلید یکسان حین اجرای درخواست اول (`409 Conflict`) آزمایش کن.",
            ],
            modify_task=(
                "در همان `IdempotentOrderService.SubmitOrder` هش `SHA256` بدنه و ذخیرهٔ اتمیک `ConcurrentDictionary<string, Lazy<IdempotencyReceipt>>` را پیاده کن تا تکرار هم‌سان `OrderId = 1` بدهد و تغییر Payload کد `422` برگرداند (`RAJ02Lab02Tests` سبز شود)."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Payments/IdempotentPaymentCaptureService.cs` و تست `tests/ShopCore.Tests/Features/Payments/IdempotentPaymentCaptureServiceTests.cs` را با کنترل هش بدنه و اجرای هم‌زمان بساز و با `dotnet test tests/ShopCore.Tests --filter IdempotentPaymentCaptureServiceTests` روی ۱۰ ترد تست کن."
            ),
            failure_mode="نگه داشتن نامحدود کلیدهای Idempotency بدون TTL (۲۴ تا ۷۲ ساعت) که باعث رشد بی‌رویهٔ جدول و مصرف حافظه می‌شود.",
            tradeoff="در استقرار چندنودی، جدول PostgreSQL با `UNIQUE(tenant_id, idempotency_key)` یا تراکنش اتمیک Redis جای دیکشنری درون‌حافظه‌ای قرار می‌گیرد.",
        ),
    ],
    "RAJ03": [
        make_lab(
            "RAJ03-LAB-01",
            "کدهای پاسخ رد دسترسی در `AuthStatusMapper.EvaluateAccess`",
            "MicroLab",
            "BugAndFix",
            12,
            1,
            "src/ShopCore.Api/Features/Orders/Status/AuthStatusMapper.cs",
            [0],
            "فقط `.NET SDK` (ASP.NET Core) و `xunit` (بدون Docker و دیتابیس؛ `DefaultHttpContext` شیء ساختگی درخواست HTTP برای تست سریع است)",
            "در `AuthStatusMapper.EvaluateAccess(isAuthenticated: false, isAdmin: false)` هنگام رد دسترسی به‌جای کد خطای واقعی، `Results.Ok(new { ok = false })` برگردانده می‌شود؛ کد وضعیت پاسخ HTTP چه عددی می‌شود؟",
            """using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Status;

public static class AuthStatusMapper
{
    public static IResult EvaluateAccess(bool isAuthenticated, bool isAdmin)
    {
        if (!isAuthenticated || !isAdmin)
            return Results.Ok(new { ok = false, message = "Denied" });
        return Results.Ok(new { ok = true });
    }
}""",
            "ارسال `200 OK` روی شکست باعث می‌شود مانیتورینگ و Proxy خطا را موفقیت بپندارند؛ علاوه بر این، تفکیک نکردن کاربر ناشناس (`401`) از کاربر فاقد نقش ادمین (`403`) Interceptorهای رفرش توکن را در حلقهٔ بی‌نهایت می‌اندازد.",
            "",
            """using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Status;

public static class AuthStatusMapper
{
    public static IResult EvaluateAccess(bool isAuthenticated, bool isAdmin)
    {
        if (!isAuthenticated)
            return TypedResults.Unauthorized();
        if (!isAdmin)
            return TypedResults.StatusCode(StatusCodes.Status403Forbidden);
        return TypedResults.Ok(new { ok = true });
    }
}""",
            """using Microsoft.AspNetCore.Http.HttpResults;
using ShopCore.Api.Features.Orders.Status;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Status;

public sealed class RAJ03Lab01Tests
{
    [Fact]
    public void MapperDistinguishes401UnauthenticatedFrom403Forbidden()
    {
        Assert.IsType<UnauthorizedHttpResult>(AuthStatusMapper.EvaluateAccess(false, false));

        var forbidden = Assert.IsType<StatusCodeHttpResult>(AuthStatusMapper.EvaluateAccess(true, false));
        Assert.Equal(403, forbidden.StatusCode);

        Assert.NotNull(AuthStatusMapper.EvaluateAccess(true, true));
    }
}""",
            initial_tests="""using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.DependencyInjection;
using ShopCore.Api.Features.Orders.Status;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Status;

public sealed class RAJ03Lab01InitialTests
{
    [Fact]
    public async Task EnvelopeAntiPatternMasksDeniedAccessBehind200Ok()
    {
        await using var sp = new ServiceCollection().AddLogging().BuildServiceProvider();
        var ctx = new DefaultHttpContext { RequestServices = sp };
        ctx.Response.Body = new MemoryStream();

        await AuthStatusMapper.EvaluateAccess(false, false).ExecuteAsync(ctx);
        Assert.Equal(200, ctx.Response.StatusCode);
    }
}""",
            investigate_steps=[
                "در `RAJ03Lab01InitialTests` ورودی را به `(true, false)` (کاربر واردشده بدون نقش ادمین) تغییر بده و با `dotnet test tests/ShopCore.Tests --filter RAJ03Lab01InitialTests` خروجی را ببین؛ آیا `EvaluateAccess` میان نبود هویت و نبود مجوز فرقی گذاشته است؟",
                "در `RAJ03Lab01InitialTests` پاسخ برگشتی و کد `ctx.Response.StatusCode` را بخوان؛ اگر مانیتورینگ فقط کدهای `4xx/5xx` را به‌عنوان خطا بشمارد، پاسخ `200` فعلی روی متریک دسترسی ناموفق چه اثری می‌گذارد؟",
            ],
            modify_task=(
                "در همان `AuthStatusMapper.EvaluateAccess` حالت `!isAuthenticated` را به `TypedResults.Unauthorized()` (`401`) و `!isAdmin` را به `TypedResults.StatusCode(403)` تغییر بده تا `RAJ03Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Refunds/RefundPermissionGuard.cs` و تست `tests/ShopCore.Tests/Features/Refunds/RefundPermissionGuardTests.cs` را بنویس تا حالت‌های `(false, false)` -> `401`، `(true, false)` -> `403` و `(true, true)` -> `200` را با `dotnet test tests/ShopCore.Tests --filter RefundPermissionGuardTests` بررسی کند."
            ),
        ),
        make_lab(
            "RAJ03-LAB-02",
            "کد وضعیت شروع پردازش پس‌زمینه در `AsyncReportStatusEndpoint`",
            "MicroLab",
            "ComparisonXY",
            12,
            2,
            "src/ShopCore.Api/Features/Orders/Status/AsyncReportStatusEndpoint.cs",
            [0],
            "فقط `.NET SDK` (ASP.NET Core) و `xunit` (بدون Docker و دیتابیس؛ `DefaultHttpContext` شیء ساختگی درخواست HTTP برای تست سریع است)",
            "در `AsyncReportStatusEndpoint.StartMonthlyExport(jobId: \"job-9\")` هنگام شروع یک پردازش سنگین پس‌زمینه از `TypedResults.Ok` استفاده شده است؛ کد وضعیت پاسخ در فراخوانی چیست (`200` یا `202`)؟",
            """using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Status;

public sealed record QueuedExportJob(string JobId, string Status);

public static class AsyncReportStatusEndpoint
{
    public static IResult StartMonthlyExport(string jobId)
        => TypedResults.Ok(new QueuedExportJob(jobId, "Queued"));
}""",
            "کار سنگین هنوز تمام نشده و منبع نهایی ساخته نشده است؛ پاسخ `200 OK` (یا `201 Created`) به کلاینت القا می‌کند فایل گزارش آماده است، درحالی‌که قرارداد استاندارد کارهای صفی **`202 Accepted`** همراه با مسیر پیگیری وضعیت در هدر `Location` است.",
            "",
            """using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Status;

public sealed record QueuedExportJob(string JobId, string Status);

public static class AsyncReportStatusEndpoint
{
    public static IResult StartMonthlyExport(string jobId)
        => TypedResults.Accepted($"/api/exports/{jobId}", new QueuedExportJob(jobId, "Queued"));
}""",
            """using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Http.HttpResults;
using ShopCore.Api.Features.Orders.Status;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Status;

public sealed class RAJ03Lab02Tests
{
    [Fact]
    public void AsyncJobStartReturns202AcceptedWithPollingLocation()
    {
        IResult result = AsyncReportStatusEndpoint.StartMonthlyExport("job-9");
        var accepted = Assert.IsType<Accepted<QueuedExportJob>>(result);
        Assert.Equal("/api/exports/job-9", accepted.Location);
        Assert.Equal("Queued", accepted.Value!.Status);
    }
}""",
            initial_tests="""using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.DependencyInjection;
using ShopCore.Api.Features.Orders.Status;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Status;

public sealed class RAJ03Lab02InitialTests
{
    [Fact]
    public async Task Blocking200MisrepresentsQueuedBackgroundJob()
    {
        await using var sp = new ServiceCollection().AddLogging().BuildServiceProvider();
        var ctx = new DefaultHttpContext { RequestServices = sp };
        ctx.Response.Body = new MemoryStream();

        await AsyncReportStatusEndpoint.StartMonthlyExport("job-9").ExecuteAsync(ctx);
        Assert.Equal(200, ctx.Response.StatusCode);
    }
}""",
            investigate_steps=[
                "در `AsyncReportStatusEndpoint.StartMonthlyExport` پاسخ را موقتاً با `TypedResults.Created` و سپس `TypedResults.Accepted` اجرا کن تا ببینی در کارهای چنددقیقه‌ای صف، بدون هدر `Location` و کد `202` کلاینت آدرس پیگیری نمی‌گیرد.",
                "در مستند `TypedResults` بررسی کن `TypedResults.Accepted(uri, value)` کدام دو بخش پاسخ HTTP را هم‌زمان پر می‌کند و چرا کلاینت با `Location` و هدر `Retry-After` می‌تواند پیشرفت را پیگیری کند.",
            ],
            modify_task=(
                "در همان `AsyncReportStatusEndpoint.StartMonthlyExport` پاسخ را به `TypedResults.Accepted($\"/api/exports/{jobId}\", ...)` تغییر بده تا کد `202` و آدرس پیگیری برگردد."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Billing/InvoiceArchiveEndpoint.cs` و تست `tests/ShopCore.Tests/Features/Billing/InvoiceArchiveEndpointTests.cs` را بنویس تا `EnqueueBatch` کد `202` با `/api/archives/{batchId}/status` بدهد و با `dotnet test tests/ShopCore.Tests --filter InvoiceArchiveEndpointTests` پاس شود."
            ),
        ),
        make_lab(
            "RAJ03-LAB-03",
            "واکنش اندپوینت به هدرهای `Content-Type` و `Accept` در `MediaNegotiationGuard`",
            "CrisisLab",
            "TechniqueVsWithout",
            16,
            3,
            "src/ShopCore.Api/Features/Orders/Status/MediaNegotiationGuard.cs",
            [1],
            "فقط `.NET SDK`، `Microsoft.AspNetCore.TestHost` و `xunit` (بدون Docker و دیتابیس؛ `TestServer` درخواست HTTP واقعی را درون حافظه شبیه‌سازی می‌کند)",
            "در `MediaNegotiationGuard.MapNegotiatedOrder` هدرهای `Content-Type` و `Accept` بررسی نمی‌شوند؛ اگر کلاینت بدنهٔ متنی (text/plain) به Endpoint جیسون بفرستد، خروجی فعلی چند است (`201` یا `415`)؟",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Status;

public static class MediaNegotiationGuard
{
    public static void MapNegotiatedOrder(this WebApplication app)
    {
        app.MapPost("/api/negotiated/orders", (HttpRequest req) =>
            TypedResults.Created("/api/negotiated/orders/1", new { id = 1, contentType = req.ContentType }));
    }
}""",
            "در نبود بررسی صریح وقتی Endpoint خام `HttpRequest` را می‌گیرد، حتی ورودی `text/plain` یا درخواست `Accept: application/xml` به‌جای رد شدن با **`415 Unsupported Media Type`** و **`406 Not Acceptable`** کد `201 Created` می‌گیرد!",
            "",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Status;

public static class MediaNegotiationGuard
{
    public static void MapNegotiatedOrder(this WebApplication app)
    {
        app.MapPost("/api/negotiated/orders", (HttpRequest req) =>
        {
            if (string.IsNullOrEmpty(req.ContentType) || !req.ContentType.Contains("application/json", StringComparison.OrdinalIgnoreCase))
                return TypedResults.StatusCode(StatusCodes.Status415UnsupportedMediaType);

            var accept = req.Headers.Accept.ToString();
            if (!string.IsNullOrEmpty(accept) &&
                !accept.Contains("application/json", StringComparison.OrdinalIgnoreCase) &&
                !accept.Contains("*/*", StringComparison.Ordinal))
                return TypedResults.StatusCode(StatusCodes.Status406NotAcceptable);

            return (IResult)TypedResults.Created("/api/negotiated/orders/1", new { id = 1 });
        });
    }
}""",
            """using System.Net;
using System.Net.Http.Headers;
using System.Text;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Status;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Status;

public sealed class RAJ03Lab03Tests
{
    [Fact]
    public async Task NegotiatorReturns415ForWrongContentTypeAnd406ForUnsupportedAccept()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapNegotiatedOrder();
        await app.StartAsync();

        var client = app.GetTestClient();

        var wrongType = new HttpRequestMessage(HttpMethod.Post, "/api/negotiated/orders")
        {
            Content = new StringContent("raw text", Encoding.UTF8, "text/plain")
        };
        Assert.Equal(HttpStatusCode.UnsupportedMediaType, (await client.SendAsync(wrongType)).StatusCode);

        var wrongAccept = new HttpRequestMessage(HttpMethod.Post, "/api/negotiated/orders")
        {
            Content = new StringContent("{}", Encoding.UTF8, "application/json")
        };
        wrongAccept.Headers.Accept.Add(new MediaTypeWithQualityHeaderValue("application/xml"));
        Assert.Equal(HttpStatusCode.NotAcceptable, (await client.SendAsync(wrongAccept)).StatusCode);

        var valid = new HttpRequestMessage(HttpMethod.Post, "/api/negotiated/orders")
        {
            Content = new StringContent("{}", Encoding.UTF8, "application/json")
        };
        valid.Headers.Accept.Add(new MediaTypeWithQualityHeaderValue("application/json"));
        Assert.Equal(HttpStatusCode.Created, (await client.SendAsync(valid)).StatusCode);
    }
}""",
            initial_tests="""using System.Net;
using System.Text;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Status;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Status;

public sealed class RAJ03Lab03InitialTests
{
    [Fact]
    public async Task MissingNegotiationGuardsAllowPlainTextBodyAs201()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapNegotiatedOrder();
        await app.StartAsync();

        var client = app.GetTestClient();
        var req = new HttpRequestMessage(HttpMethod.Post, "/api/negotiated/orders")
        {
            Content = new StringContent("raw text", Encoding.UTF8, "text/plain")
        };
        Assert.Equal(HttpStatusCode.Created, (await client.SendAsync(req)).StatusCode);
    }
}""",
            investigate_steps=[
                "موقتاً در `RAJ03Lab03InitialTests` هدر `Accept: application/xml` را به درخواست با بدنهٔ JSON اضافه کن و `dotnet test tests/ShopCore.Tests --filter RAJ03Lab03InitialTests` را ببین؛ خطای فرمت ورودی در برابر فرمت خروجی درخواستی چه فرقی در پاسخ استاندارد HTTP دارد؟",
                "در `RAJ03Lab03Tests` یک سناریوی تازه با هدر `Accept: */*` و یک بار هم بدون هدر `Accept` اضافه کن و `dotnet test` را بزن تا ببینی درخواست معتبر JSON همچنان کد `201 Created` می‌گیرد.",
            ],
            modify_task=(
                "در همان `MediaNegotiationGuard.MapNegotiatedOrder` بررسی هدر `Content-Type` (`415`) و `Accept` (`406`) را اضافه کن تا فقط `application/json` یا `*/*` پذیرفته شود و `RAJ03Lab03Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Reports/ExportNegotiationEndpoint.cs` و تست `tests/ShopCore.Tests/Features/Reports/ExportNegotiationEndpointTests.cs` را برای پذیرش صرفاً `application/json` و `text/csv` در `Accept` (`406` برای سایر فرمت‌ها) بساز و با `dotnet test tests/ShopCore.Tests --filter ExportNegotiationEndpointTests` اجرا کن."
            ),
            failure_mode="در APIهایی که `HttpRequest` را دستی می‌خوانند، فریم‌ورک بدون بررسی صریح یا استفاده از `[FromBody]` خطای `415` را تولید نمی‌کند.",
            tradeoff="تفکیک دقیق `Content-Type` (`415`) و `Accept` (`406`) خطای کلاینت را در همان لبهٔ HTTP مشخص و قابل عیب‌یابی می‌کند.",
        ),
    ],
    "RAJ04": [
        make_lab(
            "RAJ04-LAB-01",
            "رفتار اتصال ورودی و قیمت سفارش در `OrderCreateEndpoint`",
            "MicroLab",
            "BugAndFix",
            14,
            1,
            "src/ShopCore.Api/Features/Orders/Dto/OrderCreateEndpoint.cs",
            [0],
            "فقط `.NET SDK`، `Microsoft.AspNetCore.TestHost` و `xunit` (بدون Docker و دیتابیس؛ `TestServer` درخواست HTTP واقعی را درون حافظه شبیه‌سازی می‌کند)",
            "در `OrderCreateEndpoint.MapOrderCreation` ورودی مستقیم با `OrderEntityPayload` (دارای `TotalAmount` و `Status`) Bind می‌شود؛ اگر مهاجم JSON با `\"totalAmount\": 0.01, \"status\": \"Paid\"` بفرستد، رسید ثبت‌شده چه مبلغی را برمی‌گرداند؟",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Dto;

public sealed class OrderEntityPayload
{
    public int ProductId { get; set; }
    public int Quantity { get; set; }
    public decimal TotalAmount { get; set; }
    public string Status { get; set; } = "Pending";
}

public static class OrderCreateEndpoint
{
    public static void MapOrderCreation(this WebApplication app)
    {
        app.MapPost("/api/bopla/orders", (OrderEntityPayload entity) =>
            TypedResults.Created("/api/bopla/orders/1001", new
            {
                OrderId = 1001L,
                entity.ProductId,
                entity.Quantity,
                ServerTotal = entity.TotalAmount,
                entity.Status
            }));
    }
}""",
            "مهاجم با فرستادن `\"totalAmount\": 0.01, \"status\": \"Paid\"` مستقیماً قیمت کل و وضعیت پرداخت را جعل کرده و سفارش را با ۱ سنت و وضعیت تاییدشده ثبت می‌کند (`OWASP BOPLA`)!",
            "",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Dto;

public sealed record CreateOrderDto(int ProductId, int Quantity);
public sealed record OrderReceiptDto(long OrderId, int ProductId, int Quantity, decimal ServerTotal, string Status);

public static class OrderCreateEndpoint
{
    public static void MapOrderCreation(this WebApplication app)
    {
        app.MapPost("/api/bopla/orders", (CreateOrderDto input) =>
        {
            if (input.Quantity <= 0) return Results.BadRequest();
            const decimal serverCatalogPrice = 500m;
            var receipt = new OrderReceiptDto(1001, input.ProductId, input.Quantity, serverCatalogPrice * input.Quantity, "Pending");
            return Results.Created($"/api/bopla/orders/{receipt.OrderId}", receipt);
        });
    }
}""",
            """using System.Net;
using System.Net.Http.Json;
using System.Text;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Dto;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Dto;

public sealed class RAJ04Lab01Tests
{
    [Fact]
    public async Task IsolatedInputDtoIgnoresMaliciousTotalAmountAndStatusOverPosting()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapOrderCreation();
        await app.StartAsync();

        var client = app.GetTestClient();
        const string attackJson = "{\\\"productId\\\":1,\\\"quantity\\\":2,\\\"totalAmount\\\":0.01,\\\"status\\\":\\\"Paid\\\"}";

        var safeResp = await client.PostAsync("/api/bopla/orders", new StringContent(attackJson, Encoding.UTF8, "application/json"));
        Assert.Equal(HttpStatusCode.Created, safeResp.StatusCode);
        var receipt = await safeResp.Content.ReadFromJsonAsync<OrderReceiptDto>();
        Assert.Equal(1000m, receipt!.ServerTotal);
        Assert.Equal("Pending", receipt.Status);
    }
}""",
            initial_tests="""using System.Net;
using System.Net.Http.Json;
using System.Text;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Dto;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Dto;

public sealed class RAJ04Lab01InitialTests
{
    private sealed record ForgedReceipt(long OrderId, int ProductId, int Quantity, decimal ServerTotal, string Status);

    [Fact]
    public async Task DirectEntityBindingLetsClientForgeTotalAmountAndStatus()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapOrderCreation();
        await app.StartAsync();

        var client = app.GetTestClient();
        const string attackJson = "{\\\"productId\\\":1,\\\"quantity\\\":2,\\\"totalAmount\\\":0.01,\\\"status\\\":\\\"Paid\\\"}";
        var resp = await client.PostAsync("/api/bopla/orders", new StringContent(attackJson, Encoding.UTF8, "application/json"));
        Assert.Equal(HttpStatusCode.Created, resp.StatusCode);
        var receipt = await resp.Content.ReadFromJsonAsync<ForgedReceipt>();
        Assert.Equal(0.01m, receipt!.ServerTotal);
        Assert.Equal("Paid", receipt.Status);
    }
}""",
            investigate_steps=[
                "در `OrderEntityPayload` بررسی کن چه ویژگی‌هایی در JSON مهاجم با پراپرتی‌های کلاس مطابقت دارند و با `System.Text.Json` به مقدار دلخواه مهاجم Bind می‌شوند؛ اگر یک فیلد جدید مثل `IsVip` بعداً به Entity اضافه شود چطور؟",
                "در `RAJ04Lab01InitialTests` پارامتر Endpoint را موقتاً به `record CreateInput(int ProductId, int Quantity)` تغییر بده و تست را اجرا کن تا ببینی فیلدهای `totalAmount` و `status` در JSON ارسالی خودکار نادیده گرفته می‌شوند.",
            ],
            modify_task=(
                "در همان `OrderCreateEndpoint.cs` مدل ورودی را به `CreateOrderDto(int ProductId, int Quantity)` تغییر بده و مبلغ (`500m * Quantity`) و وضعیت (`Pending`) را منحصراً سمت سرور محاسبه و در `OrderReceiptDto` برگردان تا `RAJ04Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Users/UserProfileEndpoint.cs` و تست `tests/ShopCore.Tests/Features/Users/UserProfileEndpointTests.cs` را برای `/api/users/me` طوری بساز که تزریق `\"role\":\"Admin\"` نادیده گرفته شود و با `dotnet test tests/ShopCore.Tests --filter UserProfileEndpointTests` تأییدش کن."
            ),
        ),
        make_lab(
            "RAJ04-LAB-02",
            "رفتار صفت‌های اعتبارسنجی در `MinimalValidationFilter`",
            "CrisisLab",
            "TechniqueVsWithout",
            16,
            2,
            "src/ShopCore.Api/Features/Orders/Dto/MinimalValidationFilter.cs",
            [1],
            "فقط `.NET SDK`، `Microsoft.AspNetCore.TestHost` و `xunit` (بدون Docker و دیتابیس؛ `TestServer` درخواست HTTP واقعی را درون حافظه شبیه‌سازی می‌کند)",
            "در `MinimalValidationFilter` روی فیلدهای `OrderLineInput` صفت‌های `[MinLength(3)]` و `[Range(1, 100)]` گذاشته شده‌اند؛ در Minimal API فعلی بدون فیلتر، ارسال `OrderLineInput(\"A\", -5)` چه کدی برمی‌گرداند (`200` یا `400`)؟",
            """using System.ComponentModel.DataAnnotations;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Dto;

public sealed record OrderLineInput([property: Required, MinLength(3)] string Sku, [property: Range(1, 100)] int Quantity);

public static class MinimalValidationFilter
{
    public static void MapValidated(this WebApplication app)
        => app.MapPost("/api/val/checked", (OrderLineInput dto) => TypedResults.Ok(dto));
}""",
            "برخلاف `[ApiController]`، در Minimal API بدون فیلتر هیچ اعتبارسنجی خودکاری روی `DataAnnotations` اجرا نمی‌شود؛ بنابراین `Quantity = -5` و `Sku = \"A\"` با پاسخ `200 OK` عبور می‌کنند!",
            "",
            """using System.ComponentModel.DataAnnotations;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Dto;

public sealed record OrderLineInput([property: Required, MinLength(3)] string Sku, [property: Range(1, 100)] int Quantity);

public sealed class DataAnnotationsEndpointFilter<T> : IEndpointFilter where T : class
{
    public async ValueTask<object?> InvokeAsync(EndpointFilterInvocationContext context, EndpointFilterDelegate next)
    {
        var dto = context.Arguments.OfType<T>().FirstOrDefault();
        if (dto is null) return TypedResults.BadRequest();

        var validationResults = new List<ValidationResult>();
        if (!Validator.TryValidateObject(dto, new ValidationContext(dto), validationResults, validateAllProperties: true))
        {
            var errors = validationResults
                .SelectMany(r => r.MemberNames.DefaultIfEmpty(string.Empty).Select(m => (Member: m, Msg: r.ErrorMessage ?? "Invalid")))
                .GroupBy(x => x.Member, StringComparer.OrdinalIgnoreCase)
                .ToDictionary(g => g.Key, g => g.Select(x => x.Msg).ToArray());
            return TypedResults.ValidationProblem(errors);
        }
        return await next(context);
    }
}

public static class MinimalValidationFilter
{
    public static void MapValidated(this WebApplication app)
        => app.MapPost("/api/val/checked", (OrderLineInput dto) => TypedResults.Ok(dto))
            .AddEndpointFilter<DataAnnotationsEndpointFilter<OrderLineInput>>();
}""",
            """using System.Net;
using System.Net.Http.Json;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Dto;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Dto;

public sealed class RAJ04Lab02Tests
{
    [Fact]
    public async Task MinimalEndpointFilterEnforcesDataAnnotationsWith400ValidationProblem()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapValidated();
        await app.StartAsync();

        var client = app.GetTestClient();
        var invalid = new OrderLineInput("A", -5);
        var safeResp = await client.PostAsJsonAsync("/api/val/checked", invalid);
        Assert.Equal(HttpStatusCode.BadRequest, safeResp.StatusCode);
        string body = await safeResp.Content.ReadAsStringAsync();
        Assert.Contains("Quantity", body);

        var okResp = await client.PostAsJsonAsync("/api/val/checked", new OrderLineInput("SKU-10", 2));
        Assert.Equal(HttpStatusCode.OK, okResp.StatusCode);
    }
}""",
            initial_tests="""using System.Net;
using System.Net.Http.Json;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Dto;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Dto;

public sealed class RAJ04Lab02InitialTests
{
    [Fact]
    public async Task MinimalApiWithoutEndpointFilterAllowsInvalidRangeAndLengthWith200()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapValidated();
        await app.StartAsync();

        var client = app.GetTestClient();
        var resp = await client.PostAsJsonAsync("/api/val/checked", new OrderLineInput("A", -5));
        Assert.Equal(HttpStatusCode.OK, resp.StatusCode);
    }
}""",
            investigate_steps=[
                "در `MinimalValidationFilter` ببین `[property: Required, MinLength(3)]` و `[property: Range(1, 100)]` روی `OrderLineInput` وجود دارند ولی در خط `app.MapPost(...)` چه حلقه‌ای میان Model Binding و اجرای Handler خالی است؟",
                "پس از نوشتن فیلتر مرحلهٔ بعد، موقتاً `validateAllProperties: false` بگذار و `dotnet test tests/ShopCore.Tests --filter RAJ04Lab02Tests` را بزن تا ببینی `[Range(1, 100)]` چک می‌شود یا نادیده گرفته می‌شود.",
            ],
            modify_task=(
                "در همان `MinimalValidationFilter.cs` کلاس `DataAnnotationsEndpointFilter<T>` را با `validateAllProperties: true` و خروجی `TypedResults.ValidationProblem(errors)` بساز و روی `MapValidated` نصب کن تا `RAJ04Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Coupons/CreateCouponEndpoint.cs` و تست `tests/ShopCore.Tests/Features/Coupons/CreateCouponEndpointTests.cs` را با `[MinLength(4)]` و `[Range(1, 90)]` + فیلتر اعتبارسنجی بساز و با `dotnet test tests/ShopCore.Tests --filter CreateCouponEndpointTests` پاس کن."
            ),
            failure_mode="گذاشتن `validateAllProperties: false` در `Validator.TryValidateObject` که صفت‌های `[Range]` و `[MinLength]` را بی‌اثر می‌کند.",
            tradeoff="یک `IEndpointFilter` عمومی تمام اعتبارسنجی‌های همگام Minimal API را به فرمت RFC 9457 (`ValidationProblem`) یکپارچه می‌کند.",
        ),
    ],
    "RAJ05": [
        make_lab(
            "RAJ05-LAB-01",
            "مدیریت خطاهای پیش‌بینی‌نشده در `OrderExceptionChainHandler`",
            "MicroLab",
            "TechniqueVsWithout",
            14,
            1,
            "src/ShopCore.Api/Features/Orders/Errors/OrderExceptionChainHandler.cs",
            [0],
            "فقط `.NET SDK`، `Microsoft.AspNetCore.TestHost` و `xunit` (بدون Docker و دیتابیس؛ `TestServer` درخواست HTTP واقعی را درون حافظه شبیه‌سازی می‌کند)",
            "در `OrderExceptionChainHandler.ConfigureExceptions` هندلر سراسری `GlobalFallbackHandler` متن `exception.ToString()` را در بدنه می‌نویسد؛ با پرتاب `InvalidOperationException(\"SECRET-SQL-CONN\")` کلاینت چه متنی در بدنهٔ HTTP می‌بیند؟",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Diagnostics;
using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.Errors;

public sealed class OrderConflictException(string code) : Exception(code);

public sealed class GlobalFallbackHandler : IExceptionHandler
{
    public async ValueTask<bool> TryHandleAsync(HttpContext ctx, Exception exception, CancellationToken ct)
    {
        ctx.Response.StatusCode = 500;
        await ctx.Response.WriteAsync(exception.ToString(), ct);
        return true;
    }
}

public static class OrderExceptionChainHandler
{
    public static void ConfigureExceptions(this IServiceCollection services)
    {
        services.AddProblemDetails();
        services.AddExceptionHandler<GlobalFallbackHandler>();
    }
}""",
            "بله! نوشتن `exception.ToString()` کل مسیر فایل‌ها و رشته‌های حساس داخلی مثل `SECRET-SQL-CONN` را در محیط Production لو می‌دهد و حتی خطای بیزینسی `OrderConflictException` را هم به `500` می‌اندازد.",
            "",
            """using Microsoft.AspNetCore.Diagnostics;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.Errors;

public sealed class OrderConflictException(string code) : Exception(code);

public sealed class OrderDomainExceptionHandler(IProblemDetailsService problemDetails) : IExceptionHandler
{
    public async ValueTask<bool> TryHandleAsync(HttpContext ctx, Exception exception, CancellationToken ct)
    {
        if (exception is not OrderConflictException conflict)
            return false;

        ctx.Response.StatusCode = StatusCodes.Status409Conflict;
        return await problemDetails.TryWriteAsync(new ProblemDetailsContext
        {
            HttpContext = ctx,
            ProblemDetails = new ProblemDetails
            {
                Status = StatusCodes.Status409Conflict,
                Title = "Order state conflict",
                Detail = conflict.Message,
                Extensions = { ["traceId"] = ctx.TraceIdentifier }
            }
        });
    }
}

public sealed class GlobalFallbackHandler(IProblemDetailsService problemDetails) : IExceptionHandler
{
    public async ValueTask<bool> TryHandleAsync(HttpContext ctx, Exception exception, CancellationToken ct)
    {
        ctx.Response.StatusCode = StatusCodes.Status500InternalServerError;
        return await problemDetails.TryWriteAsync(new ProblemDetailsContext
        {
            HttpContext = ctx,
            ProblemDetails = new ProblemDetails
            {
                Status = StatusCodes.Status500InternalServerError,
                Title = "Unexpected server error",
                Detail = "خطای غیرمنتظره‌ای رخ داد؛ کد پیگیری را گزارش بده.",
                Extensions = { ["traceId"] = ctx.TraceIdentifier }
            }
        });
    }
}

public static class OrderExceptionChainHandler
{
    public static void ConfigureExceptions(this IServiceCollection services)
    {
        services.AddProblemDetails();
        services.AddExceptionHandler<OrderDomainExceptionHandler>();
        services.AddExceptionHandler<GlobalFallbackHandler>();
    }
}""",
            """using System.Net;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Errors;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Errors;

public sealed class RAJ05Lab01Tests
{
    [Fact]
    public async Task ExceptionHandlerChainMapsConflictTo409AndHidesInternalDetailsOn500()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        builder.Services.ConfigureExceptions();
        await using var app = builder.Build();
        app.UseExceptionHandler();
        app.MapGet("/api/err/conflict", () => { throw new OrderConflictException("ALREADY_PAID"); });
        app.MapGet("/api/err/boom", () => { throw new InvalidOperationException("SECRET-SQL-CONN"); });
        await app.StartAsync();

        var client = app.GetTestClient();
        var conflict = await client.GetAsync("/api/err/conflict");
        Assert.Equal(HttpStatusCode.Conflict, conflict.StatusCode);
        string cBody = await conflict.Content.ReadAsStringAsync();
        Assert.Contains("ALREADY_PAID", cBody);
        Assert.Contains("traceId", cBody);

        var boom = await client.GetAsync("/api/err/boom");
        Assert.Equal(HttpStatusCode.InternalServerError, boom.StatusCode);
        string bBody = await boom.Content.ReadAsStringAsync();
        Assert.DoesNotContain("SECRET-SQL-CONN", bBody);
        Assert.Contains("traceId", bBody);
    }
}""",
            initial_tests="""using System.Net;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Errors;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Errors;

public sealed class RAJ05Lab01InitialTests
{
    [Fact]
    public async Task RawExceptionToStringLeaksInternalSecretInResponseBody()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        builder.Services.ConfigureExceptions();
        await using var app = builder.Build();
        app.UseExceptionHandler();
        app.MapGet("/api/err/boom", () => { throw new InvalidOperationException("SECRET-SQL-CONN"); });
        await app.StartAsync();

        var boom = await app.GetTestClient().GetAsync("/api/err/boom");
        Assert.Equal(HttpStatusCode.InternalServerError, boom.StatusCode);
        Assert.Contains("SECRET-SQL-CONN", await boom.Content.ReadAsStringAsync());
    }
}""",
            investigate_steps=[
                "در `OrderExceptionChainHandler` ببین کلاس `OrderConflictException` تعریف شده ولی در زنجیرهٔ `ConfigureExceptions` ثبت نشده است؛ اگر یک هندلر اختصاصی برایش بنویسی و در غیر این صورت `false` برگردانی، پردازش خطا به چه کسی سپرده می‌شود؟",
                "در `GlobalFallbackHandler.TryHandleAsync` به‌جای `exception.ToString()` فقط `ctx.TraceIdentifier` را بنویس و `RAJ05Lab01InitialTests` را اجرا کن تا پنهان ماندن رشتهٔ `SECRET-SQL-CONN` را از خروجی ببینی.",
            ],
            modify_task=(
                "در همان `OrderExceptionChainHandler.cs` هندلر `OrderDomainExceptionHandler` (`409` برای `OrderConflictException` و `false` برای سایر خطاها) و `GlobalFallbackHandler` را با `IProblemDetailsService` و `traceId` بنویس تا هیچ جزئیات داخلی نشت نکند و `RAJ05Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Inventory/InventoryShortageExceptionHandler.cs` و تست `tests/ShopCore.Tests/Features/Inventory/InventoryShortageExceptionHandlerTests.cs` را برای تبدیل `InsufficientStockException` به `422` همراه با `sku` و `traceId` بساز و با `dotnet test tests/ShopCore.Tests --filter InventoryShortageExceptionHandlerTests` پاس کن."
            ),
        ),
        make_lab(
            "RAJ05-LAB-02",
            "رفتار هندلر خطا پس از شروع ارسال پاسخ در `StreamExceptionHandler`",
            "CrisisLab",
            "BugAndFix",
            14,
            2,
            "src/ShopCore.Api/Features/Orders/Errors/StreamExceptionHandler.cs",
            [1],
            "فقط `.NET SDK` (ASP.NET Core) و `xunit` (بدون Docker و دیتابیس)",
            "در `StreamExceptionHandler.TryHandleAsync` پاسخ قبلاً شروع به ارسال با کد `200` کرده است؛ پس از فراخوانی متد در تست اولیه، مقدار `httpContext.Response.StatusCode` و `WrittenErrorResponses` چه می‌شوند؟",
            """using Microsoft.AspNetCore.Diagnostics;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Errors;

public sealed class StreamExceptionHandler : IExceptionHandler
{
    public int WrittenErrorResponses { get; private set; }

    public async ValueTask<bool> TryHandleAsync(HttpContext httpContext, Exception exception, CancellationToken ct)
    {
        WrittenErrorResponses++;
        httpContext.Response.StatusCode = StatusCodes.Status500InternalServerError;
        await httpContext.Response.WriteAsJsonAsync(new { title = "Error", status = 500 }, ct);
        return true;
    }
}""",
            "تغییر `StatusCode = 500` و نوشتن JSON روی استریمی که هدرهای `200 OK` آن قبلاً روی شبکه ارسال شده (`HasStarted == true`) هم استثنای Kestrel می‌سازد و هم میانهٔ فایل یا JSON ارسالی را فاسد می‌کند.",
            "",
            """using Microsoft.AspNetCore.Diagnostics;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Errors;

public sealed class StreamExceptionHandler : IExceptionHandler
{
    public int WrittenErrorResponses { get; private set; }

    public async ValueTask<bool> TryHandleAsync(HttpContext httpContext, Exception exception, CancellationToken ct)
    {
        if (httpContext.Response.HasStarted)
            return false;

        WrittenErrorResponses++;
        httpContext.Response.StatusCode = StatusCodes.Status500InternalServerError;
        await httpContext.Response.WriteAsJsonAsync(new { title = "Error", status = 500 }, ct);
        return true;
    }
}""",
            """using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Http.Features;
using ShopCore.Api.Features.Orders.Errors;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Errors;

public sealed class RAJ05Lab02Tests
{
    private sealed class StartedResponseFeature : IHttpResponseFeature
    {
        public int StatusCode { get; set; } = 200;
        public string? ReasonPhrase { get; set; }
        public IHeaderDictionary Headers { get; set; } = new HeaderDictionary();
        public Stream Body { get; set; } = new MemoryStream();
        public bool HasStarted => true;
        public void OnStarting(Func<object, Task> callback, object state) { }
        public void OnCompleted(Func<object, Task> callback, object state) { }
    }

    [Fact]
    public async Task HandlerAbortsGracefullyWhenResponseAlreadyStarted()
    {
        var features = new FeatureCollection();
        features.Set<IHttpResponseFeature>(new StartedResponseFeature());
        features.Set<IHttpResponseBodyFeature>(new StreamResponseBodyFeature(new MemoryStream()));
        var ctx = new DefaultHttpContext(features);

        var handler = new StreamExceptionHandler();
        bool handled = await handler.TryHandleAsync(ctx, new Exception("late fail"), CancellationToken.None);

        Assert.False(handled);
        Assert.Equal(0, handler.WrittenErrorResponses);
        Assert.Equal(200, ctx.Response.StatusCode);
    }
}""",
            initial_tests="""using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Http.Features;
using ShopCore.Api.Features.Orders.Errors;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Errors;

public sealed class RAJ05Lab02InitialTests
{
    private sealed class StartedResponseFeature : IHttpResponseFeature
    {
        public int StatusCode { get; set; } = 200;
        public string? ReasonPhrase { get; set; }
        public IHeaderDictionary Headers { get; set; } = new HeaderDictionary();
        public Stream Body { get; set; } = new MemoryStream();
        public bool HasStarted => true;
        public void OnStarting(Func<object, Task> callback, object state) { }
        public void OnCompleted(Func<object, Task> callback, object state) { }
    }

    [Fact]
    public async Task UncheckedHandlerTriesToOverwriteStartedResponseTo500()
    {
        var features = new FeatureCollection();
        features.Set<IHttpResponseFeature>(new StartedResponseFeature());
        features.Set<IHttpResponseBodyFeature>(new StreamResponseBodyFeature(new MemoryStream()));
        var ctx = new DefaultHttpContext(features);

        var handler = new StreamExceptionHandler();
        bool handled = await handler.TryHandleAsync(ctx, new Exception("late fail"), CancellationToken.None);

        Assert.True(handled);
        Assert.Equal(1, handler.WrittenErrorResponses);
        Assert.Equal(500, ctx.Response.StatusCode);
    }
}""",
            investigate_steps=[
                "در `StartedResponseFeature` داخل `RAJ05Lab02InitialTests` ببین `HasStarted => true` و `StatusCode = 200` است؛ وقتی هدرها و وضعیت `200` روی سوکت TCP فرستاده شده باشند، بازنویسی `StatusCode = 500` چه تناقضی در سرور واقعی ایجاد می‌کند؟",
                "در ابتدای `TryHandleAsync` ابتدا با `if (httpContext.Response.HasStarted) return true;` و سپس با `return false;` روی `RAJ05Lab02InitialTests` آزمایش کن چه تفاوتی در گذر به لایهٔ بعدی رخ می‌دهد.",
            ],
            modify_task=(
                "در ابتدای `StreamExceptionHandler.TryHandleAsync` بررسی `if (httpContext.Response.HasStarted) return false;` را اضافه کن تا بدنهٔ استریم‌شده دست‌نخورده بماند و `RAJ05Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Orders/Errors/StreamSafeFallbackMiddleware.cs` و تست `tests/ShopCore.Tests/Features/Orders/Errors/StreamSafeFallbackMiddlewareTests.cs` را برای مدیریت خطا در دو حالت `HasStarted == true` و `false` بساز و با `dotnet test tests/ShopCore.Tests --filter StreamSafeFallbackMiddlewareTests` اجرا کن."
            ),
            failure_mode="فراموش کردن کنترل `Response.HasStarted` در هندلرها یا میدل‌ورهای سفارشی پیش از بازنویسی بدنهٔ پاسخ.",
            tradeoff="یک `if (httpContext.Response.HasStarted) return false;` ساده مانع سقوط دوگانه (`InvalidOperationException: Headers are read-only`) روی سرور Kestrel می‌شود.",
        ),
    ],
    "RAJ06": [
        make_lab(
            "RAJ06-LAB-01",
            "رفتار درخواست Preflight در ترتیب Middlewareهای `CorsOrderPipeline`",
            "MicroLab",
            "BugAndFix",
            14,
            1,
            "src/ShopCore.Api/Features/Orders/Pipeline/CorsOrderPipeline.cs",
            [0, 1],
            "فقط `.NET SDK`، `Microsoft.AspNetCore.TestHost` و `xunit` (بدون Docker و دیتابیس؛ `TestServer` درخواست HTTP واقعی را درون حافظه شبیه‌سازی می‌کند)",
            "در `CorsOrderPipeline.BuildCorsOrderAsync` لایهٔ کنترل هدر `Authorization` جلوتر از `app.UseCors()` قرار گرفته است؛ اگر مرورگر یک درخواست Preflight بدون توکن به `/api/ping` بفرستد چه کد وضعیتی دریافت می‌کند؟",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.Pipeline;

public static class CorsOrderPipeline
{
    public static async Task<WebApplication> BuildCorsOrderAsync()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        builder.Services.AddCors(o => o.AddDefaultPolicy(p => p.WithOrigins("https://shop.local").AllowAnyHeader().AllowAnyMethod()));
        var app = builder.Build();
        app.Use(async (ctx, next) =>
        {
            if (!ctx.Request.Headers.ContainsKey("Authorization"))
            {
                ctx.Response.StatusCode = StatusCodes.Status401Unauthorized;
                return;
            }
            await next();
        });
        app.UseCors();
        app.MapGet("/api/ping", () => "ok");
        await app.StartAsync();
        return app;
    }
}""",
            "درخواست `OPTIONS` Preflight مرورگر طبق استاندارد بدون هدر `Authorization` می‌آید و با `401 Unauthorized` بریده می‌شود؛ در نتیجه مرورگر کل فراخوانی API را به نام خطای CORS مسدود می‌کند!",
            "",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.Pipeline;

public static class CorsOrderPipeline
{
    public static async Task<WebApplication> BuildCorsOrderAsync()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        builder.Services.AddCors(o => o.AddDefaultPolicy(p => p.WithOrigins("https://shop.local").AllowAnyHeader().AllowAnyMethod()));
        var app = builder.Build();
        app.UseCors();
        app.Use(async (ctx, next) =>
        {
            if (!ctx.Request.Headers.ContainsKey("Authorization"))
            {
                ctx.Response.StatusCode = StatusCodes.Status401Unauthorized;
                return;
            }
            await next();
        });
        app.MapGet("/api/ping", () => "ok");
        await app.StartAsync();
        return app;
    }
}""",
            """using System.Net;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Pipeline;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Pipeline;

public sealed class RAJ06Lab01Tests
{
    [Fact]
    public async Task CorsBeforeAuthLetsPreflightOptionsSucceedWithoutToken()
    {
        static HttpRequestMessage MakePreflight()
        {
            var req = new HttpRequestMessage(HttpMethod.Options, "/api/ping");
            req.Headers.Add("Origin", "https://shop.local");
            req.Headers.Add("Access-Control-Request-Method", "POST");
            return req;
        }

        await using var app = await CorsOrderPipeline.BuildCorsOrderAsync();
        var client = app.GetTestClient();
        var okResp = await client.SendAsync(MakePreflight());
        Assert.Equal(HttpStatusCode.NoContent, okResp.StatusCode);
        Assert.Contains("https://shop.local", okResp.Headers.GetValues("Access-Control-Allow-Origin"));

        Assert.Equal(HttpStatusCode.Unauthorized, (await client.GetAsync("/api/ping")).StatusCode);
    }
}""",
            initial_tests="""using System.Net;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Pipeline;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Pipeline;

public sealed class RAJ06Lab01InitialTests
{
    [Fact]
    public async Task AuthBeforeCorsBlocksPreflightOptionsWith401()
    {
        await using var app = await CorsOrderPipeline.BuildCorsOrderAsync();
        var req = new HttpRequestMessage(HttpMethod.Options, "/api/ping");
        req.Headers.Add("Origin", "https://shop.local");
        req.Headers.Add("Access-Control-Request-Method", "POST");

        var resp = await app.GetTestClient().SendAsync(req);
        Assert.Equal(HttpStatusCode.Unauthorized, resp.StatusCode);
    }
}""",
            investigate_steps=[
                "در `CorsOrderPipeline.BuildCorsOrderAsync` میدل‌ور بررسی `Authorization` را به پایین‌ترین خط پیش از `Run` یا با تغییر پیام ۴۰۱ تست کن؛ آیا وقتی بالاتر است `app.UseCors()` اصلاً اجرا می‌شود؟",
                "اگر `app.UseExceptionHandler()` بعد از `UseCors()` قرار بگیرد، هنگام پرتاب یک خطای `500` در Endpoint هدرهای `Access-Control-Allow-Origin` در پاسخ خطا می‌مانند یا پاک می‌شوند؟",
            ],
            modify_task=(
                "در همان `CorsOrderPipeline.BuildCorsOrderAsync` دستور `app.UseCors();` را به قبل از میدل‌ور بررسی توکن منتقل کن تا `OPTIONS` پاسخ `204` بگیرد و `RAJ06Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Portal/PortalPipelineBuilder.cs` و تست `tests/ShopCore.Tests/Features/Portal/PortalPipelineBuilderTests.cs` را با `UseCors` برای `https://admin.shopcore.ir` پیش از گارد توکن بساز و با `dotnet test tests/ShopCore.Tests --filter PortalPipelineBuilderTests` هم `OPTIONS -> 204` و هم `GET -> 401` را بررسی کن."
            ),
        ),
        make_lab(
            "RAJ06-LAB-02",
            "چرخه‌عمر وابستگی `Scoped` در `ScopedAuditMiddleware`",
            "CrisisLab",
            "BugAndFix",
            16,
            2,
            "src/ShopCore.Api/Features/Orders/Pipeline/ScopedAuditMiddleware.cs",
            [2],
            "فقط `.NET SDK`، `Microsoft.AspNetCore.TestHost` و `xunit` (بدون Docker و دیتابیس؛ `TestServer` درخواست HTTP واقعی را درون حافظه شبیه‌سازی می‌کند)",
            "در `ScopedAuditMiddleware` وابستگی `RequestAuditState` درون سازندهٔ کلاس قرار گرفته و به‌صورت Middleware قراردادی با `RequestDelegate next` نوشته شده است؛ هنگام ساخت برنامه با `ValidateScopes = true` چه اتفاقی می‌افتد؟",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;

namespace ShopCore.Api.Features.Orders.Pipeline;

public sealed class RequestAuditState { public Guid Id { get; } = Guid.NewGuid(); }

public sealed class ScopedAuditMiddleware(RequestDelegate next, RequestAuditState state)
{
    public async Task InvokeAsync(HttpContext context)
    {
        context.Response.Headers["X-Audit-Scope"] = state.Id.ToString("N");
        await next(context);
    }
}

public static class AuditPipelineFactory
{
    public static WebApplication BuildWithAuditMiddleware()
    {
        var builder = WebApplication.CreateBuilder();
        builder.Host.UseDefaultServiceProvider(o => o.ValidateScopes = true);
        builder.WebHost.UseTestServer();
        builder.Services.AddScoped<RequestAuditState>();
        var app = builder.Build();
        app.UseMiddleware<ScopedAuditMiddleware>();
        app.MapGet("/ping", () => "ok");
        return app;
    }
}""",
            "کلاس Middleware قراردادی فقط یک‌بار هنگام استارت اپ ساخته می‌شود و عملاً `Singleton` است؛ پس تزریق سرویس `Scoped` در سازنده با `ValidateScopes = true` بلافاصله خطای `InvalidOperationException` می‌اندازد (`Captive Dependency`)!",
            "",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;

namespace ShopCore.Api.Features.Orders.Pipeline;

public sealed class RequestAuditState { public Guid Id { get; } = Guid.NewGuid(); }

public sealed class ScopedAuditMiddleware(RequestAuditState state) : IMiddleware
{
    public async Task InvokeAsync(HttpContext context, RequestDelegate next)
    {
        context.Response.Headers["X-Audit-Scope"] = state.Id.ToString("N");
        await next(context);
    }
}

public static class AuditPipelineFactory
{
    public static WebApplication BuildWithAuditMiddleware()
    {
        var builder = WebApplication.CreateBuilder();
        builder.Host.UseDefaultServiceProvider(o => o.ValidateScopes = true);
        builder.WebHost.UseTestServer();
        builder.Services.AddScoped<RequestAuditState>();
        builder.Services.AddScoped<ScopedAuditMiddleware>();
        var app = builder.Build();
        app.UseMiddleware<ScopedAuditMiddleware>();
        app.MapGet("/ping", () => "ok");
        return app;
    }
}""",
            """using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Pipeline;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Pipeline;

public sealed class RAJ06Lab02Tests
{
    [Fact]
    public async Task IMiddlewareResolvesFreshScopedDependencyPerHttpRequest()
    {
        await using var app = AuditPipelineFactory.BuildWithAuditMiddleware();
        await app.StartAsync();

        var client = app.GetTestClient();
        var r1 = await client.GetAsync("/ping");
        var r2 = await client.GetAsync("/ping");
        string s1 = r1.Headers.GetValues("X-Audit-Scope").Single();
        string s2 = r2.Headers.GetValues("X-Audit-Scope").Single();
        Assert.NotEqual(s1, s2);
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.Pipeline;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Pipeline;

public sealed class RAJ06Lab02InitialTests
{
    [Fact]
    public async Task ConventionalMiddlewareCtorCapturesScopedDependencyAndThrows()
    {
        await using var app = AuditPipelineFactory.BuildWithAuditMiddleware();
        var ex = await Assert.ThrowsAsync<InvalidOperationException>(() => app.StartAsync());
        Assert.Contains("Scoped", ex.Message, StringComparison.OrdinalIgnoreCase);
    }
}""",
            investigate_steps=[
                "در `AuditPipelineFactory` موقتاً گزینهٔ `ValidateScopes` را روی `false` بگذار و دو درخواست پیاپی به `/ping` بفرست تا ببینی هر دو مقدار هدر `X-Audit-Scope` یکسان می‌مانند.",
                "یک بار `RequestAuditState` را مستقیماً در پارامتر `InvokeAsync` بگذار و بار دیگر `: IMiddleware` را روی `RAJ06Lab02InitialTests` آزمایش کن تا تفاوت بررسی زمان کامپایل را ببینی.",
            ],
            modify_task=(
                "در همان `ScopedAuditMiddleware.cs` کلاس را به `: IMiddleware` با امضای `InvokeAsync(HttpContext context, RequestDelegate next)` تبدیل کن و آن را با `AddScoped<ScopedAuditMiddleware>()` در DI ثبت کن تا هر درخواست `Guid` جدید بگیرد و `RAJ06Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Tenancy/TenantCorrelationMiddleware.cs` و تست `tests/ShopCore.Tests/Features/Tenancy/TenantCorrelationMiddlewareTests.cs` را با پیاده‌سازی `IMiddleware` بساز و با `dotnet test tests/ShopCore.Tests --filter TenantCorrelationMiddlewareTests` یکتایی شناسه در دو درخواست پیاپی را تست کن."
            ),
            failure_mode="فراموش کردن ثبت `services.AddScoped<MyIMiddleware>()` هنگام پیاده‌سازی `IMiddleware`، یا تغییر هدر `Response` بعد از `await next(context)` وقتی `HasStarted == true` است.",
            tradeoff="اینترفیس `IMiddleware` ایمنی Scope را در DI و امضای زمان کامپایل تضمین می‌کند و جلوی نشت داده بین کاربران در محیط Production را می‌گیرد.",
        ),
    ],
    "RAJ07": [
        make_lab(
            "RAJ07-LAB-01",
            "تشخیص فرمت نامعتبر شناسه در مسیر `GuidOrderRouteEndpoint`",
            "MicroLab",
            "BugAndFix",
            12,
            1,
            "src/ShopCore.Api/Features/Orders/Routing/GuidOrderRouteEndpoint.cs",
            [0, 1],
            "فقط `.NET SDK`، `Microsoft.AspNetCore.TestHost` و `xunit` (بدون Docker و دیتابیس؛ `TestServer` درخواست HTTP واقعی را درون حافظه شبیه‌سازی می‌کند)",
            "در `GuidOrderRouteEndpoint.MapExplicitGuidOrderRoute` الگوی مسیر `/api/r7/orders/{id:guid}` با قید `:guid` نوشته شده است؛ وقتی کلاینت درخواست `/api/r7/orders/bad-id` بفرستد چه کد وضعیتی (`400` یا `404`) دریافت می‌کند؟",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Routing;

public static class GuidOrderRouteEndpoint
{
    public static void MapExplicitGuidOrderRoute(this WebApplication app, Guid knownOrderId)
    {
        app.MapGet("/api/r7/orders/{id:guid}", (Guid id) =>
            id == knownOrderId ? (IResult)TypedResults.Ok(id) : TypedResults.NotFound());
    }
}""",
            "قید `:guid` هنگام تطبیق مسیر شکست می‌خورد و پیش از رسیدن به Endpoint کد گمراه‌کنندهٔ `404 NotFound` می‌دهد؛ در نتیجه کلاینت نمی‌فهمد فرمت شناسه غلط بوده است (`400`) یا رکورد وجود ندارد (`404`).",
            "",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Http.HttpResults;

namespace ShopCore.Api.Features.Orders.Routing;

public static class GuidOrderRouteEndpoint
{
    public static void MapExplicitGuidOrderRoute(this WebApplication app, Guid knownOrderId)
    {
        app.MapGet("/api/r7/orders/{rawId}",
            Results<Ok<Guid>, BadRequest<string>, NotFound> (string rawId) =>
            {
                if (!Guid.TryParse(rawId, out Guid id))
                    return TypedResults.BadRequest("فرمت شناسهٔ سفارش باید GUID معتبر باشد.");
                return id == knownOrderId ? TypedResults.Ok(id) : TypedResults.NotFound();
            });
    }
}""",
            """using System.Net;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Routing;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Routing;

public sealed class RAJ07Lab01Tests
{
    [Fact]
    public async Task ExplicitTryParseDistinguishesInvalid400FromMissing404()
    {
        var existingId = Guid.NewGuid();
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapExplicitGuidOrderRoute(existingId);
        await app.StartAsync();

        var client = app.GetTestClient();
        Assert.Equal(HttpStatusCode.BadRequest, (await client.GetAsync("/api/r7/orders/bad-id")).StatusCode);
        Assert.Equal(HttpStatusCode.NotFound, (await client.GetAsync($"/api/r7/orders/{Guid.NewGuid()}")).StatusCode);
        Assert.Equal(HttpStatusCode.OK, (await client.GetAsync($"/api/r7/orders/{existingId}")).StatusCode);
    }
}""",
            initial_tests="""using System.Net;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Routing;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Routing;

public sealed class RAJ07Lab01InitialTests
{
    [Fact]
    public async Task RouteConstraintSilentlyTurnsMalformedGuidInto404()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapExplicitGuidOrderRoute(Guid.NewGuid());
        await app.StartAsync();

        var resp = await app.GetTestClient().GetAsync("/api/r7/orders/bad-id");
        Assert.Equal(HttpStatusCode.NotFound, resp.StatusCode);
    }
}""",
            investigate_steps=[
                "در `RAJ07Lab01InitialTests` یک بار با `/api/r7/orders/bad-id` و یک بار با `/api/r7/orders/00000000-0000-0000-0000-000000000001` تست کن؛ آیا خروجی هر دو حالت عیناً `404 NotFound` است و کلاینت فرمت غلط را از نبودن رکورد تشخیص نمی‌دهد؟",
                "یک مسیر دوم متنی `/api/r7/orders/by-code/{slug}` کنار مسیر `{id:guid}` اضافه کن و تست بزن تا ببینی در مسیرهای هم‌پوشان قید `:guid` مانع تداخل می‌شود، ولی در تک‌مسیر `{rawId}` پارس دستی تفکیک `400` و `404` می‌دهد.",
            ],
            modify_task=(
                "در همان `GuidOrderRouteEndpoint.MapExplicitGuidOrderRoute` قید `:guid` را بردار و با `{rawId}` و `Guid.TryParse` فرمت غلط را با `400 BadRequest` و شناسهٔ نبوده را با `404 NotFound` تفکیک کن تا `RAJ07Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Invoices/InvoiceMonthRoute.cs` و تست `tests/ShopCore.Tests/Features/Invoices/InvoiceMonthRouteTests.cs` را برای پارس `{rawRef}` با فرمت `yyyy-MM` و تفکیک `400` از `404` بساز و با `dotnet test tests/ShopCore.Tests --filter InvoiceMonthRouteTests` تست کن."
            ),
        ),
        make_lab(
            "RAJ07-LAB-02",
            "دسترسی به پارامتر ورودی در `OrderValidationFilter`",
            "CrisisLab",
            "BugAndFix",
            14,
            2,
            "src/ShopCore.Api/Features/Orders/Routing/OrderValidationFilter.cs",
            [2],
            "فقط `.NET SDK`، `Microsoft.AspNetCore.TestHost` و `xunit` (بدون Docker و دیتابیس؛ `TestServer` درخواست HTTP واقعی را درون حافظه شبیه‌سازی می‌کند)",
            "در `OrderValidationFilter.InvokeAsync` آرگومان با `context.GetArgument<OrderCommand>(0)` خوانده می‌شود، اما Endpoint در جایگاه صفر یک `CancellationToken` دارد؛ هنگام فراخوانی `/api/flt/safe` چه رخ می‌دهد (خطای تبدیل نوع یا `200`)؟",
            """using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Routing;

public sealed record OrderCommand(string Code);

public sealed class OrderValidationFilter : IEndpointFilter
{
    public async ValueTask<object?> InvokeAsync(EndpointFilterInvocationContext context, EndpointFilterDelegate next)
    {
        var cmd = context.GetArgument<OrderCommand>(0);
        return string.IsNullOrWhiteSpace(cmd.Code) ? Results.BadRequest() : await next(context);
    }
}""",
            "با جابه‌جایی پارامتر `CancellationToken` به خانهٔ صفر، متد `GetArgument<OrderCommand>(0)` شکست خورده و کل Endpoint در زمان اجرا خطای `InvalidCastException` می‌اندازد!",
            "",
            """using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Routing;

public sealed record OrderCommand(string Code);

public sealed class OrderValidationFilter : IEndpointFilter
{
    public async ValueTask<object?> InvokeAsync(EndpointFilterInvocationContext context, EndpointFilterDelegate next)
    {
        var cmd = context.Arguments.OfType<OrderCommand>().FirstOrDefault();
        if (cmd is null || string.IsNullOrWhiteSpace(cmd.Code))
            return TypedResults.BadRequest("کد سفارش خالی است.");
        return await next(context);
    }
}""",
            """using System.Net;
using System.Net.Http.Json;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Routing;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Routing;

public sealed class RAJ07Lab02Tests
{
    [Fact]
    public async Task OfTypeArgumentLookupSurvivesReorderedEndpointParameters()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();

        app.MapPost("/api/flt/safe", (CancellationToken ct, OrderCommand cmd) => TypedResults.Ok(cmd))
            .AddEndpointFilter<OrderValidationFilter>();
        await app.StartAsync();

        var client = app.GetTestClient();
        var ok = await client.PostAsJsonAsync("/api/flt/safe", new OrderCommand("ORD-1"));
        Assert.Equal(HttpStatusCode.OK, ok.StatusCode);

        var bad = await client.PostAsJsonAsync("/api/flt/safe", new OrderCommand(""));
        Assert.Equal(HttpStatusCode.BadRequest, bad.StatusCode);
    }
}""",
            initial_tests="""using System.Net.Http.Json;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Routing;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Routing;

public sealed class RAJ07Lab02InitialTests
{
    [Fact]
    public async Task HardcodedGetArgument0CrashesWhenCancellationTokenIsFirstParameter()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();

        app.MapPost("/api/flt/safe", (CancellationToken ct, OrderCommand cmd) => TypedResults.Ok(cmd))
            .AddEndpointFilter<OrderValidationFilter>();
        await app.StartAsync();

        var client = app.GetTestClient();
        await Assert.ThrowsAsync<InvalidCastException>(
            () => client.PostAsJsonAsync("/api/flt/safe", new OrderCommand("ORD-1")));
    }
}""",
            investigate_steps=[
                "در `RAJ07Lab02InitialTests` ببین ترتیب پارامترها `(CancellationToken ct, OrderCommand cmd)` است؛ وقتی `GetArgument<OrderCommand>(0)` اجرا می‌شود دقیقاً کدام شیء در خانهٔ `0` قرار دارد و چرا تبدیل نوع شکست می‌خورد؟",
                "در `RAJ07Lab02InitialTests` یک Endpoint دوم با امضای `(HttpContext ctx, OrderCommand cmd, CancellationToken ct)` اضافه کن و `dotnet test` را بزن تا ببینی اتکا به اندیس عددی `0` روی آن هم کرش می‌کند.",
            ],
            modify_task=(
                "در همان `OrderValidationFilter.InvokeAsync` فراخوانی `GetArgument<OrderCommand>(0)` را به `context.Arguments.OfType<OrderCommand>().FirstOrDefault()` تغییر بده تا با جابه‌جایی `CancellationToken` کار کند و `RAJ07Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Catalog/NonEmptySkuFilter.cs` و تست `tests/ShopCore.Tests/Features/Catalog/NonEmptySkuFilterTests.cs` را بر پایهٔ `IHasSkuCode` بنویس و با `dotnet test tests/ShopCore.Tests --filter NonEmptySkuFilterTests` وقتی `CancellationToken` و `HttpContext` اول آمده‌اند اجرا کن."
            ),
            failure_mode="اتکا به `GetArgument<T>(index)` با اندیس سخت‌کدشده که با افزوده‌شدن پارامتر جدید در امضای Endpoint باعث سقوط زمان اجرا می‌شود.",
            tradeoff="استفاده از `OfType<T>()` یا یک Interface مشترک فیلتر را در برابر بازآرایی امضای متد مقاوم و روی ده‌ها Endpoint قابل استفادهٔ مجدد می‌کند.",
        ),
    ],
}
