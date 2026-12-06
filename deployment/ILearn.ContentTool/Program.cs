using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Nodes;
using ILearn.ContentTool;
using ILearn.Domain.Academy;
using ILearn.Infrastructure.Curriculum;
using Npgsql;

if (args is ["migrate-schema"])
{
    return await RunWithDatabase(async source =>
    {
        var store = new PostgresCurriculum(source);
        await store.Initialize();
        var content = await DatabaseValidator.VerifyAsync(source);
        Console.WriteLine(
            $"Database schema verified at Core v3 ({content.Courses.Count} courses, {content.Lessons.Count} chapters, " +
            $"{content.Lessons.Sum(l => l.Sessions.Length)} sessions, {CountScenarios(content)} interview scenarios).");
        return 0;
    });
}

if (args is ["verify-db"])
{
    return await RunWithDatabase(async source =>
    {
        var content = await DatabaseValidator.VerifyAsync(source);
        Console.WriteLine(
            $"Verified PostgreSQL Core curriculum: {content.Courses.Count} courses, " +
            $"{content.Lessons.Count} chapters, {content.Lessons.Sum(l => l.Sessions.Length)} sessions, " +
            $"{content.Lessons.Sum(l => l.Activities.Count)} activities, " +
            $"{content.StudyAssessments.Values.Sum(v => v.Sum(q => q.Length))} assessments, " +
            $"{CountPlacements(content)} placement questions, {CountScenarios(content)} interview scenarios.");
        return 0;
    });
}

if (args is not ["import-pack" or "publish-pack" or "verify-pack" or "export-pack" or "export-offline", var path])
{
    Console.Error.WriteLine(
        """
        Usage: ILearn.ContentTool <import-pack|publish-pack|verify-pack|export-pack|export-offline> <path>
               ILearn.ContentTool <migrate-schema|verify-db>
        """);
    return 2;
}

return await RunWithDatabase(async source =>
{
    var store = new PostgresCurriculum(source);
    if (args[0] is "import-pack" or "publish-pack")
    {
        var content = CurriculumSnapshot.ReadPack(File.ReadAllBytes(path)).RequirePublishedEdition();
        await store.Initialize();
        if (args[0] == "publish-pack")
        {
            var previous = (await store.ReadUnvalidated())!;
            await CurriculumPublisher.Write(source, content, previous.Number);
        }
        else
        {
            await CurriculumPublisher.Write(source, content);
        }
        Console.WriteLine(
            $"Published {content.Courses.Count} courses, {content.Lessons.Count} chapters, " +
            $"{content.Lessons.Sum(lesson => lesson.Sessions.Length)} sessions, " +
            $"{CountPlacements(content)} placement questions, and {CountScenarios(content)} interview scenarios.");
        return 0;
    }

    var current = await DatabaseValidator.VerifyAsync(source);
    if (args[0] == "verify-pack")
    {
        var expected = CurriculumSnapshot.ReadPack(File.ReadAllBytes(path));
        if (!JsonNode.DeepEquals(Comparable(expected), Comparable(current)))
            throw new InvalidDataException("PostgreSQL curriculum differs from the pack source.");
        Console.WriteLine(
            $"Verified {current.Courses.Count} courses, {current.Lessons.Count} chapters, " +
            $"{current.Lessons.Sum(lesson => lesson.Sessions.Length)} sessions, " +
            $"{CountScenarios(current)} interview scenarios against the pack source.");
        return 0;
    }

    if (args[0] == "export-pack")
    {
        var directory = Path.GetDirectoryName(Path.GetFullPath(path));
        if (!string.IsNullOrEmpty(directory)) Directory.CreateDirectory(directory);
        WriteFile(path, temp =>
        {
            using var stream = File.Create(temp);
            current.WritePack(stream);
        });
        Console.WriteLine($"Exported PostgreSQL curriculum pack to {Path.GetFullPath(path)}.");
        return 0;
    }

    using var buffer = new MemoryStream();
    current.WritePack(buffer);
    var bytes = buffer.ToArray();
    var digest = Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();
    Directory.CreateDirectory(path);
    WriteFile(Path.Combine(path, "curriculum.pack"), temp => File.WriteAllBytes(temp, bytes));
    WriteFile(Path.Combine(path, "curriculum.version"), temp => File.WriteAllText(temp, digest));
    Console.WriteLine($"Exported {current.Lessons.Count} chapters for IndexedDB to {Path.GetFullPath(path)}.");
    return 0;
});

static int CountScenarios(CurriculumSnapshot snapshot) =>
    snapshot.Lessons.Sum(l => l.JobReady?.AllInterviews.Count ?? 0);

static int CountPlacements(CurriculumSnapshot snapshot) =>
    snapshot.Courses.Sum(c => c.PlacementQuestions?.Length ?? 0);

static async Task<int> RunWithDatabase(Func<NpgsqlDataSource, Task<int>> action)
{
    var connectionString = Environment.GetEnvironmentVariable("ConnectionStrings__ILearn");
    if (string.IsNullOrWhiteSpace(connectionString))
    {
        Console.Error.WriteLine("Set ConnectionStrings__ILearn to the target PostgreSQL database.");
        return 2;
    }

    try
    {
        await using var source = NpgsqlDataSource.Create(connectionString);
        return await action(source);
    }
    catch (Exception error) when (error is InvalidDataException or InvalidOperationException or IOException or JsonException or NpgsqlException)
    {
        Console.Error.WriteLine(error.Message);
        return 1;
    }
}

static JsonNode Comparable(CurriculumSnapshot snapshot)
{
    var json = JsonSerializer.SerializeToNode(snapshot, CurriculumSnapshot.Serialization)!;
    foreach (var lesson in json["Lessons"]!.AsArray())
    {
        var id = lesson!["Id"]!.GetValue<string>();
        lesson["CourseId"] ??= Lesson.SubjectFor(id);
        var sessions = lesson["Sessions"]!.AsArray();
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
    finally
    {
        File.Delete(temporary);
    }
}
