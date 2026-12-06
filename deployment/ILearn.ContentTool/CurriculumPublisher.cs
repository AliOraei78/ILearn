using ILearn.Infrastructure.Curriculum;
using Npgsql;

namespace ILearn.ContentTool;

public static class CurriculumPublisher
{
    public static async Task Write(NpgsqlDataSource source, CurriculumSnapshot content, long? replacingRevision = null)
    {
        content.Validate().RequirePublishedEdition();

        await using var connection = await source.OpenConnectionAsync();
        await using var transaction = await connection.BeginTransactionAsync();

        await using var gate = new NpgsqlCommand("SELECT revision FROM curriculum_revision WHERE singleton FOR UPDATE", connection, transaction);
        var revision = (long)(await gate.ExecuteScalarAsync() ?? throw new InvalidDataException("Missing curriculum revision."));

        if (replacingRevision is { } expected)
        {
            if (revision != expected)
                throw new InvalidOperationException("The curriculum changed while the new edition was being prepared. Try again.");
            await using var clear = new NpgsqlCommand(ClearPublishedContent, connection, transaction);
            await clear.ExecuteNonQueryAsync();
        }
        else
        {
            await using var exists = new NpgsqlCommand("SELECT EXISTS (SELECT 1 FROM curriculum_courses)", connection, transaction);
            if (await exists.ExecuteScalarAsync() is true)
                throw new InvalidOperationException("The curriculum database already contains content. Import requires an empty curriculum.");
        }

        await using var batch = new NpgsqlBatch(connection, transaction);
        AcademyWriter.AppendCore(batch, content);
        AcademyWriter.AppendActivitiesAndAssessments(batch, content);
        batch.BatchCommands.Add(new NpgsqlBatchCommand("UPDATE curriculum_revision SET schema_version = 3 WHERE singleton"));

        await batch.ExecuteNonQueryAsync();
        await transaction.CommitAsync();
    }

    static readonly string ClearPublishedContent = string.Join(
        '\n',
        CurriculumSchema.AllEntityTables.Reverse().Select(table => $"DELETE FROM {table};"));
}
