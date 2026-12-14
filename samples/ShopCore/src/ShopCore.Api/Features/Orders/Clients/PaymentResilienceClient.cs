using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Http.Resilience;

namespace ShopCore.Api.Features.Orders.Clients;

public static class PaymentResilienceClient
{
    public static ServiceProvider BuildResilientBankClient(HttpMessageHandler transportHandler)
    {
        var sc = new ServiceCollection();
        sc.AddHttpClient("BankGateway", client => client.BaseAddress = new Uri("http://bank.local"))
            .ConfigurePrimaryHttpMessageHandler(() => transportHandler)
            .AddStandardResilienceHandler(options =>
            {
                options.Retry.MaxRetryAttempts = 2;
                options.Retry.Delay = TimeSpan.FromMilliseconds(5);
            });
        return sc.BuildServiceProvider();
    }
}
