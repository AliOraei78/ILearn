using ILearn.Infrastructure.Curriculum;
using Npgsql;
using static ILearn.ContentTool.BatchRowHelpers;

namespace ILearn.ContentTool;

static class CodeRoomWriter
{
    public static void AppendTemplates(NpgsqlBatch batch, CurriculumSnapshot content)
    {
        AddRows(batch, "code_room_templates", "id, sort_order, title, description, accepts_code",
            content.CodeTemplates.Select((template, index) => new
            {
                id = template.Id,
                sort_order = index,
                title = template.Title,
                description = template.Description,
                accepts_code = template.CodeAnswer
            }));
    }

    public static void AppendSubjectsAndExercises(NpgsqlBatch batch, CurriculumSnapshot content)
    {
        var chapterIds = content.Lessons.Select(l => l.Id).ToHashSet(StringComparer.Ordinal);

        AddRows(batch, "code_room_subjects", "id, course_id, sort_order, title",
            content.CodeSubjects.Select((subject, index) => new
            {
                id = subject.Id,
                course_id = subject.CourseId,
                sort_order = index,
                title = subject.Title
            }));

        AddRows(batch, "code_room_exercises",
            "exercise_key, subject_id, chapter_id, topic_code, topic_title, template_id, activity_id, sort_order, " +
            "content_version, kind, title, prompt, code, answer_format, preparation, hint, explanation, solution, " +
            "solution_code, accepted_answers, rubric_criteria, placeholder",
            content.CodeRoomSamples.Select((exercise, index) => new
            {
                exercise_key = exercise.Key,
                subject_id = exercise.Subject,
                chapter_id = chapterIds.Contains(exercise.LessonId) ? exercise.LessonId : null,
                topic_code = exercise.LessonId,
                topic_title = exercise.LessonTitle,
                template_id = exercise.Template,
                activity_id = exercise.Activity.Id,
                sort_order = index,
                content_version = exercise.Activity.ContentVersion,
                kind = exercise.Activity.Kind,
                title = exercise.Activity.Title,
                prompt = exercise.Activity.Prompt,
                code = exercise.Activity.Code,
                answer_format = exercise.Activity.AnswerFormat,
                preparation = exercise.Preparation,
                hint = exercise.Activity.Hint,
                explanation = exercise.Activity.Explanation,
                solution = exercise.Activity.Solution,
                solution_code = exercise.Activity.SolutionCode,
                accepted_answers = exercise.Activity.AcceptedAnswers,
                rubric_criteria = exercise.Activity.RubricCriteria,
                placeholder = exercise.Activity.Placeholder
            }));

        AddRows(batch, "code_room_exercise_files", "exercise_key, file_path, sort_order, content",
            content.CodeRoomSamples.SelectMany(exercise => exercise.Activity.ReferenceFiles.Select((file, fileIndex) => new
            {
                exercise_key = exercise.Key,
                file_path = file.Key,
                sort_order = fileIndex,
                content = file.Value
            })));
    }
}
