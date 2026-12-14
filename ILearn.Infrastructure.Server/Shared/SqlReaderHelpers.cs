using Npgsql;

namespace ILearn.Infrastructure.Server.Shared;

/// <summary>Typed reader helpers for multi-result PostgreSQL queries.</summary>
internal static class SqlReaderHelpers
{
    public static async Task<IReadOnlyList<T>> ReadRows<T>(
        NpgsqlDataReader rows,
        Func<NpgsqlDataReader, T> map,
        CancellationToken token)
    {
        var values = new List<T>();
        while (await rows.ReadAsync(token)) values.Add(map(rows));
        return values.AsReadOnly();
    }

    public static async Task<IReadOnlyList<T>> ReadNext<T>(
        NpgsqlDataReader rows,
        Func<NpgsqlDataReader, T> map,
        CancellationToken token)
    {
        await rows.NextResultAsync(token);
        return await ReadRows(rows, map, token);
    }

    public static string? NullableString(NpgsqlDataReader row, int ordinal) =>
        row.IsDBNull(ordinal) ? null : row.GetString(ordinal);

    public static int? NullableInt32(NpgsqlDataReader row, int ordinal) =>
        row.IsDBNull(ordinal) ? null : row.GetInt32(ordinal);

    public static string[]? NullableStringArray(NpgsqlDataReader row, int ordinal) =>
        row.IsDBNull(ordinal) ? null : row.GetFieldValue<string[]>(ordinal);
}
