using ShopCore.Api.Features.Orders.Pipeline;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Pipeline;

public sealed class RAJ06Lab02InitialTests
{
    [Fact]
    public async Task ConventionalMiddlewareCtorCapturesScopedDependencyAndThrows()
    {
        await using var app = AuditPipelineFactory.BuildWithAuditMiddleware();
        var ex = await Assert.ThrowsAsync<InvalidOperationException>(() => app.StartAsync());
        Assert.Contains("Scoped", ex.Message, StringComparison.OrdinalIgnoreCase);
    }
}
