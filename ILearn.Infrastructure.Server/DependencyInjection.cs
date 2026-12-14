using ILearn.Infrastructure.Server.AiTutor;
using ILearn.Infrastructure.Server.Curriculum;
using ILearn.Infrastructure.Server.Identity;
using ILearn.Infrastructure.Server.Learning;
using ILearn.Infrastructure.Server.Shared;
using Microsoft.Extensions.DependencyInjection;
using Npgsql;

namespace ILearn.Infrastructure.Server;

/// <summary>Composition root wiring PostgreSQL data sources and modular server adapters.</summary>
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

        services.AddHttpClient();
        services.AddSingleton<SchemaInitializer>();

        services.AddIdentityModule();
        services.AddCurriculumModule();
        services.AddLearningModule();
        services.AddAiTutorModule();
        return services;
    }
}
