using Microsoft.Extensions.DependencyInjection;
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
}
