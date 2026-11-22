"""Execute course references in a disposable PostgreSQL 18 cluster."""
import argparse
import os
import re
import shutil
import socket
import subprocess
from contextlib import contextmanager
from pathlib import Path
from queue import Queue
from secrets import token_hex
from threading import Thread
from time import monotonic, sleep

from author_postgresql import CHECKS, FIXTURE, HERE, load

NULL = "<NULL>"
DB = "ilearn_pg"
INIT = "DROP SCHEMA IF EXISTS library CASCADE;\n" + FIXTURE
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


class Lab:
    def __init__(self, bin_path, work, port, password):
        self.bin_path = bin_path
        self.work = work
        self.port = port
        self.data = work / "data"
        self.env = dict(os.environ, PGHOST="127.0.0.1", PGPORT=str(port),
                        PGUSER="postgres", PGPASSWORD=password, PGCLIENTENCODING="UTF8")

    def command(self, name, *arguments):
        return [str(self.bin_path / (name + (".exe" if os.name == "nt" else ""))), *map(str, arguments)]

    def run(self, name, *arguments, source=None, env=None, check=True, quiet=False):
        result = subprocess.run(self.command(name, *arguments), input=source, env=env or self.env,
                                stdout=subprocess.DEVNULL if quiet else subprocess.PIPE,
                                stderr=subprocess.DEVNULL if quiet else subprocess.PIPE,
                                encoding="utf-8", errors="replace", timeout=35, creationflags=NO_WINDOW)
        if check and result.returncode:
            raise AssertionError(f"{name} exited {result.returncode}\n{result.stderr or self.log_tail()}")
        return result

    def log_tail(self):
        log = self.work / "postgres.log"
        return "\n".join(log.read_text(encoding="utf-8", errors="replace").splitlines()[-12:]) if log.exists() else ""

    def psql(self, source, *, database=DB, env=None, check=True):
        return self.run("psql", "-d", database, "-qXAt", "-F", "\t", "-P", f"null={NULL}",
                        "-v", "ON_ERROR_STOP=1", "-v", "VERBOSITY=verbose", "-f", "-",
                        source=source + "\n", env=env, check=check)

    def rows(self, source, **options):
        return [tuple(line.split("\t")) for line in self.psql(source, **options).stdout.splitlines()]

    def reset(self):
        self.psql(INIT)

    @contextmanager
    def session(self, *, env=None, database=DB):
        process = subprocess.Popen(self.command("psql", "-d", database, "-qXAt", "-P", f"null={NULL}", "-f", "-"),
                                   env=env or self.env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=subprocess.DEVNULL, encoding="utf-8", bufsize=1, creationflags=NO_WINDOW)
        connection = Session(process)
        try:
            connection.execute("SET statement_timeout = '12s';")
            yield connection
        finally:
            process.stdin.close()
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=3)
            process.stdout.close()

    def run_case(self, source, expected, setup, contains, error, verify):
        sql = INIT + "\nSET DateStyle TO 'ISO, YMD';\nSET TIME ZONE 'UTC';\n" + setup + "\n" + source
        response = self.psql(sql, check=False)
        if error:
            assert response.returncode and f"ERROR:  {error}:" in response.stderr, (error, response.stderr, source)
        else:
            assert response.returncode == 0, (source, response.stderr)
            if expected is not None:
                rows = [tuple(line.split("\t")) for line in response.stdout.splitlines()]
                wanted = [tuple(NULL if item is None else str(item) for item in row) for row in expected]
                assert rows == wanted, (source, rows, wanted)
            for fragment in contains:
                assert fragment in response.stdout, (source, fragment, response.stdout)
        if verify:
            query, wanted = verify
            assert self.rows(query) == wanted, (source, query, wanted)


class Session:
    marker = "__ilearn_pg_statement__"

    def __init__(self, process):
        self.process = process
        self.output = Queue()
        self.pending = False
        Thread(target=self.read, daemon=True).start()

    def read(self):
        for line in self.process.stdout:
            self.output.put(line.rstrip("\r\n"))
        self.output.put(None)

    def send(self, source):
        assert not self.pending, "Read the previous statement result first."
        self.pending = True
        self.process.stdin.write(source + f"\n\\echo {self.marker} :SQLSTATE\n")
        self.process.stdin.flush()

    def finish(self):
        rows = []
        while True:
            line = self.output.get(timeout=15)
            assert line is not None, ("PostgreSQL session exited", rows)
            if line.startswith(self.marker + " "):
                self.pending = False
                return line.split()[1], rows
            rows.append(line)

    def execute(self, source, state="00000"):
        self.send(source)
        actual, rows = self.finish()
        assert actual == state, (source, actual, state, rows)
        return rows

    def pid(self):
        return int(self.execute("SELECT pg_backend_pid();")[0])


@contextmanager
def cluster():
    configured = os.getenv("ILEARN_PG_BIN")
    if not configured:
        configured = ("C:/Program Files/PostgreSQL/18/bin" if os.name == "nt" else
                      subprocess.check_output(["pg_config", "--bindir"], text=True).strip())
    artifacts = (HERE.parent / "artifacts").resolve()
    artifacts.mkdir(exist_ok=True)
    work = artifacts / ("pg-reference-" + token_hex(6))
    work.mkdir()
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    password = token_hex(24)
    lab = Lab(Path(configured), work, port, password)
    pwfile = work / "password"
    pwfile.write_text(password + "\n", encoding="ascii")
    try:
        try:
            lab.run("initdb", "-D", lab.data, "-U", "postgres", "--auth=scram-sha-256",
                    "--encoding=UTF8", "--locale=C", "--pwfile", pwfile)
        finally:
            pwfile.unlink()
        lab.run("pg_ctl", "-D", lab.data, "-l", work / "postgres.log",
                "-o", f"-h 127.0.0.1 -p {port}", "-w", "start", quiet=True)
        lab.run("createdb", DB)
        assert lab.rows("SELECT current_setting('server_version_num')::int / 10000;") == [("18",)]
        yield lab
    finally:
        if (lab.data / "postmaster.pid").exists():
            lab.run("pg_ctl", "-D", lab.data, "-w", "-m", "fast", "stop", quiet=True)
        # Only remove the cluster directory created by this invocation.
        if work.resolve().parent == artifacts and work.name.startswith("pg-reference-"):
            shutil.rmtree(work)


def wait_for_lock(lab, waiter, holder):
    deadline = monotonic() + 5
    while monotonic() < deadline:
        if lab.rows(f"SELECT {holder} = ANY(pg_blocking_pids({waiter}));") == [("t",)]:
            return
        sleep(0.025)
    raise AssertionError(f"PostgreSQL never reported {waiter} blocked by {holder}")


def verify_concurrency(lab):
    from postgresql_content.phase03 import OPEN_INDEX, TRY_BORROW

    lab.reset()
    with lab.session() as a, lab.session() as b:
        a_pid, b_pid = a.pid(), b.pid()
        assert a_pid != b_pid
        name = "SELECT name FROM library.members WHERE id = 1;"
        b.execute("BEGIN ISOLATION LEVEL READ COMMITTED;")
        assert b.execute(name) == ["Ava"]
        a.execute("BEGIN;")
        a.execute("UPDATE library.members SET name = 'Ava changed' WHERE id = 1;")
        assert a.execute(name) == ["Ava changed"]
        assert b.execute(name) == ["Ava"]
        a.execute("COMMIT;")
        assert b.execute(name) == ["Ava changed"]
        b.execute("COMMIT;")

        open_count = "SELECT count(*) FROM library.loans WHERE member_id = 2 AND returned_on IS NULL;"
        b.execute("BEGIN ISOLATION LEVEL READ COMMITTED;")
        assert b.execute(open_count) == ["1"]
        a.execute("BEGIN;")
        a.execute("UPDATE library.loans SET returned_on = DATE '2025-02-10' WHERE id = 4;")
        assert b.execute(open_count) == ["1"]
        a.execute("COMMIT;")
        assert b.execute(open_count) == ["0"]
        b.execute("COMMIT;")
        a.execute("UPDATE library.loans SET returned_on = NULL WHERE id = 4;")

        b.execute("BEGIN ISOLATION LEVEL REPEATABLE READ;")
        assert b.execute(name) == ["Ava changed"]
        a.execute("UPDATE library.members SET name = 'Ava' WHERE id = 1;")
        assert b.execute(name) == ["Ava changed"]
        b.execute("COMMIT;")
        assert b.execute(name) == ["Ava"]

        name = "SELECT name FROM library.members WHERE id = 2;"
        a.execute("BEGIN ISOLATION LEVEL SERIALIZABLE;")
        assert a.execute(name) == ["Dara"]
        b.execute("UPDATE library.members SET name = 'Dara B' WHERE id = 2;")
        update = "UPDATE library.members SET name = 'Dara final' WHERE id = 2 RETURNING name;"
        a.execute(update, "40001")
        a.execute("ROLLBACK;")
        a.execute("BEGIN ISOLATION LEVEL SERIALIZABLE;")
        assert a.execute(name) == ["Dara B"]
        assert a.execute(update) == ["Dara final"]
        a.execute("COMMIT;")

        lock101 = "SELECT id FROM library.copies WHERE id = 101 FOR UPDATE"
        lock102 = "SELECT id FROM library.copies WHERE id = 102 FOR UPDATE"
        a.execute("BEGIN;")
        a.execute(lock101 + ";")
        b.execute(lock101 + " NOWAIT;", "55P03")
        assert b.execute(lock101 + " SKIP LOCKED;") == []
        a.execute("ROLLBACK;")

        take_next = "SELECT id FROM library.copies WHERE branch_id = 2 ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED;"
        a.execute("BEGIN;")
        a.execute(lock102 + ";")
        b.execute(lock102 + " NOWAIT;", "55P03")
        assert b.execute(take_next) == ["302"]
        a.execute("ROLLBACK;")
        assert b.execute(take_next) == ["102"]

        a.execute("BEGIN;")
        b.execute("BEGIN;")
        a.execute(lock101 + ";")
        b.execute(lock102 + ";")
        a.send(lock102 + ";")
        wait_for_lock(lab, a_pid, b_pid)
        b.send(lock101 + ";")
        assert sorted([a.finish()[0], b.finish()[0]]) == ["00000", "40P01"]
        a.execute("ROLLBACK;")
        b.execute("ROLLBACK;")

        lab.psql(OPEN_INDEX)
        a.execute("BEGIN;")
        assert a.execute(TRY_BORROW) == ["102|3"]
        b.send(TRY_BORROW)
        wait_for_lock(lab, b_pid, a_pid)
        a.execute("COMMIT;")
        assert b.finish() == ("00000", [])
    assert lab.rows("SELECT count(*) FROM library.loans WHERE copy_id = 102 AND returned_on IS NULL;") == [("1",)]


def restore(lab, database, *, preserve_access):
    archive = lab.work / f"{database}.dump"
    lab.run("pg_dump", "-d", DB, "-Fc", "-f", archive)
    lab.run("createdb", "-T", "template0", database)
    options = [] if preserve_access else ["--no-owner", "--no-privileges"]
    lab.run("pg_restore", "--exit-on-error", "--single-transaction", *options, "-d", database, archive)


def verify_restore_and_capstone(lab):
    from postgresql_content.phase05 import BORROW, BORROW_OTHER_MEMBER, CAPSTONE_AUDIT, CAPSTONE_FILE

    lab.reset()
    restore(lab, "ilearn_pg_base_restore", preserve_access=False)
    counts = "SELECT (SELECT count(*) FROM library.loans), (SELECT count(*) FROM library.copies);"
    assert lab.rows(counts, database="ilearn_pg_base_restore") == lab.rows(counts) == [("6", "7")]
    invalid_copy = "INSERT INTO library.copies VALUES (999, 999, 1);"
    assert "ERROR:  23503:" in lab.psql(invalid_copy, database="ilearn_pg_base_restore", check=False).stderr

    lab.run("psql", "-d", DB, "-qX", "-v", "ON_ERROR_STOP=1", "-f", CAPSTONE_FILE)
    app_password = token_hex(24)
    lab.psql(f"ALTER ROLE ilearn_course_app PASSWORD '{app_password}';")
    app = dict(lab.env, PGUSER="ilearn_course_app", PGPASSWORD=app_password)
    with lab.session(env=app) as a, lab.session(env=app) as b:
        a_pid, b_pid = a.pid(), b.pid()
        assert a_pid != b_pid
        a.execute("BEGIN;")
        assert a.execute(BORROW) == ["7"]
        b.send(BORROW_OTHER_MEMBER)
        wait_for_lock(lab, b_pid, a_pid)
        a.execute("COMMIT;")
        assert b.finish() == ("00000", [NULL])

    capstone_counts = """
SELECT (SELECT count(*) FROM library.loans WHERE copy_id = 102 AND returned_on IS NULL),
       (SELECT count(*) FROM library.loan_events AS e
        JOIN library.loans AS l ON l.id = e.loan_id WHERE l.copy_id = 102);
"""
    restore(lab, "ilearn_pg_project_restore", preserve_access=True)
    for database in (DB, "ilearn_pg_project_restore"):
        assert lab.rows(capstone_counts, database=database) == [("1", "1")]
        assert lab.rows(CAPSTONE_AUDIT, database=database) == [("102", "3", "borrowed")]
        assert lab.rows("SELECT count(*) FROM library.loans;", database=database, env=app) == [("7",)]
        assert lab.rows(BORROW, database=database, env=app) == [(NULL,)]
        for denied in ("ALTER TABLE library.loans ADD COLUMN forbidden text;",
                       "CREATE TABLE library.forbidden (id integer);",
                       "INSERT INTO library.loans (copy_id, member_id, borrowed_on, due_on) "
                       "VALUES (401, 3, DATE '2025-03-01', DATE '2025-03-15');"):
            assert "ERROR:  42501:" in lab.psql(denied, database=database, env=app, check=False).stderr
        assert "ERROR:  23503:" in lab.psql(
            "SELECT library.borrow_copy(401, 999, DATE '2025-03-01', DATE '2025-03-15');",
            database=database, env=app, check=False).stderr
        assert lab.rows("SELECT count(*) FROM library.loan_events;", database=database) == [("1",)]
        assert lab.rows("""SELECT r.rolname, r.rolcanlogin, p.prosecdef
            FROM pg_proc AS p JOIN pg_roles AS r ON r.oid = p.proowner
            WHERE p.oid = 'library.borrow_copy(integer,integer,date,date)'::regprocedure;""",
                        database=database) == [("ilearn_course_owner", "f", "t")]


def record_plans(lab):
    from postgresql_content.phase04 import PLAN_DATA, PLAN_INDEX, PLAN_QUERY

    explain = "EXPLAIN (ANALYZE, BUFFERS) " + PLAN_QUERY
    source = PLAN_DATA + "\n\\echo Before index\n" + explain + "\n" + PLAN_INDEX + "\n\\echo After index\n" + explain
    output = lab.psql(source).stdout
    before, after = output.split("After index", 1)
    assert "Seq Scan" in before and "plan_member_date" in after
    assert all(re.search(r"actual [^)\n]*rows=20(?:\.0+)? loops=1", section) and "Buffers:" in section
               for section in (before, after)), output
    (HERE.parent / "artifacts/postgresql-plans.txt").write_text(output, encoding="utf-8")


def verify_pool(lab):
    from postgresql_content.phase04 import POOL_SAMPLE

    project = lab.work / "pool"
    project.mkdir()
    (project / "Program.cs").write_text(POOL_SAMPLE, encoding="utf-8")
    (project / "Pool.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net10.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
  </PropertyGroup>
  <ItemGroup><PackageReference Include="Npgsql" Version="10.0.3" /></ItemGroup>
</Project>
""", encoding="utf-8")
    connection = (f"Host=127.0.0.1;Port={lab.port};Database={DB};Username=postgres;"
                  f"Password={lab.env['PGPASSWORD']};Maximum Pool Size=1;GSS Encryption Mode=Disable")
    environment = dict(os.environ, ILEARN_PG_LAB_CONNECTION=connection)
    source = os.getenv("ILEARN_PG_NUGET_SOURCE")
    restore_options = ["--source", source] if source else []
    subprocess.run(["dotnet", "restore", *restore_options, "-p:NuGetAudit=false"], cwd=project,
                   env=environment, check=True, capture_output=True, text=True, timeout=45)
    result = subprocess.run(["dotnet", "run", "--no-restore"], cwd=project, env=environment,
                            check=True, capture_output=True, text=True, timeout=45)
    pids = result.stdout.splitlines()
    assert len(pids) == 2 and pids[0] == pids[1] and pids[0].isdigit(), pids
    print("PASS Npgsql reused one PostgreSQL backend for both sequential requests")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pool", action="store_true", help="also compile and run the Npgsql pool example")
    args = parser.parse_args()
    load()
    with cluster() as lab:
        for case in CHECKS:
            lab.run_case(*case)
        record_plans(lab)
        verify_concurrency(lab)
        verify_restore_and_capstone(lab)
        if args.pool:
            verify_pool(lab)
        print(f"PASS {len(CHECKS)} PostgreSQL {lab.rows('SHOW server_version;')[0][0]} reference cases")
        print("PASS dual-session MVCC, retry, lock conflict, deadlock, unique race, restricted login and two restores")


if __name__ == "__main__":
    main()
