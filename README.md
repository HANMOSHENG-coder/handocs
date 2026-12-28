# HanDocs

[项目介绍](docs/index.html) · [批量解析](docs/project.html) · [提供算力](docs/partner.html) · [技术文档](docs/guide.html)

HanDocs 探索如何用多台授权设备协作处理成批 PDF。MinerU 负责页面识别，HanDocs 负责组织设备、汇总结果和追溯原页。网站公开展示技术路线、模拟案例、清点工具和内测指南。真实账号、设备接入、订单和业务数据留在独立的测试环境。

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
