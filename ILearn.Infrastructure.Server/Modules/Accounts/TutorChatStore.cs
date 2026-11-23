using ILearn.Application.Reviewing;
using Npgsql;

namespace ILearn.Infrastructure.Accounts;

public sealed class TutorChatStore(NpgsqlDataSource source) : ITutorChatStore
{
    public async Task<IReadOnlyList<TutorTurn>> ReadNewest(Guid owner, long? before, int count, CancellationToken ct)
    {
        await using var command = source.CreateCommand("""
            SELECT id, topic, question, answer
              FROM tutor_chat_turns
             WHERE profile_id = $1 AND id < $2
             ORDER BY id DESC
             LIMIT $3
            """);
        command.Parameters.AddWithValue(owner);
        command.Parameters.AddWithValue(before ?? long.MaxValue);
        command.Parameters.AddWithValue(count);
        await using var reader = await command.ExecuteReaderAsync(ct);
        var turns = new List<TutorTurn>();
        while (await reader.ReadAsync(ct))
            turns.Add(new(reader.GetInt64(0), reader.GetString(1), reader.GetString(2), reader.GetString(3)));
        return turns;
    }

    public async Task<long> Append(Guid owner, string topic, string question, string answer, CancellationToken ct)
    {
        await using var command = source.CreateCommand("""
            INSERT INTO tutor_chat_turns(profile_id, topic, question, answer)
            VALUES ($1, $2, $3, $4)
            RETURNING id
            """);
        command.Parameters.AddWithValue(owner);
        command.Parameters.AddWithValue(topic);
        command.Parameters.AddWithValue(question);
        command.Parameters.AddWithValue(answer);
        return (long)(await command.ExecuteScalarAsync(ct))!;
    }
}
