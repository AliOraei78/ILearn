using System.Net;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.Hosting;
using ShopCore.Api.Features.Orders.Versioning;
using Xunit;

namespace ShopCore.Tests.Features.Orders.Versioning;

public sealed class RAJ12Lab02InitialTests
{
    [Fact]
    public async Task UnconditionalOpenApiMappingExposesDocsInProductionWith200()
    {
        await using var prodApp = OpenApiDocsConfig.BuildAppForEnvironment(Environments.Production);
        await prodApp.StartAsync();
        var prodClient = prodApp.GetTestClient();
        Assert.Equal(HttpStatusCode.OK, (await prodClient.GetAsync("/openapi/v1.json")).StatusCode);
    }
}
