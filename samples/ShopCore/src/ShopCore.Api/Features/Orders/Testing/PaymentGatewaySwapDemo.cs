using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.Testing;

public interface IExternalBankGateway { string Charge(decimal amount); }
public sealed class RealBankGateway : IExternalBankGateway { public string Charge(decimal amount) => "REAL-HTTP-CHARGE"; }
public sealed class FakeBankGateway : IExternalBankGateway { public string Charge(decimal amount) => $"FAKE-OK:{amount}"; }

public static class PaymentGatewaySwapDemo
{
    public static WebApplication BuildTestablePaymentApp(Action<IServiceCollection>? configureTestServices = null)
    {
        var builder = WebApplication.CreateBuilder();
        builder.WebHost.UseTestServer();
        configureTestServices?.Invoke(builder.Services);
        builder.Services.AddSingleton<IExternalBankGateway, RealBankGateway>();
        var app = builder.Build();
        app.MapPost("/api/test-pay", (IExternalBankGateway gw) => gw.Charge(150m));
        return app;
    }
}
