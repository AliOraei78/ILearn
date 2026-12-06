using ILearn.Infrastructure.Curriculum;
using Npgsql;

namespace ILearn.ContentTool;

public static class DatabaseValidator
{
    public static async Task<CurriculumSnapshot> VerifyAsync(NpgsqlDataSource source)
    {
        await using var connection = await source.OpenConnectionAsync();

        const string legacyCheckSql = """
            SELECT COUNT(*) FROM information_schema.tables
             WHERE table_schema = 'public'
               AND (table_name IN ('curriculum_interviews', 'curriculum_code_samples', 'curriculum_code_templates', 'curriculum_foundations', 'curriculum_catalog', 'curriculum_retired_xp')
                    OR table_name LIKE 'code_room_%'
                    OR table_name LIKE 'interview_%')
            """;
        await using (var checkTables = new NpgsqlCommand(legacyCheckSql, connection))
        {
            if ((long)(await checkTables.ExecuteScalarAsync())! > 0)
                throw new InvalidDataException("Database still contains legacy archive, code-room, or interview tables.");
        }

        const string normalizedCheckSql = """
            SELECT COUNT(*) FROM information_schema.columns
             WHERE table_schema = 'public'
               AND table_name = ANY(@tables)
               AND data_type IN ('json', 'jsonb')
            """;
        await using (var checkCols = new NpgsqlCommand(normalizedCheckSql, connection))
        {
            checkCols.Parameters.AddWithValue("tables", CurriculumSchema.AllEntityTables.ToArray());
            if ((long)(await checkCols.ExecuteScalarAsync())! > 0)
                throw new InvalidDataException("Curriculum tables must be entity-normalized without JSON blob columns.");
        }

        var store = new PostgresCurriculum(source);
        var revision = await store.Read() ?? throw new InvalidDataException("Missing curriculum revision.");
        return revision.Content.RequirePublishedEdition();
    }
}
