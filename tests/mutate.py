"""Breaks the code on purpose, one small change at a time, and counts how many breaks the tests notice.
    python3 tests/mutate.py [breaks per file]      (needs Python 3.9+; takes several minutes)
Display-only functions are left out. Some misses are harmless: < and <= can be the same thing in practice."""
import ast, concurrent.futures as cf, copy, glob, os, random, shutil, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = {"main", "report", "describe", "chart", "trade_line", "plain", "cmd_log", "cmd_show", "fetch", "yahoo", "run", "nse_file", "_open", "crore", "calendar_note", "cmd_backtest", "cmd_weights", "cmd_watch", "cmd_watchlist"}
FILES = ["nse-risk/check.py", "nse-broker/ticket.py", "nse-budget/size.py", "nse-timemachine/timemachine.py", "nse-exit/exit.py", "nse-entry/entry.py", "nse-scanner/nse.py",
         "nse-events/events.py", "nse-diary/diary.py", "nse-portfolio/portfolio.py", "nse-lab/lab.py"]
CMP = {ast.Lt: ast.GtE, ast.LtE: ast.Gt, ast.Gt: ast.LtE, ast.GtE: ast.Lt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq}
EDGE = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt}
BIN = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Div, ast.Div: ast.Mult}
def text(n): return isinstance(n, ast.Constant) and isinstance(n.value, str) or isinstance(n, (ast.JoinedStr, ast.List)) or isinstance(n, ast.BinOp) and (text(n.left) or text(n.right))
def sites(tree):
    out = []
    def walk(n):
        if isinstance(n, ast.FunctionDef) and n.name in SKIP: return
        if isinstance(n, ast.Compare) and type(n.ops[0]) in CMP: out.append((n, "flip")); out.extend([(n, "edge")] if type(n.ops[0]) in EDGE else [])
        if isinstance(n, ast.BinOp) and type(n.op) in BIN and not text(n.left) and not text(n.right): out.append((n, "math"))
        if isinstance(n, ast.BoolOp): out.append((n, "bool"))
        for c in ast.iter_child_nodes(n): walk(c)
    walk(tree); return out
def one(job):
    f, i = job; src = open(os.path.join(ROOT, "skills", f)).read(); tree = ast.parse(src); n, how = sites(tree)[i]; line = src.splitlines()[n.lineno - 1].strip()[:110]
    if how in ("flip", "edge"): n.ops[0] = (CMP if how == "flip" else EDGE)[type(n.ops[0])]()
    elif how == "math": n.op = BIN[type(n.op)]()
    else: n.op = ast.Or() if isinstance(n.op, ast.And) else ast.And()
    with tempfile.TemporaryDirectory() as t:
        w = os.path.join(t, "r"); shutil.copytree(ROOT, w, ignore=shutil.ignore_patterns(".git", "__pycache__")); code = ast.unparse(tree)
        for p in (glob.glob(w + "/skills/*/nse.py") if f.endswith("nse.py") else [os.path.join(w, "skills", f)]): open(p, "w").write(code)
        try: rc = subprocess.run([sys.executable, "-m", "unittest", "discover", "-f", "-s", "tests"], cwd=w, capture_output=True, timeout=90).returncode
        except subprocess.TimeoutExpired: rc = 1
    return f, how, line, rc != 0
if __name__ == "__main__":
    if subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=ROOT, capture_output=True).returncode:
        sys.exit("The tests fail before anything is broken, so the count would mean nothing. Fix them first.")
    per, jobs = int(sys.argv[1]) if len(sys.argv) > 1 else 25, []
    for f in FILES:
        n = len(sites(ast.parse(open(os.path.join(ROOT, "skills", f)).read()))); jobs += [(f, i) for i in random.Random(3).sample(range(n), min(per, n))]
    with cf.ThreadPoolExecutor(os.cpu_count() or 2) as ex: res = list(ex.map(one, jobs))
    for f in FILES: r = [x for x in res if x[0] == f]; print("%-34s caught %d of %d" % (f, sum(x[3] for x in r), len(r)))
    for k in ("flip", "math", "bool", "edge"): r = [x for x in res if x[1] == k]; print("  %-5s %d of %d" % (k, sum(x[3] for x in r), len(r)))
    print("TOTAL %d of %d" % (sum(x[3] for x in res), len(res))); [print("  missed", *x[:3]) for x in res if not x[3]]
