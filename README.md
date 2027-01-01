# HanDocs

[项目介绍](docs/index.html) · [批量解析](docs/project.html) · [提供算力](docs/partner.html) · [企业方案](docs/enterprise.html) · [技术文档](docs/guide.html)

HanDocs 用 MinerU 识别 PDF 页面，处理设备调度、结果汇总和原页核对。你可以在公司内网自建私有集群，也可以通过原有的批量解析和算力合作入口了解受邀服务。

## [下载 HanDocs 2.2 · 联网测试版第 2 版](https://hanmosheng-coder.github.io/handocs/enterprise.html#download)

**[Mac · Apple 芯片](https://hanmosheng-coder.github.io/handocs/downloads/2.2.0-preview.2/HanDocs-2.2-Online-Mac-arm64.dmg)**　**[Windows · x64](https://hanmosheng-coder.github.io/handocs/downloads/2.2.0-preview.2/HanDocs-2.2-Online-Windows-x64.exe)**　[SHA-256](docs/downloads/2.2.0-preview.2/SHA256SUMS.txt)　[GitHub 备用下载](https://github.com/HANMOSHENG-coder/handocs/releases/tag/v2.2.0-preview.2)

同一个应用支持单机解析、内网组队、交付复核和受邀社区接单。两端都能创建企业或加入算力组。首次安装需联网访问 GitHub 和 PyPI，建议预留 5 GB 空间。

1. **安装**　macOS 14+ 打开 DMG，将应用拖入「应用程序」，打开后点「下载并安装」。Windows 10 / 11 x64 需要 VC++ v14 x64，双击 EXE 安装后用快捷方式启动。
2. **试跑**　首次打开可免注册下载约 414 MiB 模型，试跑 4 页内置样例。已有模型可在创建企业后从本机导入。
3. **处理文件夹**　创建企业后，在「解析任务」选择 PDF 文件夹。选「仅此电脑」或邀请同事加入，核对设备和时间再确认。每批完成后从结果目录取回 ZIP。

[工作台实拍](https://hanmosheng-coder.github.io/handocs/enterprise.html#preview) · [企业使用指南与内网权限](https://hanmosheng-coder.github.io/handocs/guide.html#enterprise) · [2.1 与 Linux 节点](https://hanmosheng-coder.github.io/handocs/enterprise.html#previous)

在企业工作台，默认原始 PDF 留在主机，受邀设备可见分配到的完整页图。若选用内网 MinerU 服务，该服务会收到完整 PDF。请先用非敏感资料试跑。旧版任务保留在 2.1。已有 2.2 内测版请先退出并备份工作区。

Mac 已在空白用户目录验证联网安装至首屏，应用未经 Apple 公证。Windows 安装包已检查内容，未签名，尚待真机安装和解析验证。Linux 节点沿用 2.1，请搭配 2.1 主机。

### 第 2 版新增

- **[交付复核](https://hanmosheng-coder.github.io/handocs/guide.html#quality)**　从任务或工程 ZIP 打开结果，选择原始 PDF，按页对照表格、图片和公式。锁定或退出前导出 JSON，之后可用同一版本的包继续复核。
- **[社区算力](https://hanmosheng-coder.github.io/handocs/guide.html#install)**　从工作台进入，独立登录。Mac 和 Windows 提供受邀接单入口。Mac 可创建临时联测，批准设备并核对订单、模拟账单和异议。Windows 仍待真机验证。
- 社区联测限获准公开的文档，运营主机接收原件，接单设备可见所分配的完整页图。企业任务不会自动转到社区。全程模拟对账，不发生真实支付。

## [浏览器演示](https://hanmosheng-coder.github.io/handocs/preview.html)

查看分批交付、补齐缺页和[模拟账单](https://hanmosheng-coder.github.io/handocs/preview.html#billing)。演示不读取原件、不开单、不付款。社区接单端需要单独邀请。

## 交付样例

- [批量文稿](docs/sample/batch.zip)含三份百页合成技术资料的 MinerU 识别稿，沿用 HanDocs 既有评测样本，保留原有识别差错。样例订单号为 A000000001、B000000002、C000000003。批量导出使用 `batch_delivery.build` 格式。[交付样例页](docs/examples.html)按原页码展示同一份文本，支持切换 Markdown 原文。
- [核对清单](docs/sample/review.csv)与[知识库包](docs/sample/knowledge.zip)来自另一份三页合成文档。它们演示单份文档验收后的两种独立导出。
- 样例文件均不包含客户业务数据。

## 当前证据

- Mac CPU 在合成扫描件上完成过 656 页 OCR。从入队到观察到全部回传约 15 分 38 秒，已核验页序和指定字段。
- 早期接单端在一台 Windows CPU 设备上完成两页模拟巡检记录的定向试单。从入队到全部回传 55 秒。在[算力伙伴接入流程](docs/partner.html#examples)展开联测样例，可对照[扫描原件](docs/sample/inspection.pdf)和[交付 Markdown](docs/sample/inspection.md)。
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
