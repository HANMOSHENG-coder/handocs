# HanDocs

[项目介绍](docs/index.html) · [批量解析](docs/project.html) · [提供算力](docs/partner.html) · [技术文档](docs/guide.html)

HanDocs 探索如何用多台授权设备协作处理成批 PDF。MinerU 负责页面识别，HanDocs 负责组织设备、汇总结果和追溯原页。网站公开展示技术路线、模拟案例、清点工具和内测指南。真实账号、设备接入、订单和业务数据留在独立的测试环境。

## 当前证据

- Mac CPU 在合成扫描件上完成过 656 页 OCR。从入队到观察到全部回传约 15 分 38 秒，已核验页序和指定字段。
- 一台 Windows CPU 设备完成两页模拟巡检记录的定向试单。从入队到全部回传 55 秒。可对照[扫描原件](docs/sample/inspection.pdf)和[交付 Markdown](docs/sample/inspection.md)。
- 20 份各 500 页的空白 PDF 用于验证本地清点与排批。没有用这批文件执行 OCR，也没有验证万页交期。首页的 200 份项目和异常演示均使用模拟数据。

## 本地预览

直接在浏览器打开 `docs/index.html`。也可以在仓库根目录启动仅本机可访问的静态站点。

```sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory docs
```

GitHub Pages 的发布源是 main 分支下的 docs。切换本地评审分支或打开预览不会触发发布。

## 使用清点工具

在 macOS 或 Linux 环境，使用已安装 pypdf 的 Python 3.11。当前测试组合为 Python 3.11 和 pypdf 6.21.3。工具只读取可信的本地 PDF，不提取正文，不调起 MinerU。

```sh
python3 -B tools/inventory.py "资料目录" "独立输出目录"
```

请提供真实目录路径，避免符号链接。输出目录须位于资料目录之外，不会覆盖现有同名清单。在「批量解析」页选择生成的 `handocs-manifest.json`，查看筛选结果和排批表。清单、下载的 CSV 均含相对文件名，请留在本机。跳过的条目、加密文件和异常文件需另行检查。工具只检查页数、体积等基本条件，不能保证文件可识别或已获授权。

## 本地验证

```sh
python3 -B tools/test_inventory.py
python3 -B tools/check_site.py
```

第二条命令需要 Python Playwright 和 Chromium，可通过环境变量 HD_TEST_BROWSER 指定本机的 Chrome。脚本使用临时空白 PDF，检查清点、全量 CSV、异常输入、站内导航、样本下载、设备切换和文档搜索。可用 `--save 新目录` 保留模拟清单和排批表。只在本机测试，不访问生产服务。

HanDocs 是独立项目。有关 MinerU 的识别能力和本地使用方式，见 [MinerU 官方说明](https://github.com/opendatalab/MinerU/blob/master/README_zh-CN.md)。
