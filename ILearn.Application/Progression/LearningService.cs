using ILearn.Application.Academy;
using ILearn.Application.CodeRoom;
using ILearn.Application.Curriculum;

namespace ILearn.Application.Progression;

public static class LearningService
{
    public static int Xp(IAcademyCatalog academy, ICodeRoomCatalog? codeRoom, Progress progress) =>
        Xp(academy.Lessons, progress, codeRoom?.CodeExercises) +
        progress.Entries.Where(entry => entry.Value.Complete)
            .Sum(entry => academy.RetiredActivityXp.GetValueOrDefault(entry.Key));

    public static int Xp(ICurriculum content, Progress progress) =>
        Xp(content, content, progress);

    public static int Xp(IEnumerable<Lesson> lessons, Progress progress, IEnumerable<CodeExercise>? codeExercises = null) =>
        lessons.Sum(lesson => lesson.Activities
            .Where(activity => progress.Entries.GetValueOrDefault(lesson.ActivityKey(activity.Id))?.Complete == true)
            .Sum(activity => activity.Xp)) +
        (codeExercises?.Where(exercise => progress.Entries.GetValueOrDefault(exercise.Key)?.Complete == true)
            .Sum(exercise => exercise.Xp) ?? 0) +
        StudyTracker.TotalBonusXp(progress.Study) +
        StudyTracker.TotalStudyXp(progress.Study);

    public static void Complete(Entry entry)
    {
        if (string.IsNullOrWhiteSpace(entry.Draft)) return;
        entry.Complete = true;
        entry.Source = "ثبت شخصی";
        entry.NeedsReview = entry.FeedbackError = false;
        entry.Feedback = "تکمیل با ارزیابی شخصی ثبت شد.";
    }
}

public sealed class ExperienceCalculator(IAcademyCatalog academy, ICodeRoomCatalog codeRoom)
{
    public int Calculate(Progress progress) =>
        LearningService.Xp(academy, codeRoom, progress);
}
