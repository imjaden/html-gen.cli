"""demos/slimdown 冻结守卫（SCRIPT-MINER-CL407 转交）：改副本必须同时升 .upstream.json 指纹。"""
import hashlib, json, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "demos" / "slimdown"
FROZEN = ("index.html", "exercises.html", "archive.html")
UPSTREAM_POINTER = DEMO / ".upstream.json"     # {"repo": "script-miner/projects/slimdown", "sha256": {...}}


def test_冻结指纹与产物一致():
    record = json.loads(UPSTREAM_POINTER.read_text(encoding="utf-8"))
    actual = {n: hashlib.sha256((DEMO / n).read_bytes()).hexdigest() for n in FROZEN}
    diff = {n: (record["sha256"].get(n, "")[:8], actual[n][:8]) for n in FROZEN
            if record["sha256"].get(n) != actual[n]}
    assert not diff, (
        "demos/slimdown 是冻结副本，真源在 script-miner/projects/slimdown。\n"
        "若这次改造型是**有意**的，请同批更新 demos/slimdown/.upstream.json 的 sha256；"
        f"不一致文件（记录 vs 现状）：{diff}"
    )


def test_最近一笔提交说明指向真源():
    msg = subprocess.run(["git", "log", "-1", "--format=%B", "--", "demos/slimdown"],
                         cwd=ROOT, capture_output=True, text=True).stdout
    assert ("SCRIPT-MINER-CL" in msg) or ("allow-frozen" in msg) or (not msg.strip()), (
        "冻结目录最近一笔提交需在说明里指向真源（写 SCRIPT-MINER-CL<号>）或标 allow-frozen"
    )
