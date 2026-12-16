using System.Data;
using System.Text.Json;
using System.Text.Json.Serialization.Metadata;
using ILearn.Infrastructure.Server.Shared;
using Npgsql;

namespace ILearn.Infrastructure.Server.Learning;

/// <summary>PostgreSQL persistence repository with optimistic JSONB progress concurrency and relational lab/attempt tables.</summary>
public sealed class PlayerRepository(NpgsqlDataSource source, SchemaInitializer schema) : IPlayerRepository
{
    static readonly JsonSerializerOptions ServerProgressJson = CreateServerProgressOptions();
    readonly SemaphoreSlim gate = new(1, 1);

    static JsonSerializerOptions CreateServerProgressOptions()
    {
        var resolver = new DefaultJsonTypeInfoResolver();
        resolver.Modifiers.Add(typeInfo =>
        {
            if (typeInfo.Type != typeof(StudyProgress)) return;
            for (var i = typeInfo.Properties.Count - 1; i >= 0; i--)
            {
                if (typeInfo.Properties[i].Name is nameof(StudyProgress.LabProgress) or nameof(StudyProgress.AssessmentAttempts))
                    typeInfo.Properties.RemoveAt(i);
            }
        });
        return new JsonSerializerOptions { TypeInfoResolver = resolver };
    }

    public async Task<Player> Profile(Guid owner)
    {
        return await StorageErrors.Run(async () =>
        {
            await using var command = source.CreateCommand("SELECT name, avatar FROM profiles WHERE id = $1");
            command.Parameters.AddWithValue(owner);
            await using var reader = await command.ExecuteReaderAsync();
            if (!await reader.ReadAsync()) throw new UnauthorizedAccessException();
            return new Player(owner, reader.GetString(0), reader.GetString(1));
        });
    }

    public async Task SaveProfile(Player player)
    {
        await StorageErrors.Run(async () =>
        {
            if (!PlayerPolicies.IsValidName(player.Name) || !PlayerPolicies.IsValidAvatar(player.Avatar))
                throw new ArgumentException("نام یا کاراکتر معتبر نیست.");
            var name = player.Name.Trim();
            await using var command = source.CreateCommand(
                "UPDATE profiles SET name = $1, normalized_name = $2, avatar = $3 WHERE id = $4");
            command.Parameters.AddWithValue(name);
            command.Parameters.AddWithValue(name.ToUpperInvariant());
            command.Parameters.AddWithValue(player.Avatar);
            command.Parameters.AddWithValue(player.Id);
            await command.ExecuteNonQueryAsync();
        });
    }

    public async Task Avatar(Guid owner, string avatar)
    {
        await StorageErrors.Run(async () =>
        {
            if (!PlayerPolicies.IsValidAvatar(avatar))
                throw new ArgumentException();
            await using var command = source.CreateCommand("UPDATE profiles SET avatar = $1 WHERE id = $2");
            command.Parameters.AddWithValue(avatar);
            command.Parameters.AddWithValue(owner);
            await command.ExecuteNonQueryAsync();
        });
    }

    public async Task<Progress> Load(Guid owner)
    {
        return await StorageErrors.Run(async () =>
        {
            await schema.Initialize();
            await using var connection = await source.OpenConnectionAsync();
            await using (var insert = new NpgsqlCommand("INSERT INTO progress(profile_id, data) VALUES($1, '{}') ON CONFLICT DO NOTHING", connection))
            {
                insert.Parameters.AddWithValue(owner);
                await insert.ExecuteNonQueryAsync();
            }

            await using var transaction = await connection.BeginTransactionAsync(IsolationLevel.RepeatableRead);

            Progress result;
            await using (var command = new NpgsqlCommand("SELECT data::text, revision FROM progress WHERE profile_id = $1", connection, transaction))
            {
                command.Parameters.AddWithValue(owner);
                await using var reader = await command.ExecuteReaderAsync();
                await reader.ReadAsync();
                result = JsonSerializer.Deserialize<Progress>(reader.GetString(0)) ?? throw new InvalidDataException();
                result.Revision = reader.GetInt64(1);
            }

            result.Study ??= new();
            result.Study.LabProgress ??= [];
            result.Study.AssessmentAttempts ??= [];

            await LabProgressBatchWriter.ReadAsync(connection, transaction, owner, result.Study.LabProgress);
            await AssessmentAttemptBatchWriter.ReadAsync(connection, transaction, owner, result.Study.AssessmentAttempts);

            await transaction.CommitAsync();
            return ProgressMigrator.NormalizeOnLoad(result);
        });
    }

    public async Task Save(Guid owner, Progress progress)
    {
        await StorageErrors.Run(async () =>
        {
            await schema.Initialize();
            await gate.WaitAsync();
            try
            {
                ProgressMigrator.NormalizeOnLoad(progress);
                await using var connection = await source.OpenConnectionAsync();
                await using var transaction = await connection.BeginTransactionAsync();

                long nextRevision;
                await using (var command = new NpgsqlCommand(
                    "UPDATE progress SET data = $1::jsonb, revision = revision + 1 WHERE profile_id = $2 AND revision = $3 RETURNING revision",
                    connection, transaction))
                {
                    command.Parameters.AddWithValue(JsonSerializer.Serialize(progress, ServerProgressJson));
                    command.Parameters.AddWithValue(owner);
                    command.Parameters.AddWithValue(progress.Revision);
                    var scalar = await command.ExecuteScalarAsync()
                        ?? throw new InvalidOperationException("پیشرفت حسابت در تب دیگری تغییر کرده. نوشته‌ات اینجا باقی مانده؛ قبل از بستن صفحه نگهش دار.");
                    nextRevision = (long)scalar;
                }

                await using (var batch = new NpgsqlBatch(connection, transaction))
                {
                    foreach (var lp in progress.Study.LabProgress.Values)
                    {
                        if (!string.IsNullOrWhiteSpace(lp.LabId))
                            batch.BatchCommands.Add(LabProgressBatchWriter.BuildUpsertCommand(owner, lp));
                    }

                    var seenAttemptIds = new HashSet<Guid>();
                    foreach (var attempt in progress.Study.AssessmentAttempts)
                    {
                        if (seenAttemptIds.Add(attempt.Id))
                            batch.BatchCommands.Add(AssessmentAttemptBatchWriter.BuildInsertCommand(owner, attempt));
                    }

                    if (batch.BatchCommands.Count > 0)
                        await batch.ExecuteNonQueryAsync();
                }

                await transaction.CommitAsync();
                progress.Revision = nextRevision;
            }
            finally
            {
                gate.Release();
            }
        });
    }
}
