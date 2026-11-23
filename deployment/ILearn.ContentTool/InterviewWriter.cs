using ILearn.Infrastructure.Curriculum;
using Npgsql;
using static ILearn.ContentTool.BatchRowHelpers;

namespace ILearn.ContentTool;

static class InterviewWriter
{
    public static void AppendAll(NpgsqlBatch batch, CurriculumSnapshot content)
    {
        AddRows(batch, "interview_subjects", "id, course_id, sort_order, title, selection_note, reviewed_on",
            content.Interviews.Select((subject, index) => new
            {
                id = subject.Id,
                course_id = subject.Id,
                sort_order = index,
                title = subject.Title,
                selection_note = subject.SelectionNote,
                reviewed_on = subject.ReviewedOn
            }));

        AddRows(batch, "interview_sources", "subject_id, id, sort_order, title, url, role",
            content.Interviews.SelectMany(subject => subject.Sources.Select((source, index) => new
            {
                subject_id = subject.Id,
                id = source.Id,
                sort_order = index,
                title = source.Title,
                url = source.Url,
                role = source.Role
            })));

        AddRows(batch, "interview_questions",
            "subject_id, id, sort_order, content_version, category, level, title, prompt, code, answer_format, " +
            "hint, explanation, solution, solution_code, accepted_answers, rubric_criteria, placeholder, " +
            "preparation_chapter_id, preparation_resume_index",
            content.Interviews.SelectMany(subject => subject.Questions.Select((question, index) => new
            {
                subject_id = subject.Id,
                id = question.Activity.Id,
                sort_order = index,
                content_version = question.Activity.ContentVersion,
                category = question.Category,
                level = question.Level,
                title = question.Activity.Title,
                prompt = question.Activity.Prompt,
                code = question.Activity.Code,
                answer_format = string.IsNullOrEmpty(question.Activity.AnswerFormat) ? "text" : question.Activity.AnswerFormat,
                hint = question.Activity.Hint,
                explanation = question.Activity.Explanation,
                solution = question.Activity.Solution,
                solution_code = question.Activity.SolutionCode,
                accepted_answers = question.Activity.AcceptedAnswers,
                rubric_criteria = question.Activity.RubricCriteria,
                placeholder = question.Activity.Placeholder,
                preparation_chapter_id = question.Preparation?.ChapterId,
                preparation_resume_index = question.Preparation?.ResumeIndex
            })));

        AddRows(batch, "interview_question_sources", "subject_id, question_id, source_id, sort_order",
            content.Interviews.SelectMany(subject => subject.Questions.SelectMany(question =>
                question.SourceIds.Select((sourceId, index) => new
                {
                    subject_id = subject.Id,
                    question_id = question.Activity.Id,
                    source_id = sourceId,
                    sort_order = index
                }))));
    }
}
