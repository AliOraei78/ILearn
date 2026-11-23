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
        firstProgress.Entries["csharp/R001/workshop"] = new() { Draft = "draft", Complete = true };
        await store.Save(first, firstProgress);

        Assert.Empty((await store.Load(second)).Entries);

        var stale = await store.Load(first);
        var fresh = await store.Load(first);
        await store.Save(first, fresh);

        var ex = await Assert.ThrowsAsync<InvalidOperationException>(() => store.Save(first, stale));
        Assert.Contains("تب", ex.Message);
        Assert.Equal("draft", (await store.Load(first)).Entries["csharp/R001/workshop"].Draft);

        var chat = new TutorChatStore(source);
        var t1 = await chat.Append(first, "R001", "سؤال اول", "پاسخ اول", default);
        var t2 = await chat.Append(first, "R001", "سؤال دوم", "پاسخ دوم", default);
        Assert.True(t2 > t1);

        var latest = await chat.ReadNewest(first, null, 1, default);
        Assert.Single(latest);
        Assert.Equal("سؤال دوم", latest[0].Question);

        var older = await chat.ReadNewest(first, t2, 5, default);
        Assert.Single(older);
        Assert.Equal("سؤال اول", older[0].Question);
        Assert.Empty(await chat.ReadNewest(second, null, 5, default));
    }
}
