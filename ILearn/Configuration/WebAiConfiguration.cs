using System.Threading.RateLimiting;
using ILearn.Presentation;

namespace ILearn.Configuration;

internal static class WebAiConfiguration
{
    public static IServiceCollection AddWebAiTutor(this IServiceCollection services)
    {
        services.AddSingleton(new AiPolicyOptions());
        services.AddScoped<WebReviewer>(sp => new WebReviewer(
            sp.GetRequiredService<ICurrentPlayer>(),
            sp.GetRequiredService<IAiProfileResolver>(),
            sp.GetRequiredService<IHttpClientFactory>(),
            sp.GetRequiredService<PartitionedRateLimiter<Guid>>()));
        services.AddScoped<IReviewer>(sp => sp.GetRequiredService<WebReviewer>());
        services.AddScoped<ITutorModel>(sp => sp.GetRequiredService<WebReviewer>());
        services.AddScoped<TutorChat>();
        services.AddScoped<TutorContextState>();
        services.AddSingleton<PartitionedRateLimiter<Guid>>(_ =>
            PartitionedRateLimiter.CreateChained(
                PartitionedRateLimiter.Create<Guid, Guid>(id =>
                    RateLimitPartition.GetFixedWindowLimiter(id, _ => new() { PermitLimit = 10, Window = TimeSpan.FromMinutes(1), QueueLimit = 0 })),
                PartitionedRateLimiter.Create<Guid, Guid>(id =>
                    RateLimitPartition.GetConcurrencyLimiter(id, _ => new() { PermitLimit = 2, QueueLimit = 0 }))));
        services.AddHttpClient("AiModel", client => client.Timeout = TimeSpan.FromSeconds(180))
            .ConfigurePrimaryHttpMessageHandler(() => new HttpClientHandler { AllowAutoRedirect = false });
        return services;
    }
}
