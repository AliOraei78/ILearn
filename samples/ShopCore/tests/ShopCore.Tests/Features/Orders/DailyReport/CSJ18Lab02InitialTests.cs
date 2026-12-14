using System;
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
}
