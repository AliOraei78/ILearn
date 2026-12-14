using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using ShopCore.Api.Features.Orders.Testing;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Testing;

public sealed class RAJ22Lab01InitialTests
{
    [Fact]
    public async Task RunningTestOverridesBeforeAppRegistrationsStillInvokesRealBankGateway()
    {
        await using var app = PaymentGatewaySwapDemo.BuildTestablePaymentApp(services =>
        {
            services.RemoveAll<IExternalBankGateway>();
            services.AddSingleton<IExternalBankGateway, FakeBankGateway>();
        });
        await app.StartAsync();

        var res = await (await app.GetTestClient().PostAsync("/api/test-pay", null)).Content.ReadAsStringAsync();
        Assert.Equal("REAL-HTTP-CHARGE", res);
    }
}
