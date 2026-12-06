namespace ILearn.Domain.Academy;

public sealed record Course(
    string Id,
    string Title,
    string DisplayTitle,
    string Summary,
    CoursePlacementQuestion[]? PlacementQuestions = null)
{
    public bool Equals(Course? other) =>
        other is not null &&
        Id == other.Id &&
        Title == other.Title &&
        DisplayTitle == other.DisplayTitle &&
        Summary == other.Summary &&
        (PlacementQuestions ?? []).SequenceEqual(other.PlacementQuestions ?? []);

    public override int GetHashCode() => HashCode.Combine(Id, Title, DisplayTitle, Summary);
}
