\set ON_ERROR_STOP on
\getenv app_password ILEARN_APP_DB_PASSWORD
BEGIN;
SELECT format('CREATE ROLE ilearn_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='ilearn_app')
\gexec
SELECT format('ALTER ROLE ilearn_app WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L', :'app_password')
\gexec
SELECT format('GRANT CONNECT ON DATABASE %I TO ilearn_app', current_database())
\gexec
GRANT USAGE, CREATE ON SCHEMA public TO ilearn_app;
-- Transfer only ILearn tables, preserving existing profiles and progress on older local volumes.
SELECT format('ALTER TABLE public.%I OWNER TO ilearn_app', tablename)
FROM pg_tables WHERE schemaname='public' AND tablename IN
 ('profiles','progress','tutor_chat_turns','tutor_chat_threads','player_ai_settings','user_lab_progress','user_assessment_attempts','pending_signups','email_deliveries','password_resets','email_challenges','player_sessions','password_grants','login_failures',
  'curriculum_revision','curriculum_courses','curriculum_phases','curriculum_chapters','curriculum_chapter_prerequisites',
  'curriculum_chapter_job_ready','curriculum_chapter_interview_scenarios','curriculum_chapter_interview_rubric',
  'curriculum_sessions','curriculum_practical_labs','curriculum_practical_lab_lessons')
\gexec
SELECT 'ALTER FUNCTION public.bump_curriculum_revision() OWNER TO ilearn_app'
WHERE to_regprocedure('public.bump_curriculum_revision()') IS NOT NULL
\gexec
COMMIT;
