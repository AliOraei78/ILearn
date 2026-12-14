"""Verify every CLI workflow (Example, FDD, SCD, NETSDK1047 reproduction, clean vs force-restore) & XML/JSON snippets in dev-foundations."""
from __future__ import annotations

import json
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLS_PARENT = HERE.parent
ROOT = HERE.parents[2]
for p in (str(HERE), str(TOOLS_PARENT)):
    if p not in sys.path:
        sys.path.insert(0, p)

import build_dev_foundations
from modular_v4_common import sandbox_dotnet_env


def _detect_host_rid() -> str:
    info = subprocess.check_output(["dotnet", "--info"], text=True, encoding="utf-8", errors="replace")
    m = re.search(r"^\s*RID:\s*([A-Za-z0-9._-]+)\s*$", info, re.M)
    if not m:
        raise RuntimeError("Could not detect host RID from `dotnet --info`")
    return m.group(1)


def _validate_session_xml_and_json(lessons: list[dict]) -> tuple[int, int]:
    xml_count = 0
    json_count = 0
    for lesson in lessons:
        lid = lesson["Id"]
        for s_idx, sess in enumerate(lesson.get("Sessions") or []):
            text = sess.get("Text") or ""
            for xml_body in re.findall(r"```xml\s*\n(.*?)```", text, re.S):
                ET.fromstring(xml_body.strip())
                xml_count += 1
            for json_body in re.findall(r"```json\s*\n(.*?)```", text, re.S):
                json.loads(json_body.strip())
                json_count += 1
            for cs_body in re.findall(r"```csharp\s*\n(.*?)```", text, re.S):
                if "#:package" in cs_body and "PublishAot=false" not in cs_body:
                    raise RuntimeError(f"{lid} S{s_idx}: file-based app example with #:package should document PublishAot=false")
    return xml_count, json_count


def _extract_s3_scd_commands(dev00: dict) -> list[list[str]]:
    s3_text = dev00["Sessions"][3]["Text"]
    bash_blocks = re.findall(r"```bash\s*\n(.*?)```", s3_text, re.S)
    scd_block = next((b for b in bash_blocks if "--self-contained true" in b), None)
    if not scd_block:
        raise RuntimeError("Could not locate SCD bash block in DEV00 S3")
    cmds = []
    for raw in scd_block.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        cmds.append(shlex.split(line))
    return cmds


def _run(cmd: list[str], cwd: Path, env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def _run_checked(cmd: list[str], cwd: Path, env: dict[str, str], label: str) -> str:
    res = _run(cmd, cwd, env)
    if res.returncode != 0:
        raise RuntimeError(
            f"{label} failed (exit={res.returncode}): {' '.join(cmd)}\n"
            f"STDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"
        )
    return res.stdout + "\n" + res.stderr


def verify_dev_examples() -> None:
    _, lessons, _ = build_dev_foundations.build_dev_foundations()
    xml_n, json_n = _validate_session_xml_and_json(lessons)
    host_rid = _detect_host_rid()

    dev00 = next(l for l in lessons if l["Id"] == "DEV00")
    example_lines = [ln.strip() for ln in (dev00.get("Example") or "").splitlines() if ln.strip()]
    assert example_lines[0] == "cd samples/ShopCore", f"DEV00.Example must start with 'cd samples/ShopCore', got {example_lines[0]!r}"
    example_cmds = [shlex.split(line) for line in example_lines[1:]]
    assert len(example_cmds) == 4, f"Expected 4 FDD commands in DEV00.Example, got {len(example_cmds)}"

    starter = ROOT / "samples" / "ShopCore"
    if not starter.exists():
        raise RuntimeError(f"Starter repo missing: {starter}")

    # 1. Execute every exact command parsed from DEV00.Example (FDD) on a clean temp ShopCore copy
    work_fdd = Path(tempfile.mkdtemp(prefix="dev_fdd_verify_"))
    try:
        shop_fdd = work_fdd / "ShopCore"
        shutil.copytree(starter, shop_fdd, ignore=shutil.ignore_patterns("bin", "obj", ".vs"))
        env, cfg = sandbox_dotnet_env(work_fdd)
        env["LOCALAPPDATA"] = str(work_fdd / ".localappdata")
        (work_fdd / ".localappdata").mkdir(exist_ok=True)
        if cfg and cfg.exists():
            shutil.copyfile(cfg, shop_fdd / "NuGet.Config")

        test_out = ""
        for idx, cmd in enumerate(example_cmds):
            run_cmd = list(cmd)
            if idx == 0:
                run_cmd.append("-p:RestoreIgnoreFailedSources=true")
            out = _run_checked(run_cmd + ["--nologo"], shop_fdd, env, f"DEV00.Example[{idx}]")
            if run_cmd[:2] == ["dotnet", "test"]:
                test_out = out
        assert "Passed:     1" in test_out and "Failed:     0" in test_out, f"Expected 1 passing test in DEV00.Example:\n{test_out}"
        for req_file in ("ShopCore.Api.dll", "ShopCore.Api.deps.json", "ShopCore.Api.runtimeconfig.json"):
            if not (shop_fdd / "out" / req_file).exists():
                raise RuntimeError(f"Missing published FDD artifact '{req_file}' in {shop_fdd / 'out'}")

        # Verify dotnet clean preserves project.assets.json and dotnet restore --force rebuilds cleanly
        _run_checked(["dotnet", "clean", "ShopCore.slnx", "-c", "Release", "--nologo"], shop_fdd, env, "dotnet clean")
        assert (shop_fdd / "src" / "ShopCore.Api" / "obj" / "project.assets.json").exists(), (
            "Expected dotnet clean to preserve obj/project.assets.json as taught in DEV00 S2"
        )
        _run_checked(["dotnet", "restore", "ShopCore.slnx", "--force", "-p:RestoreIgnoreFailedSources=true", "--nologo"], shop_fdd, env, "dotnet restore --force")
    finally:
        shutil.rmtree(work_fdd, ignore_errors=True)

    # 2. Execute exact S3 SCD commands (substituting linux-x64 -> host_rid so offline local cache applies cleanly)
    scd_cmds_raw = _extract_s3_scd_commands(dev00)
    assert len(scd_cmds_raw) == 4 and scd_cmds_raw[0][:2] == ["dotnet", "test"], (
        f"DEV00 S3 SCD pipeline must run dotnet test BEFORE RID-specific restore/build/publish: {scd_cmds_raw}"
    )

    work_scd = Path(tempfile.mkdtemp(prefix="dev_scd_verify_"))
    try:
        shop_scd = work_scd / "ShopCore"
        shutil.copytree(starter, shop_scd, ignore=shutil.ignore_patterns("bin", "obj", ".vs"))
        env, cfg = sandbox_dotnet_env(work_scd)
        env["LOCALAPPDATA"] = str(work_scd / ".localappdata")
        (work_scd / ".localappdata").mkdir(exist_ok=True)
        if cfg and cfg.exists():
            shutil.copyfile(cfg, shop_scd / "NuGet.Config")

        for idx, raw_cmd in enumerate(scd_cmds_raw):
            cmd = [host_rid if tok == "linux-x64" else tok for tok in raw_cmd]
            if cmd[:2] == ["dotnet", "test"]:
                cmd += ["--filter", "DEV00Lab02InitialTests", "-p:RestoreIgnoreFailedSources=true"]
            elif cmd[:2] == ["dotnet", "restore"]:
                cmd += ["-p:RestoreIgnoreFailedSources=true"]
            _run_checked(cmd + ["--nologo"], shop_scd, env, f"DEV00.S3.SCD[{idx}]")

        assert (shop_scd / "out-linux" / "coreclr.dll").exists() or (shop_scd / "out-linux" / "libcoreclr.so").exists(), (
            f"Expected self-contained coreclr runtime inside {shop_scd / 'out-linux'}"
        )

        # Negative proof: running `dotnet test` AFTER `build -r` wipes RID assets and causes NETSDK1047 on `publish --no-build -r`
        bad_test = _run(["dotnet", "test", "tests/ShopCore.Tests/ShopCore.Tests.csproj", "-c", "Release", "--filter", "DEV00Lab02InitialTests", "-p:RestoreIgnoreFailedSources=true", "--nologo"], shop_scd, env)
        assert bad_test.returncode == 0
        bad_pub = _run(["dotnet", "publish", "src/ShopCore.Api/ShopCore.Api.csproj", "--no-build", "-c", "Release", "--self-contained", "true", "-r", host_rid, "-o", str(work_scd / "bad-out"), "--nologo"], shop_scd, env)
        combined_bad = bad_pub.stdout + "\n" + bad_pub.stderr
        assert bad_pub.returncode != 0 and "NETSDK1047" in combined_bad, (
            f"Expected NETSDK1047 when dotnet test runs between build -r and publish --no-build -r, got exit={bad_pub.returncode}:\n{combined_bad}"
        )
    finally:
        shutil.rmtree(work_scd, ignore_errors=True)

    print(
        f"DEV FOUNDATIONS VERIFIED CLEANLY: XML={xml_n}, JSON={json_n}, HostRID={host_rid}, "
        "DynamicExampleFDD=PASS (1/1 DEV00Lab01InitialTests), CleanPreservesAssets=PASS, ForceRestore=PASS, "
        "DynamicS3SCD=PASS (coreclr verified), BadMidTestReproNETSDK1047=CONFIRMED"
    )


if __name__ == "__main__":
    verify_dev_examples()
