"""Build one portable Codex archive using only the Python standard library."""

from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
SKILLS = {
    "board-game-insert-designer": ("brief.md", "insert-profile.md"),
    "insert-research": ("components.csv", "measurements.csv", "placements.csv"),
    "insert-layout": ("instances.csv", "options.csv"),
    "insert-module-design": (),
    "insert-engineering": ("fit.csv",),
}


def entries():
    """Include only the distributed templates and toolkit sources."""
    for skill, assets in SKILLS.items():
        base = ROOT / "skills" / skill
        spec = (base / "SKILL.md").read_text(encoding="utf8")
        ui = (base / "agents/openai.yaml").read_text(encoding="utf8")
        if f"name: {skill}\n" not in spec or "$" + skill not in ui:
            raise ValueError(f"Incorrect metadata for {skill}")
        files = ["SKILL.md", "agents/openai.yaml", *("assets/" + a for a in assets)]
        for link in re.findall(r"\]\(([^)]+)\)", spec):
            if link not in files:
                raise ValueError(f"Missing package resource in {skill}: {link}")
        for name in files:
            yield base / name, f"{skill}/{name}"

    kit = ROOT / "toolkit"
    files = [kit / "README.md", kit / "pyproject.toml"]
    files.extend(kit / "examples" / p for p in ("small_box.py", "components.csv", "placements.csv"))
    files.extend(sorted((kit / "tests").glob("test_*.py")))
    files.extend(p for p in sorted((kit / "insertkit").iterdir())
                 if p.suffix in {".py", ".js", ".html"} and not p.name.startswith("."))
    for path in files:
        yield path, "insert-engineering/scripts/toolkit/" + path.relative_to(kit).as_posix()


def build(destination):
    """Use normalized text, stable paths and fixed timestamps for portable builds."""
    destination = Path(destination)
    members = {}
    for path, name in entries():
        if name in members or not path.resolve().is_relative_to(ROOT):
            raise ValueError(f"Unexpected source path: {path}")
        members[name] = path.read_text(encoding="utf8").encode("utf8")
    with ZipFile(destination, "w") as archive:
        for name, content in members.items():
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, content, compress_type=ZIP_DEFLATED, compresslevel=7)
    with ZipFile(destination) as archive:
        if archive.testzip() or set(archive.namelist()) != members.keys():
            raise ValueError("Invalid archive")
        for name, content in members.items():
            if archive.read(name) != content:
                raise ValueError(f"Content mismatch: {name}")
    print(f"Verified {len(members)} files for {len(SKILLS)} skills in {destination}.")


if __name__ == "__main__":
    build(ROOT / "insert-skills.zip")
