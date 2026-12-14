namespace ShopCore.Api.Features.Foundations;

public static class ProjectManifestInspector
{
    public static string NormalizeCiPath(string rawPath)
    {
        return rawPath.Replace('/', '\\');
    }

    public static bool ShouldIgnoreInGit(string relativePath)
    {
        return relativePath == "bin/";
    }

    public static string ClassifyCsprojLine(string xmlLine)
    {
        if (xmlLine.Contains("Reference", StringComparison.Ordinal))
            return "package-ref";

        return "setting";
    }
}
