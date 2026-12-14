# GUED Design Acceptance Review

对照 Figma 设计稿和前端页面或截图，生成带双栏对照、编号标注、修改建议和问题统计的 HTML 验收报告。可记录复验结果和通过结论，并查询历史验收进度。

## 安装

下载 [Skill ZIP](https://github.com/HaoNanNanNanNan/GUED-Design-Acceptance-Review/releases/latest) 并解压。把整个 `design-acceptance` 文件夹放到 `~/.agents/skills/`，或放进项目的 `.agents/skills/`。报告脚本使用 Python 3.8 或更新版本。[Codex Skill 文档](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills)

## 使用

1. 在 Codex 中调用 `$design-acceptance`。
2. 提供需求名称、版本号、Figma 链接，以及测试页地址或一组前端截图。测试页受内网限制时，可用截图对照弹窗、错误提示等状态。
3. 打开生成的 `report.html` 查看结果。可在浏览器里更新问题状态，下载状态变更文件后交给 Skill 归档。

验收资料默认保存在 Skill 的 `local-reports/` 目录。历史查询和汇总读取该目录中的归档记录。详细字段见 [验收记录格式](design-acceptance/references.md)。
