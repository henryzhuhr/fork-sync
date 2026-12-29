import json
import os
import subprocess
import sys
from urllib.parse import quote

OWNER = "henryzhuhr"
token = os.environ.pop("SYNC_TOKEN", "")
write = bool(token) and os.getenv("DRY_RUN") != "true"


def public(repo):
    return repo.get("visibility") == "public" and repo.get("private") is False


def api(path, *args, token=None):
    env = os.environ.copy()
    if token:
        env["GH_TOKEN"] = token
    result = subprocess.run(["gh", "api", path, *args], env=env,
                            capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError((result.stderr.strip() or "API 请求失败").splitlines()[0][:180])
    return json.loads(result.stdout) if result.stdout.strip() else None


def check_actions(path):
    endpoint = f"{path}/actions/permissions"
    try:
        enabled = api(endpoint, token=token)["enabled"]
        if enabled is True and write:
            api(endpoint, "-X", "PUT", "-F", "enabled=false", token=token)
            enabled = api(endpoint, token=token)["enabled"]
        if enabled is False:
            return None
        if enabled is True and not write:
            return "只读", "正式运行时需先关闭 Actions"
        return "跳过", "未确认 Actions 已关闭"
    except (RuntimeError, KeyError, ValueError, TypeError, OSError) as error:
        return "跳过", f"无法确认 Actions 已关闭，请检查管理权限和网络：{error}"


def sync(repo):
    name = repo["name"]
    path = f"repos/{OWNER}/{name}"
    if name.lower() in excluded or repo["archived"] or repo["disabled"]:
        return "跳过", "已排除、归档或停用"
    info = api(path)
    parent = info.get("parent")
    if not (public(info) and info.get("fork") and parent and public(parent)
            and info["owner"]["login"] == OWNER):
        return "跳过", "未确认公开 Fork、公开上游或所有者"
    branch = info["default_branch"]
    upstream = parent["full_name"]
    target = api(f"repos/{upstream}/commits/{quote(parent['default_branch'], safe='')}")["sha"]
    ref = "heads/" + quote(branch, safe="/")
    base = api(f"{path}/git/ref/{ref}")["object"]["sha"]
    if base == target:
        return check_actions(path) or ("一致", target[:8])
    try:
        diff = api(f"{path}/compare/{base}...{target}?per_page=1")
    except RuntimeError as error:
        if "No common ancestor" in str(error):
            return "跳过", "没有共同祖先"
        raise
    if diff["behind_by"]:
        return "跳过", f"独有 {diff['behind_by']}，落后 {diff['ahead_by']}"
    if diff["status"] != "ahead" or diff["merge_base_commit"]["sha"] != base:
        return "跳过", "无法确认可快进"
    blocked = check_actions(path)
    if blocked:
        return blocked
    if not write:
        return "可同步", str(diff["ahead_by"])
    result = api(f"{path}/git/refs/{ref}", "-X", "PATCH", "-f", f"sha={target}",
                 "-F", "force=false", token=token)
    if result["object"]["sha"] != target:
        raise RuntimeError("更新结果不匹配")
    return "已同步", f"{base[:8]} → {target[:8]}"


with open("exclude.txt", encoding="utf-8") as exclusions:
    excluded = {s.strip().lower() for s in exclusions if s.strip() and not s.startswith("#")}
pages = api(f"users/{OWNER}/repos?type=owner&per_page=100", "--paginate", "--slurp")
rows = ["## " + ("快进同步" if write else "只读检查"), "", "| Fork | 状态 | 详情 |", "|---|---|---|"]
failed = 0
for repo in [r for page in pages for r in page if r["fork"] and public(r)]:
    try:
        status, detail = sync(repo)
    except (RuntimeError, KeyError, ValueError, IndexError, TypeError, OSError) as error:
        status, detail = "失败", str(error)
        failed += 1
    row = f"| {repo['name']} | {status} | {detail} |"
    print(row, flush=True)
    rows.append(row)
with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as report:
    print(*rows, sep="\n", file=report)
if failed:
    sys.exit("[错误] 部分仓库检查或同步失败，请查看报告并核对授权和分支保护设置。")
