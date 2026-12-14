using ShopCore.Api.Features.Orders.Observability;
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
}
