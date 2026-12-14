namespace ShopCore.Api.Features.Foundations;

public static class CliWorkflowPlanner
{
    public static string[] BuildCiCommands(
        string solutionPath,
        string appProjectPath,
        string testProjectPath,
        bool selfContained,
        string runtimeId)
    {
        return
        [
            $"dotnet build {appProjectPath} --no-restore",
            $"dotnet restore {solutionPath}",
            $"dotnet test {appProjectPath} --no-build",
            $"dotnet publish {appProjectPath} -c Debug",
        ];
    }

    public static bool ShouldStopPipeline(int exitCode)
    {
        return false;
    }

    public static string ClassifyArtifact(string filePath)
    {
        if (filePath.EndsWith(".dll", StringComparison.OrdinalIgnoreCase))
            return "binary";

        return "other";
    }
}
