using Microsoft.Extensions.DependencyInjection;

namespace ILearn.Infrastructure.Server.Learning;

internal static class LearningModuleRegistration
{
    public static IServiceCollection AddLearningModule(this IServiceCollection services)
    {
        services.AddScoped<IPlayerRepository, PlayerRepository>();
        return services;
    }
}
