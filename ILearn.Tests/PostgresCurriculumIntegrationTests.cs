using ILearn.ContentTool;
using Npgsql;

namespace ILearn.Tests;

[Collection("Postgres")]
public sealed class PostgresCurriculumIntegrationTests(PostgresTestCluster cluster)
{
    static readonly string[] ExpectedTables =
        ["curriculum_revision", .. CurriculumSchema.AllEntityTables];

    [Fact]
    public async Task EntityCentricSchemaPublishReadTriggersAndConstraintsWorkEndToEnd()
    {
        await using var source = NpgsqlDataSource.Create(cluster.CurriculumConnection);
        var store = new PostgresCurriculum(source);

        // Initialize schema twice to verify idempotency.
        await store.Initialize();
        await store.Initialize();

        await AssertNormalizedSchema(source);

        var original = CurriculumTestBuilder.Build();
        await CurriculumPublisher.Write(source, original);

        var verified = await DatabaseValidator.VerifyAsync(source);
        var loaded = (await store.Read())!;
        Assert.Null(await store.Read(loaded.Number));

        AssertSnapshotEquivalent(original, loaded.Content);
        Assert.Equal(verified.Lessons.Count, loaded.Content.Lessons.Count);

        // Verify bump_curriculum_revision triggers fire on entity table updates.
        var revBefore = loaded.Number;
        await using (var cmd = source.CreateCommand("UPDATE curriculum_sessions SET title = title WHERE chapter_id = 'CSJ00' AND resume_index = 0"))
            await cmd.ExecuteNonQueryAsync();
        var afterSessionEdit = (await store.Read(revBefore))!;
        Assert.True(afterSessionEdit.Number > revBefore);

        await using (var cmd = source.CreateCommand("UPDATE curriculum_chapter_interview_scenarios SET scenario_title = scenario_title WHERE chapter_id = 'CSJ01' AND scenario_order = 1"))
            await cmd.ExecuteNonQueryAsync();
        var afterScenarioEdit = (await store.Read(afterSessionEdit.Number))!;
        Assert.True(afterScenarioEdit.Number > afterSessionEdit.Number);

        // Verify database constraints reject invalid rows.
        var fkEx = await Assert.ThrowsAsync<PostgresException>(async () =>
        {
            await using var cmd = source.CreateCommand(
                "INSERT INTO curriculum_sessions(chapter_id, resume_index, sort_order, title, goal, body, common_mistake) VALUES ('MISSING', 0, 0, 'T', 'G', 'B', 'M')");
            await cmd.ExecuteNonQueryAsync();
        });
        Assert.Equal("23503", fkEx.SqlState);

        var sessionCheckEx = await Assert.ThrowsAsync<PostgresException>(async () =>
        {
            await using var cmd = source.CreateCommand(
                "INSERT INTO curriculum_sessions(chapter_id, resume_index, sort_order, title, goal, body, common_mistake, practice_prompt, practice_criteria, show_with_activity) VALUES ('CSJ00', 99, 99, 'T', 'G', 'B', 'M', 'Prompt', NULL, NULL)");
            await cmd.ExecuteNonQueryAsync();
        });
        Assert.Equal("23514", sessionCheckEx.SqlState);

        var prereqCheckEx = await Assert.ThrowsAsync<PostgresException>(async () =>
        {
            await using var cmd = source.CreateCommand(
                "INSERT INTO curriculum_chapter_prerequisites(chapter_id, prerequisite_id, sort_order) VALUES ('CSJ00', 'CSJ00', 0)");
            await cmd.ExecuteNonQueryAsync();
        });
        Assert.Equal("23514", prereqCheckEx.SqlState);

        // Verify republishing increments revision cleanly.
        await CurriculumPublisher.Write(source, original, afterScenarioEdit.Number);
        var republished = (await store.Read(afterScenarioEdit.Number))!;
        Assert.True(republished.Number > afterScenarioEdit.Number);
    }

    static async Task AssertNormalizedSchema(NpgsqlDataSource source)
    {
        await using var conn = await source.OpenConnectionAsync();

        var foundTables = new HashSet<string>(StringComparer.Ordinal);
        await using (var cmd = new NpgsqlCommand("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'", conn))
        await using (var reader = await cmd.ExecuteReaderAsync())
            while (await reader.ReadAsync()) foundTables.Add(reader.GetString(0));

        Assert.Equal(14, ExpectedTables.Length);
        foreach (var table in ExpectedTables)
            Assert.Contains(table, foundTables);

        Assert.DoesNotContain(foundTables, t => t.StartsWith("code_room_", StringComparison.Ordinal));
        Assert.DoesNotContain(foundTables, t => t.StartsWith("interview_", StringComparison.Ordinal));
        Assert.DoesNotContain("curriculum_retired_xp", foundTables);
        Assert.DoesNotContain("curriculum_interviews", foundTables);
        Assert.DoesNotContain("curriculum_code_samples", foundTables);
        Assert.DoesNotContain("curriculum_code_templates", foundTables);

        await using (var cmd = new NpgsqlCommand("""
            SELECT COUNT(*) FROM information_schema.columns
             WHERE table_schema = 'public'
               AND table_name LIKE 'curriculum_%'
               AND (data_type IN ('json', 'jsonb')
                    OR (table_name = 'curriculum_activities' AND column_name = 'code_room_template')
                    OR (table_name = 'curriculum_courses' AND column_name = 'track'))
            """, conn))
        {
            Assert.Equal(0L, (long)(await cmd.ExecuteScalarAsync())!);
        }
    }

    static void AssertSnapshotEquivalent(CurriculumSnapshot original, CurriculumSnapshot loaded)
    {
        Assert.Equal(original.Courses, loaded.Courses);
        Assert.Equal(original.Lessons.Select(l => l.Id), loaded.Lessons.Select(l => l.Id));

        foreach (var (expLesson, actLesson) in original.Lessons.Zip(loaded.Lessons))
        {
            Assert.Equal(expLesson.Title, actLesson.Title);
            Assert.Equal(expLesson.Prerequisites, actLesson.Prerequisites);
            Assert.Equal(expLesson.JobReady, actLesson.JobReady);
            Assert.Equal(expLesson.Sessions.Length, actLesson.Sessions.Length);
            for (var i = 0; i < expLesson.Sessions.Length; i++)
            {
                Assert.Equal(expLesson.Sessions[i].ResumeIndex, actLesson.Sessions[i].ResumeIndex);
                Assert.Equal(expLesson.Sessions[i].Title, actLesson.Sessions[i].Title);
                Assert.Equal(expLesson.Sessions[i].Practice, actLesson.Sessions[i].Practice);
                Assert.Equal(expLesson.Sessions[i].ActivityIds, actLesson.Sessions[i].ActivityIds);
            }

            Assert.Equal(expLesson.Activities.Count, actLesson.Activities.Count);
            foreach (var (expAct, actAct) in expLesson.Activities.Zip(actLesson.Activities))
            {
                Assert.Equal(expAct.Id, actAct.Id);
                Assert.Equal(expAct.Kind, actAct.Kind);
                Assert.Equal(expAct.Options, actAct.Options);
                Assert.Equal(expAct.Answers, actAct.Answers);
                Assert.Equal(expAct.OptionHints, actAct.OptionHints);
                Assert.Equal(expAct.AcceptedAnswers, actAct.AcceptedAnswers);
                Assert.Equal(expAct.RubricCriteria, actAct.RubricCriteria);
                Assert.Equal(expAct.ReferenceFiles, actAct.ReferenceFiles);
            }
        }

        foreach (var (lessonId, expVariants) in original.StudyAssessments)
        {
            var actVariants = loaded.StudyAssessments[lessonId];
            Assert.Equal(expVariants.Length, actVariants.Length);
            for (var v = 0; v < expVariants.Length; v++)
            {
                Assert.Equal(expVariants[v].Length, actVariants[v].Length);
                for (var q = 0; q < expVariants[v].Length; q++)
                {
                    Assert.Equal(expVariants[v][q].EffectiveKind, actVariants[v][q].EffectiveKind);
                    Assert.Equal(expVariants[v][q].Answer, actVariants[v][q].Answer);
                    Assert.Equal(expVariants[v][q].AcceptedAnswers, actVariants[v][q].AcceptedAnswers);
                    Assert.Equal(expVariants[v][q].OptionHints, actVariants[v][q].OptionHints);
                    Assert.Equal(expVariants[v][q].Placeholder, actVariants[v][q].Placeholder);
                }
            }
        }
    }
}
