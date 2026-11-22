"""Check the C# study pack against its source lessons and execute numeric questions."""
from pathlib import Path
from legacy_content import LEGACY_CONTENT
import json
import re
import subprocess
import tempfile


root = Path(__file__).resolve().parents[1]
content = LEGACY_CONTENT


def load(name):
    return json.loads((content / name).read_text(encoding="utf-8-sig"))


def main():
    teaching = load("teaching.json")
    curriculum = {lesson["Id"] for lesson in load("csharp-v2.json")}
    bank = load("study-csharp-objects.json")
    assert list(bank) == [f"R{number:03}" for number in range(21, 44)]
    authored_questions = {session["Question"] for topic in bank for session in teaching[topic]}
    prompts = set()
    cases = []

    for lesson_id, variants in bank.items():
        assert lesson_id in curriculum and len(variants) == 6
        skills = [q["Skill"] for q in variants[0]]
        assert len(skills) == len(set(skills)) == 2
        for variant_number, variant in enumerate(variants):
            assert [q["Skill"] for q in variant] == skills
            for question_number, question in enumerate(variant):
                case_id = f"{lesson_id}_{variant_number}_{question_number}"
                prompt = question["Prompt"]
                assert prompt and prompt not in prompts and prompt not in authored_questions
                assert question["Feedback"] and question["Skill"]
                prompts.add(prompt)
                if "Options" in question:
                    options = question["Options"]
                    assert len(options) == len(set(options)) == 3 and all(option.strip() for option in options)
                    assert question["Answer"] in {"0", "1", "2"}
                    continue
                assert re.fullmatch(r"-?\d+(?:,-?\d+)*", question["Answer"])
                match = re.search(r"\x60\x60\x60csharp\n(.*?)\n\x60\x60\x60$", prompt, re.S)
                assert match, case_id
                cases.append((case_id, match.group(1), question["Answer"]))

    verify_numeric(cases)
    print(f"{len(bank)} lessons, {len(prompts)} unique prompts, {len(cases)} compiled and executed numeric answers")


def verify_numeric(cases):
    project_text = """<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <OutputType>Exe</OutputType>
    <LangVersion>14.0</LangVersion>
  </PropertyGroup>
</Project>
"""
    with tempfile.TemporaryDirectory(prefix="study-csharp-", dir=root) as temporary:
        work = Path(temporary)
        project = work / "StudyCheck.csproj"
        project.write_text(project_text, encoding="utf-8")
        (work / "NuGet.Config").write_text("<configuration><packageSources><clear /></packageSources></configuration>", encoding="utf-8")
        calls = []
        for case_id, program, _ in cases:
            # Each pair keeps its own namespace and types while one build verifies the pack.
            prelude, scenario = program.split("\n\n", maxsplit=1)
            body, types = scenario.rsplit("\n\n", maxsplit=1)
            assert prelude.splitlines()[0] == "using System;", case_id
            calls.extend([f'Console.WriteLine("{case_id}");', f"{case_id}.Question.Run();"])
            parts = [
                prelude,
                f"namespace {case_id};",
                "static class Question",
                "{",
                "    public static void Run()",
                "    {",
                *["        " + line for line in body.splitlines()],
                "    }",
                "}",
                types,
            ]
            (work / f"{case_id}.cs").write_text("\n".join(parts), encoding="utf-8")

        (work / "Program.cs").write_text("using System;\n" + "\n".join(calls), encoding="utf-8")
        subprocess.run(["dotnet", "build", str(project), "--nologo", "--verbosity", "quiet"], check=True)
        assembly = work / "bin" / "Debug" / "net10.0" / "StudyCheck.dll"
        output = subprocess.check_output(["dotnet", str(assembly)], text=True).splitlines()

    for case_id, _, expected in cases:
        start = output.index(case_id) + 1
        stop = next((i for i in range(start, len(output)) if re.fullmatch(r"R\d{3}_\d_\d", output[i])), len(output))
        actual = ",".join(output[start:stop])
        assert actual == expected, (case_id, actual, expected)


if __name__ == "__main__":
    main()
