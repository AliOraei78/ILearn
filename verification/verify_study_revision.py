"""Execute revised worked examples and verify publication in isolated PostgreSQL."""
import argparse
import email.parser
import json
import os
import sqlite3
import subprocess
import tempfile
from pathlib import Path

from revise_study_content import FENCE, load_pack, overlaps, revise, sections
from verify_postgresql import DB, cluster


ROOT = Path(__file__).resolve().parents[1]
CONTENT_TOOL = ROOT / "deployment/ILearn.ContentTool/bin/Debug/net10.0/ILearn.ContentTool.dll"


def run_sqlite(source):
    lines = []
    statement = ""
    with sqlite3.connect(":memory:") as database:
        for character in source:
            statement += character
            if character != ";" or not sqlite3.complete_statement(statement):
                continue
            for row in database.execute(statement):
                lines.append("|".join("" if value is None else str(value) for value in row))
            statement = ""
    assert not statement.strip(), statement
    return "\n".join(lines)


def run_csharp(source, env, parent, name):
    project = parent / name
    project.mkdir()
    (project / "Program.cs").write_text(source, encoding="utf-8")
    csproj = project / "Example.csproj"
    framework = '<ItemGroup><FrameworkReference Include="Microsoft.AspNetCore.App" /></ItemGroup>' if name.startswith("API") else ""
    csproj.write_text(
        '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType>'
        '<TargetFramework>net10.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings>'
        '<Nullable>enable</Nullable><NuGetAudit>false</NuGetAudit><UseSharedCompilation>false</UseSharedCompilation>'
        f'</PropertyGroup>{framework}</Project>',
        encoding="utf-8",
    )
    result = subprocess.run(["dotnet", "run", "--project", str(csproj), "--nologo", "--verbosity", "quiet"],
                            env=env, text=True, encoding="utf-8", capture_output=True, timeout=50)
    assert result.returncode == 0, (name, result.stdout, result.stderr)
    return result.stdout.strip()


def verify_http(source):
    start, _, rest = source.rstrip("\n").partition("\n")
    headers, _, body = rest.partition("\n\n")
    message = email.parser.Parser().parsestr(headers)
    if start.startswith("HTTP/1.1 "):
        status = int(start.split()[1])
        if status == 503:
            assert int(message["Content-Length"]) == 0 and not body
            assert int(message["Retry-After"]) > 5 - 4
        else:
            assert status == 200 and message["Content-Type"] == "application/x-ndjson"
            assert int(message["Content-Length"]) == len((body + "\n").encode("utf-8"))
            assert [json.loads(line) for line in body.splitlines()] == [
                {"sensor": "A", "reading": 18}, {"sensor": "B", "reading": None}
            ]
        return
    method, path, version = start.split()
    assert version == "HTTP/1.1" and path.startswith("/") and message["Host"].endswith(".example"), source
    if method == "PUT":
        assert int(message["Content-Length"]) == len(body.encode("utf-8"))
        assert message["Content-Type"] == "application/json"
        replacement = json.loads(body)
        assert replacement == {"target": 22, "mode": "heat"}
        reading = {"target": 20, "mode": "heat"}
        for _ in range(2):
            reading.update(replacement)
            assert reading == {"target": 22, "mode": "heat"}
    else:
        assert method == "GET" and not body
        assert message["Accept"] == "text/plain, application/json;q=0.4"


def verify_pack_revision(baseline, revised):
    before = load_pack(baseline)["Content"]
    content = load_pack(revised)["Content"]
    assert not overlaps(content)
    assert [c["Id"] for c in before["Courses"]] == [c["Id"] for c in content["Courses"]]
    assert set(before["StudyAssessments"]) == set(content["StudyAssessments"])
    assert all(content["StudyAssessments"][key][:len(bank)] == bank for key, bank in before["StudyAssessments"].items())
    all_prompts = [q["Prompt"] for bank in content["StudyAssessments"].values() for test in bank for q in test]
    assert len(all_prompts) == len(set(all_prompts)), "Repeated assessment prompt"
    for old, new in zip(before["Lessons"], content["Lessons"], strict=True):
        assert (old["Id"], old["CourseId"], old["Prerequisites"]) == (new["Id"], new["CourseId"], new["Prerequisites"])
        for previous, current in zip(old["Sessions"], new["Sessions"], strict=True):
            assert previous["ResumeIndex"] == current["ResumeIndex"] and previous["ActivityIds"] == current["ActivityIds"]
            assert FENCE.search(current["Text"]), (old["Id"], current["ResumeIndex"])
        for previous, current in zip(old["Activities"], new["Activities"], strict=True):
            assert (previous["Id"], previous["Kind"], previous["Answers"]) == (current["Id"], current["Kind"], current["Answers"])
            assert current == previous or (current["ContentVersion"] == previous["ContentVersion"] + 1 and not current["Code"])
    for key in ("RetiredActivityXp", "CodeTemplates", "CodeRoomSamples", "Interviews"):
        assert content[key] == before[key], key
    revise(before)
    assert before == content, "The revised pack differs from the authored edits"
    print(f"PASS {len(content['Lessons'])} chapters, {len(all_prompts)} distinct assessment prompts, resume and reward compatibility",
          flush=True)
    return content


def verify_assessment_answers(content, database):
    def correct_option(chapter, question):
        item = content["StudyAssessments"][chapter][-1][question]
        return item["Options"][int(item["Answer"])]

    count = correct_option("SQL015", 1)
    actual = run_sqlite(f"""
        WITH booths(id) AS (VALUES (1), (2)),
             sale(id, booth_id) AS (VALUES (8, 1), (9, 1)),
             item(sale_id) AS (VALUES (8), (8), (9))
        SELECT {count} FROM booths LEFT JOIN sale ON sale.booth_id = booths.id
        LEFT JOIN item ON item.sale_id = sale.id
        GROUP BY booths.id ORDER BY booths.id;
    """)
    assert actual == "2\n0", actual

    cursor = correct_option("PG07", 1)
    actual = database.rows(f"""
        WITH page(day, id) AS (VALUES (8, 21), (7, 12), (7, 13), (6, 3), (6, 20))
        SELECT id FROM page WHERE {cursor} ORDER BY day DESC, id ASC;
    """)
    assert actual == [("13",), ("3",), ("20",)], actual
    print("PASS independent assessment answers for counting and mixed-direction pagination", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("revised", type=Path)
    parser.add_argument("--export", type=Path, help="Save the verified curriculum database dump and offline pack here.")
    args = parser.parse_args()
    baseline, revised = args.baseline.resolve(), args.revised.resolve()
    content = verify_pack_revision(baseline, revised)
    environment = dict(os.environ, DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
    with cluster() as database, tempfile.TemporaryDirectory(prefix="ilearn-study-examples-") as directory:
        for (chapter, part), (_, body, _) in sections().items():
            blocks = [(language, source.strip()) for language, source in FENCE.findall(body)]
            if not blocks:
                assert (chapter, part) == ("R086", 2) and "| کارهای آماده در صف | ۲ | ۳۰ |" in body
                print(f"PASS {chapter}/{part} (diagnostic trace)", flush=True)
                continue
            (language, source), *output = blocks
            if language == "http":
                verify_http(source)
            else:
                (label, expected), = output
                assert label == "output", (chapter, part)
                if language == "csharp":
                    actual = run_csharp(source, environment, Path(directory), f"{chapter}-{part}")
                elif chapter.startswith("SQL"):
                    actual = run_sqlite(source)
                else:
                    actual = "\n".join("|".join(row) for row in database.rows(source))
                assert actual == expected, (chapter, part, actual, expected)
            print(f"PASS {chapter}/{part} ({language})", flush=True)

        # The second constraint in the worked example must still hit the error path.
        _, pg25, _ = sections()["PG25", 1]
        sql = FENCE.findall(pg25)[0][1]
        rejected = database.psql(sql + "\nSELECT pg_temp.register_badge('dara', 8);", check=False)
        assert rejected.returncode and "23505" in rejected.stderr and "badge_card_unique" in rejected.stderr
        rejected = database.psql(sql + "\nSELECT pg_temp.register_badge('dara', -1);", check=False)
        assert rejected.returncode and "23514" in rejected.stderr and "badge_positive_card" in rejected.stderr
        verify_assessment_answers(content, database)

        connection = (f"Host=127.0.0.1;Port={database.port};Database={DB};Username=postgres;"
                      f"Password={database.env['PGPASSWORD']};GssEncryptionMode=Disable")
        publish_env = dict(environment, ConnectionStrings__ILearn=connection)

        def content_tool(action, path):
            subprocess.run(["dotnet", str(CONTENT_TOOL), action, str(path)], env=publish_env, check=True, timeout=45)

        content_tool("import-pack", baseline)
        content_tool("publish-pack", revised)
        content_tool("verify-pack", revised)
        if args.export:
            destination = args.export.resolve()
            destination.mkdir(parents=True, exist_ok=True)
            content_tool("export-offline", destination / "offline")
            database.run("pg_dump", "-d", DB, "--format=custom", "--no-owner", "--no-privileges",
                         "--file", destination / "curriculum.dump")
            exported = load_pack(destination / "offline/curriculum.pack")["Content"]
            assert exported == load_pack(revised)["Content"]


if __name__ == "__main__":
    main()
