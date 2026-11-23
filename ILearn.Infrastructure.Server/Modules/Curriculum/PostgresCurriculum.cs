using System.Data;
using Npgsql;

namespace ILearn.Infrastructure.Curriculum;

public sealed record CurriculumRevision(long Number, CurriculumSnapshot Content);

public sealed class PostgresCurriculum(NpgsqlDataSource source)
{
    public Task Initialize(CancellationToken cancellationToken = default) =>
        CurriculumSchema.Initialize(source, cancellationToken);

    public async Task<CurriculumRevision?> Read(long? knownRevision = null, CancellationToken cancellationToken = default)
    {
        await using var connection = await source.OpenConnectionAsync(cancellationToken);
        await using var transaction = await connection.BeginTransactionAsync(IsolationLevel.RepeatableRead, cancellationToken);

        await using var version = new NpgsqlCommand("SELECT revision FROM curriculum_revision WHERE singleton", connection, transaction);
        var rawRevision = await version.ExecuteScalarAsync(cancellationToken)
            ?? throw new InvalidDataException("Missing curriculum revision.");
        var revision = (long)rawRevision;
        if (revision == knownRevision) return null;

        var academy = await AcademyReader.ReadAsync(connection, transaction, cancellationToken);
        var codeRoom = await CodeRoomReader.ReadAsync(connection, transaction, cancellationToken);
        var interviews = await InterviewReader.ReadAsync(connection, transaction, cancellationToken);
        await transaction.CommitAsync(cancellationToken);

        var snapshot = new CurriculumSnapshot(
            academy.Courses,
            academy.Lessons,
            codeRoom.Exercises,
            interviews,
            academy.Assessments,
            academy.RetiredXp)
        {
            CodeSubjects = codeRoom.Subjects,
            CodeTemplates = codeRoom.Templates
        }.Validate();

        return new CurriculumRevision(revision, snapshot);
    }
}
