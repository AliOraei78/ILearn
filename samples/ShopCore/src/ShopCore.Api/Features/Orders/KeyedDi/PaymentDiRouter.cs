using System;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.KeyedDi;

public interface IPaymentChannel { string Pay(decimal amount); }
public sealed class CardChannel : IPaymentChannel { public string Pay(decimal amount) => $"CARD:{amount}"; }
public sealed class WalletChannel : IPaymentChannel { public string Pay(decimal amount) => $"WALLET:{amount}"; }

public static class PaymentDiRouter
{
    public static ServiceProvider BuildSampleProvider()
    {
        var services = new ServiceCollection();
        services.AddScoped<IPaymentChannel, CardChannel>();
        services.AddScoped<IPaymentChannel, WalletChannel>();
        return services.BuildServiceProvider(validateScopes: true);
    }

    public static string DispatchViaServiceLocator(IServiceProvider sp, string kind, decimal amount)
    {
        var impl = kind == "card" ? sp.GetRequiredService<CardChannel>() : throw new InvalidOperationException("Unregistered concrete type");
        return impl.Pay(amount);
    }
}
