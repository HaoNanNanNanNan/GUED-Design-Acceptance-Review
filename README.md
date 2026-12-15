# GUED Design Acceptance Review

版本 v0.1.4。支持使用本地设计稿导出图和前端截图验收。安装、HTML 报告生成、浏览器查看和历史查询均可离线完成。使用 Codex 自动比对时，模型仍需要可用的服务连接。

各版本的变更见 [发布日志](CHANGELOG.md)。

## 安装

从 [GitHub Releases](https://github.com/HaoNanNanNanNan/GUED-Design-Acceptance-Review/releases/latest) 下载 ZIP 并解压。把整个 `design-acceptance` 文件夹放到 `~/.agents/skills/`，或放到项目的 `.agents/skills/`。在 Codex 中用 `$design-acceptance` 调用。如果已装过这个 Skill，先备份已有的 `local-reports/`，更新 Skill 文件时沿用该目录。

## 版本检查

每次调用 Skill 都会先核对 GitHub 的最新正式版本。旧版先更新再运行，更新时沿用 `local-reports/` 中的历史记录。断网时仍可直接打开已有报告或用 Python 脚本处理本地归档。

## 使用测试地址和 Figma 链接

首次验收或复验资料不全时，按需引导用户补齐。已经提供的字段直接沿用。

```text
需求名称：
版本号：
测试地址：
账号（集团登录时填写）：
密码：在集团登录页输入，已登录可留空
设计稿 Figma 地址：
Figma 个人访问令牌（已连接 MCP 可不填）：留空或注明已配置 FIGMA_ACCESS_TOKEN
待验收页面及操作状态：
```

提交前提醒用户把冗余草稿、废弃方案和旧版探索稿移到单独页面，尽量提供直达本次定稿 Frame 的链接。多个验收状态可分别提供链接或 Frame 名。

已登录集团测试环境时可直接打开测试地址。遇到集团登录，请在登录页输入密码并完成验证。Figma MCP 可用时，令牌留空。使用令牌时，将它配置在运行 Codex 的本机进程环境变量 `FIGMA_ACCESS_TOKEN` 中，表单里只写「已配置」。[在线访问说明](design-acceptance/references.md#在线访问)

## 用本地截图验收

准备需求名称、版本号、Figma 导出的设计稿图片和前端截图。每组图片应对应同一页面和操作状态。准备好后可在 Codex 里这样使用：

> 用 $design-acceptance 验收「个人设置」v1.0。我已提供设计稿导出图和前端截图，请对照后生成 HTML 报告。

## 验收深度

初验和复验默认逐场景细致验收。场景多时可以分批，每组按同一标准检查。只有用户明确要求时才使用简验。生成报告前检查各对照组记录是否齐全。[逐组检查记录格式](design-acceptance/references.md#逐组检查记录)

## 统一报告模板

报告通过随包的 `scripts/report.py` 和 `assets/report.html` 生成。首次验收、复验和状态更新交付前均运行 `verify`。校验会对照归档数据和模板检查整份 HTML，报告被改写或数据过期时，用 `render` 重新生成。

## 离线生成报告

在有 Python 3.8 或更新版本的电脑上，可以手动填写验收数据并生成报告。进入 `design-acceptance` 目录，在 `local-reports/example/` 放入 `design.png`、`frontend.png` 和以下 `audit.json`。把示例需求、版本、日期和范围改成实际信息。把示例里的逐组检查记录替换成实际结果。问题明细按 [验收记录格式](design-acceptance/references.md) 填写。

```json
{
  "requirement": "个人设置",
  "version": "v1.0",
  "title": "个人设置",
  "date": "2026-12-14",
  "scope": "桌面端 · 默认状态",
  "note": "",
  "sources": {
    "design": {
      "image": "design.png"
    },
    "frontend": {
      "image": "frontend.png"
    }
  },
  "issues": [],
  "review": {
    "depth": "detailed",
    "checks": {
      "page": {
        "layout": "表单两侧内边距均为 24 px，标签和输入框左对齐。",
        "typography": "分组标题为 16 px，字段标签为 14 px。",
        "appearance": "输入框描边和圆角与设计稿一致。",
        "content": "已核对字段顺序、标签及保存按钮。",
        "interaction": "两图均为默认状态，保存后的反馈需另外提交截图。"
      }
    }
  }
}
```

```sh
python3 scripts/report.py render local-reports/example/audit.json --require-review
python3 scripts/report.py verify local-reports/example/audit.json --require-review
python3 scripts/report.py query local-reports --requirement 个人设置 --version v1.0
```

在浏览器打开同目录下的 `report.html`。报告内嵌截图，可以把这一份 HTML 文件单独发给同事。
