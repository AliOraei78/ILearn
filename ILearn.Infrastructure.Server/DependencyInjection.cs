using ILearn.Application.Reviewing;
using ILearn.Infrastructure.Accounts;
using Microsoft.Extensions.DependencyInjection;
using Npgsql;

namespace ILearn.Infrastructure.Server;

public static class DependencyInjection
{
    public static IServiceCollection AddServerInfrastructure(this IServiceCollection services, IConfiguration configuration)
    {
        var codeKey = configuration["Auth:CodeKey"]
            ?? throw new InvalidOperationException("Auth:CodeKey is required.");
        if (Convert.FromBase64String(codeKey).Length < 32)
            throw new InvalidOperationException("Auth:CodeKey requires at least 32 random bytes.");

        services.AddSingleton(_ => NpgsqlDataSource.Create(configuration.GetConnectionString("ILearn")
            ?? "Host=localhost;Port=5441;Database=ilearn;Username=ilearn_app"));

        services.AddAccountsModule();
        services.AddCurriculumModule();
        return services;
    }

    static IServiceCollection AddAccountsModule(this IServiceCollection services)
    {
        services.AddHttpClient();
        services.AddSingleton<SchemaInitializer>();
        services.AddHostedService<CredentialCleanup>();
        services.AddSingleton<PostgresAccounts>();
        services.AddSingleton<IAccounts>(p => p.GetRequiredService<PostgresAccounts>());
        services.AddSingleton<IEmailSender, EmailSender>();
        services.AddSingleton<IEmailVerification, EmailVerification>();
        services.AddScoped<IPlayerRepository, PlayerRepository>();
        services.AddScoped<ITutorChatStore, TutorChatStore>();
        services.AddScoped<ServerAiSettingsStore>();
        services.AddScoped<IAiSettingsStore>(sp => sp.GetRequiredService<ServerAiSettingsStore>());
        return services;
    }

    static IServiceCollection AddCurriculumModule(this IServiceCollection services)
    {
        services.AddSingleton<PostgresCurriculum>();
        services.AddSingleton<CurriculumRuntime>();
        services.AddHostedService(p => p.GetRequiredService<CurriculumRuntime>());
        services.AddScoped<ICurriculum>(p => p.GetRequiredService<CurriculumRuntime>().Content);
        services.AddScoped<IAcademyCatalog>(p => p.GetRequiredService<ICurriculum>());
        services.AddScoped<ICodeRoomCatalog>(p => p.GetRequiredService<ICurriculum>());
        services.AddScoped<IInterviewCatalog>(p => p.GetRequiredService<ICurriculum>());
        return services;
    }
}
