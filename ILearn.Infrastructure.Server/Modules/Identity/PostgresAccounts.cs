using ILearn.Infrastructure.Server.Shared;
using Npgsql;

namespace ILearn.Infrastructure.Server.Identity;

/// <summary>PostgreSQL-backed <see cref="IAccounts"/> implementation managing sessions, logins, and profile credentials.</summary>
public sealed partial class PostgresAccounts(NpgsqlDataSource source, IConfiguration config, SchemaInitializer schema) : IAccounts
{
    public Task Initialize() => schema.Initialize();
}
