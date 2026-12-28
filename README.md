# HanDocs

[项目介绍](docs/index.html) · [批量解析](docs/project.html) · [提供算力](docs/partner.html) · [企业方案](docs/enterprise.html) · [技术文档](docs/guide.html)

HanDocs 用 MinerU 识别 PDF 页面，处理设备调度、结果汇总和原页核对。你可以在公司内网自建私有集群，也可以通过原有的批量解析和算力合作入口了解受邀服务。

## 企业私有集群 · HanDocs 2.1 工作台预览

管理员选一个档案目录，安排办公室电脑在空闲时分批解析。早上打开结果目录，就能查看已完成批次的 ZIP、按原目录整理的 Markdown 和核对清单。未完成的任务可以留到下一个夜班。

**[预览 2.1 工作台](https://hanmosheng-coder.github.io/handocs/enterprise.html#preview)** · [企业使用指南](https://hanmosheng-coder.github.io/handocs/guide.html#enterprise)

2.1 登录后直接进入「解析任务」。先选文件夹，核对页数和预计用时，再选「仅此电脑」或算力组。管理员临时开放算力组 1 或 2 小时前，可以查看受影响的任务。定时任务仍按原时段执行，已暂停的任务需手动恢复。

### 当前公开下载

官网提供 **2.0 联网试用版**。2.1 的联网版与完整离线版暂未开放下载。

[下载 2.0 联网试用版](https://hanmosheng-coder.github.io/handocs/enterprise.html#download) · [发行说明](https://github.com/HANMOSHENG-coder/handocs/releases/tag/v2.0.0-preview.1) · [校验清单](docs/downloads/2.0.0-preview.1/SHA256SUMS.txt)

| 设备 | 可选角色 | 2.0 试用版使用方式 |
| --- | --- | --- |
| Apple 芯片 Mac，macOS 14+ | 管理主机或员工设备 | 从 DMG 安装，打开独立的 HanDocs 窗口 |
| Windows 10/11 x64 | 管理主机或员工设备 | 运行 EXE 安装程序，从桌面图标打开本机浏览器工作台。需 VC++ v14 x64 运行库 |
| Ubuntu 24.04 x86_64 桌面 | 专用算力节点 | 安装 DEB 后在应用菜单打开企业节点。需 Python 3.12、GTK 3 及相关系统组件 |

### 第一次使用 2.0

1. **创建企业。** 在管理主机上设置本机管理员账户。公开安装包首次联网准备运行环境。Mac 和 Windows 可在应用内下载并校验 MinerU 4.5.6 模型、导入离线模型或从获批设备绑定的主机获取。可先在一台 Mac 上进入「管理算力组」，点击「本机试跑」，核对四页合成样例的识别结果。
2. **加入设备。** 按资料访问权限建立普通算力组。管理员选择办公室内网地址并开启接入，为每台设备生成一份 30 分钟内有效的单次邀请。员工选择邀请文件，管理员核对设备编号并批准。员工电脑可在空闲 5 分钟后接单。
3. **安排夜班。** 在「夜间计划」中选择主机上的目录和时段，例如 01:00 至 08:00。清点后先核对页数、跳过项、批次与工期估算，批准后才会派发。可限制页面下发带宽和识别线程数。工作期间请保持应用运行、设备唤醒。

### 数据范围与验证进度

管理台仅在主机本地开放。员工设备主动通过内网 HTTPS 连接主机的 TCP 18870，原始 PDF 留在主机。获批设备能看到分配给它的完整页图。请先用非敏感资料和受管设备试跑，核对组内授权及企业磁盘加密策略。本机账户尚未接入企业统一身份系统。

Mac 已用真实 MinerU 完成两份共四页样例的解析、回传和 ZIP 核对。100 个模拟客户端的测试覆盖任务分发与限速，识别结果由测试程序模拟。Windows 和 Ubuntu 尚待真机验收，百台真机吞吐与十万份档案工期仍需现场验证。

**使用 1.0.0 的团队**可继续使用原工作区。1.0.0 由 Mac 管理，Windows 和 Linux 仅作为节点，首次安装需要联网。2.0 使用独立工作区，旧账户、设备和计划不会自动迁移。客户 Skill、对外接单和企业内部设备各自使用独立的邀请流程。

## 交付样例

- [批量文稿](docs/sample/batch.zip)含三份百页合成技术资料的 MinerU 识别稿，沿用 HanDocs 既有评测样本，保留原有识别差错。样例订单号为 A000000001、B000000002、C000000003。批量导出使用 `batch_delivery.build` 格式。[交付样例页](docs/examples.html)按原页码展示同一份文本，支持切换 Markdown 原文。
- [核对清单](docs/sample/review.csv)与[知识库包](docs/sample/knowledge.zip)来自另一份三页合成文档。它们演示单份文档验收后的两种独立导出。
- 样例文件均不包含客户业务数据。

## 当前证据

- Mac CPU 在合成扫描件上完成过 656 页 OCR。从入队到观察到全部回传约 15 分 38 秒，已核验页序和指定字段。
- 一台 Windows CPU 设备完成两页模拟巡检记录的定向试单。从入队到全部回传 55 秒。在[算力伙伴接入流程](docs/partner.html#examples)展开联测样例，可对照[扫描原件](docs/sample/inspection.pdf)和[交付 Markdown](docs/sample/inspection.md)。
- 20 份各 500 页的空白 PDF 用于验证本地清点与排批。没有用这批文件执行 OCR，也没有验证万页交期。首页的两段动画演示分发、汇总和交付流程。动画中的设备和速度仅为示意。

## 本地预览

在仓库根目录启动仅本机可访问的静态站点，打开 [本地首页](http://127.0.0.1:8000/index.html)。清点 PDF 和 ZIP 使用独立 Web Worker，直接双击 HTML 时浏览器可能阻止加载。

```sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory docs
```

GitHub Pages 的发布源是 main 分支下的 docs。切换本地评审分支或打开预览不会触发发布。

## 客户和算力伙伴

- [批量解析](docs/project.html)支持拖入文件夹、ZIP 和 PDF，或导入本地 JSON 清单。页面只在浏览器中清点，可导出清单、CSV 和 Markdown 试算结果。模拟总价按可安排页数乘以单价，处理时间按发送与识别重叠估算，不含排队、重试和验收。浏览器不会上传原文或创建订单。
- [提供算力](docs/partner.html)分别介绍 Windows、Mac 和 Linux 的接入条件。收益试算按派单量和设备能力中的较小值估计实际处理量，按验收页计算模拟分成，分别扣运行与待机电费。预约模板需要自行发给邀请人。
- 两端价格均为内测示例。万页清点测试只统计页数。实际解析、授权和结算不在这个静态站点完成。

## 命令行与 Skill

[下载 HanDocs Skill](docs/handocs-skill.zip) 并解压为一个 `handocs` 文件夹。适用于 macOS、Linux 和 Python 3.11+，包内已附 pypdf。将文件夹安装到本地助手，按[使用指南](docs/guide.html#skill)操作。升级旧版请先备份。客户只安装一次，邀请文件单独发放，无需另装接单端或 MinerU。

- **无邀请** 在本机清点 PDF、目录或 ZIP 并估算费用。清点完整、少于 2,000 页且每份在 600 页和 200 MB 以内时，若资料适合外发，可先试 [MinerU 官方在线解析](https://mineru.net/OpenSourceTools/Extractor)。这是建议阈值。[官方精准解析 API 文档](https://mineru.net/doc/docs/)说明超过每日高优额度会降低优先级。HanDocs 不代传、不读取官方账号、不保证可用额度。
- **有客户邀请** 用相同的 `$handocs` 预览设备与报价。仅限可公开的测试 PDF，运营方 Mac 收到原件，指定边缘设备能看到每页内容。等用户同意外发和自动验收后再提交，完成后下载 ZIP、Markdown 和 Obsidian 笔记。联测每轮限 30 分钟、10 份去重文档、80 页及 100 MiB。尚未验证大批量解析交期。
- **只做本地处理** 给 `plan` 加 `--private`，不使用邀请或推荐外部服务。估算或清点不会自行开始解析。

手动使用时，在解压后的 `handocs` 目录运行。两种预览按需选择，邀请文件放在输入目录之外。

```sh
python3 -IBS scripts/handocs.py plan "资料路径"
python3 -IBS scripts/handocs.py plan "公开测试资料路径" --invitation "客户邀请.json"
python3 -IBS scripts/handocs.py inventory "资料目录或ZIP" "清点结果目录" --json
python3 -IBS scripts/handocs.py organize "交付目录或交付ZIP" "整理结果目录" --json
```

受邀预览通过后，助手会核对清单、报价和授权，确认后带上本次确认码执行 `run`。已知文件名和相对路径仅供用户在本机查看。清点生成的 `handocs-manifest.json` 可导入网页。已有的批量文稿包、知识库 ZIP 和核对 CSV 可用 `organize` 整理到独立的新目录。独立 CSV 只检查格式。受邀解析所得的 `HanDocs.zip` 已含索引，可直接解压阅读。

## 本地构建与验证

源码运行时用 tools/handocs.py，需已有 pypdf。修改 CLI 或 skills/handocs 下的指令后，用装有 pypdf 6.21.3 的 Python 3.11 执行 `python3 -B tools/package_skill.py` 重新打包。网页使用已捆绑的本机解析依赖，许可证在 docs/vendor。仅在更新浏览器依赖时进入 tools/reader 执行 `npm ci` 和 `npm run build`，核对同步后的第三方许可文件。

```sh
python3 -B tools/test_inventory.py
python3 -B tools/test_samples.py
python3 -B tools/test_handocs.py
python3 -B tools/test_skill.py
python3 -B tools/test_reader.py
python3 -B tools/test_partner.py
python3 -B tools/check_site.py
```

最后三项需要 Python Playwright 和 Chromium，可通过环境变量 HD_TEST_BROWSER 指定本机 Chrome。测试使用临时空白 PDF 与合成样例，覆盖离线清点、ZIP 核验、交付整理、下载包、首页动画、文件选择和拖放、用时费用、收益试算、导航与指南。check_site.py 可用 `--save 新目录` 保留模拟清单和排批表。测试不访问生产服务。

HanDocs 是独立项目。有关 MinerU 的识别能力和本地使用方式，见 [MinerU 官方说明](https://github.com/opendatalab/MinerU/blob/master/README_zh-CN.md)。
