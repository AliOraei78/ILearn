using Asp.Versioning;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.DependencyInjection;

namespace ShopCore.Api.Features.Orders.Versioning;

public static class VersionedOrderEndpoints
{
    public static void AddOrderApiVersioning(this IServiceCollection services)
    {
        services.AddApiVersioning(options =>
        {
            options.AssumeDefaultVersionWhenUnspecified = false;
            options.ReportApiVersions = true;
            options.ApiVersionReader = new UrlSegmentApiVersionReader();
        });
    }

    public static void MapVersionedOrderGroups(this WebApplication app)
    {
        var versionSet = app.NewApiVersionSet()
            .HasDeprecatedApiVersion(new ApiVersion(1, 0))
            .HasApiVersion(new ApiVersion(2, 0))
            .ReportApiVersions()
            .Build();

        app.MapGet("/api/v{version:apiVersion}/orders/{id:long}", (long id) =>
            TypedResults.Ok(new { id, total = 100m }))
            .WithApiVersionSet(versionSet).MapToApiVersion(new ApiVersion(1, 0));

        app.MapGet("/api/v{version:apiVersion}/orders/{id:long}", (long id) =>
            TypedResults.Ok(new { id, total = 100m, currency = "IRR" }))
            .WithApiVersionSet(versionSet).MapToApiVersion(new ApiVersion(2, 0));
    }
}
