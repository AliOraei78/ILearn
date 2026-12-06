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

        var store = new PlayerRepository(source);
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
    }
}
