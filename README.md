# HanDocs

[浏览项目介绍](https://hanmosheng-coder.github.io/handocs/) · [核对试单结果](https://hanmosheng-coder.github.io/handocs/#examples) · [查看设备联测进度](https://hanmosheng-coder.github.io/handocs/#join)

HanDocs 探索用空闲电脑协作处理大批量 PDF。MinerU 负责识别，HanDocs 负责设备授权、任务调度、按原页码归档和验收。项目希望让成套档案、教材与论文更容易整理成知识库。

## 可以验证的结果

一次定向试单中，Windows CPU 节点处理了两页模拟巡检记录。从入队到结果全部回传用时 55 秒。打开[扫描原件](docs/sample/inspection.pdf)和[交付的 Markdown](docs/sample/inspection.md)，可以按页核对设备编号、输出功率和运行状态。两页的六项字段均与原件一致。

网站中的 32 页示例来自一台 Mac 与同机 Linux 虚拟机的协作测试。万页规模和设备数量均为数学演示，未做集群吞吐验证。

## 关于网站

本仓库仅包含项目介绍站和公开测试样本。试算与清单导出在浏览器内完成。工作台、设备接入、账号和订单服务仅在独立的内测环境运行。

GitHub Pages 发布 `main` 分支下的 `docs/`。从本仓库根目录运行 `python3 -m http.server 8000 --bind 127.0.0.1 --directory docs` 即可在本机预览。

HanDocs 是独立项目。[MinerU](https://mineru.net/) 的版面解析示例可在其官网查看。
