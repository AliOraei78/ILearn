namespace ILearn.Application.CodeRoom;

public interface ICodeRoomCatalog
{
    IReadOnlyList<CodeSubject> CodeSubjects { get; }
    IReadOnlyList<CodeTemplate> CodeTemplates { get; }
    IReadOnlyList<CodeExercise> CodeExercises { get; }
}
