namespace ILearn.Domain.Academy;

public sealed record Course(
    string Id,
    string Title,
    string DisplayTitle,
    string Summary,
    string Track = Course.ReferenceTrack,
    CoursePlacementQuestion[]? PlacementQuestions = null)
{
    public const string CoreTrack = "core";
    public const string ReferenceTrack = "reference";

    public bool IsCore => string.Equals(Track, CoreTrack, StringComparison.Ordinal);

    public bool Equals(Course? other) =>
        other is not null &&
        Id == other.Id &&
        Title == other.Title &&
        DisplayTitle == other.DisplayTitle &&
        Summary == other.Summary &&
        Track == other.Track &&
        (PlacementQuestions ?? []).SequenceEqual(other.PlacementQuestions ?? []);

    public override int GetHashCode() => HashCode.Combine(Id, Title, DisplayTitle, Summary, Track);
}
