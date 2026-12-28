# TuxBuddy 官网

本仓维护[产品入口](https://tuxbuddy.github.io/#ecosystem)、[独立试用](https://tuxbuddy.github.io/try/)和旧地址。主机文档由 [deploy](https://github.com/tuxbuddy/deploy) 发布，集群文档由 [ku](https://github.com/tuxbuddy/ku) 发布。保留旧链接时请在对应的 Pages 仓处理。

## 入口验收

2026-12-27 UTC，Chrome 访问本地候选站与已构建的两套文档站。下表的备用链接为公开 GitHub 页面。对每条主路径单独模拟一次 HTTP 503，后退到产品选择页，使用同一区域的备用链接。四次均验证到目标正文。正式发布结果记录在 [#4](https://github.com/tuxbuddy/tuxbuddy.github.io/issues/4)。

| 场景 | 主路径与实测范围 | 主路径 HTTP | 备用入口及 HTTP |
| --- | --- | --- | --- |
| 主机 | [单机面板](https://tuxbuddy.github.io/deploy/guide/panel-recovery.html) · 0.4.3-rc.1，Linux arm64，SQLite，无 AI | 200 | [固定版本手册](https://github.com/tuxbuddy/deploy/blob/9d68b13ce066ffde423cc7cb905099c12d0db5ee/docs/panel-recovery.md) 200 |
| 集群 | [KuBuddy](https://tuxbuddy.github.io/ku/guide/quickstart.html) · 0.6.2 同版空库，隔离试用并核验授权 | 200 | [安装与回切](https://github.com/tuxbuddy/ku-service/blob/e95af159c53da13f4f7066df4822ae694bc7160a/docs/installation-check.md) 200 |
| 资产 | [Ark](https://tuxbuddy.github.io/try/#ark) · 0.3.0 源码快照，演示台账 | 200 | [源码说明](https://github.com/tuxbuddy/ark/blob/b46690fe7ed868d5b0d84c9f6569da1df84d9f42/README.md) 200 |
| AI | [独立服务](https://tuxbuddy.github.io/try/#ai) · v0.3.0，离线健康检查 | 200 | [构建与配置](https://github.com/tuxbuddy/ai-service/blob/1d5b72b44f8e0786860bbd2f71be0280462906b6/README.md) 200 |

四条路径的版本与限制分别展示。Ark 示例不连接正式数据，AI 不请求模型。共享集群控制台仍需等修复版配套发布并重测。控制台链接的兼容处理见 [ku#15](https://github.com/tuxbuddy/ku/pull/15)，历史 AI 标签的构建差异见 [ai-service#51](https://github.com/tuxbuddy/ai-service/pull/51)。

## 修改与发布

1. 编辑 `index.html` 时同时维护中英文、版本、验证日期、限制和固定提交的备用地址。替换版本前应在空目录复跑对应步骤。
2. 用 Python 3.10 以上运行 `python3 -B .github/scripts/check-guides.py`。它读取工作树，联网检查两套文档、静态资源及 GitHub 备用内容。不要把组织站直接复制到项目站子目录。
3. 在浏览器测试 320、390、820、1280、1320 像素宽度，核对中英文切换、主链接、返回、备用链接、标题与代码段。试用页的命令块允许横向滚动。检查旧目录的 13 个跳转和独立保留的 [v0.6.0 记录](https://tuxbuddy.github.io/kubuddy/changelog/v0.6.0.html)。旧安装入口应到达快速开始，代理链接应定位到对应小节。
4. Pages 从 main 的根目录构建。发布后运行 `python3 -B .github/scripts/check-guides.py --published` 检查线上实际响应。若主地址失效，先使用固定提交的说明，修好目标及资源后再切换入口。
