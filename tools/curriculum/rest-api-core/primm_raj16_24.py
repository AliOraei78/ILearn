"""PRIMM-compliant PracticalLabs for rest-api-core P3..P4 (RAJ16..RAJ24)."""
from __future__ import annotations

import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parents[1]
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from modular_v4_common import make_lab


LABS_RAJ16_24: dict[str, list[dict]] = {
    "RAJ16": [
        make_lab(
            "RAJ16-LAB-02",
            "کنترل مجوز مالکیت منبع در `OrderOwnerAuthHandler`",
            "MicroLab",
            "BugAndFix",
            14,
            1,
            "src/ShopCore.Api/Features/Orders/Security/ResourceAuthOrderHandler.cs",
            [0],
            "فقط `.NET SDK`، `Microsoft.AspNetCore.Authorization` و `xunit` (بدون Docker و دیتابیس)",
            "در `OrderOwnerAuthHandler.HandleRequirementAsync` وجود احراز هویت کاربر چک شده اما تطابق شناسهٔ کاربر با `resource.OwnerUserId` بررسی نمی‌شود؛ اگر کاربر علی درخواست مجوز روی سفارش سارا بدهد، نتیجه چیست؟",
            """using System.Security.Claims;
using Microsoft.AspNetCore.Authorization;

namespace ShopCore.Api.Features.Orders.Security;

public sealed record OwnedOrder(long Id, string OwnerUserId, decimal Total);

public sealed class OrderOwnerRequirement : IAuthorizationRequirement;

public sealed class OrderOwnerAuthHandler : AuthorizationHandler<OrderOwnerRequirement, OwnedOrder>
{
    protected override Task HandleRequirementAsync(
        AuthorizationHandlerContext context,
        OrderOwnerRequirement requirement,
        OwnedOrder resource)
    {
        if (context.User.Identity?.IsAuthenticated == true)
        {
            context.Succeed(requirement);
        }
        return Task.CompletedTask;
    }
}""",
            "فقط احراز هویت کردن کاربر (`IsAuthenticated`) حفرهٔ کلاسیک `BOLA/IDOR` را باز می‌گذارد: `user-ali` می‌تواند تمام سفارش‌های `user-sara` را ببیند چون مالکیت منبع چک نشده است!",
            "",
            """using System.Security.Claims;
using Microsoft.AspNetCore.Authorization;

namespace ShopCore.Api.Features.Orders.Security;

public sealed record OwnedOrder(long Id, string OwnerUserId, decimal Total);

public sealed class OrderOwnerRequirement : IAuthorizationRequirement;

public sealed class OrderOwnerAuthHandler : AuthorizationHandler<OrderOwnerRequirement, OwnedOrder>
{
    protected override Task HandleRequirementAsync(
        AuthorizationHandlerContext context,
        OrderOwnerRequirement requirement,
        OwnedOrder resource)
    {
        string? sub = context.User.FindFirstValue(ClaimTypes.NameIdentifier);
        if (string.Equals(sub, resource.OwnerUserId, StringComparison.Ordinal) || context.User.IsInRole("Admin"))
        {
            context.Succeed(requirement);
        }
        return Task.CompletedTask;
    }
}""",
            """using System.Security.Claims;
using Microsoft.AspNetCore.Authorization;
using Microsoft.Extensions.DependencyInjection;
using ShopCore.Api.Features.Orders.Security;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Security;

public sealed class RAJ16Lab02Tests
{
    [Fact]
    public async Task ResourceBasedAuthBlocksBolaIdorForNonOwner()
    {
        var sc = new ServiceCollection();
        sc.AddLogging();
        sc.AddAuthorization();
        sc.AddSingleton<IAuthorizationHandler, OrderOwnerAuthHandler>();
        await using var sp = sc.BuildServiceProvider();

        var authSvc = sp.GetRequiredService<IAuthorizationService>();
        var saraOrder = new OwnedOrder(101, OwnerUserId: "user-sara", Total: 750m);
        var aliPrincipal = new ClaimsPrincipal(new ClaimsIdentity([new Claim(ClaimTypes.NameIdentifier, "user-ali")], "Bearer"));
        var saraPrincipal = new ClaimsPrincipal(new ClaimsIdentity([new Claim(ClaimTypes.NameIdentifier, "user-sara")], "Bearer"));

        var req = new OrderOwnerRequirement();
        Assert.False((await authSvc.AuthorizeAsync(aliPrincipal, saraOrder, req)).Succeeded);
        Assert.True((await authSvc.AuthorizeAsync(saraPrincipal, saraOrder, req)).Succeeded);
    }
}""",
            initial_tests="""using System.Security.Claims;
using Microsoft.AspNetCore.Authorization;
using Microsoft.Extensions.DependencyInjection;
using ShopCore.Api.Features.Orders.Security;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Security;

public sealed class RAJ16Lab02InitialTests
{
    [Fact]
    public async Task AuthenticationOnlyHandlerGrantsAccessToForeignOrderBola()
    {
        var sc = new ServiceCollection();
        sc.AddLogging();
        sc.AddAuthorization();
        sc.AddSingleton<IAuthorizationHandler, OrderOwnerAuthHandler>();
        await using var sp = sc.BuildServiceProvider();

        var authSvc = sp.GetRequiredService<IAuthorizationService>();
        var saraOrder = new OwnedOrder(101, OwnerUserId: "user-sara", Total: 750m);
        var aliPrincipal = new ClaimsPrincipal(new ClaimsIdentity([new Claim(ClaimTypes.NameIdentifier, "user-ali")], "Bearer"));

        Assert.True((await authSvc.AuthorizeAsync(aliPrincipal, saraOrder, new OrderOwnerRequirement())).Succeeded);
    }
}""",
            investigate_steps=[
                "در `OrderOwnerAuthHandler` ببین صفت `[Authorize(Roles = \"Customer\")]` فقط نقش کاربر را می‌بیند؛ اگر کاربر دوم هم نقش `Customer` داشته باشد چه چیزی غیر از چک `ClaimTypes.NameIdentifier == resource.OwnerUserId` جلوی دیدن سفارش دیگری را می‌گیرد؟",
                "اگر کاربر درخواست‌دهنده نقش `Admin` داشته باشد، افزودن `|| context.User.IsInRole(\"Admin\")` به شرط هندلر چه تأثیری روی پشتیبانی مدیر از سفارش مشتری دارد؟",
            ],
            modify_task=(
                "در همان `OrderOwnerAuthHandler.HandleRequirementAsync` بررسی `ClaimTypes.NameIdentifier == resource.OwnerUserId || context.User.IsInRole(\"Admin\")` را جایگزین چک سادهٔ `IsAuthenticated` کن تا `RAJ16Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Customers/AddressOwnerAuthHandler.cs` و تست `tests/ShopCore.Tests/Features/Customers/AddressOwnerAuthHandlerTests.cs` را برای مالکیت آدرس بساز و با `dotnet test tests/ShopCore.Tests --filter AddressOwnerAuthHandlerTests` کاربر مالک، غریبه و ادمین را بررسی کن."
            ),
        ),
        make_lab(
            "RAJ16-LAB-01",
            "کنترل دسترسی بین مستأجرها و حذف در `TenantOrderEndpoints`",
            "MicroLab",
            "BugAndFix",
            14,
            2,
            "src/ShopCore.Api/Features/Orders/Security/TenantOrderEndpoints.cs",
            [1, 2],
            "فقط `.NET SDK`، `Microsoft.AspNetCore.TestHost` و `xunit` (بدون Docker و دیتابیس؛ `TestServer` درخواست HTTP واقعی را درون حافظه شبیه‌سازی می‌کند)",
            "در `TenantOrderEndpoints.MapTenantSafeOrders` هنگام تلاش مستأجر اول برای خواندن سفارش `20` متعلق به مستأجر دیگر، سرور کد `403` می‌دهد؛ آیا مهاجم می‌تواند از فرق میان `403` و `404` وجود شماره‌سفارش رقیب را کشف کند؟",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Security;

public sealed record TenantScopedOrder(long Id, string TenantId, decimal Amount);

public static class TenantOrderEndpoints
{
    public static void MapTenantSafeOrders(this WebApplication app, IReadOnlyList<TenantScopedOrder> orders)
    {
        app.MapGet("/api/sec/orders/{id:long}", (long id, HttpRequest req) =>
        {
            string? callerTenant = req.Headers["X-Tenant-Id"].FirstOrDefault();
            if (string.IsNullOrEmpty(callerTenant)) return TypedResults.Unauthorized();

            var byId = orders.FirstOrDefault(o => o.Id == id);
            if (byId is null) return TypedResults.NotFound();
            if (!string.Equals(byId.TenantId, callerTenant, StringComparison.Ordinal))
                return TypedResults.StatusCode(StatusCodes.Status403Forbidden);
            return (IResult)TypedResults.Ok(byId);
        });

        app.MapDelete("/api/sec/orders/{id:long}", (long id, HttpRequest req) =>
        {
            string? role = req.Headers["X-Role"].FirstOrDefault();
            if (!string.Equals(role, "Admin", StringComparison.Ordinal))
                return (IResult)TypedResults.StatusCode(StatusCodes.Status403Forbidden);
            return TypedResults.NoContent();
        });
    }
}""",
            "برگرداندن `403` برای سفارشِ وجودداشتهٔ مستأجرِ دیگر و `404` برای سفارشِ ناموجود، به مهاجم امکان `ID Enumeration` می‌دهد؛ علاوه بر این واکشی پیش از شرط Tenant پرخطر است.",
            "",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Security;

public sealed record TenantScopedOrder(long Id, string TenantId, decimal Amount);

public static class TenantOrderEndpoints
{
    public static void MapTenantSafeOrders(this WebApplication app, IReadOnlyList<TenantScopedOrder> orders)
    {
        app.MapGet("/api/sec/orders/{id:long}", (long id, HttpRequest req) =>
        {
            string? callerTenant = req.Headers["X-Tenant-Id"].FirstOrDefault();
            if (string.IsNullOrEmpty(callerTenant)) return TypedResults.Unauthorized();

            var found = orders.FirstOrDefault(o => o.Id == id && string.Equals(o.TenantId, callerTenant, StringComparison.Ordinal));
            return found is null ? (IResult)TypedResults.NotFound() : TypedResults.Ok(found);
        });

        app.MapDelete("/api/sec/orders/{id:long}", (long id, HttpRequest req) =>
        {
            string? role = req.Headers["X-Role"].FirstOrDefault();
            if (!string.Equals(role, "Admin", StringComparison.Ordinal))
                return (IResult)TypedResults.StatusCode(StatusCodes.Status403Forbidden);
            return TypedResults.NoContent();
        });
    }
}""",
            """using System.Net;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Security;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Security;

public sealed class RAJ16Lab01Tests
{
    [Fact]
    public async Task CrossTenantReadReturns404AntiEnumeration_AndNonAdminDeleteReturns403Bfla()
    {
        var orders = new[] { new TenantScopedOrder(10, "org-A", 200m), new TenantScopedOrder(20, "org-B", 900m) };
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapTenantSafeOrders(orders);
        await app.StartAsync();

        var client = app.GetTestClient();
        var crossGet = new HttpRequestMessage(HttpMethod.Get, "/api/sec/orders/20");
        crossGet.Headers.Add("X-Tenant-Id", "org-A");
        Assert.Equal(HttpStatusCode.NotFound, (await client.SendAsync(crossGet)).StatusCode);

        var nonAdminDel = new HttpRequestMessage(HttpMethod.Delete, "/api/sec/orders/10");
        nonAdminDel.Headers.Add("X-Role", "Customer");
        Assert.Equal(HttpStatusCode.Forbidden, (await client.SendAsync(nonAdminDel)).StatusCode);
    }
}""",
            initial_tests="""using System.Net;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Security;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Security;

public sealed class RAJ16Lab01InitialTests
{
    [Fact]
    public async Task Returning403OnCrossTenantReadLeaksOrderExistenceToAttacker()
    {
        var orders = new[] { new TenantScopedOrder(10, "org-A", 200m), new TenantScopedOrder(20, "org-B", 900m) };
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapTenantSafeOrders(orders);
        await app.StartAsync();

        var client = app.GetTestClient();
        var crossGet = new HttpRequestMessage(HttpMethod.Get, "/api/sec/orders/20");
        crossGet.Headers.Add("X-Tenant-Id", "org-A");
        Assert.Equal(HttpStatusCode.Forbidden, (await client.SendAsync(crossGet)).StatusCode);
    }
}""",
            investigate_steps=[
                "موقتاً در `RAJ16Lab01InitialTests` یک بار با شناسهٔ وجودندار `999` و یک بار با سفارش رقیب (`20`) درخواست بزن؛ چرا گرفتن `404` برای اولی و `403` برای دومی وجود رکورد رقیب را به مهاجم لو می‌دهد؟",
                "در `RAJ16Lab01Tests` شرط `o.TenantId == callerTenant` را روی `GET` نگه دار و کنترل نقش `Admin` را موقتاً از `DELETE /api/sec/orders/10` بردار تا ببینی هر لایه جلوی کدام رخنه را می‌گیرد (`ID Enumeration` در برابر `BFLA`).",
            ],
            modify_task=(
                "در همان `TenantOrderEndpoints.MapTenantSafeOrders` جست‌وجو را مستقیماً مقید به `o.TenantId == callerTenant` کن تا دسترسی فراتر از سازمان دقیقاً `404 NotFound` بدهد و `RAJ16Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Invoices/TenantSafeInvoiceEndpoints.cs` و تست `tests/ShopCore.Tests/Features/Invoices/TenantSafeInvoiceEndpointsTests.cs` را با فیلتر یکدست `TenantId` (`404`) و گارد نقش `FinanceManager` (`403`) بساز و با `dotnet test tests/ShopCore.Tests --filter TenantSafeInvoiceEndpointsTests` تأیید کن."
            ),
        ),
        make_lab(
            "RAJ16-LAB-03",
            "رفتار `.IgnoreQueryFilters()` با فیلترهای نام‌گذاری‌شده در `TenantNamedQueryFilterContext`",
            "MicroLab",
            "BugAndFix",
            14,
            3,
            "src/ShopCore.Api/Features/Orders/Security/TenantNamedQueryFilterContext.cs",
            [2],
            "فقط `.NET SDK`، `Npgsql.EntityFrameworkCore.PostgreSQL` (EF Core 10) و `xunit` (بدون Docker)",
            "در `TenantNamedQueryFilterContext.BuildDeletedLookupSql` برای خواندن سفارش‌های حذف منطقی (`SoftDelete`) از `.IgnoreQueryFilters()` بدون پارامتر استفاده شده است؛ آیا شرط `TenantId` در SQL تولیدی باقی می‌ماند یا حذف می‌شود؟",
            """using Microsoft.EntityFrameworkCore;

namespace ShopCore.Api.Features.Orders.Security;

public interface ITenantScope { string CurrentTenantId { get; } }

public sealed class FixedTenantScope(string tenantId) : ITenantScope
{
    public string CurrentTenantId { get; } = tenantId;
}

public sealed class MultiTenantOrder
{
    public long Id { get; set; }
    public string TenantId { get; set; } = "";
    public bool IsDeleted { get; set; }
}

public sealed class TenantNamedQueryFilterContext(
    DbContextOptions<TenantNamedQueryFilterContext> options,
    ITenantScope tenant) : DbContext(options)
{
    public DbSet<MultiTenantOrder> TenantOrders => Set<MultiTenantOrder>();

    protected override void OnModelCreating(ModelBuilder modelBuilder)
    {
        modelBuilder.Entity<MultiTenantOrder>()
            .HasQueryFilter("TenantFilter", o => o.TenantId == tenant.CurrentTenantId)
            .HasQueryFilter("SoftDelete", o => !o.IsDeleted);
    }

    public string BuildDeletedLookupSql()
        => TenantOrders.IgnoreQueryFilters().ToQueryString();
}""",
            "صدا زدن `.IgnoreQueryFilters()` بدون نام هر دو فیلتر `SoftDelete` و `TenantFilter` را پاک می‌کند (`WHERE` خالی می‌شود!) و داده‌های حذف‌شدهٔ سازمان‌های رقیب را به سازمان فعلی لو می‌دهد!",
            "",
            """using Microsoft.EntityFrameworkCore;

namespace ShopCore.Api.Features.Orders.Security;

public interface ITenantScope { string CurrentTenantId { get; } }

public sealed class FixedTenantScope(string tenantId) : ITenantScope
{
    public string CurrentTenantId { get; } = tenantId;
}

public sealed class MultiTenantOrder
{
    public long Id { get; set; }
    public string TenantId { get; set; } = "";
    public bool IsDeleted { get; set; }
}

public sealed class TenantNamedQueryFilterContext(
    DbContextOptions<TenantNamedQueryFilterContext> options,
    ITenantScope tenant) : DbContext(options)
{
    public DbSet<MultiTenantOrder> TenantOrders => Set<MultiTenantOrder>();

    protected override void OnModelCreating(ModelBuilder modelBuilder)
    {
        modelBuilder.Entity<MultiTenantOrder>()
            .HasQueryFilter("TenantFilter", o => o.TenantId == tenant.CurrentTenantId)
            .HasQueryFilter("SoftDelete", o => !o.IsDeleted);
    }

    public string BuildDeletedLookupSql()
        => TenantOrders.IgnoreQueryFilters(["SoftDelete"]).ToQueryString();
}""",
            """using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Orders.Security;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Security;

public sealed class RAJ16Lab03Tests
{
    [Fact]
    public void EfCore10NamedQueryFilterAllowsSelectiveSoftDeleteIgnoreWithoutLeakingTenant()
    {
        var opts = new DbContextOptionsBuilder<TenantNamedQueryFilterContext>()
            .UseNpgsql("Host=localhost;Port=5432;Database=shopcore;Username=postgres;Password=DevPassword!123")
            .Options;

        using var db = new TenantNamedQueryFilterContext(opts, new FixedTenantScope("org-A"));
        string fullSql = db.TenantOrders.ToQueryString();
        string softDeletedSql = db.BuildDeletedLookupSql();
        string whereFull = fullSql[fullSql.IndexOf("WHERE", StringComparison.OrdinalIgnoreCase)..];
        string whereSoft = softDeletedSql[softDeletedSql.IndexOf("WHERE", StringComparison.OrdinalIgnoreCase)..];

        Assert.Contains("TenantId", whereFull, StringComparison.OrdinalIgnoreCase);
        Assert.Contains("IsDeleted", whereFull, StringComparison.OrdinalIgnoreCase);
        Assert.Contains("TenantId", whereSoft, StringComparison.OrdinalIgnoreCase);
        Assert.DoesNotContain("IsDeleted", whereSoft, StringComparison.OrdinalIgnoreCase);
    }
}""",
            initial_tests="""using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Orders.Security;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Security;

public sealed class RAJ16Lab03InitialTests
{
    [Fact]
    public void ParameterlessIgnoreQueryFiltersStripsTenantIsolationWhereClause()
    {
        var opts = new DbContextOptionsBuilder<TenantNamedQueryFilterContext>()
            .UseNpgsql("Host=localhost;Port=5432;Database=shopcore;Username=postgres;Password=DevPassword!123")
            .Options;

        using var db = new TenantNamedQueryFilterContext(opts, new FixedTenantScope("org-A"));
        string leakedSql = db.BuildDeletedLookupSql();

        Assert.DoesNotContain("WHERE", leakedSql, StringComparison.OrdinalIgnoreCase);
    }
}""",
            investigate_steps=[
                "در `RAJ16Lab03InitialTests` رشتهٔ `leakedSql` تولیدشده را ببین؛ با وجود تعریف دو فیلتر `" + '"TenantFilter"' + "` و `" + '"SoftDelete"' + "` در `OnModelCreating`، چرا بند `WHERE` به کلی غیب شده است؟",
                "اگر در تعریف `HasQueryFilter` به جای `tenant.CurrentTenantId` مقدار فیلد را از یک متغیر محلی گرفته در سازنده میخواندی، هنگام استفاده از همان مدل در مستأجر دوم چه مشکلی در کش مدل EF پیش می‌آمد؟",
            ],
            modify_task=(
                "در همان `TenantNamedQueryFilterContext.BuildDeletedLookupSql` فراخوانی `.IgnoreQueryFilters()` را به `.IgnoreQueryFilters([\"SoftDelete\"])` تغییر بده تا فیلتر `TenantFilter` در SQL بماند و `RAJ16Lab03Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Invoices/MultiTenantInvoiceContext.cs` و تست `tests/ShopCore.Tests/Features/Invoices/MultiTenantInvoiceContextTests.cs` را با سه فیلتر `Tenant`، `SoftDelete` و `ActiveYear` بساز و با `dotnet test tests/ShopCore.Tests --filter MultiTenantInvoiceContextTests` حذف انتخابی `SoftDelete` را بررسی کن."
            ),
            failure_mode="فراخوانی `.IgnoreQueryFilters()` بدون نام در پروژه‌های چندمستأجری یا ذخیرهٔ مقدار یک مستأجر در کش مدل EF.",
            tradeoff="فیلترهای نام‌گذاری‌شده در EF Core 10 انعطاف گزارش‌گیری روی رکوردهای حذف‌شده را می‌دهند بی‌آنکه دیوارهٔ امنیتی `TenantId` شکسته شود.",
        ),
    ],
    "RAJ17": [
        make_lab(
            "RAJ17-LAB-01",
            "پیکربندی مبدأ مجاز CORS در `OrderCorsConfig`",
            "MicroLab",
            "BugAndFix",
            12,
            1,
            "src/ShopCore.Api/Features/Orders/Security/OrderCorsConfig.cs",
            [0],
            "فقط `.NET SDK`، `Microsoft.AspNetCore.TestHost` و `xunit` (بدون Docker و دیتابیس؛ `TestServer` درخواست HTTP واقعی را درون حافظه شبیه‌سازی می‌کند)",
            "در `OrderCorsConfig.BuildWithStrictCors` سیاست CORS با `SetIsOriginAllowed(...)` و `AllowCredentials()` پیکربندی شده است؛ اگر سایت مخرب `https://evil.example` درخواست بفرستد، هدر پاسخ Access-Control-Allow-Origin چه مقداری می‌گیرد؟",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.Security;

public static class OrderCorsConfig
{
    public static WebApplication BuildWithStrictCors(string[] allowedOrigins)
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        builder.Services.AddCors(opts => opts.AddDefaultPolicy(p =>
            p.SetIsOriginAllowed(origin => allowedOrigins.Length >= 0 && !string.IsNullOrEmpty(origin))
             .AllowAnyMethod()
             .AllowAnyHeader()
             .AllowCredentials()));

        var app = builder.Build();
        app.UseCors();
        app.MapGet("/api/me", () => "profile");
        return app;
    }
}""",
            "ترکیب `SetIsOriginAllowed(_ => true)` و `AllowCredentials()` هر سایت مهاجم را به‌عنوان مبدأ مجاز بازتاب می‌دهد و همراه با کوکی‌های کاربر به خواندن اطلاعات خصوصی دسترسی می‌دهد!",
            "",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.Security;

public static class OrderCorsConfig
{
    public static WebApplication BuildWithStrictCors(string[] allowedOrigins)
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        builder.Services.AddCors(opts => opts.AddDefaultPolicy(p =>
            p.WithOrigins(allowedOrigins)
             .AllowAnyMethod()
             .AllowAnyHeader()
             .AllowCredentials()
             .SetPreflightMaxAge(TimeSpan.FromHours(1))));

        var app = builder.Build();
        app.UseCors();
        app.MapGet("/api/me", () => "profile");
        return app;
    }
}""",
            """using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Security;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Security;

public sealed class RAJ17Lab01Tests
{
    [Fact]
    public async Task StrictCorsReflectsOnlyAllowlistedOriginNeverEvilOrigin()
    {
        await using var app = OrderCorsConfig.BuildWithStrictCors(["https://shopcore.ir"]);
        await app.StartAsync();
        var client = app.GetTestClient();

        var evil = new HttpRequestMessage(HttpMethod.Get, "/api/me");
        evil.Headers.Add("Origin", "https://evil.example");
        var evilResp = await client.SendAsync(evil);
        Assert.False(evilResp.Headers.Contains("Access-Control-Allow-Origin"));

        var good = new HttpRequestMessage(HttpMethod.Get, "/api/me");
        good.Headers.Add("Origin", "https://shopcore.ir");
        var goodResp = await client.SendAsync(good);
        Assert.Equal("https://shopcore.ir", goodResp.Headers.GetValues("Access-Control-Allow-Origin").Single());
    }
}""",
            initial_tests="""using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Security;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Security;

public sealed class RAJ17Lab01InitialTests
{
    [Fact]
    public async Task WildcardOriginWithCredentialsReflectsEvilOrigin()
    {
        await using var app = OrderCorsConfig.BuildWithStrictCors(["https://shopcore.ir"]);
        await app.StartAsync();

        var evil = new HttpRequestMessage(HttpMethod.Get, "/api/me");
        evil.Headers.Add("Origin", "https://evil.example");
        var evilResp = await app.GetTestClient().SendAsync(evil);

        Assert.Equal("https://evil.example", evilResp.Headers.GetValues("Access-Control-Allow-Origin").Single());
        Assert.Equal("true", evilResp.Headers.GetValues("Access-Control-Allow-Credentials").Single());
    }
}""",
            investigate_steps=[
                "موقتاً در `RAJ17Lab01InitialTests` یک درخواست مستقیم بدون هدر `Origin` (شبیه `curl`) بفرست؛ آیا `CORS` جلوی درخواست‌های غیردستگاهی و سمت سرور را می‌گیرد یا صرفاً یک مرز امنیتی داخل مرورگر است؟",
                "تأثیر تنظیم `.SetPreflightMaxAge(TimeSpan.FromHours(1))` روی کاهش تعداد درخواست‌های `OPTIONS` تکراری از سمت مرورگر را بررسی کن.",
            ],
            modify_task=(
                "در همان `OrderCorsConfig.BuildWithStrictCors` متد `SetIsOriginAllowed(...)` را به `WithOrigins(allowedOrigins)` تغییر بده و `SetPreflightMaxAge(TimeSpan.FromHours(1))` را اضافه کن تا `RAJ17Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Security/PartnerCorsBuilder.cs` و تست `tests/ShopCore.Tests/Features/Security/PartnerCorsBuilderTests.cs` را تنها برای دامنه‌های مجاز همراه با `AllowCredentials` بساز و عدم بازتاب مبدأ ناشناس را با `dotnet test tests/ShopCore.Tests --filter PartnerCorsBuilderTests` تأیید کن."
            ),
        ),
        make_lab(
            "RAJ17-LAB-02",
            "درخواست‌های مبتنی بر کوکی میان‌سایتی در `CookieCsrfGuard`",
            "CrisisLab",
            "ComparisonXY",
            16,
            2,
            "src/ShopCore.Api/Features/Orders/Security/CookieCsrfGuard.cs",
            [1],
            "فقط `.NET SDK`، `Microsoft.AspNetCore.TestHost` و `xunit` (بدون Docker و دیتابیس؛ `TestServer` درخواست HTTP واقعی را درون حافظه شبیه‌سازی می‌کند)",
            "در `CookieCsrfGuard.MapCsrfProtectedEndpoint` وقتی درخواست با کوکی و بدون هدر `Authorization: Bearer` از سایت `https://evil.example` به `/api/csrf/transfer` ارسال می‌شود، کد وضعیت پاسخ چیست (`200` یا `403`)؟",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Security;

public static class CookieCsrfGuard
{
    public static void MapCsrfProtectedEndpoint(this WebApplication app, string allowedOrigin)
    {
        app.MapPost("/api/csrf/transfer", IResult (HttpRequest req) =>
        {
            if (req.Headers.Authorization.ToString().StartsWith("Bearer ", StringComparison.Ordinal))
                return TypedResults.Ok(new { auth = "bearer" });

            return TypedResults.Ok(new { auth = "cookie-unchecked", expected = allowedOrigin });
        });
    }
}""",
            "مرورگر کوکی جلسه را خودکار با فرم‌های سایت‌های دیگر هم می‌فرستد! بدون کنترل `Origin` و مقایسهٔ هدر سفارشی `X-CSRF-Token` با کوکی `XSRF-TOKEN`، درخواست جعلی سایت `evil.example` با `200 OK` اجرا می‌شود!",
            "",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Security;

public static class CookieCsrfGuard
{
    public static void MapCsrfProtectedEndpoint(this WebApplication app, string allowedOrigin)
    {
        app.MapPost("/api/csrf/transfer", (HttpRequest req) =>
        {
            if (req.Headers.Authorization.ToString().StartsWith("Bearer ", StringComparison.Ordinal))
                return TypedResults.Ok(new { auth = "bearer" });

            string? origin = req.Headers.Origin.FirstOrDefault();
            string? csrfHeader = req.Headers["X-CSRF-Token"].FirstOrDefault();
            string? csrfCookie = req.Cookies["XSRF-TOKEN"];
            if (!string.Equals(origin, allowedOrigin, StringComparison.Ordinal) ||
                string.IsNullOrEmpty(csrfHeader) ||
                !string.Equals(csrfHeader, csrfCookie, StringComparison.Ordinal))
            {
                return TypedResults.StatusCode(StatusCodes.Status403Forbidden);
            }

            return (IResult)TypedResults.Ok(new { auth = "cookie+csrf" });
        });
    }
}""",
            """using System.Net;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Security;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Security;

public sealed class RAJ17Lab02Tests
{
    [Fact]
    public async Task CookieEndpointBlocksCrossSitePostWithoutMatchingCsrfToken()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapCsrfProtectedEndpoint("https://shopcore.ir");
        await app.StartAsync();

        var client = app.GetTestClient();
        var evilPost = new HttpRequestMessage(HttpMethod.Post, "/api/csrf/transfer");
        evilPost.Headers.Add("Origin", "https://evil.example");
        evilPost.Headers.Add("Cookie", "session=s1; XSRF-TOKEN=abc");
        Assert.Equal(HttpStatusCode.Forbidden, (await client.SendAsync(evilPost)).StatusCode);

        var validCookie = new HttpRequestMessage(HttpMethod.Post, "/api/csrf/transfer");
        validCookie.Headers.Add("Origin", "https://shopcore.ir");
        validCookie.Headers.Add("Cookie", "session=s1; XSRF-TOKEN=abc");
        validCookie.Headers.Add("X-CSRF-Token", "abc");
        Assert.Equal(HttpStatusCode.OK, (await client.SendAsync(validCookie)).StatusCode);
    }
}""",
            initial_tests="""using System.Net;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Security;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Security;

public sealed class RAJ17Lab02InitialTests
{
    [Fact]
    public async Task CookieEndpointWithoutCsrfGuardAcceptsCrossSitePostWith200()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapCsrfProtectedEndpoint("https://shopcore.ir");
        await app.StartAsync();

        var evilPost = new HttpRequestMessage(HttpMethod.Post, "/api/csrf/transfer");
        evilPost.Headers.Add("Origin", "https://evil.example");
        evilPost.Headers.Add("Cookie", "session=s1; XSRF-TOKEN=abc");

        Assert.Equal(HttpStatusCode.OK, (await app.GetTestClient().SendAsync(evilPost)).StatusCode);
    }
}""",
            investigate_steps=[
                "در `RAJ17Lab02Tests` یک درخواست `POST` دارای هدر `Authorization: Bearer tok` را بدون کوکی بفرست تا ببینی چرا فرم HTML از سایت رقیب فقط برای احراز هویت مبتنی بر کوکی مشکل می‌سازد.",
                "یک مسیر `app.MapGet(\"/api/csrf/unsafe-move\", ...)` برای تغییر وضعیت بساز و در تست با کوکی `SameSite=Lax` بررسی کن چرا عملیات تغییردهنده هرگز نباید روی متد `GET` تعریف شود.",
            ],
            modify_task=(
                "در همان `CookieCsrfGuard.MapCsrfProtectedEndpoint` در مسیر کوکی تطابق دقیق `Origin == allowedOrigin` و برابری غیرخالی `X-CSRF-Token` با کوکی `XSRF-TOKEN` را چک کن تا درخواست جعلی `403` بگیرد و `RAJ17Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Wallet/CsrfDoubleSubmitEndpointFilter.cs` و تست `tests/ShopCore.Tests/Features/Wallet/CsrfDoubleSubmitEndpointFilterTests.cs` را برای حفاظت `POST /api/wallet/withdraw` با `FixedTimeEquals` بساز و با `dotnet test tests/ShopCore.Tests --filter CsrfDoubleSubmitEndpointFilterTests` تست کن."
            ),
            failure_mode="تکیه بر اینکه فعال بودن CORS مانع ارسال فرم `POST` با کوکی از دامنهٔ مخرب می‌شود.",
            tradeoff="برای کلاینت‌های صرفاً `Bearer` پیچیدگی Anti-CSRF لازم نیست، اما هر Endpoint متکی به Cookie نیازمند `SameSite` + توکن CSRF است.",
        ),
    ],
    "RAJ18": [
        make_lab(
            "RAJ18-LAB-01",
            "کلید تفکیک و پاسخ خطای محدودسازی نرخ در `UserPartitionedRateLimiter`",
            "MicroLab",
            "TechniqueVsWithout",
            14,
            1,
            "src/ShopCore.Api/Features/Orders/Hardening/UserPartitionedRateLimiter.cs",
            [0],
            "فقط `.NET SDK`، `Microsoft.AspNetCore.TestHost` و `xunit` (بدون Docker و دیتابیس؛ `TestServer` درخواست HTTP واقعی را درون حافظه شبیه‌سازی می‌کند)",
            "در `UserPartitionedRateLimiter.BuildRateLimitedApp` کلید پارتیشن برای همهٔ درخواست‌ها رشتهٔ ثابت `\"global\"` است؛ اگر کاربر اول سقف `TokenLimit = 2` را پر کند و بعد کاربر دوم درخواست بفرستد، کاربر دوم چه کدی می‌گیرد (`200` یا `429`)؟",
            """using System.Threading.RateLimiting;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.RateLimiting;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.Hardening;

public static class UserPartitionedRateLimiter
{
    public static WebApplication BuildRateLimitedApp()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        builder.Services.AddRateLimiter(opts =>
        {
            opts.RejectionStatusCode = StatusCodes.Status429TooManyRequests;
            opts.AddPolicy("per-user", _ => RateLimitPartition.GetTokenBucketLimiter("global", _ => new TokenBucketRateLimiterOptions
            {
                TokenLimit = 2,
                TokensPerPeriod = 2,
                ReplenishmentPeriod = TimeSpan.FromMinutes(1),
                AutoReplenishment = false
            }));
        });

        var app = builder.Build();
        app.UseRateLimiter();
        app.MapGet("/api/rl/checkout", () => "ok").RequireRateLimiting("per-user");
        return app;
    }
}""",
            "کلید ثابت `\"global\"` باعث می‌شود هجوم یک کاربرِ مخرب (`u1`) سهمیهٔ تمام کاربران سالم فروشگاه (`u2`) را هم به `429` بیندازد و حتی هدر راهنمای `Retry-After` نیز ست نشده است!",
            "",
            """using System.Threading.RateLimiting;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.RateLimiting;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.Hardening;

public static class UserPartitionedRateLimiter
{
    public static WebApplication BuildRateLimitedApp()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        builder.Services.AddRateLimiter(opts =>
        {
            opts.RejectionStatusCode = StatusCodes.Status429TooManyRequests;
            opts.OnRejected = (ctx, _) =>
            {
                ctx.HttpContext.Response.Headers.RetryAfter = "10";
                return ValueTask.CompletedTask;
            };
            opts.AddPolicy("per-user", httpContext =>
            {
                string key = httpContext.Request.Headers["X-User-Id"].FirstOrDefault() ?? "anon";
                return RateLimitPartition.GetTokenBucketLimiter(key, _ => new TokenBucketRateLimiterOptions
                {
                    TokenLimit = 2,
                    TokensPerPeriod = 2,
                    ReplenishmentPeriod = TimeSpan.FromMinutes(1),
                    AutoReplenishment = false
                });
            });
        });

        var app = builder.Build();
        app.UseRateLimiter();
        app.MapGet("/api/rl/checkout", () => "ok").RequireRateLimiting("per-user");
        return app;
    }
}""",
            """using System.Net;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Hardening;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Hardening;

public sealed class RAJ18Lab01Tests
{
    [Fact]
    public async Task PerUserPartitionedLimiterThrottlesU1OnlyWith429AndRetryAfter()
    {
        await using var app = UserPartitionedRateLimiter.BuildRateLimitedApp();
        await app.StartAsync();
        var client = app.GetTestClient();

        static HttpRequestMessage Req(string user)
        {
            var r = new HttpRequestMessage(HttpMethod.Get, "/api/rl/checkout");
            r.Headers.Add("X-User-Id", user);
            return r;
        }

        Assert.Equal(HttpStatusCode.OK, (await client.SendAsync(Req("u1"))).StatusCode);
        Assert.Equal(HttpStatusCode.OK, (await client.SendAsync(Req("u1"))).StatusCode);
        var limited = await client.SendAsync(Req("u1"));
        Assert.Equal(HttpStatusCode.TooManyRequests, limited.StatusCode);
        Assert.Equal("10", limited.Headers.RetryAfter?.Delta?.TotalSeconds.ToString());

        Assert.Equal(HttpStatusCode.OK, (await client.SendAsync(Req("u2"))).StatusCode);
    }
}""",
            initial_tests="""using System.Net;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Hardening;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Hardening;

public sealed class RAJ18Lab01InitialTests
{
    [Fact]
    public async Task GlobalPartitionKeyAllowsU1ToExhaustQuotaForInnocentU2()
    {
        await using var app = UserPartitionedRateLimiter.BuildRateLimitedApp();
        await app.StartAsync();
        var client = app.GetTestClient();

        static HttpRequestMessage Req(string user)
        {
            var r = new HttpRequestMessage(HttpMethod.Get, "/api/rl/checkout");
            r.Headers.Add("X-User-Id", user);
            return r;
        }

        await client.SendAsync(Req("u1"));
        await client.SendAsync(Req("u1"));
        var u2Blocked = await client.SendAsync(Req("u2"));
        Assert.Equal(HttpStatusCode.TooManyRequests, u2Blocked.StatusCode);
    }
}""",
            investigate_steps=[
                "در `RAJ18Lab01InitialTests` کلید پارتیشن را روی `ctx.Connection.RemoteIpAddress` یا ثابت بگذار و دو کاربر `u1` و `u2` را تست کن تا ببینی پشت شبکهٔ شرکتی یا NAT چطور همهٔ همکاران هم‌زمان مسدود می‌شوند.",
                "ببین اگر در `Program.cs` دستور `UseRateLimiter()` جلوتر از `UseAuthentication()` و `UseForwardedHeaders()` نوشته شود، هنگام انتخاب کلید پارتیشن به هویت کاربر و IP واقعی دسترسی داریم یا هنوز خوانده نشده‌اند؟",
            ],
            modify_task=(
                "در همان `UserPartitionedRateLimiter.BuildRateLimitedApp` کلید پارتیشن را بر پایهٔ هدر `X-User-Id` تفکیک کن و در `opts.OnRejected` هدر `RetryAfter = \"10\"` ست کن تا فقط `u1` محدود شود و `RAJ18Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Payments/PaymentBurstLimiter.cs` و تست `tests/ShopCore.Tests/Features/Payments/PaymentBurstLimiterTests.cs` را با تفکیک بر اساس `X-Tenant-Id` و هدر `Retry-After` بساز و با `dotnet test tests/ShopCore.Tests --filter PaymentBurstLimiterTests` تست کن."
            ),
        ),
        make_lab(
            "RAJ18-LAB-02",
            "بررسی اعتبار تنظیمات در استارتاپ و سربرگ پاسخ در `AuthOptionsStartup`",
            "CrisisLab",
            "BugAndFix",
            16,
            2,
            "src/ShopCore.Api/Features/Orders/Hardening/AuthOptionsStartup.cs",
            [1],
            "فقط `.NET SDK`، `Microsoft.AspNetCore.TestHost` و `xunit` (بدون Docker و دیتابیس؛ `TestServer` درخواست HTTP واقعی را درون حافظه شبیه‌سازی می‌کند)",
            "در `AuthOptionsStartup.BuildWithFailFastAndHeaders(\"\")` هنگام بالا آمدن برنامه با `SigningKey` خالی، آیا اجرای آن متوقف می‌شود یا برنامه بدون خطا بالا می‌آید؟",
            """using System.ComponentModel.DataAnnotations;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.Hardening;

public sealed class AuthSecretOptions
{
    [Required, MinLength(32)]
    public string SigningKey { get; set; } = "";
}

public static class AuthOptionsStartup
{
    public static WebApplication BuildWithFailFastAndHeaders(string signingKey)
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        builder.Services.Configure<AuthSecretOptions>(o => o.SigningKey = signingKey);

        var app = builder.Build();
        app.MapGet("/api/sec/ping", () => "ok");
        return app;
    }
}""",
            "برنامه بدون خطا بالا می‌آید (`StartAsync()` موفق می‌شود) و چند ساعت بعد سر اولین درخواست کاربر سقوط می‌کند؛ با `.ValidateDataAnnotations().ValidateOnStart()` همان ثانیهٔ اول با `OptionsValidationException` از استقرار معیوب جلوگیری می‌شود.",
            "",
            """using System.ComponentModel.DataAnnotations;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.Hardening;

public sealed class AuthSecretOptions
{
    [Required, MinLength(32)]
    public string SigningKey { get; set; } = "";
}

public static class AuthOptionsStartup
{
    public static WebApplication BuildWithFailFastAndHeaders(string signingKey)
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        builder.Services.AddOptions<AuthSecretOptions>()
            .Configure(o => o.SigningKey = signingKey)
            .ValidateDataAnnotations()
            .ValidateOnStart();

        var app = builder.Build();
        app.Use(async (ctx, next) =>
        {
            ctx.Response.Headers["X-Content-Type-Options"] = "nosniff";
            await next();
        });
        app.MapGet("/api/sec/ping", () => "ok");
        return app;
    }
}""",
            """using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.Options;
using ShopCore.Api.Features.Orders.Hardening;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Hardening;

public sealed class RAJ18Lab02Tests
{
    [Fact]
    public async Task ValidateOnStartFailsBootImmediatelyOnMissingSecret_AndHeadersApply()
    {
        await using var brokenApp = AuthOptionsStartup.BuildWithFailFastAndHeaders("");
        await Assert.ThrowsAsync<OptionsValidationException>(() => brokenApp.StartAsync());

        await using var healthyApp = AuthOptionsStartup.BuildWithFailFastAndHeaders(new string('k', 32));
        await healthyApp.StartAsync();
        var resp = await healthyApp.GetTestClient().GetAsync("/api/sec/ping");
        Assert.Equal("nosniff", resp.Headers.GetValues("X-Content-Type-Options").Single());
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.Hardening;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Hardening;

public sealed class RAJ18Lab02InitialTests
{
    [Fact]
    public async Task MissingValidateOnStartLetsAppBootWithEmptySigningKey()
    {
        await using var brokenApp = AuthOptionsStartup.BuildWithFailFastAndHeaders("");
        await brokenApp.StartAsync();
        Assert.NotNull(brokenApp);
    }
}""",
            investigate_steps=[
                "در `RAJ18Lab02Tests` پس از اضافه کردن `.ValidateDataAnnotations().ValidateOnStart()` اجرا کن و ببین چرا با `IConfiguration[\"Jwt:Key\"]!` خطا تا اولین درخواست کاربر پنهان می‌ماند، ولی `ValidateOnStart` همان لحظهٔ استارت خطا می‌دهد.",
                "ببین حضور هدر `X-Content-Type-Options: nosniff` در پاسخ‌های API چه کاری با رفتار حدس نوع فایل (MIME-Sniffing) در مرورگر می‌کند.",
            ],
            modify_task=(
                "در همان `AuthOptionsStartup` ثبت آپشن را به `AddOptions<AuthSecretOptions>().Configure(...).ValidateDataAnnotations().ValidateOnStart()` تبدیل کن و میدل‌ور هدر `X-Content-Type-Options: nosniff` را بیفزا تا `RAJ18Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Shipping/PaymentWebhookOptionsGuard.cs` و تست `tests/ShopCore.Tests/Features/Shipping/PaymentWebhookOptionsGuardTests.cs` را با `[Required]` و `[Range(30, 600)]` + `ValidateOnStart()` بساز و با `dotnet test tests/ShopCore.Tests --filter PaymentWebhookOptionsGuardTests` تست کن."
            ),
            failure_mode="رها کردن کلیدهای محرمانه در کد یا استارتاپ بدون `ValidateOnStart` که خرابی را تا اولین ترافیک پنهان می‌کند.",
            tradeoff="`ValidateOnStart` در Kubernetes جلوی Ready شدن پاد معیوب را در همان ثانیهٔ اول می‌گیرد.",
        ),
    ],
    "RAJ19": [
        make_lab(
            "RAJ19-LAB-01",
            "سربرگ‌های کش مرورگر و پروکسی در `HttpCacheControlHeaders`",
            "MicroLab",
            "BugAndFix",
            12,
            1,
            "src/ShopCore.Api/Features/Orders/Cache/HttpCacheControlHeaders.cs",
            [0],
            "فقط `.NET SDK`، `Microsoft.AspNetCore.TestHost` و `xunit` (بدون Docker و دیتابیس؛ `TestServer` درخواست HTTP واقعی را درون حافظه شبیه‌سازی می‌کند)",
            "در `HttpCacheControlHeaders.MapCacheControlEndpoints` روی مسیر `/api/cache/my-orders` هدر `CacheControl = \"public, max-age=60\"` ست شده است؛ با این تنظیم آیا پروکسی و CDN مجاز به ذخیرهٔ عمومی پاسخ کاربر می‌شوند یا خیر؟",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Cache;

public static class HttpCacheControlHeaders
{
    public static void MapCacheControlEndpoints(this WebApplication app)
    {
        app.MapGet("/api/cache/my-orders", (HttpResponse res) =>
        {
            res.Headers.CacheControl = "public, max-age=60";
            return TypedResults.Ok(new { secretTotal = 1200 });
        });
    }
}""",
            "تنظیم `public` باعث می‌شود CDN پاسخ خصوصی فاکتور مشتری را ذخیره و به کاربر بعدی تحویل دهد! برای دادهٔ محرمانه باید `Cache-Control: no-store` و `Vary: Authorization` بگذاریم.",
            "",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;

namespace ShopCore.Api.Features.Orders.Cache;

public static class HttpCacheControlHeaders
{
    public static void MapCacheControlEndpoints(this WebApplication app)
    {
        app.MapGet("/api/cache/my-orders", (HttpResponse res) =>
        {
            res.Headers.CacheControl = "no-store";
            res.Headers.Vary = "Authorization";
            return TypedResults.Ok(new { secretTotal = 1200 });
        });
    }
}""",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Cache;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Cache;

public sealed class RAJ19Lab01Tests
{
    [Fact]
    public async Task PersonalEndpointEmitsNoStoreAndVaryAuthorization()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapCacheControlEndpoints();
        await app.StartAsync();

        var resp = await app.GetTestClient().GetAsync("/api/cache/my-orders");
        Assert.False(resp.Headers.CacheControl!.Public);
        Assert.True(resp.Headers.CacheControl!.NoStore);
        Assert.Contains("Authorization", resp.Headers.Vary);
    }
}""",
            initial_tests="""using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Cache;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Cache;

public sealed class RAJ19Lab01InitialTests
{
    [Fact]
    public async Task PublicCacheControlHeaderAllowsSharedProxyCachingOfPrivateOrders()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        await using var app = builder.Build();
        app.MapCacheControlEndpoints();
        await app.StartAsync();

        var resp = await app.GetTestClient().GetAsync("/api/cache/my-orders");
        Assert.True(resp.Headers.CacheControl!.Public);
        Assert.False(resp.Headers.CacheControl!.NoStore);
    }
}""",
            investigate_steps=[
                "در `HttpCacheControlHeaders.MapCacheControlEndpoints` یک بار هدر `no-cache` و بار دیگر `no-store` بگذار و `RAJ19Lab01Tests` را اجرا کن تا فرق ذخیره با اعتبارسنجی مجدد و ممنوعیت کامل ذخیره روی دادهٔ مالی روشن شود.",
                "اگر کلید کش در پروکسی بدون `Vary: Authorization` ساخته شود، درخواست کاربر دوم با توکن متفاوت چه پاسخی می‌گیرد؟",
            ],
            modify_task=(
                "در همان `HttpCacheControlHeaders.MapCacheControlEndpoints` هدرهای پاسخ را به `CacheControl = \"no-store\"` و `Vary = \"Authorization\"` تغییر بده تا `RAJ19Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Wallet/WalletCacheHeadersEndpoints.cs` و تست `tests/ShopCore.Tests/Features/Wallet/WalletCacheHeadersEndpointsTests.cs` را برای تفکیک `/api/wallet/balance` (`no-store`) از `/api/catalog/public-summary` (`no-cache`) بساز و با `dotnet test tests/ShopCore.Tests --filter WalletCacheHeadersEndpointsTests` تست کن."
            ),
        ),
        make_lab(
            "RAJ19-LAB-02",
            "نوسازی کش خروجی پس از تغییر داده در `TaggedOutputCacheEndpoints`",
            "CrisisLab",
            "TechniqueVsWithout",
            16,
            2,
            "src/ShopCore.Api/Features/Orders/Cache/TaggedOutputCacheEndpoints.cs",
            [1],
            "فقط `.NET SDK`، `Microsoft.AspNetCore.TestHost` و `xunit` (بدون Docker و دیتابیس؛ `TestServer` درخواست HTTP واقعی را درون حافظه شبیه‌سازی می‌کند)",
            "در `TaggedOutputCacheEndpoints` پس از ثبت کش خروجی روی `/api/oc/products` و صدا زدن `/api/oc/products/invalidate`، درخواست سوم به `/api/oc/products` مقدار `computeCount` چند می‌گیرد (`1` یا `2`)؟",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.Cache;

public static class TaggedOutputCacheEndpoints
{
    public static WebApplication BuildOutputCacheCatalogApp()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        builder.Services.AddOutputCache(opts =>
            opts.AddPolicy("catalog", p => p.Tag("products").Expire(TimeSpan.FromMinutes(10))));

        var app = builder.Build();
        app.UseOutputCache();

        int dbCalls = 0;
        app.MapGet("/api/oc/products", () =>
        {
            int c = Interlocked.Increment(ref dbCalls);
            return TypedResults.Ok(new { computeCount = c });
        }).CacheOutput("catalog");

        app.MapPost("/api/oc/products/invalidate", () => TypedResults.NoContent());
        return app;
    }
}""",
            "باوجود تغییر داده، کش همچنان پاسخ قبلی (`computeCount == 1`) را تا ۱۰ دقیقه سر جای خود نگه می‌دارد؛ در `OutputCache` ابطال فوری با `await cache.EvictByTagAsync(\"products\", ct)` انجام می‌شود!",
            "",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.OutputCaching;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.Cache;

public static class TaggedOutputCacheEndpoints
{
    public static WebApplication BuildOutputCacheCatalogApp()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        builder.Services.AddOutputCache(opts =>
            opts.AddPolicy("catalog", p => p.Tag("products").Expire(TimeSpan.FromMinutes(10))));

        var app = builder.Build();
        app.UseOutputCache();

        int dbCalls = 0;
        app.MapGet("/api/oc/products", () =>
        {
            int c = Interlocked.Increment(ref dbCalls);
            return TypedResults.Ok(new { computeCount = c });
        }).CacheOutput("catalog");

        app.MapPost("/api/oc/products/invalidate", async (IOutputCacheStore cache, CancellationToken ct) =>
        {
            await cache.EvictByTagAsync("products", ct);
            return TypedResults.NoContent();
        });

        return app;
    }
}""",
            """using System.Net.Http.Json;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Cache;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Cache;

public sealed class RAJ19Lab02Tests
{
    private sealed record ComputeDto(int ComputeCount);

    [Fact]
    public async Task OutputCacheServesCachedCopyUntilEvictByTagAsyncClearsIt()
    {
        await using var app = TaggedOutputCacheEndpoints.BuildOutputCacheCatalogApp();
        await app.StartAsync();
        var client = app.GetTestClient();

        var first = await client.GetFromJsonAsync<ComputeDto>("/api/oc/products");
        var second = await client.GetFromJsonAsync<ComputeDto>("/api/oc/products");
        Assert.Equal(1, first!.ComputeCount);
        Assert.Equal(1, second!.ComputeCount);

        await client.PostAsync("/api/oc/products/invalidate", null);
        var afterEvict = await client.GetFromJsonAsync<ComputeDto>("/api/oc/products");
        Assert.Equal(2, afterEvict!.ComputeCount);
    }
}""",
            initial_tests="""using System.Net.Http.Json;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Cache;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Cache;

public sealed class RAJ19Lab02InitialTests
{
    private sealed record ComputeDto(int ComputeCount);

    [Fact]
    public async Task UnEvictedOutputCacheServesStaleComputeCount1AfterInvalidatePost()
    {
        await using var app = TaggedOutputCacheEndpoints.BuildOutputCacheCatalogApp();
        await app.StartAsync();
        var client = app.GetTestClient();

        await client.GetFromJsonAsync<ComputeDto>("/api/oc/products");
        await client.PostAsync("/api/oc/products/invalidate", null);

        var afterInvalidate = await client.GetFromJsonAsync<ComputeDto>("/api/oc/products");
        Assert.Equal(1, afterInvalidate!.ComputeCount);
    }
}""",
            investigate_steps=[
                "در `RAJ19Lab02Tests` روی درخواست کلاینت هدر `Cache-Control: no-cache` اضافه کن و `dotnet test` را بزن تا ببینی `OutputCache` کنترل کش را دست سرور نگه می‌دارد و قابلیت ابطال تگی دارد.",
                "در `AddOutputCache` از متد `.VaryByValue(...)` (یا تنظیم `VaryByValues`) استفاده کن؛ اگر روی اندپوینت شخصی بدون Vary خروجی `.CacheOutput()` بگذاری، درخواست کاربر دوم چه پاسخی می‌گیرد؟",
            ],
            modify_task=(
                "در همان `TaggedOutputCacheEndpoints` داخل مسیر `POST /api/oc/products/invalidate` سرویس `IOutputCacheStore` را تزریق و `await cache.EvictByTagAsync(\"products\", ct);` را صدا بزن تا `RAJ19Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Catalog/CategoryOutputCacheEndpoints.cs` و تست `tests/ShopCore.Tests/Features/Catalog/CategoryOutputCacheEndpointsTests.cs` را با تگ `\"categories\"` و ابطال لحظه‌ای بساز و با `dotnet test tests/ShopCore.Tests --filter CategoryOutputCacheEndpointsTests` اجرا کن."
            ),
            failure_mode="فراموش کردن `app.UseOutputCache()` در پایپ‌لاین، یا گذاشتن `CacheOutput` بدون تگ و استراتژی ابطال.",
            tradeoff="در استقرار تک‌پاد کش حافظه‌ای بسیار سریع است؛ برای همگامی چند پاد Store کش خروجی باید به Redis متصل شود.",
        ),
    ],
    "RAJ20": [
        make_lab(
            "RAJ20-LAB-01",
            "هم‌خوانی کش میان دو پاد در `ClusterAwarePriceService`",
            "MicroLab",
            "ComparisonXY",
            14,
            1,
            "src/ShopCore.Api/Features/Orders/Cache/DistributedCatalogCache.cs",
            [0],
            "فقط `.NET SDK`، `Microsoft.Extensions.Caching.Hybrid`، `Microsoft.Extensions.Caching.Distributed` و `xunit` (بدون Docker و Redis زنده)",
            "در `ClusterAwarePriceService.BuildPod` اگر پاد اول با `UpdateAndInvalidateAsync` قیمت محصول `1` را به `\"250\"` تغییر دهد و پاد دوم `GetOrReadAsync` را صدا بزند، مقدار خروجی روی پاد دوم چیست (`\"250\"` یا `\"STALE\"`)؟",
            """using System.Collections.Concurrent;
using Microsoft.Extensions.Caching.Distributed;
using Microsoft.Extensions.Caching.Hybrid;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.Cache;

public sealed class InMemorySharedRedisCache : IDistributedCache
{
    private readonly ConcurrentDictionary<string, byte[]> _store = new();
    public byte[]? Get(string key) => _store.TryGetValue(key, out var v) ? v : null;
    public Task<byte[]?> GetAsync(string key, CancellationToken token = default) => Task.FromResult(Get(key));
    public void Set(string key, byte[] value, DistributedCacheEntryOptions options) => _store[key] = [.. value];
    public Task SetAsync(string key, byte[] value, DistributedCacheEntryOptions options, CancellationToken token = default)
    {
        Set(key, value, options);
        return Task.CompletedTask;
    }
    public void Refresh(string key) { }
    public Task RefreshAsync(string key, CancellationToken token = default) => Task.CompletedTask;
    public void Remove(string key) => _store.TryRemove(key, out _);
    public Task RemoveAsync(string key, CancellationToken token = default)
    {
        Remove(key);
        return Task.CompletedTask;
    }
}

public sealed class ClusterAwarePriceService(HybridCache hybrid)
{
    public ValueTask UpdateAndInvalidateAsync(int productId, string newPrice, CancellationToken ct = default)
        => hybrid.SetAsync(
            $"prod:{productId}",
            newPrice,
            new HybridCacheEntryOptions { LocalCacheExpiration = TimeSpan.FromMilliseconds(10), Expiration = TimeSpan.FromMinutes(5) },
            cancellationToken: ct);

    public async ValueTask EvictSharedAsync(int productId, CancellationToken ct = default)
        => await hybrid.RemoveAsync($"prod:{productId}", ct);

    public ValueTask<string> GetOrReadAsync(int productId, Func<CancellationToken, ValueTask<string>> loader, CancellationToken ct = default)
        => hybrid.GetOrCreateAsync(
            $"prod:{productId}",
            loader,
            new HybridCacheEntryOptions { LocalCacheExpiration = TimeSpan.FromMilliseconds(10), Expiration = TimeSpan.FromMinutes(5) },
            cancellationToken: ct);

    public static ServiceProvider BuildPod(IDistributedCache sharedL2Redis)
    {
        var sc = new ServiceCollection();
        if (sharedL2Redis is not null)
            sc.AddHybridCache();
        sc.AddSingleton<ClusterAwarePriceService>();
        return sc.BuildServiceProvider();
    }
}""",
            "وقتی هر پاد فقط از L1 رمِ محلی خود (`IMemoryCache`) می‌خواند، نوشتن یا پاک‌کردن در پاد A هیچ اثری روی پاد B ندارد (`STALE`) و داده بین نودها ناهماهنگ می‌ماند.",
            "",
            """using System.Collections.Concurrent;
using Microsoft.Extensions.Caching.Distributed;
using Microsoft.Extensions.Caching.Hybrid;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.Cache;

public sealed class InMemorySharedRedisCache : IDistributedCache
{
    private readonly ConcurrentDictionary<string, byte[]> _store = new();
    public byte[]? Get(string key) => _store.TryGetValue(key, out var v) ? v : null;
    public Task<byte[]?> GetAsync(string key, CancellationToken token = default) => Task.FromResult(Get(key));
    public void Set(string key, byte[] value, DistributedCacheEntryOptions options) => _store[key] = [.. value];
    public Task SetAsync(string key, byte[] value, DistributedCacheEntryOptions options, CancellationToken token = default)
    {
        Set(key, value, options);
        return Task.CompletedTask;
    }
    public void Refresh(string key) { }
    public Task RefreshAsync(string key, CancellationToken token = default) => Task.CompletedTask;
    public void Remove(string key) => _store.TryRemove(key, out _);
    public Task RemoveAsync(string key, CancellationToken token = default)
    {
        Remove(key);
        return Task.CompletedTask;
    }
}

public sealed class ClusterAwarePriceService(HybridCache hybrid)
{
    public ValueTask UpdateAndInvalidateAsync(int productId, string newPrice, CancellationToken ct = default)
        => hybrid.SetAsync(
            $"prod:{productId}",
            newPrice,
            new HybridCacheEntryOptions { LocalCacheExpiration = TimeSpan.FromMilliseconds(10), Expiration = TimeSpan.FromMinutes(5) },
            cancellationToken: ct);

    public async ValueTask EvictSharedAsync(int productId, CancellationToken ct = default)
        => await hybrid.RemoveAsync($"prod:{productId}", ct);

    public ValueTask<string> GetOrReadAsync(int productId, Func<CancellationToken, ValueTask<string>> loader, CancellationToken ct = default)
        => hybrid.GetOrCreateAsync(
            $"prod:{productId}",
            loader,
            new HybridCacheEntryOptions { LocalCacheExpiration = TimeSpan.FromMilliseconds(10), Expiration = TimeSpan.FromMinutes(5) },
            cancellationToken: ct);

    public static ServiceProvider BuildPod(IDistributedCache sharedL2Redis)
    {
        var sc = new ServiceCollection();
        sc.AddSingleton<IDistributedCache>(sharedL2Redis);
        sc.AddHybridCache();
        sc.AddSingleton<ClusterAwarePriceService>();
        return sc.BuildServiceProvider();
    }
}""",
            """using Microsoft.Extensions.DependencyInjection;
using ShopCore.Api.Features.Orders.Cache;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Cache;

public sealed class RAJ20Lab01Tests
{
    [Fact]
    public async Task HybridCacheWithSharedL2SynchronizesPodsAfterSharedEviction()
    {
        var sharedL2 = new InMemorySharedRedisCache();
        await using var podA = ClusterAwarePriceService.BuildPod(sharedL2);
        await using var podB = ClusterAwarePriceService.BuildPod(sharedL2);

        var svcA = podA.GetRequiredService<ClusterAwarePriceService>();
        var svcB = podB.GetRequiredService<ClusterAwarePriceService>();

        await svcA.UpdateAndInvalidateAsync(1, "250");
        string priceOnB = await svcB.GetOrReadAsync(1, _ => ValueTask.FromResult("STALE"));
        Assert.Equal("250", priceOnB);

        await svcA.EvictSharedAsync(1);
        await Task.Delay(25);
        string reloaded = await svcB.GetOrReadAsync(1, _ => ValueTask.FromResult("300"));
        Assert.Equal("300", reloaded);
    }
}""",
            initial_tests="""using Microsoft.Extensions.DependencyInjection;
using ShopCore.Api.Features.Orders.Cache;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Cache;

public sealed class RAJ20Lab01InitialTests
{
    [Fact]
    public async Task PodWithoutSharedL2DoesNotSeeUpdatesWrittenOnOtherPod()
    {
        var sharedL2 = new InMemorySharedRedisCache();
        await using var podA = ClusterAwarePriceService.BuildPod(sharedL2);
        await using var podB = ClusterAwarePriceService.BuildPod(sharedL2);

        var svcA = podA.GetRequiredService<ClusterAwarePriceService>();
        var svcB = podB.GetRequiredService<ClusterAwarePriceService>();

        await svcA.UpdateAndInvalidateAsync(1, "250");
        string priceOnB = await svcB.GetOrReadAsync(1, _ => ValueTask.FromResult("STALE"));
        Assert.Equal("STALE", priceOnB);
    }
}""",
            investigate_steps=[
                "در `ClusterAwarePriceService` ببین `LocalCacheExpiration` روی `10ms` و `Expiration` روی `5m` است؛ اگر در سیستم واقعی یک تغییر قیمت در پاد A رخ بدهد و `LocalCacheExpiration` روی L1 پاد B را ۵ دقیقه بگذاری، چه مدت قیمت قدیم سرو می‌شود؟",
                "در `BuildPod` ببین وقتی `IDistributedCache` واقعی ثبت نشده چه اتفاقی می‌افتد: `HybridCache` سراغ `MemoryDistributedCache` پیش‌فرض نمی‌رود و تنها با ثبت یک `IDistributedCache` اشتراکی (مثل Redis) لایهٔ L2 فعال می‌شود.",
            ],
            modify_task=(
                "در همان `ClusterAwarePriceService.BuildPod` وابستگی `sc.AddSingleton<IDistributedCache>(sharedL2Redis);` را پیش از `AddHybridCache()` ثبت کن تا هر دو پاد روی L2 مشترک هماهنگ شوند و `RAJ20Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Inventory/ClusterStockCache.cs` و تست `tests/ShopCore.Tests/Features/Inventory/ClusterStockCacheTests.cs` را با `IDistributedCache` مشترک بساز و همگامی دو پاد را با `dotnet test tests/ShopCore.Tests --filter ClusterStockCacheTests` بررسی کن."
            ),
        ),
        make_lab(
            "RAJ20-LAB-02",
            "هجوم درخواست هم‌زمان روی کلید غایب در `CatalogCacheLoader`",
            "CrisisLab",
            "TechniqueVsWithout",
            18,
            2,
            "src/ShopCore.Api/Features/Orders/Cache/CatalogCacheLoader.cs",
            [1],
            "فقط `.NET SDK`، `Microsoft.Extensions.Caching.Hybrid` و `xunit` (بدون Docker و دیتابیس)",
            "در `CatalogCacheLoader.GetOrCreateAsync` اگر ۵۰ درخواست هم‌زمان کلید غایب `\"missing-999\"` را بخوانند، متد `dbFactory` در اجرای فعلی چند بار صدا زده می‌شود (`1` یا `50`)؟",
            """using Microsoft.Extensions.Caching.Hybrid;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.Cache;

public sealed record CacheBox(bool Found, string? Payload);

public sealed class CatalogCacheLoader(HybridCache cache)
{
    public HybridCache Store => cache;

    public async ValueTask<CacheBox> GetOrCreateAsync(
        string key,
        Func<CancellationToken, ValueTask<string?>> dbFactory,
        TimeSpan negativeTtl,
        CancellationToken ct = default)
    {
        if (string.IsNullOrEmpty(key) || negativeTtl <= TimeSpan.Zero)
            return new CacheBox(false, null);

        string? raw = await dbFactory(ct);
        return raw is null ? new CacheBox(false, null) : new CacheBox(true, raw);
    }

    public static ServiceProvider BuildServiceProvider()
    {
        var sc = new ServiceCollection();
        sc.AddHybridCache(opt => opt.MaximumPayloadBytes = 65_536);
        sc.AddSingleton<CatalogCacheLoader>();
        return sc.BuildServiceProvider();
    }
}""",
            "بدون Coalescing بومی و کش‌کردن نتیجهٔ غایب در `HybridCache`، تمام ۵۰ درخواست هم‌زمان مستقیماً به دیتابیس می‌کوبند (`dbQueries == 50` — هم Cache Stampede و هم Cache Penetration)!",
            "",
            """using Microsoft.Extensions.Caching.Hybrid;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.Cache;

public sealed record CacheBox(bool Found, string? Payload);

public sealed class CatalogCacheLoader(HybridCache cache)
{
    public ValueTask<CacheBox> GetOrCreateAsync(
        string key,
        Func<CancellationToken, ValueTask<string?>> dbFactory,
        TimeSpan negativeTtl,
        CancellationToken ct = default)
        => cache.GetOrCreateAsync(
            key,
            async token =>
            {
                string? raw = await dbFactory(token);
                return raw is null ? new CacheBox(false, null) : new CacheBox(true, raw);
            },
            new HybridCacheEntryOptions { Expiration = negativeTtl, LocalCacheExpiration = negativeTtl },
            cancellationToken: ct);

    public static ServiceProvider BuildServiceProvider()
    {
        var sc = new ServiceCollection();
        sc.AddHybridCache(opt => opt.MaximumPayloadBytes = 65_536);
        sc.AddSingleton<CatalogCacheLoader>();
        return sc.BuildServiceProvider();
    }
}""",
            """using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Microsoft.Extensions.DependencyInjection;
using ShopCore.Api.Features.Orders.Cache;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Cache;

public sealed class RAJ20Lab02Tests
{
    [Fact]
    public async Task HybridCacheCoalescesParallelMissesAndSupportsShortNegativeTtl()
    {
        await using var sp = CatalogCacheLoader.BuildServiceProvider();
        var loader = sp.GetRequiredService<CatalogCacheLoader>();
        int dbQueries = 0;

        var burst = Enumerable.Range(0, 50).Select(_ => loader.GetOrCreateAsync("missing-999", async ct =>
        {
            Interlocked.Increment(ref dbQueries);
            await Task.Delay(20, ct);
            return null;
        }, TimeSpan.FromMilliseconds(40)).AsTask());

        var results = await Task.WhenAll(burst);
        Assert.Equal(1, dbQueries);
        Assert.All(results, r => Assert.False(r.Found));

        await Task.Delay(60);
        var afterExpiry = await loader.GetOrCreateAsync("missing-999", _ =>
        {
            Interlocked.Increment(ref dbQueries);
            return ValueTask.FromResult<string?>("FOUND-NOW");
        }, TimeSpan.FromMinutes(1));
        Assert.True(afterExpiry.Found);
        Assert.Equal(2, dbQueries);
    }
}""",
            initial_tests="""using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Microsoft.Extensions.DependencyInjection;
using ShopCore.Api.Features.Orders.Cache;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Cache;

public sealed class RAJ20Lab02InitialTests
{
    [Fact]
    public async Task UncachedLookupSuffers50DbRoundTripsUnderConcurrentBurst()
    {
        await using var sp = CatalogCacheLoader.BuildServiceProvider();
        var loader = sp.GetRequiredService<CatalogCacheLoader>();
        int dbQueries = 0;

        var burst = Enumerable.Range(0, 50).Select(_ => loader.GetOrCreateAsync("missing-999", async ct =>
        {
            Interlocked.Increment(ref dbQueries);
            await Task.Delay(20, ct);
            return null;
        }, TimeSpan.FromMilliseconds(40)).AsTask());

        await Task.WhenAll(burst);
        Assert.Equal(50, dbQueries);
    }
}""",
            investigate_steps=[
                "پس از نوشتن کد راه‌حل در مرحلهٔ بعد، موقتاً `negativeTtl` را روی `TimeSpan.FromMinutes(10)` بگذار و `RAJ20Lab02Tests` را بزن؛ ببین اگر نتیجهٔ نبود رکورد (`null`) با TTL بلند کش شود و رکورد بعداً در DB ساخته شود، چرا کاربر تازه پنهان می‌ماند؟",
                "در `RAJ20Lab02InitialTests` به جای `HybridCache` یک فراخوانی `IMemoryCache.GetOrCreateAsync` بگذار تا ببینی بدون Request Coalescing تجمیع ۵۰ درخواست هم‌زمان رخ نمی‌دهد.",
            ],
            modify_task=(
                "در همان `CatalogCacheLoader.GetOrCreateAsync` واکشی را با `cache.GetOrCreateAsync(...)`، تبدیل `null` به `new CacheBox(false, null)` و اعمال `negativeTtl` پیاده کن تا زیر ۵۰ درخواست هم‌زمان `dbQueries == 1` شود و `RAJ20Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Coupons/AntiStampedeCouponLoader.cs` و تست `tests/ShopCore.Tests/Features/Coupons/AntiStampedeCouponLoaderTests.cs` را با `HybridCache` و TTL کوتاه غایب بساز و با `dotnet test tests/ShopCore.Tests --filter AntiStampedeCouponLoaderTests` زیر ۳۰ ترد تست کن."
            ),
            failure_mode="کش کردن `null` با TTL بلند (که ایجاد محصول جدید را تا ساعت‌ها مخفی می‌کند) یا استفاده از `IMemoryCache.GetOrCreateAsync` بدون Coalescing داخلی تحت بار بالا.",
            tradeoff="`HybridCache` بومی در `.NET 10` هم Coalescing ضد Stampede، هم L1+L2 و هم تگ‌ها را یکپارچه فراهم می‌کند.",
        ),
    ],
    "RAJ21": [
        make_lab(
            "RAJ21-LAB-01",
            "عمر استخر اتصال و تزریق هدر همبستگی در `PaymentHttpHandlerFactory`",
            "MicroLab",
            "TechniqueVsWithout",
            14,
            1,
            "src/ShopCore.Api/Features/Orders/Clients/PaymentHttpHandlerFactory.cs",
            [0, 1],
            "فقط `.NET SDK` (`System.Net.Http`) و `xunit` (بدون Docker و دیتابیس)",
            "در `PaymentHttpHandlerFactory.CreatePrimaryPoolHandler` مقدار `PooledConnectionLifetime` روی `Timeout.InfiniteTimeSpan` است و `CorrelationDelegatingHandler` هدر `X-Correlation-Id` را اضافه نمی‌کند؛ پس از ارسال درخواست، `PooledConnectionLifetime` چند است و آیا هدر همبستگی به سرور مقصد می‌رسد؟",
            """using System.Net.Http;
using System.Threading;

namespace ShopCore.Api.Features.Orders.Clients;

public sealed class CorrelationDelegatingHandler(Func<string> getCorrelationId) : DelegatingHandler
{
    public string PeekId() => getCorrelationId();

    protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
        => base.SendAsync(request, cancellationToken);
}

public static class PaymentHttpHandlerFactory
{
    public static SocketsHttpHandler CreatePrimaryPoolHandler() => new()
    {
        PooledConnectionLifetime = Timeout.InfiniteTimeSpan,
        ConnectTimeout = TimeSpan.FromSeconds(5)
    };
}""",
            "با `Timeout.InfiniteTimeSpan` اتصالات TCP باز هرگز چرخش نمی‌کنند و تغییر IP سرویس در DNS تا ریست سرور کشف نمی‌شود؛ همچنین `CorrelationDelegatingHandler` باید پیش از `base.SendAsync` هدر را اضافه کند.",
            "",
            """using System.Net.Http;

namespace ShopCore.Api.Features.Orders.Clients;

public sealed class CorrelationDelegatingHandler(Func<string> getCorrelationId) : DelegatingHandler
{
    protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
    {
        request.Headers.TryAddWithoutValidation("X-Correlation-Id", getCorrelationId());
        return base.SendAsync(request, cancellationToken);
    }
}

public static class PaymentHttpHandlerFactory
{
    public static SocketsHttpHandler CreatePrimaryPoolHandler() => new()
    {
        PooledConnectionLifetime = TimeSpan.FromMinutes(2),
        ConnectTimeout = TimeSpan.FromSeconds(5)
    };
}""",
            """using System.Net;
using ShopCore.Api.Features.Orders.Clients;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Clients;

public sealed class RAJ21Lab01Tests
{
    private sealed class EchoHandler : HttpMessageHandler
    {
        public string? SeenHeader { get; private set; }
        protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken ct)
        {
            SeenHeader = request.Headers.TryGetValues("X-Correlation-Id", out var vals) ? vals.FirstOrDefault() : null;
            return Task.FromResult(new HttpResponseMessage(HttpStatusCode.OK));
        }
    }

    [Fact]
    public async Task PooledHandlerConfiguresLifetimeAndDelegatingHandlerAddsCorrelation()
    {
        using var pool = PaymentHttpHandlerFactory.CreatePrimaryPoolHandler();
        Assert.Equal(TimeSpan.FromMinutes(2), pool.PooledConnectionLifetime);

        var terminal = new EchoHandler();
        using var delegating = new CorrelationDelegatingHandler(() => "corr-99") { InnerHandler = terminal };
        using var client = new HttpClient(delegating);

        await client.GetAsync("http://localhost/ping");
        Assert.Equal("corr-99", terminal.SeenHeader);
    }
}""",
            initial_tests="""using System.Net;
using System.Threading;
using ShopCore.Api.Features.Orders.Clients;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Clients;

public sealed class RAJ21Lab01InitialTests
{
    private sealed class EchoHandler : HttpMessageHandler
    {
        public string? SeenHeader { get; private set; }
        protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken ct)
        {
            SeenHeader = request.Headers.TryGetValues("X-Correlation-Id", out var vals) ? vals.FirstOrDefault() : null;
            return Task.FromResult(new HttpResponseMessage(HttpStatusCode.OK));
        }
    }

    [Fact]
    public async Task InfiniteLifetimeAndMissingCorrelationHeaderLeaveClientVulnerableToStaleDns()
    {
        using var pool = PaymentHttpHandlerFactory.CreatePrimaryPoolHandler();
        Assert.Equal(Timeout.InfiniteTimeSpan, pool.PooledConnectionLifetime);

        var terminal = new EchoHandler();
        using var delegating = new CorrelationDelegatingHandler(() => "corr-99") { InnerHandler = terminal };
        using var client = new HttpClient(delegating);

        await client.GetAsync("http://localhost/ping");
        Assert.Null(terminal.SeenHeader);
    }
}""",
            investigate_steps=[
                "در `RAJ21Lab01Tests` یک حلقهٔ آزمایشی با `new HttpClient()` در برابر `PooledConnectionLifetime = TimeSpan.FromMinutes(2)` بنویس تا اثر پایان سوکت‌های `TIME_WAIT` و چرخش `DNS` را ببینی.",
                "در `CorrelationDelegatingHandler` یک سرویس `Scoped` مثل `StoreDbContext` تزریق کن و ببین چون استخر `DelegatingHandler` در `IHttpClientFactory` حدود ۲ دقیقه مستقل از درخواست زنده می‌ماند، اسارت (`Captive Dependency`) رخ می‌دهد.",
            ],
            modify_task=(
                "در همان فایل `PaymentHttpHandlerFactory.cs` مقدار `PooledConnectionLifetime` را به `TimeSpan.FromMinutes(2)` بگذار و در `CorrelationDelegatingHandler.SendAsync` هدر `X-Correlation-Id` را اضافه کن تا `RAJ21Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Warehouse/WarehouseHttpPoolFactory.cs` و تست `tests/ShopCore.Tests/Features/Warehouse/WarehouseHttpPoolFactoryTests.cs` را با `PooledConnectionLifetime = TimeSpan.FromMinutes(3)` و `TenantHeaderDelegatingHandler` بساز و با `dotnet test tests/ShopCore.Tests --filter WarehouseHttpPoolFactoryTests` تست کن."
            ),
        ),
        make_lab(
            "RAJ21-LAB-02",
            "تکرار خودکار روی متدهای غیرهم‌توان در `PaymentResilienceClient`",
            "MicroLab",
            "BugAndFix",
            12,
            2,
            "src/ShopCore.Api/Features/Orders/Clients/PaymentResilienceClient.cs",
            [1, 2],
            "فقط `.NET SDK`، `Microsoft.Extensions.Http.Resilience` و `xunit` (بدون Docker و دیتابیس)",
            "در `PaymentResilienceClient.BuildResilientBankClient` با ثبت `AddStandardResilienceHandler`، اگر درخواست `POST` روی `/charge` بار اول `503` بگیرد، تعداد تماس‌های ثبت‌شده به درگاه بانک چند بار می‌شود (`1` یا `2`)؟",
            """using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Http.Resilience;

namespace ShopCore.Api.Features.Orders.Clients;

public static class PaymentResilienceClient
{
    public static ServiceProvider BuildResilientBankClient(HttpMessageHandler transportHandler)
    {
        var sc = new ServiceCollection();
        sc.AddHttpClient("BankGateway", client => client.BaseAddress = new Uri("http://bank.local"))
            .ConfigurePrimaryHttpMessageHandler(() => transportHandler)
            .AddStandardResilienceHandler(options =>
            {
                options.Retry.MaxRetryAttempts = 2;
                options.Retry.Delay = TimeSpan.FromMilliseconds(5);
            });
        return sc.BuildServiceProvider();
    }
}""",
            "بدون `options.Retry.DisableForUnsafeHttpMethods()` هندلر استاندارد حتی `POST /charge` را هم هنگام `503` دوباره می‌زند (`Calls == 2`) که در درگاه بانکی باعث دو بار برداشت از حساب مشتری می‌شود!",
            "",
            """using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Http.Resilience;

namespace ShopCore.Api.Features.Orders.Clients;

public static class PaymentResilienceClient
{
    public static ServiceProvider BuildResilientBankClient(HttpMessageHandler transportHandler)
    {
        var sc = new ServiceCollection();
        sc.AddHttpClient("BankGateway", client => client.BaseAddress = new Uri("http://bank.local"))
            .ConfigurePrimaryHttpMessageHandler(() => transportHandler)
            .AddStandardResilienceHandler(options =>
            {
                options.Retry.MaxRetryAttempts = 2;
                options.Retry.Delay = TimeSpan.FromMilliseconds(5);
                options.Retry.DisableForUnsafeHttpMethods();
            });
        return sc.BuildServiceProvider();
    }
}""",
            """using System.Net;
using Microsoft.Extensions.DependencyInjection;
using ShopCore.Api.Features.Orders.Clients;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Clients;

public sealed class RAJ21Lab02Tests
{
    private sealed class FlakyGatewayHandler : HttpMessageHandler
    {
        public int Calls { get; private set; }
        protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken ct)
        {
            Calls++;
            var status = Calls == 1 ? HttpStatusCode.ServiceUnavailable : HttpStatusCode.OK;
            return Task.FromResult(new HttpResponseMessage(status));
        }
    }

    [Fact]
    public async Task StandardResilienceHandlerRetriesGetOn503_WhilePostIsNeverRetried()
    {
        var getMock = new FlakyGatewayHandler();
        await using var spGet = PaymentResilienceClient.BuildResilientBankClient(getMock);
        var getClient = spGet.GetRequiredService<IHttpClientFactory>().CreateClient("BankGateway");
        var getResp = await getClient.GetAsync("/status");
        Assert.Equal(HttpStatusCode.OK, getResp.StatusCode);
        Assert.Equal(2, getMock.Calls);

        var postMock = new FlakyGatewayHandler();
        await using var spPost = PaymentResilienceClient.BuildResilientBankClient(postMock);
        var postClient = spPost.GetRequiredService<IHttpClientFactory>().CreateClient("BankGateway");
        var postResp = await postClient.PostAsync("/charge", null);
        Assert.Equal(HttpStatusCode.ServiceUnavailable, postResp.StatusCode);
        Assert.Equal(1, postMock.Calls);
    }
}""",
            initial_tests="""using System.Net;
using Microsoft.Extensions.DependencyInjection;
using ShopCore.Api.Features.Orders.Clients;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Clients;

public sealed class RAJ21Lab02InitialTests
{
    private sealed class FlakyGatewayHandler : HttpMessageHandler
    {
        public int Calls { get; private set; }
        protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken ct)
        {
            Calls++;
            var status = Calls == 1 ? HttpStatusCode.ServiceUnavailable : HttpStatusCode.OK;
            return Task.FromResult(new HttpResponseMessage(status));
        }
    }

    [Fact]
    public async Task UnboundedRetryBlindlyRetriesUnsafePostRequestTwice()
    {
        var postMock = new FlakyGatewayHandler();
        await using var spPost = PaymentResilienceClient.BuildResilientBankClient(postMock);
        var postClient = spPost.GetRequiredService<IHttpClientFactory>().CreateClient("BankGateway");
        var postResp = await postClient.PostAsync("/charge", null);

        Assert.Equal(HttpStatusCode.OK, postResp.StatusCode);
        Assert.Equal(2, postMock.Calls);
    }
}""",
            investigate_steps=[
                "در `RAJ21Lab02InitialTests` یک بار `GetAsync(\"/status\")` و بار دیگر `PostAsync(\"/charge\", null)` ارسال کن تا ببینی تکرار خودکار روی `POST` بدون `Idempotency-Key` در پاسخ `503` چطور باعث برداشت دوگانه می‌شود.",
                "رابطهٔ عددی بین `AttemptTimeout` و `TotalRequestTimeout` در پکیج `Microsoft.Extensions.Http.Resilience` را بررسی کن: اگر هر دو برابر باشند، اصلاً فرصتی برای Retry دوم باقی می‌ماند؟",
            ],
            modify_task=(
                "در همان `PaymentResilienceClient.BuildResilientBankClient` خط `options.Retry.DisableForUnsafeHttpMethods();` را به تنظیمات Retry اضافه کن تا `GET` تا ۲ بار تلاش شود ولی `POST` تنها ۱ بار ارسال گردد (`RAJ21Lab02Tests` سبز شود)."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Shipping/ShippingResilienceClient.cs` و تست `tests/ShopCore.Tests/Features/Shipping/ShippingResilienceClientTests.cs` را با `MaxRetryAttempts = 3` و `DisableForUnsafeHttpMethods()` بساز و با `dotnet test tests/ShopCore.Tests --filter ShippingResilienceClientTests` تست کن."
            ),
            failure_mode="روشن گذاشتن Retry خودکار برای `POST` بدون `Idempotency-Key` یا تنظیم نکردن Timeout در `HttpClient`.",
            tradeoff="فراخوانی یک‌خطی `options.Retry.DisableForUnsafeHttpMethods()` از کسر پول مضاعف در شبکه جلوگیری می‌کند.",
        ),
    ],
    "RAJ22": [
        make_lab(
            "RAJ22-LAB-01",
            "ترتیب ثبت سرویس‌های آزمایشی در `PaymentGatewaySwapDemo`",
            "MicroLab",
            "ComparisonXY",
            12,
            1,
            "src/ShopCore.Api/Features/Orders/Testing/PaymentGatewaySwapDemo.cs",
            [0, 1],
            "فقط `.NET SDK`، `Microsoft.AspNetCore.TestHost` و `xunit` (بدون Docker و دیتابیس؛ `TestServer` درخواست HTTP واقعی را درون حافظه شبیه‌سازی می‌کند)",
            "در `PaymentGatewaySwapDemo.BuildTestablePaymentApp` callback جایگزینی `configureTestServices` پیش از ثبت `AddSingleton<IExternalBankGateway, RealBankGateway>()` اجرا شده و حذف سرویس قبلی هم انجام نمی‌شود؛ پس از صدا زدن `/api/test-pay` کدام درگاه اجرا می‌شود (`REAL-HTTP-CHARGE` یا `FAKE-OK`)؟",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.Testing;

public interface IExternalBankGateway { string Charge(decimal amount); }
public sealed class RealBankGateway : IExternalBankGateway { public string Charge(decimal amount) => "REAL-HTTP-CHARGE"; }
public sealed class FakeBankGateway : IExternalBankGateway { public string Charge(decimal amount) => $"FAKE-OK:{amount}"; }

public static class PaymentGatewaySwapDemo
{
    public static WebApplication BuildTestablePaymentApp(Action<IServiceCollection>? configureTestServices = null)
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        configureTestServices?.Invoke(builder.Services);
        builder.Services.AddSingleton<IExternalBankGateway, RealBankGateway>();
        var app = builder.Build();
        app.MapPost("/api/test-pay", (IExternalBankGateway gw) => gw.Charge(150m));
        return app;
    }
}""",
            "ثبت اصلی `RealBankGateway` بعد از `configureTestServices` آمده و آخرین ثبت برنده می‌شود! پس باوجود ثبت `FakeBankGateway` همچنان درگاه واقعی بانکی (`REAL-HTTP-CHARGE`) صدا زده می‌شود.",
            "",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.Testing;

public interface IExternalBankGateway { string Charge(decimal amount); }
public sealed class RealBankGateway : IExternalBankGateway { public string Charge(decimal amount) => "REAL-HTTP-CHARGE"; }
public sealed class FakeBankGateway : IExternalBankGateway { public string Charge(decimal amount) => $"FAKE-OK:{amount}"; }

public static class PaymentGatewaySwapDemo
{
    public static WebApplication BuildTestablePaymentApp(Action<IServiceCollection>? configureTestServices = null)
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        builder.Services.AddSingleton<IExternalBankGateway, RealBankGateway>();
        configureTestServices?.Invoke(builder.Services);
        var app = builder.Build();
        app.MapPost("/api/test-pay", (IExternalBankGateway gw) => gw.Charge(150m));
        return app;
    }
}""",
            """using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using ShopCore.Api.Features.Orders.Testing;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Testing;

public sealed class RAJ22Lab01Tests
{
    [Fact]
    public async Task ConfigureTestServicesOverridesProductionGatewayAfterRegistration()
    {
        await using var app = PaymentGatewaySwapDemo.BuildTestablePaymentApp(services =>
        {
            services.RemoveAll<IExternalBankGateway>();
            services.AddSingleton<IExternalBankGateway, FakeBankGateway>();
        });
        await app.StartAsync();

        var res = await (await app.GetTestClient().PostAsync("/api/test-pay", null)).Content.ReadAsStringAsync();
        Assert.Equal("FAKE-OK:150", res);
    }
}""",
            initial_tests="""using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using ShopCore.Api.Features.Orders.Testing;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Testing;

public sealed class RAJ22Lab01InitialTests
{
    [Fact]
    public async Task RunningTestOverridesBeforeAppRegistrationsStillInvokesRealBankGateway()
    {
        await using var app = PaymentGatewaySwapDemo.BuildTestablePaymentApp(services =>
        {
            services.RemoveAll<IExternalBankGateway>();
            services.AddSingleton<IExternalBankGateway, FakeBankGateway>();
        });
        await app.StartAsync();

        var res = await (await app.GetTestClient().PostAsync("/api/test-pay", null)).Content.ReadAsStringAsync();
        Assert.Equal("REAL-HTTP-CHARGE", res);
    }
}""",
            investigate_steps=[
                "در `PaymentGatewaySwapDemo` ترتیب اجرای خط `configureTestServices?.Invoke(...)` نسبت به `AddSingleton<IExternalBankGateway, RealBankGateway>()` را دنبال کن؛ چرا در `WebApplicationFactory<T>` متد `ConfigureTestServices` پس از `Program.cs` اجرا می‌شود؟",
                "اگر در تست‌های یکپارچگی به‌جای دیتابیس واقعی (`Testcontainers PostgreSQL`) از `EF Core InMemory` استفاده کنی، کدام ویژگی‌های SQL (مثل قید `UNIQUE`، تراکنش و اجرای `ExecuteUpdateAsync`) تست نشده باقی می‌مانند؟",
            ],
            modify_task=(
                "در همان `PaymentGatewaySwapDemo.BuildTestablePaymentApp` فراخوانی `configureTestServices?.Invoke(builder.Services);` را به بعد از ثبت `RealBankGateway` منتقل کن تا `FakeBankGateway` جایگزین شود و `RAJ22Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Notifications/TestableSmsHost.cs` و تست `tests/ShopCore.Tests/Features/Notifications/TestableSmsHostTests.cs` را برای جایگزینی `ISmsSender` پس از ثبت اصلی بساز و با `dotnet test tests/ShopCore.Tests --filter TestableSmsHostTests` اجرا کن."
            ),
        ),
        make_lab(
            "RAJ22-LAB-02",
            "پیکربندی احراز هویت تست یکپارچگی در `IntegrationTestAuthHost`",
            "CrisisLab",
            "TechniqueVsWithout",
            18,
            2,
            "src/ShopCore.Api/Features/Orders/Testing/IntegrationTestAuthHandler.cs",
            [0, 1],
            "فقط `.NET SDK`، `Microsoft.AspNetCore.TestHost` و `xunit` (بدون Docker و دیتابیس؛ `TestServer` درخواست HTTP واقعی را درون حافظه شبیه‌سازی می‌کند)",
            "در `IntegrationTestAuthHost.BuildProtectedAppWithTestAuth` میدل‌ورها و محافظ دسترسی روی Endpoint `/api/int/whoami` فراخوانی نشده‌اند؛ درخواست ناشناس بدون هدر `X-Test-User` چه کد وضعیتی می‌دهد (`200` یا `401`)؟",
            """using System.Security.Claims;
using System.Text.Encodings.Web;
using Microsoft.AspNetCore.Authentication;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging;
using Microsoft.Extensions.Options;

namespace ShopCore.Api.Features.Orders.Testing;

public sealed class TestAuthHandler(
    IOptionsMonitor<AuthenticationSchemeOptions> options,
    ILoggerFactory logger,
    UrlEncoder encoder) : AuthenticationHandler<AuthenticationSchemeOptions>(options, logger, encoder)
{
    protected override Task<AuthenticateResult> HandleAuthenticateAsync()
    {
        if (!Request.Headers.TryGetValue("X-Test-User", out var uid) || string.IsNullOrWhiteSpace(uid))
            return Task.FromResult(AuthenticateResult.NoResult());

        var identity = new ClaimsIdentity([new Claim(ClaimTypes.NameIdentifier, uid.ToString())], Scheme.Name);
        return Task.FromResult(AuthenticateResult.Success(new AuthenticationTicket(new ClaimsPrincipal(identity), Scheme.Name)));
    }
}

public static class IntegrationTestAuthHost
{
    public static WebApplication BuildProtectedAppWithTestAuth()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        builder.Services.AddAuthentication("Test")
            .AddScheme<AuthenticationSchemeOptions, TestAuthHandler>("Test", _ => { });
        builder.Services.AddAuthorization();

        var app = builder.Build();
        app.MapGet("/api/int/whoami", (ClaimsPrincipal user) =>
            TypedResults.Ok(new { uid = user.FindFirstValue(ClaimTypes.NameIdentifier) }));
        return app;
    }
}""",
            "حذف `.RequireAuthorization()` برای عبور راحت تست‌ها باعث می‌شود درخواست ناشناس هم `200 OK` بگیرد (`uid = null`) و تست هرگز باگ‌های واقعی `401`/`403` را شکار نکند!",
            "",
            """using System.Security.Claims;
using System.Text.Encodings.Web;
using Microsoft.AspNetCore.Authentication;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging;
using Microsoft.Extensions.Options;

namespace ShopCore.Api.Features.Orders.Testing;

public sealed class TestAuthHandler(
    IOptionsMonitor<AuthenticationSchemeOptions> options,
    ILoggerFactory logger,
    UrlEncoder encoder) : AuthenticationHandler<AuthenticationSchemeOptions>(options, logger, encoder)
{
    protected override Task<AuthenticateResult> HandleAuthenticateAsync()
    {
        if (!Request.Headers.TryGetValue("X-Test-User", out var uid) || string.IsNullOrWhiteSpace(uid))
            return Task.FromResult(AuthenticateResult.NoResult());

        var identity = new ClaimsIdentity([new Claim(ClaimTypes.NameIdentifier, uid.ToString())], Scheme.Name);
        return Task.FromResult(AuthenticateResult.Success(new AuthenticationTicket(new ClaimsPrincipal(identity), Scheme.Name)));
    }
}

public static class IntegrationTestAuthHost
{
    public static WebApplication BuildProtectedAppWithTestAuth()
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        builder.Services.AddAuthentication("Test")
            .AddScheme<AuthenticationSchemeOptions, TestAuthHandler>("Test", _ => { });
        builder.Services.AddAuthorization();

        var app = builder.Build();
        app.UseAuthentication();
        app.UseAuthorization();
        app.MapGet("/api/int/whoami", (ClaimsPrincipal user) =>
            TypedResults.Ok(new { uid = user.FindFirstValue(ClaimTypes.NameIdentifier) }))
            .RequireAuthorization();
        return app;
    }
}""",
            """using System.Net;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Testing;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Testing;

public sealed class RAJ22Lab02Tests
{
    [Fact]
    public async Task TestAuthMiddlewareExercisesReal401And200AuthorizationPipeline()
    {
        await using var app = IntegrationTestAuthHost.BuildProtectedAppWithTestAuth();
        await app.StartAsync();
        var client = app.GetTestClient();

        Assert.Equal(HttpStatusCode.Unauthorized, (await client.GetAsync("/api/int/whoami")).StatusCode);

        var authed = new HttpRequestMessage(HttpMethod.Get, "/api/int/whoami");
        authed.Headers.Add("X-Test-User", "ali-77");
        var okResp = await client.SendAsync(authed);
        Assert.Equal(HttpStatusCode.OK, okResp.StatusCode);
        Assert.Contains("ali-77", await okResp.Content.ReadAsStringAsync());
    }
}""",
            initial_tests="""using System.Net;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Testing;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Testing;

public sealed class RAJ22Lab02InitialTests
{
    [Fact]
    public async Task OmittingAuthorizationAllowsAnonymousCallerWith200()
    {
        await using var app = IntegrationTestAuthHost.BuildProtectedAppWithTestAuth();
        await app.StartAsync();

        var anon = await app.GetTestClient().GetAsync("/api/int/whoami");
        Assert.Equal(HttpStatusCode.OK, anon.StatusCode);
    }
}""",
            investigate_steps=[
                "در `TestAuthHandler` وقتی هدر `X-Test-User` غایب است مقدار `AuthenticateResult.NoResult()` برگردان و کنار یک مسیر `[AllowAnonymous]` تست کن تا ببینی هم سناریوی `401` بی‌توکن و هم `200` آزمایشی چطور هم‌زمان آزمایش می‌شوند.",
                "ببین اگر در خط لوله فقط `UseAuthorization()` بگذاری و `UseAuthentication()` را فراموش کنی، مقدار `ClaimsPrincipal.Identity` در Endpoint چه وضعیتی پیدا می‌کند؟",
            ],
            modify_task=(
                "در همان `IntegrationTestAuthHost.BuildProtectedAppWithTestAuth` دو میدل‌ور `UseAuthentication()`، `UseAuthorization()` و متد `.RequireAuthorization()` را برقرار کن تا کلاینت بی‌توکن `401` و کلاینت دارای `X-Test-User` کد `200` بگیرد (`RAJ22Lab02Tests` سبز شود)."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Admin/AdminStatsTestAuthHost.cs` و تست `tests/ShopCore.Tests/Features/Admin/AdminStatsTestAuthHostTests.cs` را با هدر `X-Test-Role` برای تفکیک `200` ادمین از `403` کاربر عادی بساز و با `dotnet test tests/ShopCore.Tests --filter AdminStatsTestAuthHostTests` تست کن."
            ),
            failure_mode="برداشتن `[Authorize]` از Endpoint در تست یا جایگزینی تمام دیتابیس و احراز هویت با `InMemory` ساده‌انگارانه.",
            tradeoff="ترکیب `TestAuthHandler` + `Testcontainers PostgreSQL` کل چرخهٔ HTTP تا SQL را واقعی و قابل اعتماد نگه می‌دارد.",
        ),
    ],
    "RAJ23": [
        make_lab(
            "RAJ23-LAB-01",
            "جداسازی مسیرهای سلامت در `SplitHealthEndpoints`",
            "MicroLab",
            "BugAndFix",
            12,
            1,
            "src/ShopCore.Api/Features/Orders/Observability/SplitHealthEndpoints.cs",
            [0],
            "فقط `.NET SDK`، `Microsoft.Extensions.Diagnostics.HealthChecks`، `Microsoft.AspNetCore.TestHost` و `xunit` (بدون Docker؛ `TestServer` درخواست HTTP واقعی را درون حافظه شبیه‌سازی می‌کند)",
            "در `SplitHealthEndpoints.BuildHealthSplitApp` هر دو مسیر `/health/live` و `/health/ready` بدون فیلتر Predicate ثبت شده‌اند؛ اگر دیتابیس موقتاً قطع شود (`isDatabaseUp() == false`)، مسیر `/health/live` چه کد وضعیتی می‌دهد (`200` یا `503`)؟",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Diagnostics.HealthChecks;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Diagnostics.HealthChecks;

namespace ShopCore.Api.Features.Orders.Observability;

public static class SplitHealthEndpoints
{
    public static WebApplication BuildHealthSplitApp(Func<bool> isDatabaseUp)
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        builder.Services.AddHealthChecks()
            .AddCheck("self", () => HealthCheckResult.Healthy(), tags: ["live"])
            .AddCheck("postgres", () => isDatabaseUp() ? HealthCheckResult.Healthy() : HealthCheckResult.Unhealthy("DB unreachable"), tags: ["ready"]);

        var app = builder.Build();
        app.MapHealthChecks("/health/live");
        app.MapHealthChecks("/health/ready", new HealthCheckOptions { Predicate = r => r.Tags.Contains("ready") });
        return app;
    }
}""",
            "وقتی `/health/live` تمام چک‌ها را (از جمله `postgres`) اجرا می‌کند، هنگام افت کوتاه دیتابیس کد `503` می‌دهد و Kubernetes پادهای سالم اپلیکیشن را پشت‌سرهم Kill و ری‌استارت می‌کند (`Cascading Restart Storm`)!",
            "",
            """using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Diagnostics.HealthChecks;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Diagnostics.HealthChecks;

namespace ShopCore.Api.Features.Orders.Observability;

public static class SplitHealthEndpoints
{
    public static WebApplication BuildHealthSplitApp(Func<bool> isDatabaseUp)
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        builder.Services.AddHealthChecks()
            .AddCheck("self", () => HealthCheckResult.Healthy(), tags: ["live"])
            .AddCheck("postgres", () => isDatabaseUp() ? HealthCheckResult.Healthy() : HealthCheckResult.Unhealthy("DB unreachable"), tags: ["ready"]);

        var app = builder.Build();
        app.MapHealthChecks("/health/live", new HealthCheckOptions { Predicate = r => r.Tags.Contains("live") });
        app.MapHealthChecks("/health/ready", new HealthCheckOptions { Predicate = r => r.Tags.Contains("ready") });
        return app;
    }
}""",
            """using System.Net;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Observability;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Observability;

public sealed class RAJ23Lab01Tests
{
    [Fact]
    public async Task LivenessStays200WhenDbDown_WhileReadinessDropsTo503()
    {
        bool dbUp = false;
        await using var app = SplitHealthEndpoints.BuildHealthSplitApp(() => dbUp);
        await app.StartAsync();
        var client = app.GetTestClient();

        Assert.Equal(HttpStatusCode.OK, (await client.GetAsync("/health/live")).StatusCode);
        Assert.Equal(HttpStatusCode.ServiceUnavailable, (await client.GetAsync("/health/ready")).StatusCode);

        dbUp = true;
        Assert.Equal(HttpStatusCode.OK, (await client.GetAsync("/health/ready")).StatusCode);
    }
}""",
            initial_tests="""using System.Net;
using Microsoft.AspNetCore.TestHost;
using ShopCore.Api.Features.Orders.Observability;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Observability;

public sealed class RAJ23Lab01InitialTests
{
    [Fact]
    public async Task UnfilteredLiveEndpointDropsTo503WhenDatabaseIsDown()
    {
        await using var app = SplitHealthEndpoints.BuildHealthSplitApp(() => false);
        await app.StartAsync();

        var live = await app.GetTestClient().GetAsync("/health/live");
        Assert.Equal(HttpStatusCode.ServiceUnavailable, live.StatusCode);
    }
}""",
            investigate_steps=[
                "در `RAJ23Lab01InitialTests` زمانی که `isDatabaseUp` برابر `false` است، خروجی دو مسیر `/health/ready` (`503` خروج موقت پاد از ترافیک) و `/health/live` (ری‌استارت مداوم کانتینر در Kubernetes) را اجرا و ثبت کن.",
                "بدنهٔ پیش‌فرض `/health/ready` در صورت تنظیم نادرست جزئیات یا نوشتن Writer سفارشی اگر پیام خطای DB را چاپ کند، چه اطلاعات حساسی می‌تواند افشا شود؟",
            ],
            modify_task=(
                "در همان `SplitHealthEndpoints.BuildHealthSplitApp` به `app.MapHealthChecks(\"/health/live\", ...)` گزینهٔ `new HealthCheckOptions { Predicate = r => r.Tags.Contains(\"live\") }` بده تا قطع DB روی Liveness اثر نگذارد و `RAJ23Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Observability/CatalogHealthEndpoints.cs` و تست `tests/ShopCore.Tests/Features/Observability/CatalogHealthEndpointsTests.cs` را با تفکیک تگ‌های `live` و `ready` (چک `postgres` و `redis`) بساز و با `dotnet test tests/ShopCore.Tests --filter CatalogHealthEndpointsTests` تست کن."
            ),
        ),
        make_lab(
            "RAJ23-LAB-03",
            "اعتماد به هدر `X-Forwarded-For` در `ForwardedProxyResolver`",
            "CrisisLab",
            "BugAndFix",
            15,
            2,
            "src/ShopCore.Api/Features/Orders/Observability/ForwardedProxyResolver.cs",
            [0],
            "فقط `.NET SDK`، `Microsoft.AspNetCore.HttpOverrides` و `xunit` (بدون Docker و دیتابیس)",
            "در `ForwardedProxyResolver.ResolveClientIp` اگر کلاینت مستقیم از `198.51.100.7` (خارج از `knownProxies`) وصل شود یا پشت پروکسی هدر جعلی `\"1.2.3.4, 203.0.113.9\"` بفرستد، خروجی متد فعلی چیست؟",
            """using System.Net;

namespace ShopCore.Api.Features.Orders.Observability;

public static class ForwardedProxyResolver
{
    public static string ResolveClientIp(IPAddress remoteIp, string? xForwardedForHeader, IReadOnlySet<IPAddress> knownProxies)
    {
        if (string.IsNullOrWhiteSpace(xForwardedForHeader) || knownProxies.Count < 0)
            return remoteIp.ToString();

        return xForwardedForHeader.Split(',')[0].Trim();
    }
}""",
            "اولاً پذیرش `X-Forwarded-For` از IP نامعتبر امکان جعل مستقیم می‌دهد؛ ثانیاً برداشتن عنصر اول (`Split(',')[0]`) حتی پشت پروکسیِ مجاز هم فریب رشتهٔ جعلی سمت چپ را می‌خورد و باید از راست به چپ پوستهٔ `knownProxies` را کند!",
            "",
            """using System.Net;

namespace ShopCore.Api.Features.Orders.Observability;

public static class ForwardedProxyResolver
{
    public static string ResolveClientIp(IPAddress remoteIp, string? xForwardedForHeader, IReadOnlySet<IPAddress> knownProxies)
    {
        if (!knownProxies.Contains(remoteIp) || string.IsNullOrWhiteSpace(xForwardedForHeader))
            return remoteIp.ToString();

        string[] hops = xForwardedForHeader.Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries);
        for (int i = hops.Length - 1; i >= 0; i--)
        {
            if (!IPAddress.TryParse(hops[i], out var hopIp) || !knownProxies.Contains(hopIp))
                return hops[i];
        }

        return remoteIp.ToString();
    }
}""",
            """using System.Net;
using ShopCore.Api.Features.Orders.Observability;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Observability;

public sealed class RAJ23Lab03Tests
{
    [Fact]
    public void ProxyResolverIgnoresUntrustedRemotesAndPeelsTrustedHopsRightToLeft()
    {
        var trusted = new HashSet<IPAddress> { IPAddress.Parse("10.0.0.5"), IPAddress.Parse("10.0.0.6") };

        string fromAttacker = ForwardedProxyResolver.ResolveClientIp(IPAddress.Parse("198.51.100.7"), "1.2.3.4", trusted);
        Assert.Equal("198.51.100.7", fromAttacker);

        string spoofedThroughProxy = ForwardedProxyResolver.ResolveClientIp(IPAddress.Parse("10.0.0.5"), "1.2.3.4, 203.0.113.9", trusted);
        Assert.Equal("203.0.113.9", spoofedThroughProxy);

        string chainedProxies = ForwardedProxyResolver.ResolveClientIp(IPAddress.Parse("10.0.0.5"), "1.2.3.4, 203.0.113.9, 10.0.0.6", trusted);
        Assert.Equal("203.0.113.9", chainedProxies);
    }
}""",
            initial_tests="""using System.Net;
using ShopCore.Api.Features.Orders.Observability;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Observability;

public sealed class RAJ23Lab03InitialTests
{
    [Fact]
    public void TrustingLeftmostSplitAcceptsSpoofedXForwardedForFromAttacker()
    {
        var trusted = new HashSet<IPAddress> { IPAddress.Parse("10.0.0.5") };
        string directSpoof = ForwardedProxyResolver.ResolveClientIp(IPAddress.Parse("198.51.100.7"), "1.2.3.4", trusted);
        Assert.Equal("1.2.3.4", directSpoof);

        string leftmostSpoof = ForwardedProxyResolver.ResolveClientIp(IPAddress.Parse("10.0.0.5"), "1.2.3.4, 203.0.113.9", trusted);
        Assert.Equal("1.2.3.4", leftmostSpoof);
    }
}""",
            investigate_steps=[
                "در `RAJ23Lab03InitialTests` ببین چطور حتی وقتی درخواست از پروکسی مجاز `10.0.0.5` می‌آید، کلاینت می‌تواند هدر اولیه `X-Forwarded-For: 1.2.3.4` بفرستد و پروکسی IP واقعی را سمت راست می‌افزاید (`\"1.2.3.4, 203.0.113.9\"`)؛ با پیمایش از چپ یا راست کدام IP واقعی است؟",
                "در تنظیمات واقعی ASP.NET Core (`UseForwardedHeaders`) بررسی کن رهاکردن `KnownProxies.Clear()` و بالا بردن بی‌پایان `ForwardLimit` چطور به حملهٔ جعل IP کمک می‌کند.",
            ],
            modify_task=(
                "در همان `ForwardedProxyResolver.ResolveClientIp` پیش از خواندن هدر عضویت `remoteIp` در `knownProxies` را چک کن و آرایهٔ هدر را از راست به چپ پیمایش کرده اولین IP خارج از `knownProxies` (شبیه رفتار `UseForwardedHeaders` با `ForwardLimit` و `KnownProxies`) را برگردان تا `RAJ23Lab03Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Observability/TrustedProxyNetworkResolver.cs` و تست `tests/ShopCore.Tests/Features/Observability/TrustedProxyNetworkResolverTests.cs` را برای پیمایش راست‌به‌چپ پروکسی‌های مجاز و رد درخواست غیرمجاز بساز و با `dotnet test tests/ShopCore.Tests --filter TrustedProxyNetworkResolverTests` حملهٔ جعل هدر را تست کن."
            ),
            failure_mode="فراخوانی `opts.KnownProxies.Clear()` و `opts.KnownIPNetworks.Clear()` روی سرویس عمومی یا خواندن عنصر اول `Split(',')[0]` به جای پیمایش راست‌به‌چپ.",
            tradeoff="محدودکردن `KnownProxies` همراه با `ForwardLimit` و کندن hopها از راست، امنیت Rate Limiting و لاگ IP را حفظ می‌کند.",
        ),
        make_lab(
            "RAJ23-LAB-02",
            "نرمال‌سازی مسیر در برچسب متریک در `OrderMetricsTagging`",
            "MicroLab",
            "BugAndFix",
            12,
            3,
            "src/ShopCore.Api/Features/Orders/Observability/OrderMetricsTagging.cs",
            [1],
            "فقط `.NET SDK` (`System.Diagnostics.Metrics` و `System.Text.RegularExpressions`) و `xunit` (بدون Docker)",
            "در `OrderMetricsTagging.NormalizeRouteTemplate` اگر مسیر ورودی `\"/api/orders/98412/items\"` ارسال شود، برچسب متریک ثبت‌شده در پیاده‌سازی فعلی چه رشته‌ای می‌شود (`\"/api/orders/98412/items\"` یا `\"/api/orders/{id}/items\"`)؟",
            """using System.Diagnostics.Metrics;

namespace ShopCore.Api.Features.Orders.Observability;

public static partial class OrderMetricsTagging
{
    private static readonly Meter OrderMeter = new("ShopCore.Api.Orders");
    private static readonly Counter<long> RequestCounter = OrderMeter.CreateCounter<long>("shopcore_requests_total");

    public static string NormalizeRouteTemplate(string rawPath) => rawPath;

    public static void RecordLowCardinalityMetric(string rawPath)
        => RequestCounter.Add(1, new KeyValuePair<string, object?>("route", NormalizeRouteTemplate(rawPath)));
}""",
            "ثبت شناسه‌های یکتا مثل `98412` یا GUID در برچسب متریک باعث تکثیر میلیون‌ها Time Series (`High Cardinality`) و سرریز رم سرور مانیتورینگ (Prometheus) می‌شود!",
            "",
            """using System.Diagnostics.Metrics;
using System.Text.RegularExpressions;

namespace ShopCore.Api.Features.Orders.Observability;

public static partial class OrderMetricsTagging
{
    private static readonly Meter OrderMeter = new("ShopCore.Api.Orders");
    private static readonly Counter<long> RequestCounter = OrderMeter.CreateCounter<long>("shopcore_requests_total");

    [GeneratedRegex(@"/(?:\\d+|[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})(?=/|$)")]
    private static partial Regex DynamicIdSegment();

    public static string NormalizeRouteTemplate(string rawPath)
        => DynamicIdSegment().Replace(rawPath, "/{id}");

    public static void RecordLowCardinalityMetric(string rawPath)
        => RequestCounter.Add(1, new KeyValuePair<string, object?>("route", NormalizeRouteTemplate(rawPath)));
}""",
            """using ShopCore.Api.Features.Orders.Observability;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Observability;

public sealed class RAJ23Lab02Tests
{
    [Fact]
    public void RouteTemplateNormalizationBoundsCardinalityAcrossNumericAndGuidIds()
    {
        Assert.Equal("/api/orders/{id}/items", OrderMetricsTagging.NormalizeRouteTemplate("/api/orders/98412/items"));
        Assert.Equal("/api/orders/{id}", OrderMetricsTagging.NormalizeRouteTemplate($"/api/orders/{Guid.NewGuid()}"));
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.Observability;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Observability;

public sealed class RAJ23Lab02InitialTests
{
    [Fact]
    public void UnnormalizedRawPathLeaksUniqueOrderIdIntoMetricLabel()
    {
        string raw = OrderMetricsTagging.NormalizeRouteTemplate("/api/orders/98412/items");
        Assert.Equal("/api/orders/98412/items", raw);
    }
}""",
            investigate_steps=[
                "در `OrderMetricsTagging` هزار مسیر با شناسه‌های متغیر از `NormalizeRouteTemplate` عبور بده و تعداد رشته‌های متمایز را چاپ کن تا ببینی چرا جای `OrderId` در `Logs` و `OpenTelemetry Traces` است، نه Tag متریک Prometheus.",
                "ببین اگر در برنامه مسیرهای داینامیک یا پروکسی بدون الگوی مسیر ثابت داشته باشی، چطور جایگزینی اعداد و GUIDها با `/{id}` تعداد کل برچسب‌ها را به تعداد اندپوینت‌ها محدود می‌کند.",
            ],
            modify_task=(
                "در همان `OrderMetricsTagging` متد `[GeneratedRegex]` را برای جایگزینی بخش‌های عددی و GUID با `/{id}` در `NormalizeRouteTemplate` پیاده کن تا `RAJ23Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Observability/CatalogMetricsRouteNormalizer.cs` و تست `tests/ShopCore.Tests/Features/Observability/CatalogMetricsRouteNormalizerTests.cs` را برای جایگزینی اعداد و GUIDها با `/{id}` و دسته‌بندی `\"4xx\"`/`\"5xx\"` بساز و با `dotnet test tests/ShopCore.Tests --filter CatalogMetricsRouteNormalizerTests` اجرا کن."
            ),
        ),
    ],
    "RAJ24": [
        make_lab(
            "RAJ24-LAB-02",
            "محدودسازی عمق و بودجهٔ کوئری در `GraphDepthGuard`",
            "MicroLab",
            "BugAndFix",
            12,
            1,
            "src/ShopCore.Api/Features/Orders/Production/GraphDepthGuard.cs",
            [0],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `GraphDepthGuard.ValidateQuery` یک کوئری GraphQL تودرتو با عمق ۶ آکولاد و پارامتر پیش‌فرض `maxDepth = 4` بررسی می‌شود؛ خروجی متد فعلی چیست (`true` یا `false`)؟",
            """namespace ShopCore.Api.Features.Orders.Production;

public static class GraphDepthGuard
{
    public static bool ValidateQuery(string query, int maxDepth = 4, int maxFields = 25)
    {
        if (string.IsNullOrWhiteSpace(query) || maxDepth < 0 || maxFields < 0)
            return false;

        int depth = 0;
        int deepest = 0;
        foreach (char ch in query)
        {
            if (ch == '{') { depth++; deepest = Math.Max(deepest, depth); }
            else if (ch == '}') { depth--; if (depth < 0) return false; }
        }
        return depth == 0 && deepest >= 1;
    }
}""",
            "نبود محدودیت سقف عمق (`maxDepth = 4`) و بودجهٔ تعداد فیلدها (`maxFields = 25`) اجازه می‌دهد یک کوئری بازگشتی عمیق یا صدها لیست موازی در عمق ۱، کل CPU و دیتابیس را قفل کند (`Query Complexity DoS`).",
            "",
            """namespace ShopCore.Api.Features.Orders.Production;

public static class GraphDepthGuard
{
    public static bool ValidateQuery(string query, int maxDepth = 4, int maxFields = 25)
    {
        if (string.IsNullOrWhiteSpace(query) || maxDepth < 1 || maxFields < 1)
            return false;

        int depth = 0;
        int deepest = 0;
        int fields = 0;
        bool inToken = false;

        foreach (char ch in query)
        {
            if (ch == '{')
            {
                inToken = false;
                depth++;
                if (depth > maxDepth) return false;
                if (depth > deepest) deepest = depth;
            }
            else if (ch == '}')
            {
                inToken = false;
                depth--;
                if (depth < 0) return false;
            }
            else if (char.IsLetterOrDigit(ch) || ch == '_')
            {
                if (!inToken)
                {
                    fields++;
                    if (fields > maxFields) return false;
                    inToken = true;
                }
            }
            else
            {
                inToken = false;
            }
        }

        return depth == 0 && deepest >= 1;
    }
}""",
            """using ShopCore.Api.Features.Orders.Production;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Production;

public sealed class RAJ24Lab02Tests
{
    [Fact]
    public void QueryGuardRejectsExcessiveNestingTooManyFieldsAndUnbalancedBraces()
    {
        Assert.False(GraphDepthGuard.ValidateQuery("{ a { b { c { d { e } } } } }", maxDepth: 4, maxFields: 25));

        string wide = "{ " + string.Join(" ", Enumerable.Range(1, 30).Select(i => $"f{i}")) + " }";
        Assert.False(GraphDepthGuard.ValidateQuery(wide, maxDepth: 4, maxFields: 25));

        Assert.False(GraphDepthGuard.ValidateQuery("{ user { id ", maxDepth: 4, maxFields: 25));
        Assert.True(GraphDepthGuard.ValidateQuery("{ user { id orders { total } } }", maxDepth: 4, maxFields: 25));
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.Production;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Production;

public sealed class RAJ24Lab02InitialTests
{
    [Fact]
    public void UnboundedParserAllowsDeeplyNestedAndWideGraphQueries()
    {
        Assert.True(GraphDepthGuard.ValidateQuery("{ a { b { c { d { e { f } } } } } }", maxDepth: 4, maxFields: 25));
        string wide = "{ " + string.Join(" ", Enumerable.Range(1, 30).Select(i => $"f{i}")) + " }";
        Assert.True(GraphDepthGuard.ValidateQuery(wide, maxDepth: 4, maxFields: 25));
    }
}""",
            investigate_steps=[
                "در `RAJ24Lab02InitialTests` ببین چطور حتی اگر عمق را به `4` محدود کنیم ولی تعداد فیلدهای هم‌عرض را نشماریم، کوئری `wide` با عمق `1` و ۳۰ فیلد همچنان عبور می‌کند؛ هر فیلد لیست‌دار چه هزینه‌ای روی CPU می‌گذارد؟",
                "کوئری ناقص `\"{ user { id \"` را به متد بده تا نحوهٔ تشخیص عدم توازن آکولادهای باز و بسته (`depth != 0`) را ببینی.",
            ],
            modify_task=(
                "در همان `GraphDepthGuard.ValidateQuery` هنگام پارس رشته، هم سقف تو در تویی (`maxDepth`) و هم تعداد کل فیلدهای نام‌گذاری‌شده (`maxFields`) را علاوه بر توازن آکولادها محدود کن تا کوئری‌های خیلی عمیق یا خیلی پهن رد شوند و `RAJ24Lab02Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Production/GraphComplexityBudgetGuard.cs` و تست `tests/ShopCore.Tests/Features/Production/GraphComplexityBudgetGuardTests.cs` را با حداکثر عمق `4` و سقف هزینهٔ `25` فیلد بساز و با `dotnet test tests/ShopCore.Tests --filter GraphComplexityBudgetGuardTests` تست کن."
            ),
        ),
        make_lab(
            "RAJ24-LAB-03",
            "تعداد رفت‌وبرگشت واکشی کاربر در `UserBatchDataLoader`",
            "CrisisLab",
            "TechniqueVsWithout",
            16,
            2,
            "src/ShopCore.Api/Features/Orders/Production/UserBatchDataLoader.cs",
            [0],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `UserBatchDataLoader.LoadMany` برای هر شناسه‌ای یک بار `batchFetcher([id])` درون حلقه صدا زده می‌شود؛ برای ۶ شناسه `[1, 2, 1, 3, 2, 4]` چند رفت‌وبرگشت (`BatchRoundTrips`) به دیتابیس انجام می‌شود (`1` یا `6`)؟",
            """namespace ShopCore.Api.Features.Orders.Production;

public sealed class UserBatchDataLoader(Func<IReadOnlyCollection<int>, IDictionary<int, string>> batchFetcher)
{
    public int BatchRoundTrips { get; private set; }

    public IReadOnlyDictionary<int, string> LoadMany(IEnumerable<int> userIds)
    {
        var map = new Dictionary<int, string>();
        foreach (int id in userIds)
        {
            BatchRoundTrips++;
            foreach (var kv in batchFetcher([id]))
                map[kv.Key] = kv.Value;
        }
        return map;
    }
}""",
            "فراخوانی تک‌به‌تک درون حلقه باعث ارسال ۶ کوئری جداگانه (`N+1` حتی با شناسه‌های تکراری `1` و `2`) به جای یک کوئری تجمیعی `WHERE id IN (1, 2, 3, 4)` می‌شود!",
            "",
            """namespace ShopCore.Api.Features.Orders.Production;

public sealed class UserBatchDataLoader(Func<IReadOnlyCollection<int>, IDictionary<int, string>> batchFetcher)
{
    public int BatchRoundTrips { get; private set; }

    public IReadOnlyDictionary<int, string> LoadMany(IEnumerable<int> userIds)
    {
        int[] distinct = userIds.Distinct().ToArray();
        if (distinct.Length == 0) return new Dictionary<int, string>();
        BatchRoundTrips++;
        var map = batchFetcher(distinct);
        return new Dictionary<int, string>(map);
    }
}""",
            """using ShopCore.Api.Features.Orders.Production;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Production;

public sealed class RAJ24Lab03Tests
{
    [Fact]
    public void DataLoaderDeduplicatesAndResolvesAllUsersInOneBatchRoundTrip()
    {
        var loader = new UserBatchDataLoader(ids => ids.ToDictionary(id => id, id => $"User-{id}"));
        var users = loader.LoadMany([1, 2, 1, 3, 2, 4]);

        Assert.Equal(1, loader.BatchRoundTrips);
        Assert.Equal("User-3", users[3]);
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.Production;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Production;

public sealed class RAJ24Lab03InitialTests
{
    [Fact]
    public void PerItemFetcherTriggersSixRoundTripsForSixIds()
    {
        var loader = new UserBatchDataLoader(ids => ids.ToDictionary(id => id, id => $"User-{id}"));
        var users = loader.LoadMany([1, 2, 1, 3, 2, 4]);

        Assert.Equal(6, loader.BatchRoundTrips);
        Assert.Equal("User-3", users[3]);
    }
}""",
            investigate_steps=[
                "ببین روی آرایهٔ `[1, 2, 1, 3, 2, 4]` چند شناسهٔ تکراری وجود دارد و چه اتفاقی می‌افتد اگر روی ورودی خالی `[]` بدون شرط خروج زودهنگام متد `batchFetcher` صدا زده شود؟",
                "در زمان استقرار نسخهٔ جدید سرویس (`Graceful Shutdown`)، توقف ناگهانی کانتینر در برابر اتصال عملیات طولانی به `ApplicationStopping` چه اثری بر درخواست‌های در حال اجرای GraphQL/REST می‌گذارد؟",
            ],
            modify_task=(
                "در همان `UserBatchDataLoader.LoadMany` شناسه‌های تکراری را حذف کن، در صورت خالی بودن ورودی بدون فراخوانی منبع داده خروجی خالی برگردان و همهٔ شناسه‌های یکتا را در یک رفت‌وبرگشت تکی (`BatchRoundTrips == 1`) واکشی کن تا `RAJ24Lab03Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Catalog/ProductPriceBatchLoader.cs` و تست `tests/ShopCore.Tests/Features/Catalog/ProductPriceBatchLoaderTests.cs` را برای حذف تکرار و واکشی در `1` رفت‌وبرگشت بساز و با `dotnet test tests/ShopCore.Tests --filter ProductPriceBatchLoaderTests` تأیید کن."
            ),
            failure_mode="رهاکردن Resolverهای GraphQL بدون `DataLoader` یا بستن سرور در لحظهٔ استقرار جدید بدون `Graceful Shutdown` و `RequestTimeouts`.",
            tradeoff="الگوی `DataLoader` سادگی مدل رابطه‌ای GraphQL را حفظ کرده و هم‌زمان جلوی افت کارایی N+1 روی PostgreSQL را می‌گیرد.",
        ),
        make_lab(
            "RAJ24-LAB-01",
            "شرایط مجاز فشرده‌سازی پاسخ در `HttpCompressionPolicy`",
            "MicroLab",
            "ComparisonXY",
            12,
            3,
            "src/ShopCore.Api/Features/Orders/Production/HttpCompressionPolicy.cs",
            [1],
            "فقط `.NET SDK` و `xunit` (بدون Docker و دیتابیس)",
            "در `HttpCompressionPolicy.SelectEncoding` با ورودی پاسخ JSON حاوی توکن (`containsSecretOrCsrfToken: true`) و هدر `\"br, gzip\"`، متد چه مقدار رشته‌ای برمی‌گرداند (`\"br\"` یا `null`)؟",
            """namespace ShopCore.Api.Features.Orders.Production;

public static class HttpCompressionPolicy
{
    public static string? SelectEncoding(string contentType, bool containsSecretOrCsrfToken, string? acceptEncodingHeader)
    {
        if (string.IsNullOrWhiteSpace(acceptEncodingHeader) ||
            (string.IsNullOrWhiteSpace(contentType) && containsSecretOrCsrfToken))
            return null;

        if (acceptEncodingHeader.Contains("br", StringComparison.OrdinalIgnoreCase))
            return "br";

        return acceptEncodingHeader.Contains("gzip", StringComparison.OrdinalIgnoreCase) ? "gzip" : null;
    }
}""",
            "فشرده‌سازی `br`/`gzip` روی HTTPS وقتی ورودی کاربر کنار راز یا توکن CSRF باشد، امکان حملهٔ Side-Channel طول بسته (`BREACH`) را می‌سازد و فشرده‌کردن `image/png` یا `application/zip` فقط CPU هدر می‌دهد.",
            "",
            """namespace ShopCore.Api.Features.Orders.Production;

public static class HttpCompressionPolicy
{
    public static string? SelectEncoding(string contentType, bool containsSecretOrCsrfToken, string? acceptEncodingHeader)
    {
        if (containsSecretOrCsrfToken || string.IsNullOrWhiteSpace(acceptEncodingHeader))
            return null;

        if (contentType.StartsWith("image/", StringComparison.OrdinalIgnoreCase) ||
            contentType.Equals("application/zip", StringComparison.OrdinalIgnoreCase))
            return null;

        bool compressibleMime =
            contentType.StartsWith("application/json", StringComparison.OrdinalIgnoreCase) ||
            contentType.StartsWith("text/", StringComparison.OrdinalIgnoreCase);

        if (!compressibleMime)
            return null;

        if (acceptEncodingHeader.Contains("br", StringComparison.OrdinalIgnoreCase))
            return "br";

        return acceptEncodingHeader.Contains("gzip", StringComparison.OrdinalIgnoreCase) ? "gzip" : null;
    }
}""",
            """using ShopCore.Api.Features.Orders.Production;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Production;

public sealed class RAJ24Lab01Tests
{
    [Fact]
    public void CompressionPolicyBlocksSecretsAndBinaryPayloadsWhileChoosingBrotliOrGzipForJson()
    {
        Assert.Null(HttpCompressionPolicy.SelectEncoding("application/json", containsSecretOrCsrfToken: true, "br, gzip"));
        Assert.Null(HttpCompressionPolicy.SelectEncoding("image/png", containsSecretOrCsrfToken: false, "br, gzip"));
        Assert.Equal("br", HttpCompressionPolicy.SelectEncoding("application/json", containsSecretOrCsrfToken: false, "br, gzip"));
        Assert.Equal("gzip", HttpCompressionPolicy.SelectEncoding("text/plain", containsSecretOrCsrfToken: false, "gzip"));
    }
}""",
            initial_tests="""using ShopCore.Api.Features.Orders.Production;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Production;

public sealed class RAJ24Lab01InitialTests
{
    [Fact]
    public void BlindCompressionReturnsBrotliEvenWithSecretsAndImages()
    {
        Assert.Equal("br", HttpCompressionPolicy.SelectEncoding("application/json", containsSecretOrCsrfToken: true, "br, gzip"));
        Assert.Equal("br", HttpCompressionPolicy.SelectEncoding("image/png", containsSecretOrCsrfToken: false, "br, gzip"));
    }
}""",
            investigate_steps=[
                "در `RAJ24Lab01InitialTests` پاسخ JSON حاوی توکن و سپس پاسخ `image/png` را تست کن و ببین باوجود رمزنگاری HTTPS چطور اندازهٔ متفاوت خروجی در حملهٔ `BREACH` امکان حدس بایت‌به‌بایت توکن را می‌دهد.",
                "ببین فشرده‌کردن دوبارهٔ فایل‌های `image/png` یا `application/zip` به حجمشان کمک می‌کند یا فقط CPU سرور را هدر می‌دهد؟",
            ],
            modify_task=(
                "در همان `HttpCompressionPolicy.SelectEncoding` پاسخ‌های دارای راز/توکن و نوع‌های باینری (`image/*`, `application/zip`) را با `null` معاف کن و برای پاسخ‌های متنی و JSON غیرحساس بر اساس `acceptEncodingHeader` مقدار `\"br\"` یا `\"gzip\"` برگردان تا `RAJ24Lab01Tests` سبز شود."
            ),
            make_challenge=(
                "فایل `src/ShopCore.Api/Features/Production/ResponseCompressionSelector.cs` و تست `tests/ShopCore.Tests/Features/Production/ResponseCompressionSelectorTests.cs` را برای معافیت `application/pdf` و پاسخ‌های دارای راز بساز و با `dotnet test tests/ShopCore.Tests --filter ResponseCompressionSelectorTests` اجرا کن."
            ),
        ),
    ],
}
