namespace ILearn.Domain.Academy;

public sealed record Course(
    string Id,
    string Title,
    string DisplayTitle,
    string Summary)
{
    public bool Equals(Course? other) =>
        other is not null &&
        Id == other.Id &&
        Title == other.Title &&
        DisplayTitle == other.DisplayTitle &&
        Summary == other.Summary;

    public override int GetHashCode() => HashCode.Combine(Id, Title, DisplayTitle, Summary);
}
