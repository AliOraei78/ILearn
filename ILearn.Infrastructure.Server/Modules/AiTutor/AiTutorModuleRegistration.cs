using ILearn.Application.AiTutor;
using Microsoft.Extensions.DependencyInjection;

namespace ILearn.Infrastructure.Server.AiTutor;

internal static class AiTutorModuleRegistration
{
    public static IServiceCollection AddAiTutorModule(this IServiceCollection services)
    {
        services.AddScoped<ITutorChatStore, TutorChatStore>();
        services.AddScoped<ServerAiSettingsStore>();
        services.AddScoped<IAiSettingsStore>(sp => sp.GetRequiredService<ServerAiSettingsStore>());
        services.AddScoped<IAiProfileResolver>(sp => sp.GetRequiredService<ServerAiSettingsStore>());
        return services;
    }
}
