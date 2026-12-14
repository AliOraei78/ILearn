using Npgsql;

namespace ILearn.Tests;

[Collection("Postgres")]
public sealed class PersistenceIntegrationTests(PostgresTestCluster cluster)
{
    [Fact]
    public async Task ProgressIsolationOptimisticConcurrencyAndTutorChatRoundTrip()
    {
        await using var source = NpgsqlDataSource.Create(cluster.PersistenceConnection);
        await new SchemaInitializer(source).Initialize();

        var first = Guid.NewGuid();
        var second = Guid.NewGuid();

        foreach (var id in new[] { first, second })
        {
            await using var cmd = source.CreateCommand(
                "INSERT INTO profiles(id, name, normalized_name, password_hash, avatar, email, email_confirmed) VALUES($1, $1::text, $1::text, 'hash', 'avatar-01', $1::text || '@example.test', true)");
            cmd.Parameters.AddWithValue(id);
            await cmd.ExecuteNonQueryAsync();
        }

        var store = new PlayerRepository(source, new SchemaInitializer(source));
        var firstProgress = await store.Load(first);
        firstProgress.Study.Topics["CSJ01"] = new()
        {
            GuidedResponses = { ["workshop"] = new("draft", [], true) }
        };
        await store.Save(first, firstProgress);

        Assert.Empty((await store.Load(second)).Study.Topics);

        var stale = await store.Load(first);
        var fresh = await store.Load(first);
        await store.Save(first, fresh);

        var ex = await Assert.ThrowsAsync<InvalidOperationException>(() => store.Save(first, stale));
        Assert.Contains("تب", ex.Message);
        Assert.Equal("draft", (await store.Load(first)).Study.Topics["CSJ01"].GuidedResponses["workshop"].Draft);

        var chat = new TutorChatStore(source);
        var threadA = await chat.CreateThread(first, "گفت‌وگوی اول", "CSJ01", default);
        var (t1, _) = await chat.Append(first, threadA.Id, "CSJ01", "سؤال اول", "پاسخ اول", default);
        var (t2, _) = await chat.Append(first, threadA.Id, "CSJ01", "سؤال دوم", "پاسخ دوم", default);
        Assert.True(t2 > t1);

        var latest = await chat.ReadNewest(first, threadA.Id, null, 1, default);
        Assert.Single(latest);
        Assert.Equal("سؤال دوم", latest[0].Question);
        Assert.Equal(threadA.Id, latest[0].ThreadId);

        var older = await chat.ReadNewest(first, threadA.Id, t2, 5, default);
        Assert.Single(older);
        Assert.Equal("سؤال اول", older[0].Question);

        var threadB = await chat.CreateThread(first, "گفت‌وگوی دوم", "RAJ01", default);
        await chat.Append(first, threadB.Id, "RAJ01", "سؤال REST", "پاسخ REST", default);

        var listed = await chat.ListThreads(first, 20, default);
        Assert.Equal([threadB.Id, threadA.Id], listed.Select(t => t.Id));
        Assert.Equal(1, listed[0].TurnCount);
        Assert.Equal(2, listed[1].TurnCount);

        Assert.True(await chat.RenameThread(first, threadA.Id, "نام جدید", default));
        Assert.Equal("نام جدید", (await chat.GetThread(first, threadA.Id, default))!.Title);

        // Anti-IDOR isolation across every operation
        Assert.Empty(await chat.ListThreads(second, 20, default));
        Assert.Null(await chat.GetThread(second, threadA.Id, default));
        Assert.Empty(await chat.ReadNewest(second, threadA.Id, null, 5, default));
        Assert.False(await chat.RenameThread(second, threadA.Id, "نفوذ", default));
        Assert.False(await chat.DeleteThread(second, threadA.Id, default));
        await Assert.ThrowsAsync<UnauthorizedAccessException>(() =>
            chat.Append(second, threadA.Id, "CSJ01", "تلاش غیرمجاز", "نباید ذخیره شود", default));

        Assert.True(await chat.DeleteThread(first, threadB.Id, default));
        Assert.Null(await chat.GetThread(first, threadB.Id, default));
        Assert.Empty(await chat.ReadNewest(first, threadB.Id, null, 5, default));

        // Legacy turn backfill migration on re-initialization
        await using (var legacyInsert = source.CreateCommand(
            "INSERT INTO tutor_chat_turns(profile_id, topic, question, answer) VALUES ($1, 'CSJ02', 'سؤال قدیمی', 'پاسخ قدیمی')"))
        {
            legacyInsert.Parameters.AddWithValue(second);
            await legacyInsert.ExecuteNonQueryAsync();
        }
        await new SchemaInitializer(source).Initialize();
        var migratedThreads = await chat.ListThreads(second, 20, default);
        var migrated = Assert.Single(migratedThreads);
        Assert.Equal("گفت‌وگوی پیشین", migrated.Title);
        Assert.Equal("CSJ02", migrated.Topic);
        Assert.Equal(1, migrated.TurnCount);
        var migratedTurns = await chat.ReadNewest(second, migrated.Id, null, 5, default);
        Assert.Equal("سؤال قدیمی", Assert.Single(migratedTurns).Question);

        // Relational UserLabProgress + append-only UserAssessmentAttempts round-trip via atomic Save + pruning + anti-IDOR
        var lab = new UserLabProgress
        {
            ChapterId = "CSJ18",
            LabId = "CSJ18-LAB-02",
            Status = LabProgressStatus.InProgress,
            CurrentStep = 2,
            PredictAnswer = "Multiple enumeration",
            CompletedCheckpoints = ["predict", "run"],
            SpentSeconds = 420,
            RemainingEstimatedMinutes = 15,
            ReadmeLogDraft = "Saved benchmark note",
            StartedAt = new DateTimeOffset(2026, 12, 6, 10, 0, 0, TimeSpan.FromHours(3.5)),
            UpdatedAt = new DateTimeOffset(2026, 12, 6, 10, 7, 0, TimeSpan.FromHours(3.5))
        };
        var attemptId = Guid.NewGuid();
        var studyDate = new DateOnly(2026, 12, 6);
        var attempt = new UserAssessmentAttempt(
            attemptId, "CSJ18", 0, AssessmentAttemptMode.TestOut, "offline-rubric",
            "پاسخ TestOut", ["پیگیری"], [1, 2], [], 75, 70, true, [], [], [],
            new DateTimeOffset(2026, 12, 6, 10, 10, 0, TimeSpan.FromHours(3.5)),
            StudyDate: studyDate);
        var practiceAttemptId = Guid.NewGuid();
        var practiceAttempt = new UserAssessmentAttempt(
            practiceAttemptId, "CSJ18", 1, AssessmentAttemptMode.Practice, "offline-rubric",
            "پاسخ تکمیلی", ["پیگیری"], [0], [], 90, 70, true, [], [], [],
            new DateTimeOffset(2026, 12, 6, 10, 12, 0, TimeSpan.FromHours(3.5)),
            StudyDate: studyDate);

        var firstToSave = await store.Load(first);
        firstToSave.Study.LabProgress[lab.LabId] = lab;
        firstToSave.Study.AssessmentAttempts.Add(attempt);
        firstToSave.Study.AssessmentAttempts.Add(attempt); // duplicate must deduplicate cleanly
        firstToSave.Study.AssessmentAttempts.Add(practiceAttempt);
        await store.Save(first, firstToSave);

        var loadedFirstAfterRelational = await store.Load(first);
        Assert.Equal(15, loadedFirstAfterRelational.Study.LabProgress["CSJ18-LAB-02"].RemainingEstimatedMinutes);
        Assert.Equal(2, loadedFirstAfterRelational.Study.LabProgress["CSJ18-LAB-02"].CurrentStep);
        Assert.Equal(2, loadedFirstAfterRelational.Study.AssessmentAttempts.Count);
        var savedAttempt = loadedFirstAfterRelational.Study.AssessmentAttempts.Single(a => a.Id == attemptId);
        Assert.Equal(AssessmentAttemptMode.TestOut, savedAttempt.AttemptMode);
        Assert.Equal(studyDate, savedAttempt.StudyDate);
        Assert.Contains(loadedFirstAfterRelational.Study.AssessmentAttempts,
            a => a.Id == practiceAttemptId && a.AttemptMode == AssessmentAttemptMode.Practice && a.StudyDate == studyDate);

        // Two distinct profiles may reuse the same attempt GUID cleanly (composite PK (profile_id, id))
        var secondForSharedId = await store.Load(second);
        secondForSharedId.Study.AssessmentAttempts.Add(attempt);
        await store.Save(second, secondForSharedId);
        Assert.Single((await store.Load(second)).Study.AssessmentAttempts);

        // Optimistic concurrency conflict rolls back relational attempt writes cleanly
        var conflictStale = await store.Load(first);
        var conflictFresh = await store.Load(first);
        await store.Save(first, conflictFresh);
        conflictStale.Study.AssessmentAttempts.Add(attempt with { Id = Guid.NewGuid(), Score = 40 });
        await Assert.ThrowsAsync<InvalidOperationException>(() => store.Save(first, conflictStale));
        Assert.Equal(2, (await store.Load(first)).Study.AssessmentAttempts.Count);

        // CHECK constraint rejects invalid attempt_mode
        var checkEx = await Assert.ThrowsAsync<PostgresException>(async () =>
        {
            await using var badCmd = source.CreateCommand(
                "INSERT INTO user_assessment_attempts(id, profile_id, chapter_id, scenario_order, attempt_mode, evaluation_mode, score, pass_threshold, passed) VALUES ($1, $2, 'CSJ18', 0, 'InvalidMode', 'offline-rubric', 50, 70, false)");
            badCmd.Parameters.AddWithValue(Guid.NewGuid());
            badCmd.Parameters.AddWithValue(first);
            await badCmd.ExecuteNonQueryAsync();
        });
        Assert.Equal("23514", checkEx.SqlState);

        // Both LabProgress (upsert-only) and AssessmentAttempts (append-only) must resist accidental deletion from partial/empty payloads.
        var beforeDelete = await store.Load(first);
        beforeDelete.Study.LabProgress.Remove("CSJ18-LAB-02");
        beforeDelete.Study.AssessmentAttempts.Clear();
        beforeDelete.Study.AssessmentAttempts.Add(attempt with { Score = 10, Passed = false });
        await store.Save(first, beforeDelete);
        var loadedAfterSave = await store.Load(first);
        Assert.True(loadedAfterSave.Study.LabProgress.ContainsKey("CSJ18-LAB-02"));
        Assert.Equal(2, loadedAfterSave.Study.AssessmentAttempts.Count);
        Assert.Equal(75, loadedAfterSave.Study.AssessmentAttempts.Single(a => a.Id == attemptId).Score);

        // Deleting profile row cascades cleanly to user_assessment_attempts (after clearing non-cascading progress row)
        await using (var delProgress = source.CreateCommand("DELETE FROM progress WHERE profile_id = $1"))
        {
            delProgress.Parameters.AddWithValue(second);
            await delProgress.ExecuteNonQueryAsync();
        }
        await using (var delProfile = source.CreateCommand("DELETE FROM profiles WHERE id = $1"))
        {
            delProfile.Parameters.AddWithValue(second);
            await delProfile.ExecuteNonQueryAsync();
        }
        await using (var countRemaining = source.CreateCommand("SELECT COUNT(*) FROM user_assessment_attempts WHERE profile_id = $1"))
        {
            countRemaining.Parameters.AddWithValue(second);
            Assert.Equal(0L, (long)(await countRemaining.ExecuteScalarAsync())!);
        }
    }
}
