using System.Text.Json;
using Npgsql;

namespace ILearn.Infrastructure.Accounts;

public sealed class PlayerRepository(NpgsqlDataSource source) : IPlayerRepository
{
    readonly SemaphoreSlim gate = new(1, 1);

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
            await using var insert = source.CreateCommand("INSERT INTO progress(profile_id, data) VALUES($1, '{}') ON CONFLICT DO NOTHING");
            insert.Parameters.AddWithValue(owner);
            await insert.ExecuteNonQueryAsync();

            await using var command = source.CreateCommand("SELECT data::text, revision FROM progress WHERE profile_id = $1");
            command.Parameters.AddWithValue(owner);
            await using var reader = await command.ExecuteReaderAsync();
            await reader.ReadAsync();
            var result = JsonSerializer.Deserialize<Progress>(reader.GetString(0)) ?? throw new InvalidDataException();
            result.Revision = reader.GetInt64(1);
            return result;
        });
    }

    public async Task Save(Guid owner, Progress progress)
    {
        await StorageErrors.Run(async () =>
        {
            await gate.WaitAsync();
            try
            {
                await using var command = source.CreateCommand(
                    "UPDATE progress SET data = $1::jsonb, revision = revision + 1 WHERE profile_id = $2 AND revision = $3 RETURNING revision");
                command.Parameters.AddWithValue(JsonSerializer.Serialize(progress));
                command.Parameters.AddWithValue(owner);
                command.Parameters.AddWithValue(progress.Revision);
                var revision = await command.ExecuteScalarAsync()
                    ?? throw new InvalidOperationException("سیوت توی تب دیگه تغییر کرده. نوشته‌ات اینجا باقی مونده؛ قبل از بستن صفحه نگهش دار.");
                progress.Revision = (long)revision;
            }
            finally
            {
                gate.Release();
            }
        });
    }
}
