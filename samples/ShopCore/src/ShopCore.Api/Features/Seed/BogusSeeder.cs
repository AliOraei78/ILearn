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
