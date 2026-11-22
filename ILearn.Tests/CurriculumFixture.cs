using ILearn.ContentTool;
using ILearn.Infrastructure.Learning;

namespace ILearn.Tests;

static class CurriculumFixture
{
    static string Directory => Environment.GetEnvironmentVariable("ILEARN_LEGACY_CURRICULUM")
        ?? Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "../../../../artifacts/curriculum-legacy"));

    public static string Read(string name) => File.ReadAllText(Path.Combine(Directory, name));

    public static CurriculumSnapshot Load() => LegacyCurriculum.Load(Read);
}
