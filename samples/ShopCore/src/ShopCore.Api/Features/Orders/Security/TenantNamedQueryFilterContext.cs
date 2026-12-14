using Microsoft.EntityFrameworkCore;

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
}
