using System.Collections.Concurrent;
using System.Security.Claims;
using System.Security.Cryptography;
using ILearn.Accounts;
using Microsoft.AspNetCore.Components.Authorization;
using Microsoft.AspNetCore.Identity;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Logging.Abstractions;
using Npgsql;

namespace ILearn.Tests;

[Collection("Postgres")]
public sealed class SecurityIntegrationTests(PostgresTestCluster cluster)
{
    [Fact]
    public async Task SecurityControlsAndNonPrivilegedRoleWorkUnderConcurrency()
    {
        var config = new ConfigurationBuilder()
            .AddInMemoryCollection(new Dictionary<string, string?>
            {
                ["Auth:CodeKey"] = Convert.ToBase64String(RandomNumberGenerator.GetBytes(32))
            })
            .Build();

        await using var source = NpgsqlDataSource.Create(cluster.SecurityAppConnection);
        var schema = new SchemaInitializer(source);
        await schema.Initialize();

        var accounts = new PostgresAccounts(source, config, schema);
        var sender = new MailFixture();
        var verification = new EmailVerification(source, schema, config, sender);
        const string password = "Quiet river birds sing 93!", replacement = "Bright mountain trail 42!";
        var runId = Guid.NewGuid().ToString("N");
        string Email(string name) => $"{name}-{runId}@example.test";

        async Task Sql(string sql, string email)
        {
            await using var cmd = source.CreateCommand(sql);
            cmd.Parameters.AddWithValue(email);
            await cmd.ExecuteNonQueryAsync();
        }

        async Task<long> Count(string sql, string email)
        {
            await using var cmd = source.CreateCommand(sql);
            cmd.Parameters.AddWithValue(email);
            return (long)(await cmd.ExecuteScalarAsync())!;
        }

        async Task<Player> Register(string email, string name)
        {
            await verification.Start(email, name, "avatar-01", "security-fixture");
            var token = await verification.Verify(email, sender.Codes[email]) ?? throw new Exception("No grant");
            return (await verification.SetPassword(token, password))!.Value.Player;
        }

        await using (var privileges = source.CreateCommand(
            "SELECT rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls FROM pg_roles WHERE rolname=current_user"))
            Assert.False((bool)(await privileges.ExecuteScalarAsync())!);

        var proofEmail = $"proof-{runId}@example.test";
        await verification.Start(proofEmail, "Pending QA", "avatar-07", "proof-test");
        Assert.Equal(0, await Count("SELECT count(*) FROM profiles WHERE email=$1", proofEmail));
        var proofGrant = await verification.Verify(proofEmail, sender.Codes[proofEmail]);
        Assert.NotNull(proofGrant);
        Assert.Equal(1, await Count("SELECT count(*) FROM profiles WHERE email=$1 AND email_confirmed AND avatar='avatar-07'", proofEmail));
        Assert.Equal(0, await Count("SELECT count(*) FROM pending_signups WHERE email=$1", proofEmail));

        var first = await Register(Email("security-player"), "<img src=x onerror=alert(1)>");
        var second = await Register(Email("second-player"), "Second QA player");
        Assert.Null(await accounts.Login(Email("security-player") + "' OR '1'='1", password, "sql-test"));
        Assert.Null(await accounts.Login(Email("security-player"), "wrong", "login-test"));
        Assert.Equal(first.Id, (await accounts.Login(Email("security-player"), password, "login-test"))?.Id);

        await using (var cmd = source.CreateCommand("SELECT password_hash FROM profiles WHERE id=$1"))
        {
            cmd.Parameters.AddWithValue(first.Id);
            var hash = (string)(await cmd.ExecuteScalarAsync())!;
            Assert.NotEqual(password, hash);
            Assert.NotEqual(PasswordVerificationResult.Failed, AccountPasswords.Hasher.VerifyHashedPassword(first, hash, password));
        }

        var repo = new PlayerRepository(source, new SchemaInitializer(source));
        var save = await repo.Load(first.Id);
        save.Study.Topics["CSJ01"] = new()
        {
            GuidedResponses = { ["workshop"] = new("private first-player draft", [], false) }
        };
        await repo.Save(first.Id, save);
        Assert.Empty((await repo.Load(second.Id)).Study.Topics);

        var stale = await repo.Load(first.Id);
        var fresh = await repo.Load(first.Id);
        await repo.Save(first.Id, fresh);
        await Assert.ThrowsAsync<InvalidOperationException>(() => repo.Save(first.Id, stale));

        var session = new SessionIdentity(first.Id, await accounts.CreateSession(first.Id), first.Stamp);
        Assert.True(await accounts.ValidSession(session));
        var principal = new ClaimsPrincipal(new ClaimsIdentity(
        [
            new Claim(ClaimTypes.NameIdentifier, first.Id.ToString()),
            new Claim("session", session.SessionId.ToString()),
            new Claim("stamp", first.Stamp)
        ], "Cookies"));
        var current = new CurrentPlayer(new State(principal), accounts);
        Assert.True((await new PlayerStore(repo, current).Load()).Study.Topics.ContainsKey("CSJ01"));

        await accounts.RevokeSession(session);
        await Assert.ThrowsAsync<UnauthorizedAccessException>(() => current.Get());
        Assert.False(await accounts.ValidSession(session with { PlayerId = second.Id }));

        session = new(first.Id, await accounts.CreateSession(first.Id), first.Stamp);
        await using (var cmd = source.CreateCommand("UPDATE player_sessions SET last_seen_at=clock_timestamp()-interval '25 hours' WHERE id=$1"))
        {
            cmd.Parameters.AddWithValue(session.SessionId);
            await cmd.ExecuteNonQueryAsync();
        }
        Assert.False(await accounts.ValidSession(session));

        session = new(first.Id, await accounts.CreateSession(first.Id), first.Stamp);
        await using (var cmd = source.CreateCommand("UPDATE player_sessions SET created_at=clock_timestamp()-interval '8 days' WHERE id=$1"))
        {
            cmd.Parameters.AddWithValue(session.SessionId);
            await cmd.ExecuteNonQueryAsync();
        }
        Assert.False(await accounts.ValidSession(session));

        await verification.Start(Email("blocked"), "Blocked QA", "avatar-01", "code-test");
        var correct = sender.Codes[Email("blocked")];
        for (var i = 0; i < 5; i++)
            Assert.Null(await verification.Verify(Email("blocked"), correct == "000000" ? "111111" : "000000"));
        Assert.Null(await verification.Verify(Email("blocked"), correct));

        await verification.Start(Email("expired"), "Expired QA", "avatar-01", "code-test");
        await Sql("UPDATE email_challenges SET expires_at=clock_timestamp()-interval '1 second' WHERE email=$1", Email("expired"));
        Assert.Null(await verification.Verify(Email("expired"), sender.Codes[Email("expired")]));

        async Task<bool> SendParallel()
        {
            try { await verification.Start(Email("parallel"), "Parallel QA", "avatar-01", "race-test"); return true; }
            catch (VerificationLimit) { return false; }
        }
        Assert.Equal(1, (await Task.WhenAll(Enumerable.Range(0, 4).Select(_ => SendParallel()))).Count(r => r));
        Assert.Equal(1, sender.Sent[Email("parallel")]);

        var grant = await verification.Verify(Email("parallel"), sender.Codes[Email("parallel")]);
        Assert.NotNull(grant);
        Assert.Null(await verification.Verify(Email("parallel"), sender.Codes[Email("parallel")]));

        async Task<bool> SetParallel() => await verification.SetPassword(grant!, password) is not null;
        Assert.Equal(1, (await Task.WhenAll(SetParallel(), SetParallel())).Count(r => r));

        await verification.Start(Email("expired-grant"), "Grant QA", "avatar-01", "grant-test");
        var expiredGrant = await verification.Verify(Email("expired-grant"), sender.Codes[Email("expired-grant")]);
        await Sql("UPDATE password_grants SET expires_at=clock_timestamp()-interval '1 second' WHERE profile_id=(SELECT id FROM profiles WHERE email=$1)", Email("expired-grant"));
        Assert.False(await verification.HasGrant(expiredGrant!));
        Assert.Null(await verification.SetPassword(expiredGrant!, password));

        for (var i = 0; i < 5; i++) await accounts.Login(Email("second-player"), "wrong", "lockout-test");
        await Assert.ThrowsAsync<VerificationLimit>(() => accounts.Login(Email("second-player"), password, "lockout-test"));

        await Sql("DELETE FROM email_deliveries WHERE email=$1", Email("security-player"));
        await Sql("UPDATE email_challenges SET next_send_at=clock_timestamp()-interval '1 second' WHERE email=$1", Email("security-player"));
        session = new(first.Id, await accounts.CreateSession(first.Id), first.Stamp);
        await verification.Start(Email("security-player"), null, null, "reset-test");
        var resetGrant = await verification.Verify(Email("security-player"), sender.Codes[Email("security-player")]);
        var reset = await verification.SetPassword(resetGrant!, replacement);
        Assert.NotNull(reset);
        Assert.False(reset.Value.Initial);
        Assert.False(await accounts.ValidSession(session));
        Assert.Null(await accounts.Login(Email("security-player"), password, "reset-test"));
        Assert.Equal(first.Id, (await accounts.Login(Email("security-player"), replacement, "reset-test"))?.Id);

        var updated = reset.Value.Player;
        var changedSession = new SessionIdentity(updated.Id, await accounts.CreateSession(updated.Id), updated.Stamp);
        await Assert.ThrowsAsync<ArgumentException>(() => accounts.UpdateProfile(changedSession, "QA", "wrong", password));
        await accounts.UpdateProfile(changedSession, "<img src=x onerror=alert(1)>", replacement, password);
        Assert.False(await accounts.ValidSession(changedSession));
        Assert.Equal("private first-player draft", (await repo.Load(first.Id)).Study.Topics["CSJ01"].GuidedResponses["workshop"].Draft);

        var retention = $"retention-{runId}";
        await Sql("INSERT INTO login_failures VALUES($1,'retention-test',clock_timestamp()-interval '2 days'),($1,'retention-test',clock_timestamp())", retention);
        await Sql("INSERT INTO email_deliveries VALUES($1,'retention-test',clock_timestamp()-interval '2 days'),($1,'retention-test',clock_timestamp())", retention + "@example.test");
        await Sql("INSERT INTO pending_signups(email,name,password_hash,code_hash,expires_at,next_send_at) VALUES($1,'expired fixture','','',clock_timestamp()-interval '1 day',clock_timestamp()-interval '1 day')", retention + "@example.test");
        using var cleanup = new CredentialCleanup(source, schema, NullLogger<CredentialCleanup>.Instance);
        await cleanup.Clean(default);
        Assert.Equal(1, await Count("SELECT count(*) FROM login_failures WHERE email_hash=$1", retention));
        Assert.Equal(1, await Count("SELECT count(*) FROM email_deliveries WHERE email=$1", retention + "@example.test"));
        Assert.Equal(0, await Count("SELECT count(*) FROM pending_signups WHERE email=$1", retention + "@example.test"));
        Assert.Equal("private first-player draft", (await repo.Load(first.Id)).Study.Topics["CSJ01"].GuidedResponses["workshop"].Draft);
    }

    sealed class MailFixture : IEmailSender
    {
        public readonly ConcurrentDictionary<string, string> Codes = new();
        public readonly ConcurrentDictionary<string, int> Sent = new();

        public Task Send(string email, string code)
        {
            Codes[email] = code;
            Sent.AddOrUpdate(email, 1, (_, n) => n + 1);
            return Task.CompletedTask;
        }
    }

    sealed class State(ClaimsPrincipal principal) : AuthenticationStateProvider
    {
        public override Task<AuthenticationState> GetAuthenticationStateAsync() =>
            Task.FromResult(new AuthenticationState(principal));
    }
}
