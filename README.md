# 船舶涂装研报 3.2 · 定时采集和手机同步

适用于 [当前网站](https://marshalljj.github.io/ship-coating-report/) 和 [原仓库](https://github.com/marshalljj/ship-coating-report)。保持原网址、五个手机导航项、图标和安装入口。公开页面原有的 54 条船舶资料和 27 条跨行业资料均保留。3.2 的动态内容由 GitHub Actions 采集，普通手机只下载发布结果。

**此包是待部署版本。** 在本机直接打开 index.html 只读到内置资料，无法验证云端任务。单独提供的试读 HTML 含 13 条中文题名和核实建议，仅用于展示试检结果。请勿用试读文件替换生产 index.html。

## 仓库管理员一次性上线

1. 备份现有 main 分支，并查看当前是否另有改动。本包基于公开仓库提交 `b27e309c448e37bc785ef78ef61fab013ba0b028e`。如有新改动，先在分支中合并，避免覆盖。建议成员在旧站点的“更新设置”中下载个人备份。
2. 在 [Settings → Actions → General](https://github.com/marshalljj/ship-coating-report/settings/actions) 核对仓库策略允许 GitHub 官方 Actions。工作流需要写入独立的 `report-data` 分支，并允许部署 `github-pages` 环境。保留 main 的保护规则。若已有同名数据分支，请先核实用途，不要覆盖。定时任务需要能够无人审批发布到 Pages。
3. 在 [Settings → Pages](https://github.com/marshalljj/ship-coating-report/settings/pages) 的 **Build and deployment → Source** 选择 **GitHub Actions**。工作流会显式执行部署。仅保留原来的 Deploy from a branch 模式无法完成这项部署。
4. 解压并将文件按原目录放到仓库根目录，确认与 `index.html` 同级有 `scripts/`、`icons/`、`sw.js`、`manifest.webmanifest`、`.nojekyll`、`.github/`。请用 Git 或 GitHub Desktop 核对提交内容，审阅后合并到默认分支 main。网页上传有时会漏掉以点开头的目录。此时用 Add file → Create new file，在文件名输入 `.github/workflows/report.yml`，粘贴包内同名文件的完整内容。不要把 ZIP 直接提交到网站。
5. 在 [Actions](https://github.com/marshalljj/ship-coating-report/actions) 中找到“船舶涂装研报 · 定时采集与发布”。合并 main 会自动跑一次。也可点 **Run workflow → main → Run workflow**。查看 collect 和 deploy 两个作业的结果及各来源的命中数。
6. 打开 [版本清单](https://marshalljj.github.io/ship-coating-report/data/latest.json) 检查是否返回 JSON，核对 run.time、run.status 和 run.sources。桌面入口无需重新安装。旧页面已打开时，联网关闭再打开，等新缓存生效。不要直接清除站点数据，以免丢失本机笔记。
7. OpenAlex 为可选密钥来源。本次公共接口曾返回 429。如有合规 API Key，可在 Settings → Secrets and variables → Actions → New repository secret 添加 `OPENALEX_API_KEY`，再手动运行。不要把密钥放入 HTML、YAML 明文、日志、备份或公开数据。其他通道可独立工作。

## 使用和验收

- 计划在北京时间每天 06:17、16:37 检索。GitHub 采用 UTC，所以配置为前一天 22:17 和当天 08:37。实际可能排队延迟。日常无人打开仍可运行。手动点击手机的“同步资料”只查网站已发布的版本。立即发起一轮检索请管理员在 Actions 使用 Run workflow。
- 首次打开先显示已有资料。之后优先显示 IndexedDB 缓存，前台每 20 分钟最多自动核对一次。手动同步可随时查。清单未变化时不重新下载资料块。每块最多 64 条，只有新增或变化的块需要下载。SHA-256 校验和版本检查通过后才替换本地版本。
- “船舶日增”仅统计快照当日收录的船舶资料。绿色或橙色状态栏显示最近一轮新增的两类资料总数。“最近收录”保留最近一次非空批次。资料来源日期与收录日期分别保存。题录可能很早发表，新增不等于新发表。
- 关闭所有手机页面，跨过下一个计划时间，检查 Actions 中是否出现 schedule 事件和新的 run.time。再用两台手机同步，检查云端时间和各组状态是否一致。本机个人补录和以前单机检索的资料可能造成总数不同。无需反复刷新。
- 联网成功一次后断网再开，应仍可读缓存。手机浏览器可能清理站点存储。换手机前请先下载备份。某些系统会为桌面入口单独分配存储空间。
- 采集失败的单组不会阻止其他组入库。超时或服务器 5xx 时同组最多再请求一次，遇到 429 当轮暂停该域名。若全失败则发布故障状态并保留历史资料，最后一步标红。历史数据损坏、权限错误或构建中断时停止发布。超过 36 小时无新运行，网页提醒管理员检查。
- 若 Actions 显示停用，请按仓库策略重新启用。GitHub 说明公共仓库连续 60 天无活动时可自动停用定时工作流。在 Actions 设置失败通知，定期核对启用状态。GitHub 可能缓存页面，发现较旧版本会保留手机原资料。

## 30 组检索和边界

| 组数 | 入口 | 方法 |
|---|---|---|
| 9 | Crossref 船舶方向 8 组、OpenAlex 1 组 | 防污、防腐、船体喷涂、清洗、除漆、水射流、舱室、膜厚与缺陷。近 30 天在线期刊题录每组最多 25 条，OpenAlex 查近 60 天最多 30 条 |
| 9 | Crossref 跨行业 | 近两年每组最多 25 条。冲砂机器人、喷涂过喷、在线测厚、粗糙度、曲面喷涂、控尘、冲砂监测、激光除漆、漆面视觉质检 |
| 7 | IMO MEPC/PPR、CCS、DNV、ABS、Coatings World、JMSE | 公开会议摘要、可见目录和期刊订阅。IMO 每类查目录靠前的 3 场会议。网页结构变化会影响命中 |
| 5 | 中英文新闻订阅 | 国内施工和船厂、国际厂商、船级社、专利新闻。近 90 天，每组最多保留 16 条匹配线索。转载可能重复 |

按 DOI、网址、长标题及部分重复事件去重。英文文献保留原题，不调用付费翻译或自动生成 AI 研读。题名、会议纪要关键词和新闻只用于发现线索，不能证明性能、行业首创、规则已生效或专利有效。研究组每次抽取相关结果，不能保证遍历所有论文。国内专利、招投标、完工验收、企业内部案例、付费期刊和标准全文仍需授权信息源或人工核对。

本轮以 2026-12-15 为资料截止日复用同一组公开响应测试。30 组里 29 组返回，OpenAlex 被限流。共检查 766 个候选条目，含重复题录、目录和会议摘要，规则匹配 92 次，和原 81 条资料比对后剩 13 条候选，其中船舶方向 6 条、跨行业 7 条。上线时按服务器当日重新采集，结果会有变化。试读资料的中文标题由本次整理，未将标题推断写成已验证结论。

## 运维和回滚

工作流只把 `_site/` 部署到公开 Pages，仅包含网页、清单、图标、缓存程序和公开资料块。每轮把公开历史和最近状态保存到独立 `report-data` 分支的 `data/state.json`。使用工作流自带的 GITHUB_TOKEN，不需要个人访问令牌。脚本不读取手机数据。GitHub Pages 是公开站点，切勿上传内部复核记录、客户资料或个人备份。

- 采集器使用 Python 3.10 以上版本的标准库。离线自测命令为 `python3 -B -m unittest discover -s scripts -p 'test_*.py'`。本地联网试跑用 `python3 -B scripts/update.py`。本地试跑后的 data、_site 和个人备份都不要提交。
- `scripts/feeds.py` 管理检索词、来源、过滤和请求间隔。增减通道时同步修改测试和界面说明。改网页缓存规则或图标时更新 sw.js 的缓存名称。
- 回滚时暂停该工作流，恢复升级前 main 的网页、清单和缓存脚本，并将 Settings → Pages 的 Source 恢复为 Deploy from a branch，选 main 和 / (root)。保留 report-data 以便恢复历史。请勿用空文件初始化已有资料库。
- 路径和仓库名保持不变。旧站已经打开的页面可能仍执行 3.1 的手机检索，关闭旧标签后从原图标重新打开即可。

[GitHub 定时运行说明](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule) · [Pages 自定义发布说明](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)
