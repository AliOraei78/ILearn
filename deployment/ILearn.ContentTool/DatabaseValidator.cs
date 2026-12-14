using ILearn.Infrastructure.Curriculum;
using Npgsql;

namespace ILearn.ContentTool;

public static class DatabaseValidator
{
    public static async Task<CurriculumSnapshot> VerifyAsync(NpgsqlDataSource source)
    {
        await VerifySchemaAsync(source);
        var store = new PostgresCurriculum(source);
        var revision = await store.Read() ?? throw new InvalidDataException("Missing curriculum revision.");
        return revision.Content.RequirePublishedEdition();
    }

    public static async Task VerifySchemaAsync(NpgsqlDataSource source)
    {
        await using var connection = await source.OpenConnectionAsync();

        const string legacyCheckSql = """
            SELECT COUNT(*) FROM information_schema.tables
             WHERE table_schema = 'public'
               AND (table_name IN ('curriculum_interviews', 'curriculum_code_samples', 'curriculum_code_templates', 'curriculum_foundations', 'curriculum_catalog', 'curriculum_retired_xp', 'curriculum_course_placements', 'curriculum_activities', 'curriculum_activity_files', 'curriculum_session_activities', 'curriculum_assessment_questions')
                    OR table_name LIKE 'code_room_%'
                    OR table_name LIKE 'interview_%')
            """;
        await using (var checkTables = new NpgsqlCommand(legacyCheckSql, connection))
        {
            if ((long)(await checkTables.ExecuteScalarAsync())! > 0)
                throw new InvalidDataException("Database still contains legacy archive, placement, code-room, or interview tables.");
        }

        const string legacyColSql = """
            SELECT COUNT(*) FROM information_schema.columns
             WHERE table_schema = 'public'
               AND table_name = 'curriculum_chapter_job_ready'
               AND column_name = 'project_checklist'
            """;
        await using (var checkLegacyCols = new NpgsqlCommand(legacyColSql, connection))
        {
            if ((long)(await checkLegacyCols.ExecuteScalarAsync())! > 0)
                throw new InvalidDataException("Database still contains legacy project_checklist column on curriculum_chapter_job_ready.");
        }

        var requiredTables = CurriculumSchema.AllEntityTables.Append("curriculum_revision").ToArray();
        const string requiredTablesSql = """
            SELECT COUNT(*) FROM information_schema.tables
             WHERE table_schema = 'public'
               AND table_name = ANY(@tables)
            """;
        await using (var checkRequired = new NpgsqlCommand(requiredTablesSql, connection))
        {
            checkRequired.Parameters.AddWithValue("tables", requiredTables);
            var presentCount = (long)(await checkRequired.ExecuteScalarAsync())!;
            if (presentCount != requiredTables.Length)
                throw new InvalidDataException($"Expected {requiredTables.Length} curriculum tables, found {presentCount}.");
        }

        const string triggerCheckSql = """
            SELECT COUNT(DISTINCT event_object_table) FROM information_schema.triggers
             WHERE trigger_schema = 'public'
               AND trigger_name = 'curriculum_changed'
               AND event_object_table = ANY(@tables)
            """;
        await using (var checkTriggers = new NpgsqlCommand(triggerCheckSql, connection))
        {
            checkTriggers.Parameters.AddWithValue("tables", CurriculumSchema.AllEntityTables.ToArray());
            var trigCount = (long)(await checkTriggers.ExecuteScalarAsync())!;
            if (trigCount != CurriculumSchema.AllEntityTables.Count)
                throw new InvalidDataException($"Expected {CurriculumSchema.AllEntityTables.Count} curriculum_changed triggers, found {trigCount}.");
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

        const string versionCheckSql = "SELECT schema_version FROM curriculum_revision WHERE singleton";
        await using (var checkVer = new NpgsqlCommand(versionCheckSql, connection))
        {
            var raw = await checkVer.ExecuteScalarAsync();
            if (raw is not int schemaVersion || schemaVersion < 5)
                throw new InvalidDataException($"Curriculum schema_version must be >= 5, found '{raw}'.");
        }
    }
}
