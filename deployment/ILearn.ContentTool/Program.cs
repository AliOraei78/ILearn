using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Nodes;
using ILearn.ContentTool;
using ILearn.Infrastructure.Learning;
using Npgsql;

if (args is ["prepare-study", var legacyDirectory, var output])
{
    var study = StudyEdition.FromLegacy(LegacyCurriculum.LoadDirectory(legacyDirectory));
    WriteFile(output, temp => { using var stream = File.Create(temp); study.WritePack(stream); });
    Console.WriteLine($"Prepared {study.Lessons.Count} chapters and {study.Lessons.Sum(chapter => chapter.Sessions.Length)} sessions for the study routine.");
    return 0;
}

if (args is not ["import-legacy" or "verify-legacy" or "import-pack" or "publish-pack" or "verify-pack" or "export-offline", var path])
{
    Console.Error.WriteLine(
        """
        Usage: ILearn.ContentTool <import-legacy|verify-legacy|import-pack|publish-pack|verify-pack|export-offline> <path>
               ILearn.ContentTool prepare-study <legacy-directory> <output-pack>
        """);
    return 2;
}

var connectionString = Environment.GetEnvironmentVariable("ConnectionStrings__ILearn");
if (string.IsNullOrWhiteSpace(connectionString))
{
    Console.Error.WriteLine("Set ConnectionStrings__ILearn to the target PostgreSQL database.");
    return 2;
}

try
{
    await using var source = NpgsqlDataSource.Create(connectionString);
    var store = new PostgresCurriculum(source);
    if (args[0] is "import-legacy" or "import-pack" or "publish-pack")
    {
        var content = args[0] == "import-legacy" ? LegacyCurriculum.LoadDirectory(path) : CurriculumSnapshot.ReadPack(File.ReadAllBytes(path));
        if (args[0] == "publish-pack") content.RequirePublishedEdition();
        await store.Initialize();
        if (args[0] == "publish-pack")
        {
            var previous = (await store.Read())!;
            content = StudyEdition.KeepEarnedRewards(content, previous.Content).Validate();
            await CurriculumImport.Write(source, content, previous.Number);
        }
        else await CurriculumImport.Write(source, content);
        Console.WriteLine($"Published {content.Courses.Count} courses, {content.Lessons.Count} chapters and {content.Lessons.Sum(lesson => lesson.Sessions.Length)} sessions.");
        return 0;
    }

    var current = (await store.Read())!.Content;
    if (args[0] is "verify-legacy" or "verify-pack")
    {
        var expected = args[0] == "verify-legacy" ? LegacyCurriculum.LoadDirectory(path) : CurriculumSnapshot.ReadPack(File.ReadAllBytes(path));
        if (!JsonNode.DeepEquals(Comparable(expected), Comparable(current)))
            throw new InvalidDataException("PostgreSQL curriculum differs from the import source.");
        Console.WriteLine($"Verified {current.Lessons.Count} chapters and {current.Lessons.Sum(lesson => lesson.Sessions.Length)} sessions against the import source.");
        return 0;
    }

    using var buffer = new MemoryStream();
    current.RequirePublishedEdition().WritePack(buffer);
    var bytes = buffer.ToArray();
    var digest = Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();
    Directory.CreateDirectory(path);
    WriteFile(Path.Combine(path, "curriculum.pack"), temp => File.WriteAllBytes(temp, bytes));
    WriteFile(Path.Combine(path, "curriculum.version"), temp => File.WriteAllText(temp, digest));
    Console.WriteLine($"Exported {current.Lessons.Count} lessons for IndexedDB to {Path.GetFullPath(path)}.");
    return 0;
}
catch (Exception error) when (error is InvalidDataException or InvalidOperationException or IOException or JsonException or NpgsqlException)
{
    Console.Error.WriteLine(error.Message);
    return 1;
}

static JsonNode Comparable(CurriculumSnapshot snapshot)
{
    var json = JsonSerializer.SerializeToNode(snapshot, CurriculumSnapshot.Serialization)!;
    foreach (var lesson in json["Lessons"]!.AsArray())
    {
        var id = lesson!["Id"]!.GetValue<string>();
        lesson["CourseId"] ??= ILearn.Domain.Learning.Lesson.SubjectFor(id);
        lesson["Archived"] ??= id.StartsWith('S') && ILearn.Domain.Learning.Lesson.SubjectFor(id) == "csharp";
        var sessions = lesson!["Sessions"]!.AsArray();
        for (int position = 0; position < sessions.Count; position++)
            sessions[position]!["ResumeIndex"] ??= position;
    }
    return json;
}

static void WriteFile(string path, Action<string> write)
{
    var temporary = $"{path}.{Guid.NewGuid():N}.tmp";
    try
    {
        write(temporary);
        File.Move(temporary, path, overwrite: true);
    }
    finally { File.Delete(temporary); }
}
