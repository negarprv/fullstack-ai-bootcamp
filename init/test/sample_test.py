import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from instructions import instruction_files  # noqa: E402
from permissions import check_request, decide  # noqa: E402
from skills import check_skill, find_skills, read_frontmatter  # noqa: E402

WORKSPACE = ROOT / "workspace"
RULES = json.loads((WORKSPACE / "permissions.json").read_text(encoding="utf-8"))["permissions"]


class SampleTests(unittest.TestCase):
    def test_step1_read_frontmatter_of_apk_size_skill(self):
        meta = read_frontmatter((WORKSPACE / ".agents/skills/apk-size/SKILL.md").read_text(encoding="utf-8"))
        self.assertEqual(meta["name"], "apk-size")
        self.assertEqual(meta["metadata"], {"owner": "android-team", "version": "2.1"})

    def test_step2_check_skill_finds_name_mismatch(self):
        skills = WORKSPACE / ".agents/skills"
        self.assertEqual(check_skill(skills / "apk-size"), [])
        self.assertEqual(check_skill(skills / "release_notes"), ["name-mismatch"])

    def test_step3_find_skills_in_sample_workspace(self):
        found = find_skills(WORKSPACE)
        self.assertEqual(list(found), ["apk-size", "code-review"])
        self.assertEqual(Path(found["apk-size"].folder).resolve(), (WORKSPACE / ".agents/skills/apk-size").resolve())

    def test_step4_instruction_files_for_web_page(self):
        self.assertEqual(instruction_files(WORKSPACE, "apps/web/app/apps/[id]/page.tsx"),
                         ["AGENTS.md", "apps/web/AGENTS.md"])

    def test_step5_decide_denies_env_and_allows_git_status(self):
        self.assertEqual(decide(RULES, "read", "services/payment/.env"), "deny")
        self.assertEqual(decide(RULES, "shell", "git status"), "allow")

    def test_step6_check_request_denies_chained_push(self):
        request = {"action": "shell", "resources": ["npm test && git push origin main"]}
        self.assertEqual(check_request(RULES, request), "deny")


if __name__ == "__main__":
    unittest.main()
