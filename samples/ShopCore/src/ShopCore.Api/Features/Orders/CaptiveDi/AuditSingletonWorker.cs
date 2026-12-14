using System;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.CaptiveDi;

public sealed class RequestAuditScope { public Guid ScopeId { get; } = Guid.NewGuid(); }

public sealed class AuditSingletonWorker(RequestAuditScope capturedScope)
{
    public Guid ExecuteAudit() => capturedScope.ScopeId;
}

public static class AuditDiSetup
{
    public static ServiceProvider BuildProvider(bool validateScopes)
    {
        var sc = new ServiceCollection();
        sc.AddScoped<RequestAuditScope>();
        sc.AddSingleton<AuditSingletonWorker>();
        return sc.BuildServiceProvider(new ServiceProviderOptions
        {
            ValidateScopes = validateScopes,
            ValidateOnBuild = validateScopes,
        });
    }
}
