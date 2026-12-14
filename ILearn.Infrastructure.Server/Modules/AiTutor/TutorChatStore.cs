using ILearn.Application.AiTutor;
using ILearn.Infrastructure.Server.Shared;
using Npgsql;

namespace ILearn.Infrastructure.Server.AiTutor;

/// <summary>PostgreSQL persistence store for scoped AI tutor conversation threads and messages.</summary>
public sealed class TutorChatStore(NpgsqlDataSource source) : ITutorChatStore
{
    public Task<IReadOnlyList<TutorThread>> ListThreads(Guid owner, int limit, CancellationToken ct) =>
        StorageErrors.Run<IReadOnlyList<TutorThread>>(async () =>
        {
            await using var command = source.CreateCommand("""
                SELECT t.id, t.title, t.topic, t.created_at, t.updated_at, COUNT(m.id)::int AS turn_count
                  FROM tutor_chat_threads t
                  LEFT JOIN tutor_chat_turns m ON m.thread_id = t.id AND m.profile_id = t.profile_id
                 WHERE t.profile_id = $1
                 GROUP BY t.id
                 ORDER BY t.updated_at DESC, t.id DESC
                 LIMIT $2
                """);
            command.Parameters.AddWithValue(owner);
            command.Parameters.AddWithValue(limit);
            await using var reader = await command.ExecuteReaderAsync(ct);
            var threads = new List<TutorThread>();
            while (await reader.ReadAsync(ct))
                threads.Add(ReadThread(reader));
            return threads;
        });

    public Task<TutorThread?> GetThread(Guid owner, Guid threadId, CancellationToken ct) =>
        StorageErrors.Run(async () =>
        {
            await using var command = source.CreateCommand("""
                SELECT t.id, t.title, t.topic, t.created_at, t.updated_at, COUNT(m.id)::int AS turn_count
                  FROM tutor_chat_threads t
                  LEFT JOIN tutor_chat_turns m ON m.thread_id = t.id AND m.profile_id = t.profile_id
                 WHERE t.profile_id = $1 AND t.id = $2
                 GROUP BY t.id
                """);
            command.Parameters.AddWithValue(owner);
            command.Parameters.AddWithValue(threadId);
            await using var reader = await command.ExecuteReaderAsync(ct);
            return await reader.ReadAsync(ct) ? ReadThread(reader) : null;
        });

    public Task<TutorThread> CreateThread(Guid owner, string title, string topic, CancellationToken ct) =>
        StorageErrors.Run(async () =>
        {
            var id = Guid.NewGuid();
            await using var command = source.CreateCommand("""
                INSERT INTO tutor_chat_threads(id, profile_id, title, topic, created_at, updated_at)
                VALUES ($1, $2, $3, $4, clock_timestamp(), clock_timestamp())
                RETURNING created_at, updated_at
                """);
            command.Parameters.AddWithValue(id);
            command.Parameters.AddWithValue(owner);
            command.Parameters.AddWithValue(title);
            command.Parameters.AddWithValue(topic);
            await using var reader = await command.ExecuteReaderAsync(ct);
            await reader.ReadAsync(ct);
            return new TutorThread(id, title, topic, reader.GetFieldValue<DateTimeOffset>(0), reader.GetFieldValue<DateTimeOffset>(1), 0);
        });

    public Task<bool> RenameThread(Guid owner, Guid threadId, string title, CancellationToken ct) =>
        StorageErrors.Run(async () =>
        {
            await using var command = source.CreateCommand("""
                UPDATE tutor_chat_threads
                   SET title = $3
                 WHERE id = $2 AND profile_id = $1
                """);
            command.Parameters.AddWithValue(owner);
            command.Parameters.AddWithValue(threadId);
            command.Parameters.AddWithValue(title);
            return await command.ExecuteNonQueryAsync(ct) > 0;
        });

    public Task<bool> DeleteThread(Guid owner, Guid threadId, CancellationToken ct) =>
        StorageErrors.Run(async () =>
        {
            await using var command = source.CreateCommand("""
                DELETE FROM tutor_chat_threads
                 WHERE id = $2 AND profile_id = $1
                """);
            command.Parameters.AddWithValue(owner);
            command.Parameters.AddWithValue(threadId);
            return await command.ExecuteNonQueryAsync(ct) > 0;
        });

    public Task<IReadOnlyList<TutorTurn>> ReadNewest(Guid owner, Guid threadId, long? before, int count, CancellationToken ct) =>
        StorageErrors.Run<IReadOnlyList<TutorTurn>>(async () =>
        {
            await using var command = source.CreateCommand("""
                SELECT id, topic, question, answer, thread_id, created_at
                  FROM tutor_chat_turns
                 WHERE profile_id = $1 AND thread_id = $2 AND id < $3
                 ORDER BY id DESC
                 LIMIT $4
                """);
            command.Parameters.AddWithValue(owner);
            command.Parameters.AddWithValue(threadId);
            command.Parameters.AddWithValue(before ?? long.MaxValue);
            command.Parameters.AddWithValue(count);
            await using var reader = await command.ExecuteReaderAsync(ct);
            var turns = new List<TutorTurn>();
            while (await reader.ReadAsync(ct))
            {
                turns.Add(new(
                    reader.GetInt64(0),
                    reader.GetString(1),
                    reader.GetString(2),
                    reader.GetString(3),
                    reader.GetGuid(4),
                    reader.GetFieldValue<DateTimeOffset>(5)));
            }
            return turns;
        });

    public Task<(long Id, DateTimeOffset CreatedAt)> Append(Guid owner, Guid threadId, string topic, string question, string answer, CancellationToken ct) =>
        StorageErrors.Run(async () =>
        {
            await using var command = source.CreateCommand("""
                WITH updated AS (
                    UPDATE tutor_chat_threads
                       SET updated_at = clock_timestamp()
                     WHERE id = $2 AND profile_id = $1
                    RETURNING id, updated_at
                )
                INSERT INTO tutor_chat_turns(profile_id, thread_id, topic, question, answer, created_at)
                SELECT $1, updated.id, $3, $4, $5, updated.updated_at
                  FROM updated
                RETURNING id, created_at
                """);
            command.Parameters.AddWithValue(owner);
            command.Parameters.AddWithValue(threadId);
            command.Parameters.AddWithValue(topic);
            command.Parameters.AddWithValue(question);
            command.Parameters.AddWithValue(answer);
            await using var reader = await command.ExecuteReaderAsync(ct);
            if (!await reader.ReadAsync(ct))
                throw new UnauthorizedAccessException();
            return (reader.GetInt64(0), reader.GetFieldValue<DateTimeOffset>(1));
        });

    static TutorThread ReadThread(NpgsqlDataReader reader) => new(
        reader.GetGuid(0),
        reader.GetString(1),
        reader.GetString(2),
        reader.GetFieldValue<DateTimeOffset>(3),
        reader.GetFieldValue<DateTimeOffset>(4),
        reader.GetInt32(5));
}
