using Microsoft.Extensions.DependencyInjection;

namespace ILearn.Infrastructure.Server.Identity;

internal static class IdentityModuleRegistration
{
    public static IServiceCollection AddIdentityModule(this IServiceCollection services)
    {
        services.AddHostedService<CredentialCleanup>();
        services.AddSingleton<PostgresAccounts>();
        services.AddSingleton<IAccounts>(p => p.GetRequiredService<PostgresAccounts>());
        services.AddSingleton<IEmailSender, EmailSender>();
        services.AddSingleton<IEmailVerification, EmailVerification>();
        return services;
    }
}
