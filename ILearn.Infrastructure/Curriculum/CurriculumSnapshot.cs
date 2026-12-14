using System.IO.Compression;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace ILearn.Infrastructure.Curriculum;

public sealed record CurriculumSnapshot(
    IReadOnlyList<Course> Courses,
    IReadOnlyList<Lesson> Lessons,
    IReadOnlyDictionary<string, StudyQuestion[][]>? StudyAssessments = null) : IAcademyCatalog
{
    public static readonly JsonSerializerOptions Serialization = new()
    {
        Encoder = System.Text.Encodings.Web.JavaScriptEncoder.UnsafeRelaxedJsonEscaping,
        IgnoreReadOnlyProperties = true,
        DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull
    };

    public CurriculumSnapshot RequirePublishedEdition()
    {
        if (Courses.Count == 0 || Lessons.Count == 0)
            throw new InvalidDataException("Import or publish the current study curriculum before running ILearn.");
        return this;
    }

    public CurriculumSnapshot Validate()
    {
        AcademyValidator.Validate(Courses, Lessons);
        AssessmentValidator.Validate(Lessons, StudyAssessments);
        return this;
    }

    public void WritePack(Stream destination)
    {
        using var compressed = new GZipStream(destination, CompressionLevel.SmallestSize, leaveOpen: true);
        JsonSerializer.Serialize(compressed, new Pack(5, this), Serialization);
    }

    public static CurriculumSnapshot ReadPack(byte[] bytes)
    {
        using var input = new MemoryStream(bytes, writable: false);
        using var compressed = new GZipStream(input, CompressionMode.Decompress);
        var pack = JsonSerializer.Deserialize<Pack>(compressed, Serialization);
        if (pack is not { Version: >= 1 and <= 5, Content: { } content })
            throw new InvalidDataException("Unsupported curriculum pack.");
        return content.Validate();
    }

    sealed record Pack(int Version, CurriculumSnapshot Content);
}
