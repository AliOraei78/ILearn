using ILearn.Infrastructure.Server.AiTutor;
using ILearn.Infrastructure.Server.Identity;
using ILearn.Infrastructure.Server.Learning;
using Npgsql;

namespace ILearn.Infrastructure.Server.Shared;

/// <summary>Composes and idempotently applies database DDL across Identity, AiTutor, and Learning modules.</summary>
public sealed class SchemaInitializer(NpgsqlDataSource source)
{
    readonly SemaphoreSlim initialization = new(1, 1);
    bool initialized;

    public async Task Initialize()
    {
        await initialization.WaitAsync();
        try
        {
            if (initialized) return;
            await using var schemaConnection = await source.OpenConnectionAsync();
            await using var schemaTransaction = await schemaConnection.BeginTransactionAsync();
            await using (var schemaLock = new NpgsqlCommand("SELECT pg_advisory_xact_lock(hashtextextended('ILearn.Schema',0))", schemaConnection, schemaTransaction))
                await schemaLock.ExecuteNonQueryAsync();

            var sql = $"{IdentitySchema.DefinitionSql}\n{AiTutorSchema.DefinitionSql}\n{LearningProgressSchema.DefinitionSql}";
            await using var command = new NpgsqlCommand(sql, schemaConnection, schemaTransaction);
            await command.ExecuteNonQueryAsync();
            await schemaTransaction.CommitAsync();
            initialized = true;
        }
        finally
        {
            initialization.Release();
        }
    }
}
