using ILearn.Infrastructure.Server;

namespace ILearn.Configuration;

/// <summary>Composes the ILearn web host container across security, persistence, application modules, and AI tutor services.</summary>
public static class Services
{
    public static void AddILearn(this WebApplicationBuilder builder)
    {
        builder.Services.AddRazorComponents()
            .AddInteractiveServerComponents();

        builder.Services.AddServerInfrastructure(builder.Configuration);
        builder.Services.AddWebAuthAndSecurity(builder.Environment, builder.Configuration);
        builder.Services.AddApplicationModules();
        builder.Services.AddWebAiTutor();
    }
}
