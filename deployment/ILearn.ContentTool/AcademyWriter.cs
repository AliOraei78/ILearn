using ILearn.Infrastructure.Curriculum;
using Npgsql;
using static ILearn.ContentTool.BatchRowHelpers;

namespace ILearn.ContentTool;

static class AcademyWriter
{
    public static void AppendCore(NpgsqlBatch batch, CurriculumSnapshot content)
    {
        AddRows(batch, "curriculum_courses", "id, sort_order, title, display_title, summary",
            content.Courses.Select((course, index) => new
            {
                id = course.Id,
                sort_order = index,
                title = course.Title,
                display_title = course.DisplayTitle,
                summary = course.Summary
            }));

        AddRows(batch, "curriculum_phases", "course_id, number, title",
            content.Lessons
                .Select(chapter => new { course_id = chapter.Subject, number = chapter.Phase, title = chapter.PhaseTitle })
                .Distinct());

        AddRows(batch, "curriculum_chapters",
            "id, course_id, phase_number, sort_order, title, summary, topics, objective, example, example_output",
            content.Lessons.Select((chapter, index) => new
            {
                id = chapter.Id,
                course_id = chapter.Subject,
                phase_number = chapter.Phase,
                sort_order = index,
                title = chapter.Title,
                summary = chapter.Summary,
                topics = chapter.Topics,
                objective = chapter.Objective,
                example = chapter.Example,
                example_output = chapter.ExampleOutput
            }));

        AddRows(batch, "curriculum_chapter_prerequisites", "chapter_id, prerequisite_id, sort_order",
            content.Lessons.SelectMany(chapter => chapter.Prerequisites.Select((id, index) => new
            {
                chapter_id = chapter.Id,
                prerequisite_id = id,
                sort_order = index
            })));

        AddRows(batch, "curriculum_sessions",
            "chapter_id, resume_index, sort_order, title, goal, body, common_mistake, practice_prompt, practice_criteria, show_with_activity",
            content.Lessons.SelectMany(chapter => chapter.Sessions.Select((session, index) => new
            {
                chapter_id = chapter.Id,
                resume_index = chapter.GetSessionResumeIndex(index),
                sort_order = index,
                title = session.Title,
                goal = session.Goal,
                body = session.Text,
                common_mistake = session.CommonMistake,
                practice_prompt = session.Practice?.Prompt,
                practice_criteria = session.Practice?.Criteria,
                show_with_activity = session.Practice?.ShowWithActivity
            })));
    }

    public static void AppendActivitiesAndAssessments(NpgsqlBatch batch, CurriculumSnapshot content)
    {
        AddRows(batch, "curriculum_activities",
            "chapter_id, id, sort_order, content_version, kind, title, prompt, code, answer_format, " +
            "options, option_hints, rows, answers, accepted_answers, rubric_criteria, code_room_template, " +
            "placeholder, explanation, hint, solution, solution_code, multiple",
            content.Lessons.SelectMany(chapter => chapter.Activities.Select((activity, index) => new
            {
                chapter_id = chapter.Id,
                id = activity.Id,
                sort_order = index,
                content_version = activity.ContentVersion,
                kind = activity.Kind,
                title = activity.Title,
                prompt = activity.Prompt,
                code = activity.Code,
                answer_format = activity.AnswerFormat,
                options = activity.Options,
                option_hints = activity.OptionHints,
                rows = activity.Rows,
                answers = activity.Answers,
                accepted_answers = activity.AcceptedAnswers,
                rubric_criteria = activity.RubricCriteria,
                code_room_template = activity.CodeRoomTemplate,
                placeholder = activity.Placeholder,
                explanation = activity.Explanation,
                hint = activity.Hint,
                solution = activity.Solution,
                solution_code = activity.SolutionCode,
                multiple = activity.Multiple
            })));

        AddRows(batch, "curriculum_activity_files", "chapter_id, activity_id, file_path, sort_order, content",
            content.Lessons.SelectMany(chapter => chapter.Activities.SelectMany(activity =>
                activity.ReferenceFiles.Select((file, fileIndex) => new
                {
                    chapter_id = chapter.Id,
                    activity_id = activity.Id,
                    file_path = file.Key,
                    sort_order = fileIndex,
                    content = file.Value
                }))));

        AddRows(batch, "curriculum_session_activities", "chapter_id, resume_index, activity_id, sort_order",
            content.Lessons.SelectMany(chapter => chapter.Sessions.SelectMany((session, index) =>
                session.ActivityIds.Select((id, order) => new
                {
                    chapter_id = chapter.Id,
                    resume_index = chapter.GetSessionResumeIndex(index),
                    activity_id = id,
                    sort_order = order
                }))));

        AddRows(batch, "curriculum_assessment_questions",
            "chapter_id, variant_order, question_order, content_version, skill, kind, prompt, code, " +
            "answer, accepted_answers, feedback, options, option_hints, placeholder",
            content.StudyAssessments.SelectMany(entry => entry.Value.SelectMany((variant, variantOrder) =>
                variant.Select((question, questionOrder) => new
                {
                    chapter_id = entry.Key,
                    variant_order = variantOrder,
                    question_order = questionOrder,
                    content_version = question.ContentVersion,
                    skill = question.Skill,
                    kind = question.Kind,
                    prompt = question.Prompt,
                    code = question.Code,
                    answer = question.Answer,
                    accepted_answers = question.AcceptedAnswers,
                    feedback = question.Feedback,
                    options = question.Options,
                    option_hints = question.OptionHints,
                    placeholder = question.Placeholder
                }))));

        AddRows(batch, "curriculum_retired_xp", "activity_key, xp",
            content.RetiredActivityXp.Select(entry => new { activity_key = entry.Key, xp = entry.Value }));
    }
}
