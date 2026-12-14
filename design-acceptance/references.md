# 验收记录格式

每个验收目录包含一份 UTF-8 的 `audit.json` 和本地证据图片。报告脚本读取以下字段。

- `requirement` 和 `version` 是开始验收前核验过的需求名和版本号，均为非空字符串。旧记录可继续查询。
- `title`、`date`、`scope`、`note`。日期用 YYYY-MM-DD，范围描述视口与页面状态。
- `comparisons` 包含本轮已配对的画面。每组有唯一字符串 `id`、状态名称 `label` 及 `sources.design` 和 `sources.frontend`。来源必须有 `image`（同目录的 PNG、JPEG 或 WebP 文件名），可附 `url`。单组报告也可沿用顶层的 `sources`。
- `unmatched` 是未纳入本轮的页面及状态清单，逐项写清缺失的证据或待确认的对应关系。清单非空时，必须在用户明确同意部分验收后设置 `partial_approved: true`。
- `rounds` 为本次验收的各轮记录，包含 `date` 和 `note`。
- `acceptance` 记录用户确认通过的日期 `date` 和所接受差异的编号数组 `issue_ids`。这些问题显示为「通过」，仍保留原修复状态与证据。其余问题没有待处理项时，报告显示「本轮通过」。
- `issues` 的每项包含唯一正整数 `id`、`location`、`category`、`description`、`expected`、`actual`、`advice` 和 `status`。状态为 `open`（未修复）、`pending`（待修复）或 `fixed`（已修复）。历史记录中的 `queued` 同样按待修复读取。
- 多组对照时，每条问题通过 `comparison` 指向所属对照组的 `id`。
- `marks` 可填写 `design` 和 `frontend`，各用 `[x, y]` 表示坐标占截图宽高的百分比，从左上角起算。
- `rechecks` 保存该问题历次的 `date`、`actual`、`note`。复验截图可随同轮证据保存在本地验收目录。

- `deleted: true` 表示条目已从报告问题清单移除，证据和编号仍留在归档里。已删除条目不计入当前解决进度。
- `review_history` 记录每次导入的 `at`（UTC 时间）以及 `before`、`after` 的状态和删除标记。初验值和复验实测仍保存在原字段。
- 浏览器导出的 `.review.json` 包含验收目录标识 `archive`、生成时的记录校验值 `revision`，和带有 `id`、`status`、`deleted` 的 `changes`。通过 `import-review` 导入；文件重复导入不会重复记一笔。

## 在线访问

- 测试页需要集团登录时，复用当前已登录的会话。需要重新登录时，把浏览器交给用户，等用户在集团登录页完成密码和必要的验证，再采集指定测试页的状态。内网访问受限时请用户提供对应页面和状态的前端截图。
- Figma MCP 可读取时，个人访问令牌留空。使用令牌时，从当前本机进程的 `FIGMA_ACCESS_TOKEN` 读取，使用有目标文件访问权限且包含 `file_content:read` 的令牌。仅向 `https://api.figma.com` 的请求添加 `X-Figma-Token`，限制请求范围在本次定稿 Frame。用 `GET /v1/files/{file_key}/nodes?ids={node_id}` 读取属性，用 `GET /v1/images/{file_key}?ids={node_id}&format=png` 获取渲染地址。下载渲染图时使用独立的无凭据请求。令牌不可用时请用户提供定稿导出图及可用属性。[Figma 认证](https://developers.figma.com/docs/rest-api/authentication/) · [Figma 文件接口](https://developers.figma.com/docs/rest-api/file-endpoints/)
- 模板中的密码字段用于说明登录方式，令牌字段用于说明本机配置。报告、归档、命令行参数和日志只使用必要的来源信息，排除账号、密码、令牌、会话 Cookie 和带凭据的下载链接。
