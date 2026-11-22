"""Check the revised curriculum and round-trip it through disposable PostgreSQL."""

import argparse
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from refine_learning_content import apply_changes
from revise_study_content import FENCE, load_pack
from verify_postgresql import DB, cluster
from verify_study_revision import CONTENT_TOOL, run_csharp


def verify_release(baseline, revised, export, web_root):
    before = load_pack(baseline)["Content"]
    after = load_pack(revised)["Content"]
    assert apply_changes(before) and before == after, "The pack differs from the reviewed edits"
    assert not apply_changes(after), "Reapplying the edits altered the pack"
    questions = [q for bank in after["StudyAssessments"].values() for variant in bank for q in variant]
    assert len({q["Prompt"] for q in questions}) == len(questions), "Duplicate assessment prompt"
    parts = [part for lesson in after["Lessons"] for part in lesson["Sessions"]]
    assert all(FENCE.search(part["Text"]) and (part.get("Practice") or part["ActivityIds"]) for part in parts)
    print(f"Verified {len(after['Lessons'])} chapters, {len(parts)} lesson parts, {len(questions)} assessment prompts",
          flush=True)

    environment = dict(os.environ, DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
    with cluster() as database, TemporaryDirectory(prefix="ilearn-code-room-") as directory:
        for sample in after["CodeRoomSamples"]:
            case = sample["Activity"]["Id"]
            (language, source), (label, expected) = FENCE.findall(sample["Preparation"])
            assert label == "output", case
            if language == "redis":
                continue  # Redis transcripts are reviewed against the command reference.
            elif language == "sql":
                actual = "\n".join("|".join(row) for row in database.rows(source))
            else:
                assert language == "csharp", case
                actual = run_csharp(source, environment, Path(directory), case)
            assert actual == expected.strip(), (case, actual, expected)
            print(f"PASS code room {case}", flush=True)

        connection = (f"Host=127.0.0.1;Port={database.port};Database={DB};Username=postgres;"
                      f"Password={database.env['PGPASSWORD']};GssEncryptionMode=Disable")
        publish_env = dict(environment, ConnectionStrings__ILearn=connection)

        def content_tool(action, path):
            subprocess.run(["dotnet", str(CONTENT_TOOL), action, str(path)], env=publish_env, check=True, timeout=45)

        content_tool("import-pack", baseline)
        database.psql("ALTER TABLE curriculum_assessment_questions DROP COLUMN content_version;")
        content_tool("publish-pack", revised)
        content_tool("verify-pack", revised)
        export.mkdir(parents=True, exist_ok=True)
        content_tool("export-offline", export / "offline")
        database.run("pg_dump", "-d", DB, "--format=custom", "--no-owner", "--no-privileges",
                     "--file", export / "curriculum.dump")
        assert load_pack(export / "offline/curriculum.pack")["Content"] == after
        if web_root:
            web_db = "curriculum_qa_learning"
            database.run("createdb", "-T", DB, web_db)
            web_env = dict(database.env, ILEARN_QA_PG_PORT=str(database.port), ILEARN_QA_DATABASE=web_db,
                           ILEARN_QA_PG_USER="postgres", ILEARN_QA_WEB_ROOT=str(web_root.resolve()),
                           ILEARN_QA_POSTGRES=connection.replace(f"Database={DB}", f"Database={web_db}"))
            subprocess.run(["node", str(Path(__file__).with_name("curriculum-web.cjs"))],
                           env=web_env, check=True, timeout=180)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("revised", type=Path)
    parser.add_argument("export", type=Path)
    parser.add_argument("--web-root", type=Path, help="Published web app for the browser integration check")
    args = parser.parse_args()
    verify_release(args.baseline, args.revised, args.export, args.web_root)
