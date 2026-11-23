using System.Xml.Linq;
using ILearn.Features.LegacyRedirect;

namespace ILearn.Tests;

public class ArchitectureTests
{
    static string Root => Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "../../../../"));

    [Fact]
    public void InnerLayersDoNotReferenceAdapters()
    {
        foreach (var assembly in new[] { typeof(Activity).Assembly, typeof(ICurriculum).Assembly })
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
        foreach (var assembly in new[] { typeof(Activity).Assembly, typeof(ICurriculum).Assembly })
            Assert.All(assembly.GetReferencedAssemblies(), reference =>
                Assert.True(
                    reference.Name!.StartsWith("System", StringComparison.Ordinal) || reference.Name == "ILearn.Domain",
                    reference.Name));
    }

    [Fact]
    public void SharedPresentationDoesNotReferenceHostsOrInfrastructure()
    {
        Assert.DoesNotContain(typeof(Home).Assembly.GetReferencedAssemblies(), reference =>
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
    public void PresentationNeverResolvesServicesManuallyAndKeepsFeatureModulesIsolated()
    {
        var presentationFiles = Directory.EnumerateFiles(Path.Combine(Root, "ILearn.Presentation"), "*.*", SearchOption.AllDirectories)
            .Where(path => (path.EndsWith(".cs", StringComparison.Ordinal) || path.EndsWith(".razor", StringComparison.Ordinal))
                           && !path.Contains($"{Path.DirectorySeparatorChar}obj{Path.DirectorySeparatorChar}")
                           && !path.Contains($"{Path.DirectorySeparatorChar}bin{Path.DirectorySeparatorChar}"));

        foreach (var file in presentationFiles)
        {
            var content = File.ReadAllText(file);
            Assert.DoesNotContain("IServiceProvider", content, StringComparison.Ordinal);
            Assert.DoesNotContain("CSharpSubject", content, StringComparison.Ordinal);
            Assert.DoesNotContain("Lesson.SubjectTitle", content, StringComparison.Ordinal);
            if (file.Contains($"{Path.DirectorySeparatorChar}Features{Path.DirectorySeparatorChar}", StringComparison.Ordinal))
            {
                Assert.DoesNotContain("\"csharp\"", content, StringComparison.Ordinal);
            }
        }

        Assert.Null(typeof(Lesson).GetMethod("SubjectTitle"));
        Assert.False(Directory.Exists(Path.Combine(Root, "ILearn.Offline", "Learning")));

        foreach (var file in Directory.EnumerateFiles(Path.Combine(Root, "ILearn.Presentation", "Features", "CodeRoom"), "*.*", SearchOption.AllDirectories))
        {
            var content = File.ReadAllText(file);
            Assert.DoesNotContain("IInterviewCatalog", content, StringComparison.Ordinal);
            Assert.DoesNotContain("ICurriculum", content, StringComparison.Ordinal);
        }

        foreach (var file in Directory.EnumerateFiles(Path.Combine(Root, "ILearn.Presentation", "Features", "Interview"), "*.*", SearchOption.AllDirectories))
        {
            var content = File.ReadAllText(file);
            Assert.DoesNotContain("ICodeRoomCatalog", content, StringComparison.Ordinal);
            Assert.DoesNotContain("IAcademyCatalog", content, StringComparison.Ordinal);
            Assert.DoesNotContain("ICurriculum", content, StringComparison.Ordinal);
        }
    }

    [Fact]
    public void SourceTreeContainsNoPythonScriptsOrCurriculumDataFiles()
    {
        Assert.False(Directory.Exists(Path.Combine(Root, "verification")));

        var pythonFiles = Directory.EnumerateFiles(Root, "*.py", SearchOption.AllDirectories)
            .Where(path =>
            {
                var rel = Path.GetRelativePath(Root, path).Replace('\\', '/');
                return !rel.StartsWith(".git/", StringComparison.OrdinalIgnoreCase)
                       && !rel.StartsWith("artifacts/", StringComparison.OrdinalIgnoreCase);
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
    public void RepeatedCompletionDoesNotDuplicateXp()
    {
        var activity = new Activity { Id = "a", Kind = "choice" };
        var lesson = new Lesson { Id = "R001", CourseId = Lesson.CSharpSubject, Activities = [activity] };
        var entry = new Entry { Draft = "Console.WriteLine(1);" };
        var progress = new Progress();
        progress.Entries["csharp/R001/a"] = entry;
        LearningService.Complete(entry);
        LearningService.Complete(entry);
        Assert.Equal(10, LearningService.Xp([lesson], progress));
    }
}
