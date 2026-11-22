namespace ILearn.Application.Learning;

public sealed record StudyFoundation(
    string Id, string Path, string Title, string Goal, string Why, string[] Prerequisites,
    string Lesson, string Example, string Output, string CommonMistake, string[] Hints);
