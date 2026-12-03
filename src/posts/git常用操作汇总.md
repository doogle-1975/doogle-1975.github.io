---
title: git常用操作汇总
date: 2026-01-18
slug: git-learning
toc: true
---

## git rebase

上游已经往前走了，手里还有几条没合入的提交。用 `git rebase` 可以换一个起点，把自己的提交按顺序重新应用上去。另一个常见用法是在发补丁前整理提交，把修正归回对应的补丁，方便别人逐个 review。

### git rebase origin/main

假设正在开发 `topic` 分支，目标是远端的 `main`。先确认工作区干净，再取回上游、看一眼哪些提交属于自己。这里顺手打一个本地标签，后面可以用它比较变基前后的补丁。

```sh
git switch topic
git status --short
git fetch origin
git log --oneline origin/main..HEAD
git tag topic-before-rebase HEAD
git rebase origin/main
```

执行后，`topic` 接在最新的 `origin/main` 后面。换了父提交，被重放的提交哈希也会变。上游若已经包含等价补丁，Git 通常会跳过它。例子里的标签名只用一次，下次保留另一版时换一个名字。

### git rebase -i

最近三条提交里，第一条实现功能，第二条补了一个遗漏，第三条加测试。发出去时希望只保留「实现」和「测试」两条，可以在主题分支上整理最后三条提交。

```sh
git rebase -i HEAD~3
```

编辑器按**从旧到新**的顺序列出这三条提交。保留实际显示的哈希，把第二行开头的 `pick` 改成 `fixup` 后保存。下面是编辑后的示意。

```text
pick   a111111 add clock setup
fixup  b222222 handle missing clock
pick   c333333 add clock tests
```

| 动作 | 什么时候用 |
| --- | --- |
| `pick` | 保留这条提交。要调整顺序，可以移动整行，并检查后面的提交是否依赖它。 |
| `reword` | 改提交说明，保留代码。 |
| `edit` | 停在该提交。修改文件、暂存后执行 `git commit --amend`，再用 `git rebase --continue` 往下走。 |
| `squash` | 合进前一条提交，并在编辑器里整理合并后的说明。 |
| `fixup` | 合进前一条提交，使用前一条的说明。 |
| `drop` | 从新系列中移除这一整条提交。 |

`HEAD~3` 适用于上面这个线性分支，且三条提交之前还有一个基点。如果想整理从上游分出后的整个系列，可以把范围改成 `git rebase -i origin/main`。[Git 交互式变基文档](https://git-scm.com/docs/git-rebase#_interactive_mode)

### git rebase -i --autosquash

假设 reviewer 指出第一条补丁漏判了返回值，而你已经写到第五条。可以先在分支末尾做一个修正提交，并指定它属于哪一条补丁。下面的 `a111111` 要换成那条目标提交的实际哈希。

```sh
git add -p
git diff --staged
git commit --fixup=a111111
git rebase -i --autosquash origin/main
```

打开待办列表时，Git 已经把 `fixup!` 提交排到目标提交下面，并把动作改成了 `fixup`。核对位置后保存即可。目标提交要包含在这次变基的范围内。[git commit 的 fixup 选项](https://git-scm.com/docs/git-commit)

### git rebase --onto

假设 `topic` 分支从 `next` 分出来，自己的改动只有 D、E 两个提交。现在这两个提交依赖的功能已经进了 `master`，想把它们移到 `master` 上。

变基前的分支关系如下。

```text
A---B---C          master
     \
      N1---N2      next
            \
             D---E topic
```

把 `topic` 上属于自己的提交移到新基线，执行下面的命令。

```sh
git rebase --onto master next topic
```

这里 `master` 是新的起点，`next` 划出旧基线，`topic` 是要移动的分支。

执行后，D、E 的改动被重放成 D'、E' 两个新提交，`next` 仍指向 N2。

```text
A---B---C          master
     \   \
      \   D'---E'  topic
       N1---N2     next
```

### git rebase --continue、--skip 和 --abort

变基遇到冲突会停在某一条提交上。先看哪些文件有冲突，再看当前正在重放的补丁想解决什么问题。

```sh
git status
git rebase --show-current-patch
```

假设冲突出在 `README.md`。编辑文件，保留最终需要的内容并清理冲突标记，然后暂存解决结果，让 Git 继续处理后续提交。

```sh
git add -- README.md
git diff --staged
git rebase --continue
```

如果发现目标改动已经由上游完整实现，可以用 `git rebase --skip` 跳过**当前整条提交**。一条提交可能同时修改几个文件，决定跳过之前要看完整补丁。要是发现开头就选错了基线，变基还在进行时执行 `git rebase --abort`，就能回到开始前的分支位置。

### git rebase --exec

整理一组内核补丁时，最后一版能编译，系列中间的某一条却可能因为声明顺序不对而编不过。可以让 Git 在重放提交时逐条运行检查。下面假设项目已经配置好，平时用 `make` 构建。

```sh
git rebase -i --exec 'make' origin/main
```

某次 `make` 返回非零状态，变基会停在对应位置。修正代码后暂存，用 `git commit --amend --no-edit` 更新这条提交，手动再跑一次 `make`，通过后执行 `git rebase --continue`。其他项目可以把 `make` 换成自己的测试命令。

### git rebase 完成后怎么核对

回到第一个例子，`topic-before-rebase` 指向旧系列的末尾，`topic` 指向新系列。假设上游在原来的基础上向前推进，用下面两条命令分别看新分支的位置和每条补丁的变化。

```sh
git log --oneline --graph --decorate origin/main..topic
git range-diff origin/main..topic-before-rebase origin/main..topic
```

`range-diff` 里，`=` 表示配对的补丁等价，`!` 表示配对成功但内容或说明有变化，值得展开看。变基已经结束才发现弄错了，可以从保留的标签建一个分支，如 `git branch topic-original topic-before-rebase`。没有留标签时，先用 `git reflog show topic` 找到变基前的实际提交号，再从那里建分支。[git range-diff 官方文档](https://git-scm.com/docs/git-range-diff) · [git reflog 官方文档](https://git-scm.com/docs/git-reflog)

如果旧版本已经推到自己的远端主题分支，先确认没人基于旧历史继续开发。需要更新该远端分支时，`git push --force-with-lease origin topic` 会检查远端是否仍处于本地预期的位置。遇到拒绝，先检查远端新提交。多人共用的分支先协调再改写历史。[git rebase 官方文档](https://git-scm.com/docs/git-rebase) · [git push 官方文档](https://git-scm.com/docs/git-push)

## git format-patch

要把当前分支最近三个提交导出成邮件补丁，可以用下面这条命令。沿用原来的 `net-next` 例子，这里假设要原样重发第六版。

```sh
git format-patch -3 -v6 --cover-letter --subject-prefix='PATCH RESEND net-next'
```

- `-3` 取最近三个提交。
- `-v6` 标明这是第六版。
- `--cover-letter` 另外生成一封编号为 `0/3` 的封面信。

填好封面标题后，邮件主题可以写成 `[PATCH RESEND net-next v6 0/3] net: add support for an example device`。后面三封补丁依次编号为 `1/3`、`2/3` 和 `3/3`。

[git format-patch 官方文档](https://git-scm.com/docs/git-format-patch)

## git status

改完文件准备提交时，先看当前在哪个分支，以及哪些文件动过。

```sh
git status -sb
```

`-s` 使用短格式，`-b` 显示分支信息。文件名前面有两列状态，第一列表示暂存区的变化，第二列表示工作区的变化。

如果看到 `MM README.md`，说明上次暂存之后又改过这个文件。新建且尚未跟踪的文件显示为 `??`。

[git status 官方文档](https://git-scm.com/docs/git-status)

## git diff

同一个文件既有已暂存的改动，又有未暂存的改动时，可以分开看。

```sh
git diff -- README.md
git diff --staged -- README.md
```

- `git diff` 显示工作区相对暂存区的改动。
- `git diff --staged` 显示暂存区相对当前提交的改动。

想确认下一次普通 `git commit` 会提交哪些内容时，去掉末尾的路径，用 `git diff --staged` 检查全部已暂存的改动。

[git diff 官方文档](https://git-scm.com/docs/git-diff)

## git add

假设在 `README.md` 里改了安装步骤，顺手又修了另一段的错字。这两处可以分开提交，用 `-p` 按块选择。

```sh
git add -p -- README.md
```

看到安装步骤那一块时输入 `y`，看到错字那一块时输入 `n`。两处改动挨得近、被 Git 放进同一块时，可以按 `s` 尝试细分。

选完用 `git diff --staged` 看一眼，确认这次只暂存了安装步骤。

[git add 官方文档](https://git-scm.com/docs/git-add)

## git log

想查某个文件最近为什么改过，先列出提交，需要看每次具体改了哪几行，再加 `-p`。

```sh
git log --oneline -5 -- README.md
git log -p -2 -- README.md
```

第一条列出最近五条涉及 `README.md` 的提交，每条占一行。第二条只看最近两条，并展开各自的差异。

文件改过名字时，可以用 `git log --follow -- README.md` 沿旧文件名继续往前查。

[git log 官方文档](https://git-scm.com/docs/git-log)
