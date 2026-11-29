"""一鍵更新：Gemini 蒐集 → 模型重算 → Claude 查證與觀點 → 模型重算 → 打包網站。
執行：python -I pipeline/run_pipeline.py            （完整流程）
      python -I pipeline/run_pipeline.py --offline  （不呼叫 AI，只重算模型與打包）
排程：Windows 工作排程器每天 07:00 執行完整流程即可（見 README）。
"""
import subprocess, sys, pathlib, os
os.environ.setdefault("PYTHONIOENCODING", "utf-8")
for s in (sys.stdout, sys.stderr):
    try: s.reconfigure(encoding="utf-8")
    except Exception: pass

ROOT = pathlib.Path(__file__).resolve().parent.parent
env_file = ROOT / ".env"
if env_file.exists():
    for line in env_file.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            if v.strip(): os.environ.setdefault(k.strip(), v.strip())

def run(script):
    print(f"\n> {script}")
    subprocess.run([sys.executable, "-I", str(ROOT / script)], check=True, cwd=ROOT)

offline = "--offline" in sys.argv
if not offline:
    run("pipeline/gemini_collect.py")
run("scripts/model.py")
if not offline:
    run("pipeline/claude_review.py")
    run("scripts/model.py")  # 併入新民調後再算一次
run("scripts/build.py")
print("\nOK 更新完成，開啟 site/index.html 檢視")
