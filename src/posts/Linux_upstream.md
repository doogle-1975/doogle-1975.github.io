---
title: 为Linux内核贡献
date: 2026-01-17
slug: linux-contribution
toc: true
---

作为一名 Linux 内核学习者，我想从自己熟悉的硬件和驱动入手，参与上游开发。这里记下找邮件列表、读文档、发补丁和跟进 review 时用得上的资料。

## 1、内核邮件列表

想给一块 RISC-V 板子加支持，邮件应该发到哪里？先看改动涉及哪些文件。在内核源码根目录的 `MAINTAINERS` 里，`F:` 列出负责的文件或目录，`M:` 是维护者，`R:` 是审阅者，`L:` 是邮件列表。同一份补丁可能涉及几个条目。拿到收件人之后，可以去 lore 看看同类改动最近是怎么讨论的。[主线 MAINTAINERS](https://github.com/torvalds/linux/blob/master/MAINTAINERS) · [lore 邮件归档](https://lore.kernel.org/)

- **linux-riscv** 讨论 RISC-V 架构、平台和板级支持。想了解某块板子为什么这样写 DTS，可以从这里搜板名，再沿着邮件线程读各版补丁。[邮件归档](https://lore.kernel.org/linux-riscv/) · [订阅入口](https://lists.infradead.org/mailman/listinfo/linux-riscv)
- **devicetree** 讨论设备树和 binding。比如给新时钟控制器增加 `compatible`，binding 补丁就涉及这个列表。[邮件归档](https://lore.kernel.org/devicetree/)
- **linux-clk** 讨论内核时钟框架和时钟驱动。如果同一组补丁还实现了这个控制器的驱动，记得找时钟子系统的维护者和列表。[邮件归档](https://lore.kernel.org/linux-clk/)
- **netdev** 讨论网络协议栈和网卡驱动。例如网卡驱动在 RISC-V 板上暴露了问题，负责该驱动的网络维护者也需要看到补丁。[邮件归档](https://lore.kernel.org/netdev/)
- **linux-kernel（LKML）** 是内核通用讨论列表，适合查跨子系统的话题。准备发补丁时，仍应按涉及的文件找到具体维护者和子系统列表。[邮件归档](https://lore.kernel.org/lkml/)

## 2、Linux 相关文档

- **找文档入口**。按主题查阅内核手册可以从总目录开始。如果手上的内核版本与在线文档不同，直接读那一版源码里的 `Documentation/` 最方便。[内核文档总目录](https://docs.kernel.org/) · [官方简体中文译本](https://docs.kernel.org/translations/zh_CN/index.html)
- **准备第一版补丁**。提交指南讲怎样拆补丁、写提交说明和添加签署行。发信前可以对照检查清单，看看相关配置和测试有没有遗漏。[Submitting patches](https://docs.kernel.org/process/submitting-patches.html) · [补丁提交检查清单](https://docs.kernel.org/process/submit-checklist.html)
- **确认该跟哪棵树**。开发流程文档解释子系统树、linux-next 和主线的关系。具体到目标分支、测试和发信习惯，再查对应子系统的说明。[内核开发周期](https://docs.kernel.org/process/2.Process.html) · [子系统维护手册](https://docs.kernel.org/process/maintainer-handbooks.html)
- **写设备树**。第一次加 binding 时，先读 schema 的写法，看属性和示例怎么验证。准备把 binding、驱动和 DTS 发出去时，再看提交顺序。[编写 DT schema](https://docs.kernel.org/devicetree/bindings/writing-schema.html) · [提交 DT binding 补丁](https://docs.kernel.org/devicetree/bindings/submitting-patches.html)

## 3、Linux 主线支持推进的注意事项

**先看子系统的节奏。** 主线合并窗口通常在一个正式版发布后开启，持续约两周，到下个版本的 `-rc1` 结束。维护者在窗口开启前就已经收集、审阅和测试新功能。想赶上某个版本，应提前在对应子系统发起讨论，确认目标分支并给修改留出时间。进入 `-rc` 阶段后，主线主要接收修复。[内核开发周期](https://docs.kernel.org/process/2.Process.html)

**一份补丁讲清一件事。** 以板级支持为例，如果一个系列同时涉及 binding、时钟驱动和板级 DTS，就按逻辑拆开。先用 binding 描述新的 `compatible` 和属性，再给出实现。DTS 可以单独投递，和驱动同发时放在系列末尾。时钟、引脚控制和复位驱动是否已经合入，要和 DTS 自身的依赖分开看。例如 DTS 引用了另一棵树里新增的时钟 ID，就在封面信里链接那组补丁，说清编译依赖。[设备树补丁提交规则](https://docs.kernel.org/devicetree/bindings/submitting-patches.html)

**把验证结果写具体。** 改了 binding，跑 `make dt_binding_check` 检查 schema 和示例。改了 RISC-V 的 DTS，可以用 `make ARCH=riscv dtbs_check` 检查编译后的设备树是否符合 schema。发信时写清测了什么。如果只做了交叉编译，就写编译用的配置。如果在板上测过，再写板型、操作和结果。这样别人接手时知道还需要验证哪一步。[DT schema 检查说明](https://docs.kernel.org/devicetree/bindings/writing-schema.html)

**让下一轮 review 接得上。** 提交说明写清问题、影响和修改理由，确认符合贡献者声明后用 `git commit -s` 添加 `Signed-off-by`。收到意见后，用纯文本在原线程回复，保留相关收件人，在引用的意见下面逐条回应。重发时标上 `[PATCH v2]`，附前一版的 lore 链接和改动摘要。单个补丁的版本说明可以放在 `---` 下方，这样合入后提交日志里只留下改动本身的说明。[补丁提交与回复指南](https://docs.kernel.org/process/submitting-patches.html)

## 4、内核常用工具的介绍

- **b4** 用来整理邮件里的补丁系列。想在本地试别人发的补丁，复制 lore 线程的 Message-ID，交给 `b4 am` 就能取回适合 `git am` 的邮箱文件。自己维护系列时，可以用 `b4 prep` 管理封面信和版本，再用 `b4 send` 投递。[b4 使用手册](https://b4.docs.kernel.org/en/latest/)
- **NeoMutt** 是终端邮件客户端。按线程展开一组补丁，就能看出某条意见针对哪一封。回复时只引用正在讨论的几行，保留补丁上下文，长系列也容易跟读。[NeoMutt 手册](https://neomutt.org/guide/)
- **git format-patch 和 git send-email** 适合直接从 Git 发补丁。前者把本地提交导出为邮件文件，后者负责投递。第一次配置时，可以先用 `git send-email --dry-run` 配合补丁文件检查收件人。[git format-patch](https://git-scm.com/docs/git-format-patch) · [git send-email](https://git-scm.com/docs/git-send-email)
- **Sparse** 做静态检查。例如驱动里把 `__iomem` 指针当作普通内存指针使用，Sparse 可以帮忙发现地址空间不匹配。装好 Sparse 后，在内核构建命令里加 `C=1` 检查本次重新编译的文件，加 `C=2` 则检查指定目标涉及的文件，即使它们无需重新编译。[Sparse 内核文档](https://docs.kernel.org/dev-tools/sparse.html)
- **get_maintainer.pl 和 checkpatch.pl** 都随内核源码提供。在源码根目录对同一个补丁运行下面两条命令，第一条列出建议收件人，第二条提示常见风格问题。把输出和实际改动对照一下，再决定发给谁、哪些地方要改。[补丁提交指南](https://docs.kernel.org/process/submitting-patches.html)

```sh
./scripts/get_maintainer.pl 0001-example.patch
./scripts/checkpatch.pl 0001-example.patch
```
