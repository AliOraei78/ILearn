using Microsoft.EntityFrameworkCore;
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
}
