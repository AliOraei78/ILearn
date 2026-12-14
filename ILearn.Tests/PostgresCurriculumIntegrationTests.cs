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

        var packPath = Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "../../../../artifacts/curriculum-study.pack"));
        var original = CurriculumSnapshot.ReadPack(await File.ReadAllBytesAsync(packPath));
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

        Assert.Equal(11, ExpectedTables.Length);
        foreach (var table in ExpectedTables)
            Assert.Contains(table, foundTables);

        Assert.DoesNotContain("curriculum_activities", foundTables);
        Assert.DoesNotContain("curriculum_activity_files", foundTables);
        Assert.DoesNotContain("curriculum_session_activities", foundTables);
        Assert.DoesNotContain("curriculum_assessment_questions", foundTables);
        Assert.DoesNotContain(foundTables, t => t.StartsWith("code_room_", StringComparison.Ordinal));
        Assert.DoesNotContain(foundTables, t => t.StartsWith("interview_", StringComparison.Ordinal));
        Assert.DoesNotContain("curriculum_course_placements", foundTables);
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
                    OR (table_name = 'curriculum_courses' AND column_name = 'track')
                    OR (table_name = 'curriculum_chapter_job_ready' AND column_name = 'project_checklist'))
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
            Assert.Equal(expLesson.PracticalLabs, actLesson.PracticalLabs);
            Assert.Equal(expLesson.Sessions.Length, actLesson.Sessions.Length);
            for (var i = 0; i < expLesson.Sessions.Length; i++)
            {
                Assert.Equal(expLesson.Sessions[i].ResumeIndex, actLesson.Sessions[i].ResumeIndex);
                Assert.Equal(expLesson.Sessions[i].SessionType, actLesson.Sessions[i].SessionType);
                Assert.Equal(expLesson.Sessions[i].EstimatedMinutes, actLesson.Sessions[i].EstimatedMinutes);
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

        Assert.True(loaded.StudyAssessments is null or { Count: 0 });
    }

    [Fact]
    public async Task ModularV4SchemaRealPackRoundTripAndRepeatedMigrateProduceZeroDuplicateConstraints()
    {
        var cs = await cluster.CreateDatabaseAsync("curriculum_v5_pack");
        var packPath = Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "../../../../artifacts/curriculum-study.pack"));
        var pack = CurriculumSnapshot.ReadPack(await File.ReadAllBytesAsync(packPath));

        await using var source = NpgsqlDataSource.Create(cs);
        var curriculum = new PostgresCurriculum(source);
        await curriculum.Initialize();
        await CurriculumPublisher.Write(source, pack);

        // Re-running Initialize + SchemaInitializer repeatedly must NEVER create duplicate CHECK/FK constraints
        await new SchemaInitializer(source).Initialize();
        await curriculum.Initialize();
        await new SchemaInitializer(source).Initialize();

        var verified = await DatabaseValidator.VerifyAsync(source);
        AssertSnapshotEquivalent(pack, verified);
        var reloaded = (await curriculum.Read())!.Content;
        AssertSnapshotEquivalent(pack, reloaded);

        // Also round-trip a modular fixture with synthetic CSJ18 to ensure empty StudyAssessments & Lab triggers behave identically
        var csModular = await cluster.CreateDatabaseAsync("curriculum_modular_sample");
        await using var modSource = NpgsqlDataSource.Create(csModular);
        var modCurriculum = new PostgresCurriculum(modSource);
        var rawMod = CurriculumTestBuilder.BuildWithModularChapter();
        var csj18 = rawMod.Lessons.Single(l => l.Id == "CSJ18");
        var standaloneCsj18 = new Lesson
        {
            Id = csj18.Id,
            CourseId = csj18.CourseId,
            Phase = csj18.Phase,
            PhaseTitle = csj18.PhaseTitle,
            Title = csj18.Title,
            Objective = csj18.Objective,
            Summary = csj18.Summary,
            Example = csj18.Example,
            ExampleOutput = csj18.ExampleOutput,
            Prerequisites = [],
            Sessions = csj18.Sessions,
            Activities = [],
            PracticalLabs = csj18.PracticalLabs,
            JobReady = csj18.JobReady
        };
        var modSample = new CurriculumSnapshot(
            [rawMod.Courses.Single(c => c.Id == Lesson.CSharpCoreSubject)],
            [standaloneCsj18]).Validate().RequirePublishedEdition();
        await modCurriculum.Initialize();
        await CurriculumPublisher.Write(modSource, modSample);
        var reloadedMod = (await modCurriculum.Read())!.Content;
        AssertSnapshotEquivalent(modSample, reloadedMod);

        await using var conn = await source.OpenConnectionAsync();

        // 1. Assert zero duplicate constraints per table + constraint_def across all curriculum & account tables
        await using (var dupCmd = new NpgsqlCommand("""
            SELECT COUNT(*) FROM (
                SELECT conrelid, contype, pg_get_constraintdef(oid) AS def
                FROM pg_constraint
                WHERE connamespace = 'public'::regnamespace
                GROUP BY conrelid, contype, pg_get_constraintdef(oid)
                HAVING COUNT(*) > 1
            ) d
            """, conn))
        {
            Assert.Equal(0L, (long)(await dupCmd.ExecuteScalarAsync())!);
        }

        // 2. Assert schema_version == 5 and triggers exist for all 10 entity curriculum tables
        await using (var verCmd = new NpgsqlCommand("SELECT schema_version, revision FROM curriculum_revision WHERE singleton", conn))
        await using (var rdr = await verCmd.ExecuteReaderAsync())
        {
            Assert.True(await rdr.ReadAsync());
            Assert.Equal(5, rdr.GetInt32(0));
        }

        await using (var trigCmd = new NpgsqlCommand("""
            SELECT COUNT(DISTINCT event_object_table)
            FROM information_schema.triggers
            WHERE trigger_schema = 'public' AND trigger_name = 'curriculum_changed'
            """, conn))
        {
            Assert.Equal((long)CurriculumSchema.AllEntityTables.Count, (long)(await trigCmd.ExecuteScalarAsync())!);
        }

        // 3. Updating curriculum_practical_labs fires bump_curriculum_revision trigger
        long revBefore;
        await using (var r1 = new NpgsqlCommand("SELECT revision FROM curriculum_revision WHERE singleton", conn))
            revBefore = (long)(await r1.ExecuteScalarAsync())!;
        await using (var upd = new NpgsqlCommand("UPDATE curriculum_practical_labs SET estimated_minutes = estimated_minutes WHERE id = 'CSJ18-LAB-01'", conn))
            await upd.ExecuteNonQueryAsync();
        long revAfter;
        await using (var r2 = new NpgsqlCommand("SELECT revision FROM curriculum_revision WHERE singleton", conn))
            revAfter = (long)(await r2.ExecuteScalarAsync())!;
        Assert.Equal(revBefore + 1, revAfter);

        // 4. Verify v4 -> v5 migration drops dead activity/assessment tables cleanly while preserving modular chapters
        var csV4 = await cluster.CreateDatabaseAsync("curriculum_v4_upgrade");
        await using var v4Source = NpgsqlDataSource.Create(csV4);
        var v4Curriculum = new PostgresCurriculum(v4Source);
        await v4Curriculum.Initialize();
        await CurriculumPublisher.Write(v4Source, pack);
        await using (var simulateV4 = await v4Source.OpenConnectionAsync())
        {
            await using var cmdDown = new NpgsqlCommand("""
                CREATE TABLE curriculum_activities (id text);
                CREATE TABLE curriculum_activity_files (id text);
                CREATE TABLE curriculum_session_activities (id text);
                CREATE TABLE curriculum_assessment_questions (id text);
                UPDATE curriculum_revision SET schema_version = 4 WHERE singleton;
                """, simulateV4);
            await cmdDown.ExecuteNonQueryAsync();
        }
        await v4Curriculum.Initialize();
        await AssertNormalizedSchema(v4Source);
        var upgradedLoaded = (await v4Curriculum.Read())!.Content;
        Assert.Equal(pack.Lessons.Count, upgradedLoaded.Lessons.Count);

        // 5. Verify curriculum_chapter_interview_rubric.linked_lab_id FK rejects missing lab IDs
        var modRubricFk = await Assert.ThrowsAsync<PostgresException>(async () =>
        {
            await using var cmd = modSource.CreateCommand(
                "INSERT INTO curriculum_chapter_interview_rubric(chapter_id, scenario_order, sort_order, criterion, weight, linked_lab_id) VALUES ('CSJ18', 0, 99, 'Invalid', 10, 'NO-SUCH-LAB')");
            await cmd.ExecuteNonQueryAsync();
        });
        Assert.Equal("23503", modRubricFk.SqlState);
    }
}
