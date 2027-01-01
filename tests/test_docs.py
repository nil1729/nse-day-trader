"""The guides must match the tools: every quoted line, every command and option, every link and picture."""
import functools, glob, os, re, struct, subprocess, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "docs"))
import demo  # noqa: E402
GUIDES = sorted(glob.glob(os.path.join(ROOT, "docs", "skills", "*.md")))
PAGES = GUIDES + [os.path.join(ROOT, "docs", n + ".md") for n in ("install", "rules", "how-it-works", "development")] + [os.path.join(ROOT, "AGENTS.md")] + [os.path.join(ROOT, "docs", "README.md"), os.path.join(ROOT, "README.md")]
SKILLS = sorted(os.path.basename(p) for p in glob.glob(os.path.join(ROOT, "skills", "nse-*")))


def read(p):
    with open(p, encoding="utf-8") as fh: return fh.read()
def blocks(text, kind): return re.findall(r"```%s\n(.*?)```" % kind, text, re.S)
def anchor(h): return re.sub(r"[^\w\- ]", "", h.strip().lower()).replace(" ", "-")
@functools.lru_cache(None)
def helps(script, sub):
    p = subprocess.run([sys.executable, os.path.join(ROOT, script)] + ([sub] if sub else []) + ["-h"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return p.returncode, p.stdout.decode("utf-8", "replace")


class Guides(unittest.TestCase):
    def test_every_skill_has_a_guide_with_all_its_parts(self):
        self.assertEqual([os.path.basename(p)[:-3] for p in GUIDES], SKILLS)
        for p in GUIDES:
            t, name = read(p), os.path.basename(p)[:-3]
            for h in ("What it is", "When to use it", "How to use it", "How to read the answer", "How it helps", "Good to know"): self.assertIn("\n## %s\n" % h, t, name)
            self.assertRegex(t, r"!\[[^\]]{40,}\]\(\.\./img/%s\.gif\)" % name)                     # the picture is described in words too

    def test_both_readmes_lead_to_every_guide_and_the_main_one_shows_every_gif(self):
        for s in SKILLS:
            self.assertIn("(skills/%s.md)" % s, read(PAGES[-2])); self.assertIn("(docs/skills/%s.md)" % s, read(PAGES[-1]))
            self.assertIn("(docs/img/%s.gif)" % s, read(PAGES[-1]))

    def test_the_disclaimer_is_everywhere(self):
        top = read(PAGES[-1]).split("\n## ")[0]
        for t in [top, read(PAGES[-2])] + [read(p) for p in GUIDES] + [read(os.path.join(ROOT, ".claude-plugin", f + ".json")) for f in ("plugin", "marketplace")]:
            t = " ".join(t.replace(">", " ").split()).lower(); self.assertIn("for learning and research only", t); self.assertIn("invest at your own risk", t)

    def test_skills_follow_the_open_standard(self):
        """Any app must be able to use them: only standard header fields, and no path that one app alone fills in."""
        agents = read(os.path.join(ROOT, "AGENTS.md"))
        for s in SKILLS:
            t = read(os.path.join(ROOT, "skills", s, "SKILL.md")); head = t.split("---")[1]
            self.assertLessEqual(set(re.findall(r"^([a-z-]+):", head, re.M)), {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}, s)
            self.assertNotIn("CLAUDE_", t, s); self.assertIn("`SKILL_DIR` is the folder that holds this file", t, s); self.assertIn("`%s`" % s, agents)
            for name in re.findall(r"SKILL_DIR/([\w.]+)", t): self.assertTrue(os.path.exists(os.path.join(ROOT, "skills", s, name)), (s, name))

    def test_links_and_headings_exist(self):
        for p in PAGES:
            for link in re.findall(r"\]\(([^)\s]+)\)", re.sub(r"```.*?```", "", read(p), flags=re.S)):
                if re.match(r"[a-z]+:", link): continue
                path, _, part = link.partition("#")
                to = os.path.normpath(os.path.join(os.path.dirname(p), path)) if path else p
                self.assertTrue(os.path.exists(to), "%s -> %s" % (p, link))
                if part: self.assertIn(part, [anchor(h) for h in re.findall(r"^#+ (.+)$", read(to), re.M)], "%s -> %s" % (p, link))

    def test_gifs_move_and_stay_small(self):
        for s in SKILLS + ["flow"]:
            with open(os.path.join(ROOT, "docs", "img", s + ".gif"), "rb") as fh: b = fh.read()
            self.assertEqual((b[:6], struct.unpack("<HH", b[6:10])), (b"GIF89a", (960, 600)), s); self.assertIn(b"NETSCAPE2.0", b); self.assertLess(len(b), 600000, s)

    def test_icon_is_what_the_plugin_directory_accepts(self):
        with open(os.path.join(ROOT, ".claude-plugin", "icon.png"), "rb") as fh: b = fh.read()
        w, h = struct.unpack(">II", b[16:24]); self.assertEqual((b[:8], w), (b"\x89PNG\r\n\x1a\n", h)); self.assertTrue(512 <= w <= 2048 and len(b) < 2000000)

    def test_quoted_output_is_what_the_tools_print(self):
        real = "\n".join(" ".join(x.split()) for _, text in demo.collect().values() for x in text.split("\n"))      # guides wrap long lines
        for p in GUIDES:
            quoted = [x for b in blocks(read(p), "text") for x in b.split("\n") if x.strip()]
            self.assertTrue(quoted, p)
            for x in quoted: self.assertIn(" ".join(x.split()), real, "%s quotes a line no tool prints" % p)

    def test_commands_and_options_exist(self):
        n = 0
        for p in PAGES:
            for line in "".join(blocks(read(p), "bash")).replace("\\\n", " ").split("\n"):
                m = re.match(r"python3 (skills/\S+\.py)\s*(.*)", line.split("  #")[0].strip())
                if not m: continue
                rest = re.sub(r'"[^"]*"', "x", m.group(2)); sub = re.match(r"[a-z][a-z-]*", rest)
                code, text = helps(m.group(1), sub.group(0) if sub else ""); n += 1
                self.assertEqual(code, 0, line)
                for opt in re.findall(r"(?<!\S)--[a-z][a-z-]*", rest): self.assertRegex(text, re.escape(opt) + r"(?![a-z-])", line)
        self.assertGreater(n, 45)


if __name__ == "__main__":
    unittest.main()
