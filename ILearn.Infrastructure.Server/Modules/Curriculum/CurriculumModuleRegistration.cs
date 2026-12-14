using ILearn.Infrastructure.Curriculum;
using Microsoft.Extensions.DependencyInjection;

namespace ILearn.Infrastructure.Server.Curriculum;

internal static class CurriculumModuleRegistration
{
    public static IServiceCollection AddCurriculumModule(this IServiceCollection services)
    {
        services.AddSingleton<PostgresCurriculum>();
        services.AddSingleton<CurriculumRuntime>();
        services.AddHostedService(p => p.GetRequiredService<CurriculumRuntime>());
        services.AddScoped<IAcademyCatalog>(p => p.GetRequiredService<CurriculumRuntime>().Content);
        return services;
    }
}
