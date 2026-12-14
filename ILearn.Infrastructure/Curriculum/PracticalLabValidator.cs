namespace ILearn.Infrastructure.Curriculum;

/// <summary>Validates practical lab definitions, micro-lab bounds, and JobReady interview challenges/rubrics.</summary>
internal static class PracticalLabValidator
{
    public static void ValidateLabsAndJobReady(Lesson lesson, int[] validResumeIndices, HashSet<string> globalLabIds)
    {
        ValidatePracticalLabs(lesson, validResumeIndices, globalLabIds);
        ValidateJobReadyMetadata(lesson, validResumeIndices);
    }

    static void ValidatePracticalLabs(Lesson lesson, int[] validResumeIndices, HashSet<string> globalLabIds)
    {
        if (lesson.PracticalLabs is not { Length: > 0 }) return;

        var seenOrders = new HashSet<int>();
        var resumeSet = validResumeIndices.ToHashSet();
        var activeCount = validResumeIndices.Length;

        foreach (var lab in lesson.PracticalLabs)
        {
            if (lab is null || string.IsNullOrWhiteSpace(lab.Id) ||
                !AcademyValidator.PracticalLabIdRegex().IsMatch(lab.Id) ||
                !globalLabIds.Add(lab.Id) ||
                lab.SortOrder < 0 || !seenOrders.Add(lab.SortOrder) ||
                !Enum.IsDefined(lab.LabTier) || !Enum.IsDefined(lab.LabArchetype) ||
                string.IsNullOrWhiteSpace(lab.Title) ||
                lab.EstimatedMinutes is < 5 or > 90 ||
                string.IsNullOrWhiteSpace(lab.IsolatedModulePath) ||
                string.IsNullOrWhiteSpace(lab.RequiredPackagesAndSetup) ||
                string.IsNullOrWhiteSpace(lab.PredictPrompt) ||
                string.IsNullOrWhiteSpace(lab.HowToRunAndObserve) ||
                string.IsNullOrWhiteSpace(lab.ExpectedInitialOutput) ||
                string.IsNullOrWhiteSpace(lab.FixOrNextMissionAndAcceptanceCriteria) ||
                string.IsNullOrWhiteSpace(lab.ReferenceSolutionSpoiler) ||
                string.IsNullOrWhiteSpace(lab.ReadmeLogTemplate))
                throw new InvalidDataException($"Invalid PracticalLab definition on chapter {lesson.Id}: {lab?.Id}");

            if (lab.LinkedLessonResumeIndices is not { } linked ||
                linked.Length > 2 ||
                linked.Distinct().Count() != linked.Length ||
                linked.Any(idx => !resumeSet.Contains(idx)))
                throw new InvalidDataException($"PracticalLab {lab.Id} references invalid or duplicate lesson resume indices on {lesson.Id}.");

            if (lab.LabTier == LabTier.MicroLab)
            {
                var filledOptionalCount = new[]
                {
                    lab.InterviewTrapHandsOnTest,
                    lab.AntiPatternAndWhenNotToUse,
                    lab.FailureModeAndEdgeCase,
                    lab.TradeoffAndTestabilityCheck
                }.Count(s => !string.IsNullOrWhiteSpace(s));
                if (filledOptionalCount > 2)
                    throw new InvalidDataException($"MicroLab {lab.Id} on {lesson.Id} exceeds anti-bloat limit (max 2 optional fields).");
            }
        }

        var prevAnchor = -1;
        foreach (var lab in lesson.PracticalLabs.OrderBy(l => l.SortOrder))
        {
            var anchor = lab.LinkedLessonResumeIndices is { Length: > 0 } linked
                ? linked.Max(lesson.GetSessionPosition)
                : Math.Max(0, activeCount - 1);
            if (anchor < prevAnchor)
                throw new InvalidDataException($"PracticalLab {lab.Id} on {lesson.Id} has non-monotonic SortOrder {lab.SortOrder} relative to linked lesson position {anchor} < {prevAnchor}.");
            prevAnchor = anchor;
        }
    }

    static void ValidateJobReadyMetadata(Lesson lesson, int[] validResumeIndices)
    {
        if (lesson.JobReady is not { } meta)
        {
            if (lesson.IsModularV4)
                throw new InvalidDataException($"Modular chapter {lesson.Id} requires JobReady metadata.");
            return;
        }
        if (string.IsNullOrWhiteSpace(meta.ProblemSolved) ||
            string.IsNullOrWhiteSpace(meta.WhenNotToUse) ||
            string.IsNullOrWhiteSpace(meta.ReviewDeepSummary))
            throw new InvalidDataException($"Incomplete JobReady overview on chapter {lesson.Id}.");

        if (lesson.IsModularV4 && lesson.Activities.Count > 0)
            throw new InvalidDataException($"Modular chapter {lesson.Id} must not contain legacy Activities.");

        if (meta.BriefingEstimatedMinutes is < 3 or > 20 || meta.InterviewEstimatedMinutes is < 10 or > 45)
            throw new InvalidDataException($"Chapter {lesson.Id} has invalid briefing/interview duration.");

        if (lesson.IsModularV4 && (string.IsNullOrWhiteSpace(meta.CoreQuestion) || string.IsNullOrWhiteSpace(meta.BigPicture)))
            throw new InvalidDataException($"Modular chapter {lesson.Id} requires CoreQuestion and BigPicture for ChapterBriefing.");

        if (!meta.IsFoundationPrimer && (meta.RedFlags is null || meta.RedFlags.Length == 0 || meta.RedFlags.Any(string.IsNullOrWhiteSpace)))
            throw new InvalidDataException($"JobReady chapter {lesson.Id} must define at least one Red Flag.");

        var resumeSet = validResumeIndices.ToHashSet();
        var labSet = (lesson.PracticalLabs ?? []).Select(l => l.Id).ToHashSet(StringComparer.Ordinal);

        if (meta.Interview is { } iv)
            ValidateInterviewChallenge(lesson.Id, iv, resumeSet, labSet);
        else if (!meta.IsFoundationPrimer || lesson.IsModularV4)
            throw new InvalidDataException($"Non-primer or modular JobReady chapter {lesson.Id} must include an interview challenge.");

        if (meta.AdditionalInterviews is { Length: > 0 } extra)
        {
            foreach (var bonus in extra)
            {
                if (bonus is null)
                    throw new InvalidDataException($"Null additional interview challenge on chapter {lesson.Id}.");
                ValidateInterviewChallenge(lesson.Id, bonus, resumeSet, labSet);
            }
        }
    }

    static void ValidateInterviewChallenge(string lessonId, InterviewChallenge iv, HashSet<int> validResumes, HashSet<string> validLabs)
    {
        if (iv is null ||
            string.IsNullOrWhiteSpace(iv.ScenarioTitle) ||
            string.IsNullOrWhiteSpace(iv.MainQuestion) ||
            iv.Code is null ||
            string.IsNullOrWhiteSpace(iv.ModelAnswer) ||
            iv.FollowUps is null || iv.FollowUps.Length != 2 ||
            iv.FollowUps.Any(string.IsNullOrWhiteSpace) ||
            iv.Rubric is null || iv.Rubric.Length == 0 ||
            iv.Rubric.Any(r => r is null || string.IsNullOrWhiteSpace(r.Criterion) || r.Weight <= 0) ||
            iv.Rubric.Sum(r => r.Weight) != 100)
            throw new InvalidDataException($"Invalid JobReady interview challenge/rubric on chapter {lessonId}.");

        foreach (var item in iv.Rubric)
        {
            if (item.LinkedLessonResumeIndex is { } resumeIdx && !validResumes.Contains(resumeIdx))
                throw new InvalidDataException($"Rubric item on {lessonId} references unknown lesson resume index {resumeIdx}.");
            if (item.LinkedLabId is not null && (string.IsNullOrWhiteSpace(item.LinkedLabId) || !validLabs.Contains(item.LinkedLabId)))
                throw new InvalidDataException($"Rubric item on {lessonId} references unknown lab '{item.LinkedLabId}'.");
        }
    }
}
