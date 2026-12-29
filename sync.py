import json
import os
import subprocess
import sys
from urllib.parse import quote

OWNER = "henryzhuhr"
token = os.environ.pop("SYNC_TOKEN", "")
write = bool(token) and os.getenv("DRY_RUN") != "true"


def api(path, *args, update=False):
    env = os.environ.copy()
    if update:
        env["GH_TOKEN"] = token
    result = subprocess.run(["gh", "api", path, *args], env=env,
                            capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr.splitlines()[0][:180] or "API 请求失败")
    return json.loads(result.stdout)


def sync(repo):
    name = repo["name"]
    path = f"repos/{OWNER}/{name}"
    if name.lower() in excluded or repo["archived"] or repo["disabled"]:
        return "跳过", "已排除、归档或停用"
    info = api(path)
    parent = info.get("parent")
    if not parent or info["owner"]["login"] != OWNER:
        return "跳过", "未确认上游或所有者"
    branch = info["default_branch"]
    upstream = parent["full_name"]
    target = api(f"repos/{upstream}/commits/{quote(parent['default_branch'], safe='')}")["sha"]
    ref = "heads/" + quote(branch, safe="/")
    base = api(f"{path}/git/ref/{ref}")["object"]["sha"]
    if base == target:
        return "一致", target[:8]
    diff = api(f"{path}/compare/{base}...{target}?per_page=1")
    if diff["behind_by"]:
        return "跳过", f"独有 {diff['behind_by']}，落后 {diff['ahead_by']}"
    if diff["status"] != "ahead" or diff["merge_base_commit"]["sha"] != base:
        return "跳过", "无法确认可快进"
    if not write:
        return "可同步", str(diff["ahead_by"])
    result = api(f"{path}/git/refs/{ref}", "-X", "PATCH", "-f", f"sha={target}",
                 "-F", "force=false", update=True)
    if result["object"]["sha"] != target:
        raise RuntimeError("更新结果不匹配")
    return "已同步", f"{base[:8]} → {target[:8]}"


excluded = {s.strip().lower() for s in open("exclude.txt") if s.strip() and not s.startswith("#")}
pages = api(f"users/{OWNER}/repos?type=owner&per_page=100", "--paginate", "--slurp")
rows = ["## " + ("快进同步" if write else "只读检查"), "", "| Fork | 状态 | 详情 |", "|---|---|---|"]
failed = 0
for repo in [r for page in pages for r in page if r["fork"]]:
    try:
        status, detail = sync(repo)
    except (RuntimeError, KeyError, ValueError, IndexError) as error:
        status, detail = "失败", str(error)
        failed += 1
    row = f"| {repo['name']} | {status} | {detail} |"
    print(row, flush=True)
    rows.append(row)
with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as report:
    print(*rows, sep="\n", file=report)
if failed:
    sys.exit("[错误] 部分仓库检查或同步失败，请查看报告并核对授权和分支保护设置。")
