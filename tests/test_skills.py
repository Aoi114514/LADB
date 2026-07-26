from __future__ import annotations

from pathlib import Path

import pytest

from ladb.bundled_skills import list_bundled_skills, read_bundled_skill_file


def test_bundled_skill_registry_and_reads():
    skills = {item["name"]: item for item in list_bundled_skills()}

    assert set(skills) == {
        "engineering-project-standards",
        "godot-csharp-project-standards",
        "ladb",
    }
    assert skills["engineering-project-standards"]["entry_uri"] == (
        "ladb://skills/engineering-project-standards/SKILL.md"
    )
    assert "references/architecture.md" in (
        skills["engineering-project-standards"]["files"]
    )
    assert "references/standard-v1.0.md" in (
        skills["godot-csharp-project-standards"]["files"]
    )
    assert read_bundled_skill_file("ladb", "SKILL.md").startswith("---\nname: ladb")
    assert read_bundled_skill_file(
        "godot-csharp-project-standards", "SKILL.md"
    ).startswith("---\nname: godot-csharp-project-standards")


@pytest.mark.parametrize(
    ("skill_name", "file_path", "error"),
    [
        ("../ladb", "SKILL.md", ValueError),
        ("ladb", "../SKILL.md", ValueError),
        ("ladb", "/SKILL.md", ValueError),
        ("ladb", r"agents\openai.yaml", ValueError),
        ("ladb", "missing.md", FileNotFoundError),
        ("missing", "SKILL.md", FileNotFoundError),
    ],
)
def test_bundled_skill_reads_reject_unsafe_or_missing_paths(
    skill_name, file_path, error
):
    with pytest.raises(error):
        read_bundled_skill_file(skill_name, file_path)


def test_packaged_skills_match_repository_mirrors():
    project_root = Path(__file__).resolve().parents[1]
    package_root = project_root / "src" / "ladb" / "bundled_skills"

    for skill in list_bundled_skills():
        for relative in skill["files"]:
            repository_file = project_root / "skills" / skill["name"] / relative
            packaged_file = package_root / skill["name"] / relative
            assert repository_file.read_bytes() == packaged_file.read_bytes()
