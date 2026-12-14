using System.Xml.Linq;

namespace ILearn.Tests;

public class ArchitectureTests
{
    static string Root => Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "../../../../"));

    [Fact]
    public void InnerLayersDoNotReferenceAdapters()
    {
        foreach (var assembly in new[] { typeof(Activity).Assembly, typeof(IAcademyCatalog).Assembly })
            Assert.DoesNotContain(assembly.GetReferencedAssemblies(), a =>
                a.Name!.StartsWith("Microsoft.AspNetCore", StringComparison.Ordinal) ||
                a.Name.StartsWith("Npgsql", StringComparison.Ordinal) ||
                a.Name == "ILearn.Infrastructure" ||
                a.Name == "ILearn");
    }

    public static TheoryData<string, string[]> ProjectDependencies => new()
    {
        { "ILearn.Domain", [] },
        { "ILearn.Application", ["ILearn.Domain"] },
        { "ILearn.Infrastructure", ["ILearn.Application"] },
        { "ILearn.Infrastructure.Server", ["ILearn.Application", "ILearn.Infrastructure"] },
        { "ILearn.Presentation", ["ILearn.Application"] },
        { "ILearn", ["ILearn.Application", "ILearn.Infrastructure", "ILearn.Infrastructure.Server", "ILearn.Presentation"] },
        { "ILearn.Offline", ["ILearn.Application", "ILearn.Infrastructure", "ILearn.Presentation"] },
        { "deployment/ILearn.ContentTool", ["ILearn.Infrastructure.Server"] }
    };

    static XDocument Project(string name) => XDocument.Load(
        Path.Combine(Root, name, Path.GetFileName(name) + ".csproj"));

    [Theory]
    [MemberData(nameof(ProjectDependencies))]
    public void ProjectReferencesFollowLayerBoundaries(string name, string[] expected)
    {
        var references = Project(name).Descendants("ProjectReference")
            .Select(reference => Path.GetFileNameWithoutExtension(reference.Attribute("Include")!.Value.Replace('\\', '/')));
        Assert.Equal(expected.Order(), references.Order());
    }

    [Theory]
    [MemberData(nameof(ProjectDependencies))]
    public void ProjectsShareReferencesForSourceAndAssets(string name, string[] _)
    {
        var sourceLinks = Project(name).Descendants()
            .Where(element => element.Name.LocalName is "Compile" or "RazorComponent" or "Content")
            .SelectMany(element => (element.Attribute("Include")?.Value ?? "").Split(';'));
        Assert.DoesNotContain(sourceLinks, path =>
            Path.IsPathRooted(path) || path.Replace('\\', '/').StartsWith("../", StringComparison.Ordinal));
    }

    [Fact]
    public void DomainAndApplicationDependOnlyOnTheRuntimeAndDomain()
    {
        foreach (var assembly in new[] { typeof(Activity).Assembly, typeof(IAcademyCatalog).Assembly })
            Assert.All(assembly.GetReferencedAssemblies(), reference =>
                Assert.True(
                    reference.Name!.StartsWith("System", StringComparison.Ordinal) || reference.Name == "ILearn.Domain",
                    reference.Name));
    }

    [Fact]
    public void SharedPresentationDoesNotReferenceHostsOrInfrastructure()
    {
        Assert.DoesNotContain(typeof(ILearn.Features.Study.Study).Assembly.GetReferencedAssemblies(), reference =>
            reference.Name == "ILearn" ||
            reference.Name == "ILearn.Offline" ||
            reference.Name!.StartsWith("ILearn.Infrastructure", StringComparison.Ordinal) ||
            reference.Name.StartsWith("Npgsql", StringComparison.Ordinal));
    }

    [Theory]
    [InlineData("ILearn.Infrastructure")]
    [InlineData("ILearn.Presentation")]
    [InlineData("ILearn.Offline")]
    public void BrowserProjectsDoNotRequireTheServerRuntime(string name)
    {
        Assert.DoesNotContain(Project(name).Descendants("FrameworkReference"),
            reference => reference.Attribute("Include")?.Value == "Microsoft.AspNetCore.App");
        Assert.DoesNotContain(Project(name).Descendants("PackageReference"),
            reference => reference.Attribute("Include")?.Value.StartsWith("Npgsql", StringComparison.Ordinal) == true);
    }

    [Fact]
    public void PresentationAndLayersContainNoLegacyArchiveModulesOrReferences()
    {
        Assert.False(Directory.Exists(Path.Combine(Root, "archive")));
        Assert.False(Directory.Exists(Path.Combine(Root, "ILearn.Domain", "CodeRoom")));
        Assert.False(Directory.Exists(Path.Combine(Root, "ILearn.Domain", "Interviews")));
        Assert.False(Directory.Exists(Path.Combine(Root, "ILearn.Offline", "Learning")));
        Assert.False(Directory.Exists(Path.Combine(Root, "ILearn.Presentation", "Features", "CodeRoom")));
        Assert.False(Directory.Exists(Path.Combine(Root, "ILearn.Presentation", "Features", "Interview")));
        Assert.False(Directory.Exists(Path.Combine(Root, "ILearn.Presentation", "Features", "LegacyRedirect")));
        Assert.False(File.Exists(Path.Combine(Root, "ILearn.Presentation", "Features", "Study", "Views", "ReferenceArchiveView.razor")));
        Assert.Null(typeof(Lesson).GetMethod("SubjectTitle"));

        string[] bannedTokens = ["CodeRoom", "InterviewBank", "LegacyRedirect", "ReferenceArchive"];
        string[] codeProjects =
        [
            "ILearn.Domain",
            "ILearn.Application",
            "ILearn.Infrastructure",
            "ILearn.Infrastructure.Server",
            "ILearn.Presentation",
            "ILearn",
            "ILearn.Offline"
        ];

        foreach (var project in codeProjects)
        {
            var files = Directory.EnumerateFiles(Path.Combine(Root, project), "*.*", SearchOption.AllDirectories)
                .Where(path => (path.EndsWith(".cs", StringComparison.Ordinal) || path.EndsWith(".razor", StringComparison.Ordinal))
                               && !path.Contains($"{Path.DirectorySeparatorChar}obj{Path.DirectorySeparatorChar}")
                               && !path.Contains($"{Path.DirectorySeparatorChar}bin{Path.DirectorySeparatorChar}"));
            foreach (var file in files)
            {
                var content = File.ReadAllText(file);
                foreach (var banned in bannedTokens)
                    Assert.DoesNotContain(banned, content, StringComparison.Ordinal);

                if (project == "ILearn.Presentation")
                {
                    Assert.DoesNotContain("IServiceProvider", content, StringComparison.Ordinal);
                    Assert.DoesNotContain("Lesson.SubjectTitle", content, StringComparison.Ordinal);
                    Assert.DoesNotContain("JsonSerializer", content, StringComparison.Ordinal);
                    Assert.DoesNotContain("System.Text.Json", content, StringComparison.Ordinal);
                    if (file.Contains($"{Path.DirectorySeparatorChar}Features{Path.DirectorySeparatorChar}", StringComparison.Ordinal))
                        Assert.DoesNotContain("\"csharp\"", content, StringComparison.Ordinal);
                }
            }
        }
    }

    [Fact]
    public void PythonScriptsStayInToolsCurriculumAndNoCurriculumJsonExistsInProjects()
    {
        Assert.False(Directory.Exists(Path.Combine(Root, "verification")));

        var pythonFiles = Directory.EnumerateFiles(Root, "*.py", SearchOption.AllDirectories)
            .Where(path =>
            {
                var rel = Path.GetRelativePath(Root, path).Replace('\\', '/');
                return !rel.StartsWith(".git/", StringComparison.OrdinalIgnoreCase)
                       && !rel.StartsWith("tools/curriculum/", StringComparison.OrdinalIgnoreCase);
            })
            .ToArray();
        Assert.Empty(pythonFiles);

        string[] curriculumDataNames = ["lessons.json", "csharp-v2.json", "code-room.json", "interviews.json", "workshop-projects.json"];
        foreach (var folder in ProjectDependencies.Select(row => (string)row[0]))
        {
            var fullFolder = Path.Combine(Root, folder);
            var files = Directory.EnumerateFiles(fullFolder, "*.*", SearchOption.AllDirectories)
                .Where(path => !path.Contains($"{Path.DirectorySeparatorChar}bin{Path.DirectorySeparatorChar}", StringComparison.OrdinalIgnoreCase)
                               && !path.Contains($"{Path.DirectorySeparatorChar}obj{Path.DirectorySeparatorChar}", StringComparison.OrdinalIgnoreCase)
                               && curriculumDataNames.Contains(Path.GetFileName(path), StringComparer.OrdinalIgnoreCase))
                .ToArray();
            Assert.Empty(files);
        }
    }

    [Fact]
    public void RepeatedMasteryAndBonusTrackingDoNotDuplicateXp()
    {
        var calc = new ExperienceCalculator();
        var today = new DateOnly(2026, 11, 20);
        var progress = new Progress();
        progress.Study.Topics["CSJ01"] = new() { Mastered = true };
        progress.Study.Days[today] = new() { Completed = true, ExtraPractices = [new("free/bonus", "free", "CSJ01", "تمرین آزاد", 15)] };
        Assert.Equal(40, calc.Calculate(progress));
        progress.Study.Topics["CSJ01"].Mastered = true;
        Assert.Equal(40, calc.Calculate(progress));
    }

    [Fact]
    public void PlatformScopeFreezesAndroidAndWebSolutionExcludesMobileHosts()
    {
        var scopePath = Path.Combine(Root, ".ilearn-scope.json");
        Assert.True(File.Exists(scopePath));
        using var scopeDoc = System.Text.Json.JsonDocument.Parse(File.ReadAllText(scopePath));
        var active = scopeDoc.RootElement.GetProperty("activeTargets").EnumerateArray().Select(e => e.GetString()!).ToArray();
        var frozen = scopeDoc.RootElement.GetProperty("frozenTargets").EnumerateArray().Select(e => e.GetString()!).ToArray();
        Assert.Equal(["web"], active);
        Assert.Contains("android", frozen);

        var agentsText = File.ReadAllText(Path.Combine(Root, "AGENTS.md"));
        Assert.Contains("ANDROID_FROZEN=true", agentsText, StringComparison.Ordinal);
        Assert.Contains("ILearn.Android/**", agentsText, StringComparison.Ordinal);

        var props = XDocument.Load(Path.Combine(Root, "Directory.Build.props"));
        Assert.Equal("web", props.Descendants("ILearnActivePlatform").Single().Value);
        Assert.Equal("true", props.Descendants("ILearnAndroidFrozen").Single().Value);

        var webSlnx = XDocument.Load(Path.Combine(Root, "ILearn.Web.slnx"));
        var webProjects = webSlnx.Descendants("Project").Select(p => p.Attribute("Path")!.Value).ToArray();
        Assert.DoesNotContain(webProjects, p => p.Contains("Offline", StringComparison.OrdinalIgnoreCase) || p.Contains("Android", StringComparison.OrdinalIgnoreCase));
        Assert.Contains("ILearn/ILearn.csproj", webProjects);
    }

    [Fact]
    public void PresentationHasNoOrphanRazorComponents()
    {
        string[] uiRoots = ["ILearn.Presentation", "ILearn", "ILearn.Offline"];
        var allUiFiles = uiRoots
            .SelectMany(project => Directory.EnumerateFiles(Path.Combine(Root, project), "*.razor", SearchOption.AllDirectories))
            .Where(path => !path.Contains($"{Path.DirectorySeparatorChar}obj{Path.DirectorySeparatorChar}")
                           && !path.Contains($"{Path.DirectorySeparatorChar}bin{Path.DirectorySeparatorChar}"))
            .ToArray();

        var fileContents = allUiFiles.ToDictionary(path => path, File.ReadAllText, StringComparer.OrdinalIgnoreCase);

        foreach (var componentPath in fileContents.Keys
                     .Where(p => p.StartsWith(Path.Combine(Root, "ILearn.Presentation"), StringComparison.OrdinalIgnoreCase)))
        {
            var fileName = Path.GetFileName(componentPath);
            if (fileName.Equals("_Imports.razor", StringComparison.OrdinalIgnoreCase)) continue;
            if (fileContents[componentPath].Contains("@page ", StringComparison.Ordinal)) continue;

            var componentName = Path.GetFileNameWithoutExtension(componentPath);
            var tag = "<" + componentName;
            var isReferenced = fileContents.Any(kv =>
                !string.Equals(kv.Key, componentPath, StringComparison.OrdinalIgnoreCase) &&
                kv.Value.Contains(tag, StringComparison.Ordinal));
            Assert.True(isReferenced, $"Orphan Razor component detected in Presentation: {Path.GetRelativePath(Root, componentPath)}");
        }
    }

    [Fact]
    public void ModularCompositionBoundariesAreEnforced()
    {
        var serverDi = File.ReadAllText(Path.Combine(Root, "ILearn.Infrastructure.Server", "DependencyInjection.cs"));
        foreach (var expected in new[] { "AddIdentityModule()", "AddCurriculumModule()", "AddLearningModule()", "AddAiTutorModule()" })
            Assert.Contains(expected, serverDi, StringComparison.Ordinal);

        var hostServices = File.ReadAllText(Path.Combine(Root, "ILearn", "Configuration", "Services.cs"));
        foreach (var expected in new[] { "AddServerInfrastructure(", "AddWebAuthAndSecurity(", "AddApplicationModules()", "AddWebAiTutor()" })
            Assert.Contains(expected, hostServices, StringComparison.Ordinal);
    }
}
