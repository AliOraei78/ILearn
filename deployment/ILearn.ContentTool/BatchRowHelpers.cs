using System.Text.Json;
using ILearn.Infrastructure.Curriculum;
using Npgsql;
using NpgsqlTypes;

namespace ILearn.ContentTool;

static class BatchRowHelpers
{
    static readonly JsonSerializerOptions RowSerialization = new(CurriculumSnapshot.Serialization)
    {
        IgnoreReadOnlyProperties = false
    };

    public static void AddRows<T>(NpgsqlBatch batch, string table, string columns, IEnumerable<T> rows)
    {
        var command = new NpgsqlBatchCommand(
            $"INSERT INTO {table} ({columns}) SELECT {columns} FROM json_populate_recordset(NULL::{table}, $1)");
        command.Parameters.Add(new NpgsqlParameter
        {
            NpgsqlDbType = NpgsqlDbType.Json,
            Value = JsonSerializer.Serialize(rows, RowSerialization)
        });
        batch.BatchCommands.Add(command);
    }
}
