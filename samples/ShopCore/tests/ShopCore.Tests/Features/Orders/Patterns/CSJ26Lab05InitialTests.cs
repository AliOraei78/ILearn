using MediatR;
using Microsoft.Extensions.DependencyInjection;
using ShopCore.Api.Features.Orders.Patterns;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Patterns;

public sealed class CSJ26Lab05InitialTests
{
    [Fact]
    public async Task HardcodedCaseSensitiveHandlerMissesLowercaseVipTier()
    {
        var services = new ServiceCollection();
        services.AddMediatR(cfg => cfg.RegisterServicesFromAssemblyContaining<CalculateOrderTotalHandler>());

        await using var sp = services.BuildServiceProvider();
        var mediator = sp.GetRequiredService<IMediator>();

        decimal result = await mediator.Send(new CalculateOrderTotalCommand("vip", 200m));

        Assert.Equal(190m, result);
    }
}
