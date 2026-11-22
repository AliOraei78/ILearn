"""Run the evidence in the corrected examples from a revised study pack."""
import argparse
import json
import os
import socket
import sqlite3
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path
from time import monotonic, sleep
from urllib.error import HTTPError
from urllib.request import urlopen

from revise_study_content import AUTHORING, FENCE, load_pack
from verify_postgresql import cluster, restore, wait_for_lock
from verify_study_revision import run_csharp


def authored_parts(path):
    content = load_pack(path)["Content"]
    edits = json.loads((AUTHORING / "worked-example-corrections.json").read_text(encoding="utf-8"))
    parts = {(lesson["Id"], str(part["ResumeIndex"])): part["Text"]
             for lesson in content["Lessons"] for part in lesson["Sessions"]}
    for chapter, sessions in edits.items():
        for index, replacements in sessions.items():
            for edit in replacements:
                assert parts[chapter, index].count(edit["replacement"]) == 1, (chapter, index)

    print(f"PASS all authored replacements across {sum(map(len, edits.values()))} parts", flush=True)

    def blocks(chapter, index, language):
        return [block.strip() for kind, block in FENCE.findall(parts[chapter, str(index)]) if kind == language]

    return blocks


def dotnet(environment, directory, *arguments):
    result = subprocess.run(["dotnet", *arguments], cwd=directory, env=environment,
                            capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert result.returncode == 0, (arguments, result.stdout, result.stderr)
    return result.stdout.strip()


@contextmanager
def server(environment, directory, assembly):
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    address = f"http://127.0.0.1:{port}"
    log = directory / "server.log"
    with log.open("w", encoding="utf-8") as output:
        process = subprocess.Popen(["dotnet", str(assembly), "--urls", address], cwd=directory,
                                   env=environment, stdout=output, stderr=subprocess.STDOUT)
        try:
            deadline = monotonic() + 12
            while True:
                try:
                    with socket.create_connection(("127.0.0.1", port), timeout=1):
                        break
                except OSError:
                    assert process.poll() is None and monotonic() < deadline, log.read_text(encoding="utf-8")
                    sleep(0.1)
            yield address
        finally:
            process.terminate()
            process.wait(timeout=10)


def request(address, path):
    try:
        with urlopen(address + path, timeout=3) as response:
            return response.status, response.read().decode("utf-8")
    except HTTPError as response:
        return response.code, response.read().decode("utf-8")


def verify_dotnet(blocks, folder):
    env = dict(os.environ, DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_NOLOGO="1",
               DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_GENERATE_ASPNET_CERTIFICATE="false",
               DOTNET_CLI_HOME=str(folder), NuGetAudit="false")
    for chapter, part in [("R001", 2), ("API012", 2)]:
        source, = blocks(chapter, part, "csharp")
        expected, = blocks(chapter, part, "output")
        actual = run_csharp(source, env, folder, f"{chapter}-{part}")
        assert actual == expected, (chapter, part, actual, expected)

    def create(kind, name):
        dotnet(env, folder, "new", kind, "-n", name, "-f", "net10.0", "--no-restore")
        return folder / name

    plugin = create("classlib", "Plugin")
    host = create("console", "Host")
    marker, loader = blocks("R111", 0, "cs-snippet")
    (plugin / "Marker.cs").write_text(marker, encoding="utf-8")
    (host / "Program.cs").write_text(loader, encoding="utf-8")
    dotnet(env, plugin, "build", "-c", "Release", "--nologo")
    assembly = plugin / "bin/Release/net10.0/Plugin.dll"
    assert dotnet(env, host, "run", "-c", "Release", "--", str(assembly)) == blocks("R111", 0, "output")[0]

    report = create("classlib", "ReportCore")
    runner = create("console", "Runner")
    (report / "ReportApi.cs").write_text(blocks("R114", 0, "cs-snippet")[0], encoding="utf-8")
    property_xml, = blocks("R114", 0, "xml")
    project = report / "ReportCore.csproj"
    project.write_text(project.read_text(encoding="utf-8").replace("</PropertyGroup>",
                       f"{property_xml}\n  </PropertyGroup>"), encoding="utf-8")
    dotnet(env, report, "build", "--nologo")
    assert any((report / "obj/Debug/net10.0/generated").rglob("*ReportJson*.cs"))
    (runner / "Program.cs").write_text(blocks("R114", 1, "cs-snippet")[0], encoding="utf-8")
    dotnet(env, runner, "add", "reference", str(project))
    assert dotnet(env, runner, "run") == "Contract passed\nTrue"
    print("PASS R001/2, R111/0 and R114/0", flush=True)

    for chapter, part in (("R059", 2), ("R060", 2), ("R061", 1), ("R065", 1)):
        source = blocks(chapter, part, "csharp")[-1]
        expected = blocks(chapter, part, "output")[-1]
        assert run_csharp(source, env, folder, f"{chapter}-{part}") == expected, (chapter, part)
    print("PASS R059/2, R060/2, R061/1 and R065/1", flush=True)

    web = create("web", "LibraryApi")
    program = web / "Program.cs"
    get_book, = blocks("API006", 1, "csharp")
    get_list, = blocks("API006", 2, "csharp")
    program.write_text(get_book.replace("app.Run();", get_list + "\napp.Run();"), encoding="utf-8")
    assembly = web / "bin/Debug/net10.0/LibraryApi.dll"
    dotnet(env, web, "build", "--nologo")
    with server(env, web, assembly) as address:
        status, book = request(address, "/books/7")
        status_line, sample_body = blocks("API002", 2, "output")[0].splitlines()
        assert status == int(status_line.split()[1]) and book == sample_body
        assert request(address, "/books/99")[0] == 404
        assert request(address, "/books/not-an-integer")[0] == 404
        expected, = blocks("API006", 2, "output")
        assert request(address, "/books?available=true&limit=2") == (200, expected)
        for limit in (0, 51, "not-an-integer"):
            assert request(address, f"/books?limit={limit}")[0] == 400
        assert len(json.loads(request(address, "/books")[1])) == 3
        assert json.loads(request(address, "/books?available=false&limit=1")[1])[0]["id"] == 8

    program.write_text(blocks("API007", 0, "csharp")[0], encoding="utf-8")
    dotnet(env, web, "build", "--nologo")
    with server(env, web, assembly) as address:
        assert request(address, "/pipeline") == (200, "ready")
    expected = blocks("API007", 0, "output")[0].splitlines()
    actual = (web / "server.log").read_text(encoding="utf-8").splitlines()
    observed = [line for line in actual if line in expected]
    assert observed == expected, (observed, expected)
    print("PASS API002/2, API006/1–2, API007/0 and API012/2", flush=True)


def verify_sqlite(blocks, folder):
    setup, query = blocks("SQL001", 0, "sql")
    with sqlite3.connect(":memory:") as database:
        database.executescript(setup)
        actual = "\n".join(" | ".join(map(str, row)) for row in database.execute(query))
        assert actual == blocks("SQL001", 0, "output")[0]
    seed = blocks("SQL001", 1, "sql")[0]
    path = folder / "ilearn-sql31.db"
    writer = sqlite3.connect(path, isolation_level=None)
    reader = sqlite3.connect(path, isolation_level=None)
    try:
        writer.executescript(seed)
        writes, read = blocks("SQL031", 1, "sql")
        before, after = blocks("SQL031", 1, "output")
        for decision, expected in [("ROLLBACK", before), ("COMMIT", after)]:
            writer.executescript(writes)
            assert (reader.execute(read).fetchone()[0] or "NULL") == before
            writer.execute(decision)
            assert (reader.execute(read).fetchone()[0] or "NULL") == expected
    finally:
        writer.close()
        reader.close()

    readonly = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
    try:
        select, update = blocks("SQL033", 1, "sql")
        assert readonly.execute(select).fetchone() == (1, "North")
        try:
            readonly.execute(update)
        except sqlite3.OperationalError as error:
            assert "readonly database" in str(error)
        else:
            raise AssertionError("Read-only update succeeded")
        assert readonly.execute(select).fetchone() == (1, "North")
    finally:
        readonly.close()

    def fresh():
        database = sqlite3.connect(":memory:", isolation_level=None)
        database.executescript("PRAGMA foreign_keys=ON;\n" + seed)
        return database

    with fresh() as database:
        setup, attempt = blocks("SQL027", 1, "sql")
        database.executescript(setup)
        delete, select = attempt.splitlines()
        try:
            database.execute(delete)
        except sqlite3.IntegrityError as error:
            assert error.sqlite_errorname == "SQLITE_CONSTRAINT_FOREIGNKEY"
        else:
            raise AssertionError("Deleting a referenced parent succeeded")
        assert database.execute(select).fetchone() == (5,)

    with fresh() as database:
        before, index, after = blocks("SQL032", 1, "sql")[0].splitlines()
        expected = blocks("SQL032", 1, "output")[0].splitlines()
        assert database.execute(before).fetchone()[3] == expected[0]
        database.execute(index)
        assert database.execute(after).fetchone()[3] == expected[1]

    with fresh() as database:
        index, start, duplicate, finish = blocks("SQL036", 0, "sql")
        database.executescript(index)
        database.executescript(start)
        try:
            database.execute(duplicate)
        except sqlite3.IntegrityError as error:
            assert error.sqlite_errorname == "SQLITE_CONSTRAINT_UNIQUE"
        else:
            raise AssertionError("A second open loan succeeded")
        change, insert, select, rollback = finish.splitlines()
        database.execute(change)
        database.execute(insert)
        assert str(database.execute(select).fetchone()[0]) == blocks("SQL036", 0, "output")[-1]
        database.execute(rollback)
        assert database.execute(select).fetchone() is None

    with fresh() as database:
        example, counts = blocks("SQL036", 1, "sql")
        setup, event_and_commit = example.split("INSERT INTO loan_events (loan_id, event_kind)", 1)
        event = "INSERT INTO loan_events (loan_id, event_kind)" + event_and_commit.split(";\n", 1)[0]
        database.executescript(setup)
        try:
            database.execute(event.replace("'borrowed'", "'invalid'"))
        except sqlite3.IntegrityError as error:
            assert error.sqlite_errorname == "SQLITE_CONSTRAINT_CHECK"
        else:
            raise AssertionError("An invalid event succeeded")
        assert [database.execute(query).fetchone()[0] for query in counts.splitlines()] == [1, 0]
        database.execute("ROLLBACK")
        assert [database.execute(query).fetchone()[0] for query in counts.splitlines()] == [0, 0]

    with sqlite3.connect(":memory:") as database:
        database.executescript("CREATE TABLE Books (Id INTEGER, Title TEXT, Version INTEGER);"
                               "INSERT INTO Books VALUES (7, 'Sea', 3);")
        update, = blocks("API040", 1, "sql")
        assert database.execute(update).rowcount == 1
        assert database.execute(update).rowcount == 0
        assert database.execute("SELECT Title, Version FROM Books").fetchone() == ("River", 4)
    print("PASS SQL027/1, SQL031/1, SQL032/1, SQL033/1, SQL036/0–1 and API040/1 SQL", flush=True)


def verify_postgres(blocks):
    with cluster() as lab:
        lab.psql(blocks("PG01", 0, "sql")[0])
        assert lab.psql(blocks("PG07", 1, "sql")[0]).stdout.replace("\t", " | ").strip() == blocks("PG07", 1, "output")[0]

        with lab.session() as a, lab.session() as b:
            apid, bpid = a.pid(), b.pid()
            start, update, read = blocks("PG14", 1, "sql")
            old, new = blocks("PG14", 1, "output")
            assert b.execute(start) == [old]
            a.execute(update)
            assert b.execute(read) == [new]

            start, update, reads = blocks("PG15", 0, "sql")
            old, new = blocks("PG15", 0, "output")
            assert b.execute(start) == [old]
            a.execute(update)
            observed = b.execute(reads)
            assert observed == new.splitlines(), (observed, new)

            start, update, stale = blocks("PG15", 1, "sql")
            old, error = blocks("PG15", 1, "output")
            assert a.execute(start) == [old.replace(" | ", "|")]
            b.execute(update)
            a.execute(stale, state=error.split(":")[1].strip())
            a.execute("ROLLBACK;")
            assert a.execute(start) == ["3|Nika revised"]
            a.execute("ROLLBACK;")

            lock, conflict = blocks("PG16", 1, "sql")
            lock_a, lock_b = [line for line in lock.splitlines() if not line.startswith("--")]
            wait_a, wait_b = [line for line in conflict.splitlines() if not line.startswith("--")]
            a.execute("BEGIN;\n" + lock_a)
            b.execute("BEGIN;\n" + lock_b)
            a.send(wait_a)
            wait_for_lock(lab, apid, bpid)
            b.send(wait_b)
            error, = blocks("PG16", 1, "output")
            assert sorted([a.finish()[0], b.finish()[0]]) == ["00000", error.split(":")[1].strip()]
            a.execute("ROLLBACK;")
            b.execute("ROLLBACK;")

            index, begin, insert_a, insert_b, rollback = [query.strip().rstrip(";") + ";"
                for query in blocks("PG17", 1, "sql")[0].split(";\n")]
            a.execute(index)
            for decision, result in ((rollback, ["102|3"]), ("COMMIT;", [])):
                a.execute(begin)
                b.execute(begin)
                assert a.execute(insert_a) == ["102|3"]
                b.send(insert_b)
                wait_for_lock(lab, bpid, apid)
                a.execute(decision)
                assert b.finish() == ("00000", result)
                b.execute(rollback)

        plan = lab.psql(blocks("PG18", 0, "sql")[0]).stdout
        for line in blocks("PG18", 0, "output")[0].splitlines():
            assert line in plan, (line, plan)
        measured = lab.psql(blocks("PG18", 1, "sql")[0]).stdout
        assert "rows=20.00 loops=1" in measured and "Rows Removed by Filter: 19980" in measured, measured
        print("PASS PG07/1, PG14/1, PG15/0–1, PG16/1, PG17/1 and PG18/0–1", flush=True)

        lab.psql(blocks("PG01", 0, "sql")[0].replace("CREATE SCHEMA library;", "DROP SCHEMA library CASCADE;\nCREATE SCHEMA library;"))
        database = "ilearn_pg_restore"
        restore(lab, database, preserve_access=True)
        query, = blocks("PG23", 1, "sql")
        assert lab.psql(query, database=database).stdout.replace("\t", " | ").strip() == blocks("PG23", 1, "output")[0]
        print("PASS PG23/1 native pg_dump and pg_restore with training data", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("revised", type=Path)
    args = parser.parse_args()
    blocks = authored_parts(args.revised)
    with tempfile.TemporaryDirectory(prefix="ilearn-worked-examples-") as directory:
        verify_dotnet(blocks, Path(directory))
        verify_sqlite(blocks, Path(directory))
    verify_postgres(blocks)


if __name__ == "__main__":
    main()
