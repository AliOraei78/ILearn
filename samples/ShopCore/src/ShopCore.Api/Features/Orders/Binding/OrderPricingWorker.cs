using Microsoft.Extensions.DependencyInjection;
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
}
