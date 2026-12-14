using System.Text.RegularExpressions;

namespace ILearn.Shared;

/// <summary>Holds Starter Repo (samples/ShopCore) CLI, Docker, domain, Bogus, Program.cs, and Mini-ADR code snippets.</summary>
internal static class StarterRepoTemplates
{
    public static string EffectiveCliSetup(PracticalLab? currentLab)
    {
        var filter = currentLab is { Id: { Length: > 0 } id }
            && Regex.Match(id, @"^([A-Z]{2,5})(\d+)-LAB-(\d+)$") is { Success: true } m
                ? $"{m.Groups[1].Value}{m.Groups[2].Value}Lab{m.Groups[3].Value}InitialTests"
                : "DEV00Lab01InitialTests";
        return CliSetup.Replace("CSJ08Lab01InitialTests", filter, StringComparison.Ordinal);
    }

    const string CliSetup = """
# راه سریع (پیشنهادی · بدون اصطکاک · بدون Docker/DB):
# کل ماژول‌های اولیه و تست‌های مشاهدهٔ xUnit از قبل در samples/ShopCore آماده‌اند:
cd samples/ShopCore
dotnet build ShopCore.slnx
dotnet test tests/ShopCore.Tests --filter CSJ08Lab01InitialTests

# اجرای یکجای همهٔ تست‌های اولیهٔ بدون وابستگی به Docker:
dotnet test tests/ShopCore.Tests --filter "Category!=PostgresLive"

# --- (اختیاری) اگر می‌خواهی مخزن ShopCore را از صفر خودت بسازی: ---
# dotnet new sln -n ShopCore
# dotnet new webapi -n ShopCore.Api -o src/ShopCore.Api --framework net10.0
# dotnet new xunit -n ShopCore.Tests -o tests/ShopCore.Tests --framework net10.0
# dotnet sln add src/ShopCore.Api/ShopCore.Api.csproj tests/ShopCore.Tests/ShopCore.Tests.csproj
# dotnet add tests/ShopCore.Tests/ShopCore.Tests.csproj reference src/ShopCore.Api/ShopCore.Api.csproj
# dotnet add src/ShopCore.Api package Npgsql.EntityFrameworkCore.PostgreSQL
# dotnet add src/ShopCore.Api package Microsoft.EntityFrameworkCore.Sqlite
# dotnet add src/ShopCore.Api package Microsoft.AspNetCore.OpenApi
# dotnet add src/ShopCore.Api package Scalar.AspNetCore
# dotnet add src/ShopCore.Api package Microsoft.Extensions.Caching.Hybrid
# dotnet add src/ShopCore.Api package StackExchange.Redis
# dotnet add src/ShopCore.Api package Bogus
# dotnet add tests/ShopCore.Tests package Microsoft.AspNetCore.Mvc.Testing
# dotnet add tests/ShopCore.Tests package Microsoft.AspNetCore.TestHost
# dotnet add tests/ShopCore.Tests package Microsoft.Extensions.TimeProvider.Testing
# dotnet add tests/ShopCore.Tests package Testcontainers.PostgreSql
# dotnet add tests/ShopCore.Tests package Moq
# dotnet add tests/ShopCore.Tests package NSubstitute
""";

    public const string DockerCompose = """
services:
  postgres:
    image: postgres:18-alpine
    environment:
      POSTGRES_DB: shopcore
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: DevPassword!123
    ports:
      - "5432:5432"
    volumes:
      - shopcore_pg:/var/lib/postgresql

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

volumes:
  shopcore_pg:
""";

    public const string DomainAndContext = """
using Microsoft.EntityFrameworkCore;

namespace ShopCore.Api.Features.Store;

public sealed class User
{
    public int Id { get; set; }
    public string FullName { get; set; } = "";
    public string Email { get; set; } = "";
    public DateTimeOffset CreatedAt { get; set; }
    public ICollection<Order> Orders { get; set; } = [];
}

public sealed class Product
{
    public int Id { get; set; }
    public string Sku { get; set; } = "";
    public string Title { get; set; } = "";
    public decimal Price { get; set; }
    public int Stock { get; set; }
}

public sealed class Order
{
    public long Id { get; set; }
    public int UserId { get; set; }
    public User User { get; set; } = null!;
    public string Status { get; set; } = "Pending";
    public decimal TotalAmount { get; set; }
    public DateTimeOffset PlacedAt { get; set; }
    public List<OrderItem> Items { get; set; } = [];
    public List<Payment> Payments { get; set; } = [];
}

public sealed class OrderItem
{
    public long Id { get; set; }
    public long OrderId { get; set; }
    public int ProductId { get; set; }
    public Product Product { get; set; } = null!;
    public int Quantity { get; set; }
    public decimal UnitPrice { get; set; }
}

public sealed class Payment
{
    public long Id { get; set; }
    public long OrderId { get; set; }
    public string Method { get; set; } = "Card";
    public decimal Amount { get; set; }
    public DateTimeOffset PaidAt { get; set; }
}

public sealed class StoreDbContext(DbContextOptions<StoreDbContext> options) : DbContext(options)
{
    public DbSet<User> Users => Set<User>();
    public DbSet<Product> Products => Set<Product>();
    public DbSet<Order> Orders => Set<Order>();
    public DbSet<OrderItem> OrderItems => Set<OrderItem>();
    public DbSet<Payment> Payments => Set<Payment>();
}
""";

    public const string BogusSeederCode = """
using System.Globalization;
using Bogus;
using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Store;

namespace ShopCore.Api.Features.Seed;

public static class BogusSeeder
{
    public static async Task<int> SeedAsync(StoreDbContext db, int orderCount = 10_000, CancellationToken ct = default)
    {
        if (await db.Orders.CountAsync(ct) >= orderCount) return 0;
        Randomizer.Seed = new Random(42);

        var products = await db.Products.Take(250).ToListAsync(ct);
        if (products.Count == 0)
        {
            products = new Faker<Product>()
                .RuleFor(p => p.Sku, f => f.Commerce.Ean13())
                .RuleFor(p => p.Title, f => f.Commerce.ProductName())
                .RuleFor(p => p.Price, f => decimal.Parse(f.Commerce.Price(10, 500), CultureInfo.InvariantCulture))
                .RuleFor(p => p.Stock, f => f.Random.Int(5, 500))
                .Generate(250);
            await db.Products.AddRangeAsync(products, ct);
        }

        var users = await db.Users.Take(1_000).ToListAsync(ct);
        if (users.Count == 0)
        {
            users = new Faker<User>()
                .RuleFor(u => u.FullName, f => f.Name.FullName())
                .RuleFor(u => u.Email, f => f.Internet.Email())
                .RuleFor(u => u.CreatedAt, f => f.Date.PastOffset(1).ToUniversalTime())
                .Generate(1_000);
            await db.Users.AddRangeAsync(users, ct);
        }
        await db.SaveChangesAsync(ct);

        var targetCount = Math.Max(1, orderCount);
        var orders = new Faker<Order>()
            .RuleFor(o => o.UserId, f => f.PickRandom(users).Id)
            .RuleFor(o => o.Status, f => f.PickRandom("Pending", "Paid", "Shipped"))
            .RuleFor(o => o.PlacedAt, f => f.Date.RecentOffset(90).ToUniversalTime())
            .RuleFor(o => o.Items, (f, o) =>
            {
                var itemCount = f.Random.Int(2, 4);
                var chosen = f.PickRandom(products, itemCount).ToArray();
                var list = chosen.Select(p => new OrderItem
                {
                    ProductId = p.Id,
                    Quantity = f.Random.Int(1, 4),
                    UnitPrice = p.Price
                }).ToList();
                o.TotalAmount = list.Sum(i => i.UnitPrice * i.Quantity);
                return list;
            })
            .RuleFor(o => o.Payments, (f, o) =>
            {
                var parts = f.Random.Int(1, 3);
                var share = Math.Round(o.TotalAmount / parts, 2);
                return Enumerable.Range(0, parts)
                    .Select(idx => new Payment
                    {
                        Method = f.PickRandom("Card", "Wallet", "Transfer"),
                        Amount = idx == parts - 1 ? o.TotalAmount - share * (parts - 1) : share,
                        PaidAt = o.PlacedAt.AddMinutes(idx + 1)
                    })
                    .ToList();
            })
            .Generate(targetCount);

        await db.Orders.AddRangeAsync(orders, ct);
        await db.SaveChangesAsync(ct);
        return orders.Count;
    }
}
""";

    public const string ProgramCode = """
using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Seed;
using ShopCore.Api.Features.Store;
using StackExchange.Redis;

var builder = WebApplication.CreateBuilder(args);

var pgConn = builder.Configuration.GetConnectionString("Postgres")
    ?? "Host=localhost;Port=5432;Database=shopcore;Username=postgres;Password=DevPassword!123";
var redisConn = builder.Configuration.GetConnectionString("Redis") ?? "localhost:6379,abortConnect=false";

builder.Services.AddDbContext<StoreDbContext>(opt => opt.UseNpgsql(pgConn));
builder.Services.AddSingleton<IConnectionMultiplexer>(_ =>
{
    var options = ConfigurationOptions.Parse(redisConn);
    options.AbortOnConnectFail = false;
    return ConnectionMultiplexer.Connect(options);
});

var app = builder.Build();

await using (var scope = app.Services.CreateAsyncScope())
{
    var db = scope.ServiceProvider.GetRequiredService<StoreDbContext>();
    if (args.Contains("--migrate") || args.Contains("--seed"))
    {
        await db.Database.EnsureCreatedAsync();
        if (args.Contains("--seed"))
        {
            var count = await BogusSeeder.SeedAsync(db);
            Console.WriteLine($"Seeded {count} orders.");
            return;
        }
    }
    else
    {
        try
        {
            if (await db.Database.CanConnectAsync())
                await db.Database.EnsureCreatedAsync();
        }
        catch (Exception ex)
        {
            app.Logger.LogWarning(ex, "PostgreSQL is not reachable at startup; continuing in in-memory/C# lab mode.");
        }
    }
}

app.MapPost("/api/dev/seed", async (int? orders, StoreDbContext db, CancellationToken ct) =>
    Results.Ok(new { seededOrders = await BogusSeeder.SeedAsync(db, orders ?? 10_000, ct) }));

app.Run();
""";

    public const string MiniAdrTemplate = """
# [LAB-ID] عنوان آزمایش و تصمیم معماری (Mini-ADR)

- **مسئله و Baseline:** (تعداد کوئری SQL / زمان پاسخ یا Alloc قبل از اصلاح)
- **تغییر اعمال‌شده:** (دقیقاً چه تغییری و در کدام فایل `src/ShopCore.Api/Features/...`)
- **نتیجهٔ اندازه‌گیری پس از تغییر:** (کاهش Latency / Allocations / SQL Queries با مدرک تست یا Benchmark)
- **چه زمانی نباید استفاده شود / ریسک:** (Trade-off مثل Tracking، SplitQuery+RepeatableRead، Overhead ایندکس روی Write)
""";
}
