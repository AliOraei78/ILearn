using ShopCore.Api.Features.Foundations;
using Xunit;

namespace ShopCore.Tests.Features.Foundations;

public sealed class DEV00Lab02InitialTests
{
    [Fact]
    public void ObservesCurrentCliStepsExitHandlingAndArtifactLabel()
    {
        string[] steps = CliWorkflowPlanner.BuildCiCommands(
            "ShopCore.slnx",
            "src/ShopCore.Api/ShopCore.Api.csproj",
            "tests/ShopCore.Tests/ShopCore.Tests.csproj",
            selfContained: false,
            runtimeId: "");

        Assert.Equal("dotnet build src/ShopCore.Api/ShopCore.Api.csproj --no-restore", steps[0]);
        Assert.False(CliWorkflowPlanner.ShouldStopPipeline(1));
        Assert.Equal("other", CliWorkflowPlanner.ClassifyArtifact("bin/Release/net10.0/ShopCore.Api.deps.json"));
    }
}
