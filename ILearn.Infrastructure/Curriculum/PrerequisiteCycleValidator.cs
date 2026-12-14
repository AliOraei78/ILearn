namespace ILearn.Infrastructure.Curriculum;

/// <summary>Verifies that chapter prerequisite graphs form an acyclic DAG.</summary>
internal static class PrerequisiteCycleValidator
{
    public static void ValidateNoCycles(IReadOnlyList<Lesson> lessons)
    {
        var prerequisites = lessons.ToDictionary(lesson => lesson.Id, lesson => lesson.Prerequisites, StringComparer.Ordinal);
        var visiting = new HashSet<string>(StringComparer.Ordinal);
        var checkedIds = new HashSet<string>(StringComparer.Ordinal);

        foreach (var lesson in lessons)
            Visit(lesson.Id);

        void Visit(string id)
        {
            if (checkedIds.Contains(id)) return;
            if (!visiting.Add(id)) throw new InvalidDataException("Circular chapter prerequisite at " + id);
            foreach (var prerequisite in prerequisites[id]) Visit(prerequisite);
            visiting.Remove(id);
            checkedIds.Add(id);
        }
    }
}
