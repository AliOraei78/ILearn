using ShopCore.Api.Features.Foundations;
using Xunit;

namespace ShopCore.Tests.Features.Foundations;

public sealed class DEV00Lab01InitialTests
{
    [Fact]
    public void ObservesCurrentPathIgnoreAndXmlLineOutput()
    {
        string path = ProjectManifestInspector.NormalizeCiPath("samples\\ShopCore//src/ShopCore.Api/");
        Assert.Contains("\\", path);

        Assert.False(ProjectManifestInspector.ShouldIgnoreInGit("src/ShopCore.Api/bin/Debug/net10.0/ShopCore.Api.dll"));

        string role = ProjectManifestInspector.ClassifyCsprojLine("<ProjectReference Include=\"..\\ShopCore.Domain\\ShopCore.Domain.csproj\" />");
        Assert.Equal("package-ref", role);
    }
}
