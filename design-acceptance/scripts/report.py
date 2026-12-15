"""Render reports, archive review updates, and query acceptance history."""

import argparse
import base64
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
from html import escape
import json
from pathlib import Path
from string import Template
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit

ASSETS = Path(__file__).resolve().parent.parent / "assets"
STATUSES = {"open": "未修复", "pending": "待修复", "fixed": "已修复"}
OUTCOMES = {**STATUSES, "accepted": "通过（接受差异）"}
MIME = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
        ".webp": "image/webp", ".svg": "image/svg+xml"}
REVIEW_FIELDS = {
    "detailed": {
        "layout": "布局与尺寸",
        "typography": "字体与排版",
        "appearance": "颜色与样式",
        "content": "内容与组件",
        "interaction": "操作与状态",
    },
    "quick": {"overview": "简验记录"},
}


def load(path):
    audit = json.loads(path.read_text(encoding="utf-8"))
    seen = set()
    for issue in audit["issues"]:
        number = issue["id"]
        if type(number) is not int or number <= 0 or number in seen:
            raise ValueError(f"{path}: 有效的问题编号须为唯一正整数")
        if issue["status"] == "queued":
            issue["status"] = "pending"
        if issue["status"] not in STATUSES:
            raise ValueError(f"{path}: 问题 {number} 的状态无效")
        seen.add(number)
    if "acceptance" in audit:
        acceptance = audit["acceptance"]
        ids = acceptance.get("issue_ids") if isinstance(acceptance, dict) else None
        if not isinstance(ids, list) or any(type(number) is not int or number not in seen for number in ids):
            raise ValueError(f"{path}: 验收结论须使用本报告中的问题编号")
        date = acceptance.get("date")
        if not isinstance(date, str):
            raise ValueError(f"{path}: 验收结论须填写日期")
        datetime.strptime(date, "%Y-%m-%d")
    return audit


def active_issues(audit):
    return [issue for issue in audit["issues"] if not issue.get("deleted", False)]


def issue_outcome(issue, accepted):
    return "accepted" if issue["id"] in accepted else issue["status"]


def revision(audit):
    data = json.dumps(audit, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return sha256(data).hexdigest()


def write_atomic(path, content):
    temp = NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False)
    temporary_path = Path(temp.name)
    try:
        with temp:
            temp.write(content)
        temporary_path.replace(path)
    finally:
        temporary_path.unlink(missing_ok=True)


def embed(path):
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{MIME[path.suffix.lower()]};base64,{data}"


def source_panel(path, source, issues, side, label, accepted):
    url = source.get("url", "")
    link = (f'<a href="{escape(url)}" target="_blank" rel="noopener noreferrer">打开来源</a>'
            if urlsplit(url).scheme in {"http", "https"} else "")
    pins = []
    for issue in issues:
        point = issue.get("marks", {}).get(side)
        if point is None:
            continue
        if len(point) != 2 or any(type(n) not in (int, float) or not 0 <= n <= 100 for n in point):
            raise ValueError(f"问题 {issue['id']} 的标注坐标须为 0–100 的百分比")
        number = issue["id"]
        x, y = point
        visibility = " hidden" if issue.get("deleted") else ""
        pins.append(f'<a class="pin" data-status="{issue_outcome(issue, accepted)}" href="#issue-{number}" style="left:{x}%;top:{y}%"{visibility} '
                    f'aria-label="{label}中的问题 {number}" aria-describedby="issue-{number}-description">{number:02d}</a>')
    image = embed(path.parent / source["image"])
    media = f'<div class="evidence"><img src="{image}" alt="{label}截图">{"".join(pins)}</div>'
    return f'<section class="panel"><h2>{label}{link}</h2><div class="canvas">{media}</div></section>'


def issue_row(issue, chevron, remove, comparison_label, accepted):
    number, status = issue["id"], issue["status"]
    outcome = issue_outcome(issue, accepted)
    approved = outcome == "accepted"
    location = " · ".join(filter(None, (comparison_label, issue["location"])))
    deleted = "true" if issue.get("deleted") else "false"
    visibility = " hidden" if issue.get("deleted") else ""
    readings = "".join(
        f'<p class="values">复验 {escape(entry["date"])} · {escape(entry["actual"])} · {escape(entry["note"])}</p>'
        for entry in issue.get("rechecks", [])
    )
    options = "".join(
        f'<button type="button" data-status="{value}" aria-pressed="{str(value == status).lower()}">{label}</button>'
        for value, label in STATUSES.items()
    )
    control_visibility = " hidden" if approved else ""
    label = '<span class="accepted-status">通过</span>' if approved else ""
    return f'''<li class="issue" id="issue-{number}" data-original-status="{status}" data-original-deleted="{deleted}" data-status="{status}" data-outcome="{outcome}" tabindex="-1"{visibility}>
      <a class="number" href="#issue-{number}" aria-label="问题 {number}">{number:02d}</a>
      <div class="location"><strong>{escape(location)}</strong><span class="category">{escape(issue["category"])}</span></div>
      <div class="detail"><p id="issue-{number}-description">{escape(issue["description"])}</p>
      <p class="values">设计稿 {escape(issue["expected"])}　·　前端 {escape(issue["actual"])}</p>
      <p><strong>修改建议</strong> {escape(issue["advice"])}</p>{readings}</div>
      <div class="issue-actions">
      {label}
      <details class="status-control" name="issue-status"{control_visibility}>
      <summary aria-label="问题 {number} 的修复状态" aria-describedby="status-label-{number}">
        <span class="status-label" id="status-label-{number}">{STATUSES[status]}</span>
        <img src="{chevron}" alt="" width="24" height="24">
      </summary>
      <div class="status-menu">{options}</div>
      </details>
      <button type="button" class="delete-issue" aria-label="删除问题 {number}" title="删除问题">
      <img src="{remove}" alt="" width="32" height="32"></button>
      </div></li>'''


def validate_scope(audit):
    placeholders = {"", "-", "未知", "待定", "未提供", "待确认", "不详", "tbd", "unknown", "n/a"}
    missing = []
    for key, label in (("requirement", "需求名"), ("version", "版本号")):
        value = audit.get(key)
        if not isinstance(value, str) or value.strip().casefold() in placeholders:
            missing.append(label)
    if missing:
        raise ValueError("开始验收前请向用户确认：" + "、".join(missing))
    unmatched = audit.get("unmatched", [])
    if not isinstance(unmatched, list) or any(not isinstance(item, str) or not item.strip() for item in unmatched):
        raise ValueError("未配对清单须逐项说明缺失的证据")
    if unmatched and audit.get("partial_approved") is not True:
        raise ValueError("以下画面未配对："
                         + "；".join(unmatched) + "。请先确认是否只验收已配对的部分。")
    return unmatched


def paired_screens(path, audit):
    comparisons = audit.get("comparisons")
    if comparisons is None and audit.get("sources"):
        comparisons = [{"id": "page", "label": audit["title"], "sources": audit["sources"]}]
    if not isinstance(comparisons, list) or not comparisons:
        raise ValueError("没有已配对的画面，请补充可对应的设计稿与前端截图")
    paired = {}
    for group in comparisons:
        if not isinstance(group, dict):
            raise ValueError("每个对照组须注明页面状态及两侧截图")
        group_id, label = group.get("id"), group.get("label")
        if not isinstance(group_id, str) or not group_id.strip() or group_id in paired:
            raise ValueError("对照组须有唯一的非空编号")
        if not isinstance(label, str) or not label.strip():
            raise ValueError(f"对照组 {group_id} 须填写页面状态名称")
        for side, side_label in (("design", "设计稿"), ("frontend", "前端")):
            source = (group.get("sources") or {}).get(side) or {}
            image = source.get("image")
            if not isinstance(image, str) or not image.strip():
                raise ValueError(f"「{label}」缺少{side_label}截图，请补图或确认部分验收范围")
            screenshot = Path(image)
            if screenshot.name != image or screenshot.suffix.lower() not in MIME.keys() - {".svg"}:
                raise ValueError(f"「{label}」的{side_label}截图须是验收目录内的 PNG、JPEG 或 WebP")
            if not (path.parent / screenshot).is_file():
                raise ValueError(f"「{label}」缺少{side_label}截图文件，请补图或确认部分验收范围")
        paired[group_id] = group
    return paired


def validate_review(audit, paired, required):
    if not required and "review" not in audit:
        return

    review = audit.get("review")
    if not isinstance(review, dict):
        raise ValueError("请为本轮验收填写 review 和逐组检查记录")
    depth = review.get("depth")
    if not isinstance(depth, str) or depth not in REVIEW_FIELDS:
        raise ValueError("review.depth 须填写 detailed 或 quick")
    checks = review.get("checks")
    if not isinstance(checks, dict):
        raise ValueError("review.checks 须按对照组编号填写")
    if checks.keys() - paired.keys():
        raise ValueError("检查记录包含本报告中不存在的对照组")

    incomplete = []
    for group_id, group in paired.items():
        notes = checks.get(group_id)
        if not isinstance(notes, dict):
            incomplete.append(f"「{group['label']}」缺少检查记录")
            continue

        missing = []
        for field, label in REVIEW_FIELDS[depth].items():
            note = notes.get(field)
            if not isinstance(note, str) or not note.strip():
                missing.append(label)
        if missing:
            incomplete.append(f"「{group['label']}」缺少 {'、'.join(missing)}")

    if incomplete:
        raise ValueError("请完成本轮所有对照组的检查记录。" + "；".join(incomplete))


def render_html(path, audit, require_review=False):
    unmatched = validate_scope(audit)
    paired = paired_screens(path, audit)
    validate_review(audit, paired, require_review)
    issues = audit["issues"]
    acceptance = audit.get("acceptance")
    accepted = set(acceptance["issue_ids"]) if acceptance else set()
    issue_groups = {}
    for issue in issues:
        group_id = issue.get("comparison")
        if group_id is None and len(paired) == 1:
            group_id = next(iter(paired))
        if group_id not in paired:
            raise ValueError(f"问题 {issue['id']} 须对应本轮已配对的一个画面")
        issue_groups[issue["id"]] = group_id

    comparisons = []
    for group_id, group in paired.items():
        group_issues = [issue for issue in issues if issue_groups[issue["id"]] == group_id]
        panels = "".join(source_panel(path, group["sources"][side], group_issues, side, label, accepted)
                         for side, label in (("design", "原版设计稿"), ("frontend", "前端还原页面")))
        heading = ""
        if len(paired) > 1 or group["label"] != audit["title"]:
            heading = f'<h2 class="comparison-title">{escape(group["label"])}</h2>'
        comparisons.append(f'<section class="comparison-group">{heading}<div class="comparison">{panels}</div></section>')

    coverage = ""
    if unmatched:
        items = "".join(f"<li>{escape(item)}</li>" for item in unmatched)
        coverage = f'<section class="coverage"><h2>本轮未覆盖</h2><ul>{items}</ul></section>'
    active = active_issues(audit)
    count = Counter(issue_outcome(issue, accepted) for issue in active)
    decision = accepted_summary = ""
    if acceptance:
        hidden = " hidden" if count["open"] or count["pending"] else ""
        decision = f'<p class="decision"{hidden}><strong>本轮通过</strong> · {escape(acceptance["date"])}</p>'
        accepted_summary = f'<span>已接受差异 <b data-count="accepted">{count["accepted"]}</b> 条</span>'
    chevron = embed(ASSETS / "chevron.svg")
    remove = embed(ASSETS / "remove.svg")
    template = Template((ASSETS / "report.html").read_text(encoding="utf-8"))
    return template.substitute(
        **{key: escape(audit[key]) for key in ("title", "date", "scope", "note", "requirement", "version")},
        brand=embed(ASSETS / "brand.svg"), comparisons="".join(comparisons), coverage=coverage,
        decision=decision, accepted_summary=accepted_summary,
        issues="".join(issue_row(issue, chevron, remove,
                                 paired[issue_groups[issue["id"]]]["label"] if len(paired) > 1 else "", accepted)
                       for issue in issues),
        archive_id=escape(path.parent.name), revision=revision(audit), total=len(active),
        **{key: count[key] for key in STATUSES},
    )


def render(path, require_review=False):
    target = path.with_name("report.html")
    write_atomic(target, render_html(path, load(path), require_review))
    return target


def verify(path, require_review=False):
    target = path.with_name("report.html")
    expected = render_html(path, load(path), require_review)
    if target.read_text(encoding="utf-8") != expected:
        raise ValueError(f"{target} 与当前模板或验收数据不一致，请使用 render 重新生成")
    return target


def import_review(path, update_path):
    audit = load(path)
    update = json.loads(update_path.read_text(encoding="utf-8"))
    if not isinstance(update, dict) or update.get("archive") != path.parent.name:
        raise ValueError("状态变更文件属于另一个验收目录")
    by_number = {issue["id"]: issue for issue in audit["issues"]}
    updates = update.get("changes")
    if not isinstance(updates, list) or not updates:
        raise ValueError("状态变更文件没有可归档的更新")

    edits, seen = [], set()
    for change in updates:
        if not isinstance(change, dict):
            raise ValueError("状态变更须包含问题编号、状态和删除标记")
        number, status, deleted = change.get("id"), change.get("status"), change.get("deleted")
        if type(number) is not int or number not in by_number or number in seen:
            raise ValueError("状态变更包含重复编号或不属于此报告的问题")
        if not isinstance(status, str) or status not in STATUSES or type(deleted) is not bool:
            raise ValueError(f"问题 {number} 的状态变更格式无效")
        seen.add(number)
        issue = by_number[number]
        before = {"status": issue["status"], "deleted": issue.get("deleted", False)}
        after = {"status": status, "deleted": deleted}
        if before != after:
            edits.append((issue, before, after))

    if edits and update.get("revision") != revision(audit):
        raise ValueError("验收记录已更新，请根据最新版报告重新确认状态变更")
    when = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for issue, before, after in edits:
        issue.update(after)
        issue.setdefault("review_history", []).append({"at": when, "before": before, "after": after})

    target = path.with_name("report.html")
    html = render_html(path, audit)
    if edits:
        write_atomic(path, json.dumps(audit, ensure_ascii=False, indent=2) + "\n")
    write_atomic(target, html)
    return {"updated": len(edits), "record": str(path.resolve()), "report": str(target.resolve())}


def summarize(root):
    audits = []
    categories, statuses = Counter(), Counter()
    for path in sorted(root.glob("*/audit.json")):
        audit = load(path)
        issues = active_issues(audit)
        accepted = set(audit.get("acceptance", {}).get("issue_ids", []))
        audits.append({"title": audit["title"], "date": audit["date"],
                       "report": str(path.with_name("report.html")), "issues": len(issues),
                       **{key: audit[key] for key in ("requirement", "version") if key in audit}})
        categories.update(issue["category"] for issue in issues)
        statuses.update(issue_outcome(issue, accepted) for issue in issues)
    return {"audits": audits, "categories": dict(categories),
            "statuses": {label: statuses[key] for key, label in OUTCOMES.items()}}


def query(root, requirement="", version="", status=None):
    results = []
    requirement, version = requirement.strip().casefold(), version.strip().casefold()
    for path in sorted(root.glob("*/audit.json")):
        audit = load(path)
        name = audit.get("requirement") or audit["title"]
        stored_version = audit.get("version") or ""
        if requirement and requirement not in name.casefold():
            continue
        if version and version != stored_version.casefold():
            continue

        issues = active_issues(audit)
        acceptance = audit.get("acceptance")
        accepted = set(acceptance["issue_ids"]) if acceptance else set()
        counts = Counter(issue_outcome(issue, accepted) for issue in issues)
        remaining = counts["open"] + counts["pending"]
        labels = {group["id"]: group["label"] for group in (audit.get("comparisons") or [])}
        items = []
        for issue in issues:
            outcome = issue_outcome(issue, accepted)
            if status and outcome != status:
                continue
            items.append({
                "id": issue["id"], "state": labels.get(issue.get("comparison")),
                "location": issue["location"], "description": issue["description"],
                "status": OUTCOMES[outcome], "actual": issue.get("actual", ""),
                "rechecks": issue.get("rechecks", []), "review_history": issue.get("review_history", []),
            })
        results.append({
            "requirement": name, "version": stored_version or None, "date": audit["date"],
            "report": str(path.with_name("report.html").resolve()),
            "progress": {"total": len(issues), "resolved": counts["fixed"], "accepted": counts["accepted"],
                         "remaining": remaining,
                         "statuses": {label: counts[key] for key, label in OUTCOMES.items()}},
            "passed": bool(acceptance) and remaining == 0, "acceptance": acceptance,
            "rounds": audit.get("rounds", []), "unmatched": audit.get("unmatched", []), "issues": items,
        })
    return sorted(results, key=lambda result: result["date"], reverse=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("render", "verify", "summary", "query", "import-review"):
        command = commands.add_parser(name)
        command.add_argument("path", type=Path)
        if name in ("render", "verify"):
            command.add_argument("--require-review", action="store_true", help="要求逐组检查记录完整")
        if name == "query":
            command.add_argument("--requirement", default="")
            command.add_argument("--version", default="")
            command.add_argument("--status", choices=OUTCOMES)
        if name == "import-review":
            command.add_argument("changes", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "render":
            print(render(args.path, args.require_review))
            return
        if args.command == "verify":
            print(f"报告校验通过：{verify(args.path, args.require_review)}")
            return
        if args.command == "summary":
            result = summarize(args.path)
        elif args.command == "query":
            result = query(args.path, args.requirement, args.version, args.status)
        else:
            result = import_review(args.path, args.changes)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (KeyError, ValueError, OSError) as error:
        parser.exit(1, f"报告处理失败：{error}\n")


if __name__ == "__main__":
    main()
