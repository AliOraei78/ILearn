namespace ILearn.Domain.Academy;

public static class CourseSubjects
{
    public const string DevFoundations = "dev-foundations";
    public const string CSharpCore = "csharp-core";
    public const string PostgresSqlCore = "postgres-sql-core";
    public const string EfCoreDapperCore = "efcore-dapper-core";
    public const string RestApiCore = "rest-api-core";
    public const string DockerCicdTestingCore = "docker-cicd-testing-core";
    public const string ArchitectureDddCore = "architecture-ddd-core";
    public const string DistributedMicroservicesCore = "distributed-microservices-core";
    public const string CloudDevopsNosqlElectives = "cloud-devops-nosql-electives";

    static readonly (string Prefix, string Subject)[] PrefixMap =
    [
        ("DEV", DevFoundations),
        ("CSJ", CSharpCore),
        ("PGJ", PostgresSqlCore),
        ("EFJ", EfCoreDapperCore),
        ("RAJ", RestApiCore),
        ("DCT", DockerCicdTestingCore),
        ("ARC", ArchitectureDddCore),
        ("MSD", DistributedMicroservicesCore),
        ("OPS", CloudDevopsNosqlElectives)
    ];

    public static string SubjectFor(string id)
    {
        foreach (var (prefix, subject) in PrefixMap)
        {
            if (id.StartsWith(prefix, StringComparison.Ordinal))
                return subject;
        }
        return CSharpCore;
    }
}
