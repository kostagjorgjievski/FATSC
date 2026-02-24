#!/usr/bin/env python3
"""
Apply Ralph Wiggum Loop quality system to an existing project.

Usage:
    python3 apply_ralph_loop.py /path/to/project
"""

import argparse
import shutil
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent  # Go up from scripts/ to skill root


def apply_to_project(project_path: Path) -> None:
    """Apply Ralph Wiggum Loop boilerplate to a project."""
    
    if not project_path.exists():
        raise FileNotFoundError(f"Project not found: {project_path}")
    
    # Create docs/ directory if needed
    docs_dir = project_path / "docs"
    docs_dir.mkdir(exist_ok=True)
    
    # Copy AGENTS.md template
    agents_src = SKILL_DIR / "assets" / "AGENTS.md.template"
    agents_dst = project_path / "AGENTS.md"
    
    if agents_dst.exists():
        # Append to existing AGENTS.md
        existing = agents_dst.read_text()
        if "Ralph Wiggum Loop" not in existing:
            print(f"Appending Ralph Loop section to {agents_dst}")
            with open(agents_dst, "a") as f:
                f.write("\n\n---\n\n")
                f.write(agents_src.read_text())
        else:
            print(f"Ralph Loop already in {agents_dst}, skipping")
    else:
        print(f"Creating {agents_dst}")
        shutil.copy(agents_src, agents_dst)
    
    # Copy REVIEWERS.md
    reviewers_src = SKILL_DIR / "references" / "reviewers.md"
    reviewers_dst = docs_dir / "REVIEWERS.md"
    
    if reviewers_dst.exists():
        print(f"{reviewers_dst} already exists, skipping")
    else:
        print(f"Creating {reviewers_dst}")
        shutil.copy(reviewers_src, reviewers_dst)
    
    print(f"\n✅ Ralph Wiggum Loop applied to {project_path}")
    print("\nNext steps:")
    print("1. Review AGENTS.md and customize for your project")
    print("2. Add project-specific linting and test requirements")
    print("3. Update docs/REVIEWERS.md with domain-specific checks")
    print("4. Ensure CI runs linters and tests on every PR")


def main() -> None:
    parser = argparse.ArgumentParser(description="Apply Ralph Wiggum Loop to a project")
    parser.add_argument("project_path", type=Path, help="Path to project directory")
    args = parser.parse_args()
    
    apply_to_project(args.project_path)


if __name__ == "__main__":
    main()
