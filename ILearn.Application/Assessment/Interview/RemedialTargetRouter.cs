using ILearn.Application.Curriculum;
using ILearn.Application.Learning;

namespace ILearn.Application.Assessment;

/// <summary>Routes failed interview rubric criteria and red flags back to targeted lessons and practical labs.</summary>
internal static class RemedialTargetRouter
{
    public static void PopulateRemedialTargets(
        StudyTopic topic,
        StudyProgress progress,
        StudyTopicProgress state,
        InterviewChallenge challenge,
        string[] missedCriteria,
        string[] detectedRedFlags,
        DateTimeOffset now,
        bool mergeExisting = false)
    {
        var missedList = missedCriteria.Where(s => !string.IsNullOrWhiteSpace(s)).Select(s => s.Trim()).ToArray();
        var flagList = detectedRedFlags.Where(s => !string.IsNullOrWhiteSpace(s)).Select(s => s.Trim()).ToArray();
        var missedSet = new HashSet<string>(missedList, StringComparer.OrdinalIgnoreCase);
        var flagSet = new HashSet<string>(flagList, StringComparer.OrdinalIgnoreCase);

        var matchedIndices = new HashSet<int>();
        var exactMissedMatched = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        var exactFlagMatched = new HashSet<string>(StringComparer.OrdinalIgnoreCase);

        for (var i = 0; i < challenge.Rubric.Length; i++)
        {
            var item = challenge.Rubric[i];
            var criterionHit = missedSet.Contains(item.Criterion.Trim());
            var flagHit = !string.IsNullOrWhiteSpace(item.RedFlagHint) && flagSet.Contains(item.RedFlagHint.Trim());
            if (!criterionHit && !flagHit) continue;
            matchedIndices.Add(i);
            if (criterionHit) exactMissedMatched.Add(item.Criterion.Trim());
            if (flagHit) exactFlagMatched.Add(item.RedFlagHint!.Trim());
        }

        foreach (var unmatchedFlag in flagList.Where(f => !exactFlagMatched.Contains(f)))
        {
            var bestIdx = FindBestFuzzyRubricIndex(challenge.Rubric, unmatchedFlag, matchRedFlagHint: true);
            if (bestIdx >= 0) matchedIndices.Add(bestIdx);
        }

        foreach (var unmatchedMissed in missedList.Where(m => !exactMissedMatched.Contains(m)))
        {
            var bestIdx = FindBestFuzzyRubricIndex(challenge.Rubric, unmatchedMissed, matchRedFlagHint: false);
            if (bestIdx >= 0) matchedIndices.Add(bestIdx);
        }

        var lessonTargets = new HashSet<int>();
        var labTargets = new HashSet<string>(StringComparer.Ordinal);

        foreach (var idx in matchedIndices)
        {
            var item = challenge.Rubric[idx];
            if (item.LinkedLessonResumeIndex is { } resIdx &&
                Enumerable.Range(0, topic.Source.Sessions.Length).Any(i =>
                    !topic.Source.Sessions[i].IsDeprecated &&
                    topic.Source.GetSessionResumeIndex(i) == resIdx))
                lessonTargets.Add(resIdx);

            if (!string.IsNullOrWhiteSpace(item.LinkedLabId) &&
                topic.Source.FindLab(item.LinkedLabId) is not null)
                labTargets.Add(item.LinkedLabId);
        }

        if (mergeExisting)
        {
            foreach (var lessonIdx in lessonTargets)
                if (!state.RemedialLessonResumeIndices.Contains(lessonIdx))
                    state.RemedialLessonResumeIndices.Add(lessonIdx);
            foreach (var labId in labTargets)
                if (!state.RemedialLabIds.Contains(labId))
                    state.RemedialLabIds.Add(labId);
        }
        else
        {
            state.RemedialLessonResumeIndices = [.. lessonTargets];
            state.RemedialLabIds = [.. labTargets];
        }

        // Clear skip overrides and reopen previously completed/skipped remedial labs so the user actually reviews them.
        foreach (var resIdx in lessonTargets)
            state.SkippedLessonResumeIndices.Remove(resIdx);
        foreach (var labId in labTargets)
        {
            state.SkippedLabIds.Remove(labId);
            if (progress.LabProgress.TryGetValue(labId, out var existingLab) &&
                existingLab.Status is LabProgressStatus.Completed or LabProgressStatus.Skipped)
            {
                progress.LabProgress[labId] = StudySessionEngine.ReopenLabProgress(topic, labId, existingLab, now);
            }
        }
    }

    public static string FirstOrderedLabId(Lesson chapter, IReadOnlySet<string> labIds) =>
        chapter.OrderedPracticalLabs()
            .FirstOrDefault(l => labIds.Contains(l.Id))?.Id
        ?? labIds.OrderBy(id => id, StringComparer.Ordinal).First();

    public static StudyStage NextRemedialOrFallbackStage(StudyTopic topic, StudyTopicProgress state)
    {
        if (state.RemedialLessonResumeIndices.Count > 0)
            return StudyStage.Lesson;
        if (state.RemedialLabIds.Count > 0)
            return StudyStage.PracticalLab;
        if (topic.Source.IsModularV4)
            return StudyStage.ChapterBriefing;
        var lastIdx = Math.Max(0, topic.Source.Sessions.Length - 1);
        var hasFinishedLessons = state.Sessions.Any(s =>
            s.Completed && s.Stage == StudyStage.Lesson && PrerequisiteGraph.SessionPosition(topic, s) >= lastIdx);
        return hasFinishedLessons ? StudyStage.Assessment : StudyStage.Lesson;
    }

    static int FindBestFuzzyRubricIndex(InterviewRubricItem[] rubric, string query, bool matchRedFlagHint)
    {
        var queryTokens = TokenizeForMatch(query);
        var bestIdx = -1;
        var bestScore = 0.0;
        for (var i = 0; i < rubric.Length; i++)
        {
            var target = matchRedFlagHint ? rubric[i].RedFlagHint : rubric[i].Criterion;
            if (string.IsNullOrWhiteSpace(target)) continue;
            var trimmedTarget = target.Trim();
            if (query.Contains(trimmedTarget, StringComparison.OrdinalIgnoreCase) ||
                trimmedTarget.Contains(query, StringComparison.OrdinalIgnoreCase))
            {
                return i;
            }
            var targetTokens = TokenizeForMatch(trimmedTarget);
            if (queryTokens.Count == 0 || targetTokens.Count == 0) continue;
            var shared = queryTokens.Count(targetTokens.Contains);
            if (shared < 2 && !(shared == 1 && Math.Min(queryTokens.Count, targetTokens.Count) <= 2))
                continue;
            var overlap = (double)shared / Math.Max(queryTokens.Count, targetTokens.Count);
            if (overlap > bestScore)
            {
                bestScore = overlap;
                bestIdx = i;
            }
        }
        return bestScore >= 0.3 ? bestIdx : -1;
    }

    static HashSet<string> TokenizeForMatch(string text)
    {
        var tokens = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        var start = -1;
        for (var i = 0; i <= text.Length; i++)
        {
            var isWord = i < text.Length && (char.IsLetterOrDigit(text[i]) || text[i] == '_');
            if (isWord)
            {
                if (start < 0) start = i;
            }
            else if (start >= 0)
            {
                if (i - start >= 3)
                    tokens.Add(text[start..i]);
                start = -1;
            }
        }
        return tokens;
    }
}
