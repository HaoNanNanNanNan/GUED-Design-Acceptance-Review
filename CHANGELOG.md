# GUED Design Acceptance Review 发布日志

每次发布前，在顶部新增一节，记录版本号、发布日期、功能变更和更新事项。发布时使用该节内容编写 GitHub Release 说明，并附上这份日志。

## v0.1.4 · 2026-12-15

- 细致验收作为默认方式。多页面和多状态可以分批，每组按同一标准核对。仅在用户明确要求时使用简验。
- 初验和复验逐组记录核对内容。生成和校验报告时检查清单完整性，漏组或漏项时列出待补记录。
- 可继续查看和校验既有报告。更新 Skill 后，新验收和复验使用逐组检查记录。

[GitHub Release v0.1.4](https://github.com/HaoNanNanNanNan/GUED-Design-Acceptance-Review/releases/tag/v0.1.4)

## v0.1.3 · 2026-12-14

- 每次验收、复验或查询前，先核对 GitHub 最新正式版。版本不一致时先更新 Skill，再继续本轮工作。
- 更新时沿用本地验收归档 `local-reports/`。GitHub 暂时不可访问时，Skill 会提示无法核验版本。

[GitHub Release v0.1.3](https://github.com/HaoNanNanNanNan/GUED-Design-Acceptance-Review/releases/tag/v0.1.3)

## v0.1.2 · 2026-12-14

- 初验、复验和状态更新统一使用随包的 HTML 模板生成报告。
- 新增 `verify` 命令，按模板和当前归档数据校验整份 HTML。报告被改写或数据过期时，重新生成后再交付。
- GitHub 发布包纳入测试地址、集团登录、Figma 访问和本地截图验收说明。

[GitHub Release v0.1.2](https://github.com/HaoNanNanNanNan/GUED-Design-Acceptance-Review/releases/tag/v0.1.2)

## v0.1.1 · 2026-12-14 · 本地离线包

- 增加验收材料提交模板。集团密码在登录页输入，已连接 Figma MCP 时可留空个人访问令牌。
- 提醒用户把冗余草稿和旧方案移到独立页面，并尽量提供直达定稿 Frame 的链接。
- 支持直接提交本地设计稿导出图和前端截图进行对照。

## v0.1.0 · 2026-12-14

- 首次公开发布设计验收 Skill，支持对照 Figma 设计稿与测试页面或前端截图。
- 生成带双栏截图、编号标注、修改建议和问题统计的 HTML 报告。支持在浏览器修改状态，并导出变更文件归档。
- 支持本地记录复验结果和通过结论，按需求和版本查询历史进度。

[GitHub Release v0.1.0](https://github.com/HaoNanNanNanNan/GUED-Design-Acceptance-Review/releases/tag/v0.1.0)
