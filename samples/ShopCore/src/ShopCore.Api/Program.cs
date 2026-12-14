using Microsoft.EntityFrameworkCore;
using ShopCore.Api.Features.Seed;
using ShopCore.Api.Features.Store;

var builder = WebApplication.CreateBuilder(args);

var pgConn = builder.Configuration.GetConnectionString("Postgres")
    ?? "Host=localhost;Port=5432;Database=shopcore;Username=postgres;Password=DevPassword!123";
builder.Services.AddDbContext<StoreDbContext>(opt => opt.UseNpgsql(pgConn));

var app = builder.Build();
app.MapPost("/api/dev/seed", async (int? orders, StoreDbContext db, CancellationToken ct) =>
    Results.Ok(new { seededOrders = await BogusSeeder.SeedAsync(db, orders ?? 10_000, ct) }));
app.Run();
