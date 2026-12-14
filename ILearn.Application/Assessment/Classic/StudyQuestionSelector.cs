using ILearn.Application.Curriculum;

namespace ILearn.Application.Assessment.Classic;

/// <summary>Selects guided-practice, recovery, or assessment questions for the topic's active stage.</summary>
public static class StudyQuestionSelector
{
    public static StudyQuestion[] ForStage(StudyTopic topic, StudyTopicProgress state) => state.Stage switch
    {
        StudyStage.Lesson or StudyStage.ChapterBriefing or StudyStage.PracticalLab => [],
        StudyStage.Practice => topic.Questions(state.AlternateGuidedPractice ? 1 : 0),
        StudyStage.Recovery => topic.Questions(state.AlternateGuidedPractice ? 0 : 1)
            .Where(question => state.WeakSkills.Contains(question.Skill)).ToArray(),
        _ => topic.Questions(8 * state.Attempts.Count + 3)
    };
}
