using Npgsql;

namespace ILearn.Infrastructure.Curriculum;

public static class CurriculumSchema
{
    public static IReadOnlyList<string> AllEntityTables => AcademySchema.TableNames;

    public static async Task Initialize(NpgsqlDataSource source, CancellationToken cancellationToken)
    {
        await using var connection = await source.OpenConnectionAsync(cancellationToken);
        await using var transaction = await connection.BeginTransactionAsync(cancellationToken);

        await using (var lockCmd = new NpgsqlCommand("SELECT pg_advisory_xact_lock(hashtextextended('ILearn.CurriculumSchema', 0))", connection, transaction))
            await lockCmd.ExecuteNonQueryAsync(cancellationToken);

        await using (var command = new NpgsqlCommand(BuildDefinitionSql(), connection, transaction))
            await command.ExecuteNonQueryAsync(cancellationToken);

        await transaction.CommitAsync(cancellationToken);
    }

    static string BuildDefinitionSql()
    {
        var tableArray = string.Join(", ", AllEntityTables.Select(t => $"'{t}'"));
        return $"""
            CREATE TABLE IF NOT EXISTS curriculum_revision (
                singleton boolean PRIMARY KEY CHECK (singleton),
                revision bigint NOT NULL DEFAULT 0,
                schema_version integer NOT NULL DEFAULT 5
            );
            ALTER TABLE curriculum_revision ADD COLUMN IF NOT EXISTS schema_version integer NOT NULL DEFAULT 5;
            INSERT INTO curriculum_revision(singleton, schema_version) VALUES (true, 5) ON CONFLICT DO NOTHING;
            UPDATE curriculum_revision SET schema_version = 5 WHERE singleton AND schema_version < 5;

            DROP TABLE IF EXISTS
                curriculum_session_activities,
                curriculum_activity_files,
                curriculum_activities,
                curriculum_assessment_questions CASCADE;

            {AcademySchema.CoreTablesSql}
            {AcademySchema.JobReadyTablesSql}

            CREATE OR REPLACE FUNCTION bump_curriculum_revision() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN
                UPDATE curriculum_revision SET revision = revision + 1 WHERE singleton;
                RETURN NULL;
            END;
            $$;

            DO $$
            DECLARE relation text;
            BEGIN
                FOREACH relation IN ARRAY ARRAY[{tableArray}] LOOP
                    EXECUTE format(
                        'CREATE OR REPLACE TRIGGER curriculum_changed AFTER INSERT OR UPDATE OR DELETE OR TRUNCATE ON %I '
                        'FOR EACH STATEMENT EXECUTE FUNCTION bump_curriculum_revision()',
                        relation);
                END LOOP;
            END;
            $$;
            """;
    }
}
