using System.Text.Json;
using ILearn.ContentTool;
using Npgsql;

namespace ILearn.Tests;

[Collection("Postgres")]
public sealed class PostgresCurriculumIntegrationTests(PostgresTestCluster cluster)
{
    static readonly string[] ExpectedTables =
    [
        "curriculum_revision",
        "curriculum_courses",
        "curriculum_phases",
        "curriculum_chapters",
        "curriculum_chapter_prerequisites",
        "curriculum_course_placements",
        "curriculum_chapter_job_ready",
        "curriculum_chapter_interview_scenarios",
        "curriculum_chapter_interview_rubric",
        "curriculum_sessions",
        "curriculum_activities",
        "curriculum_activity_files",
        "curriculum_session_activities",
        "curriculum_assessment_questions",
        "curriculum_retired_xp",
        "code_room_templates",
        "code_room_subjects",
        "code_room_exercises",
        "code_room_exercise_files",
        "interview_subjects",
        "interview_sources",
        "interview_questions",
        "interview_question_sources"
    ];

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
        await using (var cmd = source.CreateCommand("UPDATE interview_questions SET title = title WHERE subject_id = 'csharp' AND id = 'C001'"))
            await cmd.ExecuteNonQueryAsync();
        var afterInterviewEdit = (await store.Read(revBefore))!;
        Assert.True(afterInterviewEdit.Number > revBefore);

        await using (var cmd = source.CreateCommand("UPDATE code_room_exercises SET topic_title = topic_title WHERE subject_id = 'redis'"))
            await cmd.ExecuteNonQueryAsync();
        var afterCodeRoomEdit = (await store.Read(afterInterviewEdit.Number))!;
        Assert.True(afterCodeRoomEdit.Number > afterInterviewEdit.Number);

        await using (var cmd = source.CreateCommand("UPDATE curriculum_sessions SET title = title WHERE chapter_id = 'R001' AND resume_index = 0"))
            await cmd.ExecuteNonQueryAsync();
        var afterSessionEdit = (await store.Read(afterCodeRoomEdit.Number))!;
        Assert.True(afterSessionEdit.Number > afterCodeRoomEdit.Number);

        // Verify database constraints reject invalid rows.
        var fkEx = await Assert.ThrowsAsync<PostgresException>(async () =>
        {
            await using var cmd = source.CreateCommand(
                "INSERT INTO code_room_exercises(exercise_key, subject_id, topic_code, topic_title, template_id, activity_id, sort_order, kind, title, prompt, explanation, solution) VALUES ('bad', 'missing-subj', 'x', 't', 'implement', 'id', 999, 'workshop', 'title', 'p', 'e', 's')");
            await cmd.ExecuteNonQueryAsync();
        });
        Assert.Equal("23503", fkEx.SqlState);

        var checkEx = await Assert.ThrowsAsync<PostgresException>(async () =>
        {
            await using var cmd = source.CreateCommand(
                "INSERT INTO code_room_exercises(exercise_key, subject_id, chapter_id, topic_code, topic_title, template_id, activity_id, sort_order, kind, title, prompt, explanation, solution) VALUES ('bad2', 'csharp', 'R001', 'R002', 't', 'implement', 'id', 998, 'workshop', 'title', 'p', 'e', 's')");
            await cmd.ExecuteNonQueryAsync();
        });
        Assert.Equal("23514", checkEx.SqlState);

        // Verify replacing published edition retains previous earned XP and increments revision.
        var next = CurriculumPublisher.KeepEarnedRewards(original, verified);
        await CurriculumPublisher.Write(source, next, afterSessionEdit.Number);
        var republished = (await store.Read(afterSessionEdit.Number))!;
        Assert.True(republished.Number > afterSessionEdit.Number);
    }

    [Fact]
    public async Task LegacyJsonSchemaMigratesAtomicallyToEntityCentricV2()
    {
        var full = CurriculumTestBuilder.Build();
        var coreIds = full.Courses.Where(c => c.IsCore).Select(c => c.Id).ToHashSet(StringComparer.Ordinal);
        var original = new CurriculumSnapshot(
            [.. full.Courses.Where(c => !c.IsCore)],
            [.. full.Lessons.Where(l => !coreIds.Contains(l.Subject))],
            full.CodeRoomSamples,
            full.Interviews,
            full.StudyAssessments
                .Where(kv => full.Lessons.Any(l => l.Id == kv.Key && !coreIds.Contains(l.Subject)))
                .ToDictionary(kv => kv.Key, kv => kv.Value, StringComparer.Ordinal),
            full.RetiredActivityXp)
        {
            CodeSubjects = full.CodeSubjects,
            CodeTemplates = full.CodeTemplates
        }.Validate().RequirePublishedEdition();
        await using var source = NpgsqlDataSource.Create(cluster.MigrationConnection);

        await using (var conn = await source.OpenConnectionAsync())
        {
            await using (var setup = new NpgsqlCommand("""
                CREATE TABLE curriculum_revision (
                    singleton boolean PRIMARY KEY CHECK (singleton),
                    revision bigint NOT NULL DEFAULT 0,
                    study_routine boolean NOT NULL DEFAULT true
                );
                INSERT INTO curriculum_revision(singleton, revision, study_routine) VALUES (true, 5, true);

                CREATE TABLE curriculum_courses (
                    id text PRIMARY KEY,
                    sort_order integer NOT NULL UNIQUE,
                    title text NOT NULL,
                    display_title text NOT NULL,
                    summary text NOT NULL
                );
                CREATE TABLE curriculum_phases (
                    course_id text REFERENCES curriculum_courses(id) ON DELETE CASCADE,
                    number integer NOT NULL,
                    title text NOT NULL,
                    PRIMARY KEY (course_id, number)
                );
                CREATE TABLE curriculum_chapters (
                    id text PRIMARY KEY,
                    course_id text NOT NULL,
                    phase_number integer NOT NULL,
                    sort_order integer NOT NULL UNIQUE,
                    archived boolean NOT NULL DEFAULT false,
                    title text NOT NULL,
                    summary text NOT NULL,
                    topics text NOT NULL,
                    objective text NOT NULL,
                    example text NOT NULL,
                    example_output text NOT NULL,
                    FOREIGN KEY (course_id, phase_number) REFERENCES curriculum_phases(course_id, number)
                );
                CREATE TABLE curriculum_chapter_prerequisites (
                    chapter_id text REFERENCES curriculum_chapters(id) ON DELETE CASCADE,
                    prerequisite_id text REFERENCES curriculum_chapters(id),
                    sort_order integer NOT NULL,
                    PRIMARY KEY (chapter_id, prerequisite_id)
                );
                CREATE TABLE curriculum_sessions (
                    chapter_id text REFERENCES curriculum_chapters(id) ON DELETE CASCADE,
                    resume_index integer NOT NULL,
                    sort_order integer NOT NULL,
                    title text NOT NULL,
                    goal text NOT NULL,
                    body text NOT NULL,
                    common_mistake text NOT NULL,
                    practice_prompt text,
                    practice_criteria text,
                    show_with_activity boolean,
                    PRIMARY KEY (chapter_id, resume_index)
                );
                CREATE TABLE curriculum_activities (
                    chapter_id text REFERENCES curriculum_chapters(id) ON DELETE CASCADE,
                    id text NOT NULL,
                    sort_order integer NOT NULL,
                    kind text NOT NULL,
                    title text NOT NULL,
                    prompt text NOT NULL,
                    data jsonb NOT NULL,
                    PRIMARY KEY (chapter_id, id)
                );
                CREATE TABLE curriculum_session_activities (
                    chapter_id text NOT NULL,
                    resume_index integer NOT NULL,
                    activity_id text NOT NULL,
                    sort_order integer NOT NULL,
                    PRIMARY KEY (chapter_id, activity_id)
                );
                CREATE TABLE curriculum_assessment_questions (
                    chapter_id text REFERENCES curriculum_chapters(id) ON DELETE CASCADE,
                    variant_order integer NOT NULL,
                    question_order integer NOT NULL,
                    content_version integer NOT NULL DEFAULT 0,
                    skill text NOT NULL,
                    kind text,
                    prompt text NOT NULL,
                    code text,
                    answer text NOT NULL,
                    accepted_answers text[],
                    feedback text NOT NULL,
                    options text[],
                    option_hints text[],
                    placeholder text,
                    PRIMARY KEY (chapter_id, variant_order, question_order)
                );
                CREATE TABLE curriculum_retired_xp (
                    activity_key text PRIMARY KEY,
                    xp integer NOT NULL
                );
                CREATE TABLE curriculum_code_templates (
                    id text PRIMARY KEY,
                    sort_order integer NOT NULL UNIQUE,
                    title text NOT NULL,
                    description text NOT NULL,
                    accepts_code boolean NOT NULL
                );
                CREATE TABLE curriculum_code_samples (
                    exercise_key text PRIMARY KEY,
                    sort_order integer NOT NULL UNIQUE,
                    data jsonb NOT NULL
                );
                CREATE TABLE curriculum_interviews (
                    id text PRIMARY KEY,
                    sort_order integer NOT NULL UNIQUE,
                    data jsonb NOT NULL
                );
                """, conn))
            {
                await setup.ExecuteNonQueryAsync();
            }

            await using var batch = new NpgsqlBatch(conn);
            for (var cIdx = 0; cIdx < original.Courses.Count; cIdx++)
            {
                var course = original.Courses[cIdx];
                var cmd = new NpgsqlBatchCommand("INSERT INTO curriculum_courses(id, sort_order, title, display_title, summary) VALUES ($1,$2,$3,$4,$5)");
                cmd.Parameters.AddWithValue(course.Id);
                cmd.Parameters.AddWithValue(cIdx);
                cmd.Parameters.AddWithValue(course.Title);
                cmd.Parameters.AddWithValue(course.DisplayTitle);
                cmd.Parameters.AddWithValue(course.Summary);
                batch.BatchCommands.Add(cmd);
            }
            foreach (var phase in original.Lessons.Select(l => (l.Subject, l.Phase, l.PhaseTitle)).Distinct())
            {
                var cmd = new NpgsqlBatchCommand("INSERT INTO curriculum_phases(course_id, number, title) VALUES ($1,$2,$3)");
                cmd.Parameters.AddWithValue(phase.Subject);
                cmd.Parameters.AddWithValue(phase.Phase);
                cmd.Parameters.AddWithValue(phase.PhaseTitle);
                batch.BatchCommands.Add(cmd);
            }
            for (var lIdx = 0; lIdx < original.Lessons.Count; lIdx++)
            {
                var lesson = original.Lessons[lIdx];
                var cmd = new NpgsqlBatchCommand("INSERT INTO curriculum_chapters(id, course_id, phase_number, sort_order, archived, title, summary, topics, objective, example, example_output) VALUES ($1,$2,$3,$4,false,$5,$6,$7,$8,$9,$10)");
                cmd.Parameters.AddWithValue(lesson.Id);
                cmd.Parameters.AddWithValue(lesson.Subject);
                cmd.Parameters.AddWithValue(lesson.Phase);
                cmd.Parameters.AddWithValue(lIdx);
                cmd.Parameters.AddWithValue(lesson.Title);
                cmd.Parameters.AddWithValue(lesson.Summary);
                cmd.Parameters.AddWithValue(lesson.Topics);
                cmd.Parameters.AddWithValue(lesson.Objective);
                cmd.Parameters.AddWithValue(lesson.Example);
                cmd.Parameters.AddWithValue(lesson.ExampleOutput);
                batch.BatchCommands.Add(cmd);
                for (var pIdx = 0; pIdx < lesson.Prerequisites.Length; pIdx++)
                {
                    var pCmd = new NpgsqlBatchCommand("INSERT INTO curriculum_chapter_prerequisites(chapter_id, prerequisite_id, sort_order) VALUES ($1,$2,$3)");
                    pCmd.Parameters.AddWithValue(lesson.Id);
                    pCmd.Parameters.AddWithValue(lesson.Prerequisites[pIdx]);
                    pCmd.Parameters.AddWithValue(pIdx);
                    batch.BatchCommands.Add(pCmd);
                }
                for (var sIdx = 0; sIdx < lesson.Sessions.Length; sIdx++)
                {
                    var s = lesson.Sessions[sIdx];
                    var sCmd = new NpgsqlBatchCommand("INSERT INTO curriculum_sessions(chapter_id, resume_index, sort_order, title, goal, body, common_mistake, practice_prompt, practice_criteria, show_with_activity) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10)");
                    sCmd.Parameters.AddWithValue(lesson.Id);
                    sCmd.Parameters.AddWithValue(lesson.GetSessionResumeIndex(sIdx));
                    sCmd.Parameters.AddWithValue(sIdx);
                    sCmd.Parameters.AddWithValue(s.Title);
                    sCmd.Parameters.AddWithValue(s.Goal);
                    sCmd.Parameters.AddWithValue(s.Text);
                    sCmd.Parameters.AddWithValue(s.CommonMistake);
                    sCmd.Parameters.AddWithValue((object?)s.Practice?.Prompt ?? DBNull.Value);
                    sCmd.Parameters.AddWithValue((object?)s.Practice?.Criteria ?? DBNull.Value);
                    sCmd.Parameters.AddWithValue((object?)s.Practice?.ShowWithActivity ?? DBNull.Value);
                    batch.BatchCommands.Add(sCmd);
                }
            }
            for (var cIdx = 0; cIdx < original.CodeTemplates.Count; cIdx++)
            {
                var t = original.CodeTemplates[cIdx];
                var cmd = new NpgsqlBatchCommand("INSERT INTO curriculum_code_templates(id, sort_order, title, description, accepts_code) VALUES ($1,$2,$3,$4,$5)");
                cmd.Parameters.AddWithValue(t.Id);
                cmd.Parameters.AddWithValue(cIdx);
                cmd.Parameters.AddWithValue(t.Title);
                cmd.Parameters.AddWithValue(t.Description);
                cmd.Parameters.AddWithValue(t.CodeAnswer);
                batch.BatchCommands.Add(cmd);
            }
            foreach (var lesson in original.Lessons)
            {
                for (var aIdx = 0; aIdx < lesson.Activities.Count; aIdx++)
                {
                    var act = lesson.Activities[aIdx];
                    var cmd = new NpgsqlBatchCommand("INSERT INTO curriculum_activities(chapter_id, id, sort_order, kind, title, prompt, data) VALUES ($1,$2,$3,$4,$5,$6,$7::jsonb)");
                    cmd.Parameters.AddWithValue(lesson.Id);
                    cmd.Parameters.AddWithValue(act.Id);
                    cmd.Parameters.AddWithValue(aIdx);
                    cmd.Parameters.AddWithValue(act.Kind);
                    cmd.Parameters.AddWithValue(act.Title);
                    cmd.Parameters.AddWithValue(act.Prompt);
                    cmd.Parameters.AddWithValue(JsonSerializer.Serialize(act, CurriculumSnapshot.Serialization));
                    batch.BatchCommands.Add(cmd);
                }
                for (var sIdx = 0; sIdx < lesson.Sessions.Length; sIdx++)
                {
                    var s = lesson.Sessions[sIdx];
                    var resume = lesson.GetSessionResumeIndex(sIdx);
                    for (var saIdx = 0; saIdx < s.ActivityIds.Length; saIdx++)
                    {
                        var cmd = new NpgsqlBatchCommand("INSERT INTO curriculum_session_activities(chapter_id, resume_index, activity_id, sort_order) VALUES ($1,$2,$3,$4)");
                        cmd.Parameters.AddWithValue(lesson.Id);
                        cmd.Parameters.AddWithValue(resume);
                        cmd.Parameters.AddWithValue(s.ActivityIds[saIdx]);
                        cmd.Parameters.AddWithValue(saIdx);
                        batch.BatchCommands.Add(cmd);
                    }
                }
                var variants = original.StudyAssessments[lesson.Id];
                for (var v = 0; v < variants.Length; v++)
                for (var q = 0; q < variants[v].Length; q++)
                {
                    var item = variants[v][q];
                    var cmd = new NpgsqlBatchCommand("""
                        INSERT INTO curriculum_assessment_questions(
                            chapter_id, variant_order, question_order, content_version, skill, kind,
                            prompt, code, answer, accepted_answers, feedback, options, option_hints, placeholder)
                        VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14)
                        """);
                    cmd.Parameters.AddWithValue(lesson.Id);
                    cmd.Parameters.AddWithValue(v);
                    cmd.Parameters.AddWithValue(q);
                    cmd.Parameters.AddWithValue(item.ContentVersion);
                    cmd.Parameters.AddWithValue(item.Skill);
                    cmd.Parameters.AddWithValue((object?)item.Kind ?? DBNull.Value);
                    cmd.Parameters.AddWithValue(item.Prompt);
                    cmd.Parameters.AddWithValue((object?)item.Code ?? DBNull.Value);
                    cmd.Parameters.AddWithValue(item.Answer);
                    cmd.Parameters.AddWithValue((object?)item.AcceptedAnswers ?? DBNull.Value);
                    cmd.Parameters.AddWithValue(item.Feedback);
                    cmd.Parameters.AddWithValue((object?)item.Options ?? DBNull.Value);
                    cmd.Parameters.AddWithValue((object?)item.OptionHints ?? DBNull.Value);
                    cmd.Parameters.AddWithValue((object?)item.Placeholder ?? DBNull.Value);
                    batch.BatchCommands.Add(cmd);
                }
            }
            foreach (var (key, xp) in original.RetiredActivityXp)
            {
                var cmd = new NpgsqlBatchCommand("INSERT INTO curriculum_retired_xp(activity_key, xp) VALUES ($1,$2)");
                cmd.Parameters.AddWithValue(key);
                cmd.Parameters.AddWithValue(xp);
                batch.BatchCommands.Add(cmd);
            }
            for (var eIdx = 0; eIdx < original.CodeRoomSamples.Count; eIdx++)
            {
                var sample = original.CodeRoomSamples[eIdx];
                var cmd = new NpgsqlBatchCommand("INSERT INTO curriculum_code_samples(exercise_key, sort_order, data) VALUES ($1,$2,$3::jsonb)");
                cmd.Parameters.AddWithValue(sample.Key);
                cmd.Parameters.AddWithValue(eIdx);
                cmd.Parameters.AddWithValue(JsonSerializer.Serialize(sample, CurriculumSnapshot.Serialization));
                batch.BatchCommands.Add(cmd);
            }
            for (var iIdx = 0; iIdx < original.Interviews.Count; iIdx++)
            {
                var bank = original.Interviews[iIdx];
                var cmd = new NpgsqlBatchCommand("INSERT INTO curriculum_interviews(id, sort_order, data) VALUES ($1,$2,$3::jsonb)");
                cmd.Parameters.AddWithValue(bank.Id);
                cmd.Parameters.AddWithValue(iIdx);
                cmd.Parameters.AddWithValue(JsonSerializer.Serialize(bank, CurriculumSnapshot.Serialization));
                batch.BatchCommands.Add(cmd);
            }
            await batch.ExecuteNonQueryAsync();
        }

        var store = new PostgresCurriculum(source);
        await store.Initialize();
        await store.Initialize();

        await AssertNormalizedSchema(source);
        var verified = await DatabaseValidator.VerifyAsync(source);
        var migrated = (await store.Read())!;
        Assert.Equal(6L, migrated.Number);
        AssertSnapshotEquivalent(original, migrated.Content);
        Assert.Equal(original.Lessons.Count, verified.Lessons.Count);
    }

    static async Task AssertNormalizedSchema(NpgsqlDataSource source)
    {
        await using var conn = await source.OpenConnectionAsync();

        var foundTables = new HashSet<string>(StringComparer.Ordinal);
        await using (var cmd = new NpgsqlCommand("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'", conn))
        await using (var reader = await cmd.ExecuteReaderAsync())
            while (await reader.ReadAsync()) foundTables.Add(reader.GetString(0));

        foreach (var table in ExpectedTables)
            Assert.Contains(table, foundTables);

        Assert.DoesNotContain("curriculum_interviews", foundTables);
        Assert.DoesNotContain("curriculum_code_samples", foundTables);
        Assert.DoesNotContain("curriculum_code_templates", foundTables);

        await using (var cmd = new NpgsqlCommand("""
            SELECT COUNT(*) FROM information_schema.columns
             WHERE table_schema = 'public'
               AND (table_name LIKE 'curriculum_%' OR table_name LIKE 'code_room_%' OR table_name LIKE 'interview_%')
               AND data_type IN ('json', 'jsonb')
            """, conn))
        {
            Assert.Equal(0L, (long)(await cmd.ExecuteScalarAsync())!);
        }
    }

    static void AssertSnapshotEquivalent(CurriculumSnapshot original, CurriculumSnapshot loaded)
    {
        Assert.Equal(original.Courses, loaded.Courses);
        Assert.Equal(original.Lessons.Select(l => l.Id), loaded.Lessons.Select(l => l.Id));
        Assert.Equal(original.CodeSubjects, loaded.CodeSubjects);
        Assert.Equal(original.CodeTemplates, loaded.CodeTemplates);
        Assert.Equal(original.CodeExercises.Select(e => e.Key), loaded.CodeExercises.Select(e => e.Key));
        Assert.Equal(original.RetiredActivityXp, loaded.RetiredActivityXp);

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

        foreach (var (expSub, actSub) in original.Interviews.Zip(loaded.Interviews))
        {
            Assert.Equal(expSub.Id, actSub.Id);
            Assert.Equal(expSub.Sources.Select(s => s.Url), actSub.Sources.Select(s => s.Url));
            Assert.Equal(expSub.Questions.Count, actSub.Questions.Count);
            foreach (var (expQ, actQ) in expSub.Questions.Zip(actSub.Questions))
            {
                Assert.Equal(expQ.Activity.Id, actQ.Activity.Id);
                Assert.Equal(expQ.Preparation, actQ.Preparation);
                Assert.Equal(expQ.SourceIds, actQ.SourceIds);
            }
        }
    }
}
