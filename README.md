# Blog of doogle-1975

[访问博客](https://doogle-1975.github.io/)

仓库内的 Python 静态站点生成器读取 Markdown，使用模板和样式生成 HTML，由 GitHub Pages 提供访问。源码集中在 `src/`，生成器同步维护根目录和 `docs/` 两份发布文件。

## 本地写作

首次使用时，在 Python 虚拟环境中运行 `python3 -m pip install Markdown PyYAML Pygments`。在仓库根目录可以运行以下命令。

```sh
python3 scripts/blog.py new "在 QEMU 中查看内核日志" --name qemu-kernel-log
python3 scripts/blog.py preview
```

第一条命令会创建 `src/posts/qemu-kernel-log.md`，填好标题和当天的首发日期，保留已有的同名文件。第二条命令启动本地预览。打开终端中的地址，编辑 Markdown、模板或样式后保存，在浏览器中刷新即可重新构建。构建报错时，终端会显示原因，修正后可以再次刷新。单独构建一遍可运行 `python3 scripts/build.py`。

## 写作和维护

每篇文章对应 `src/posts/` 下的一个 Markdown 文件。在文件开头填写标题和首发日期。例如：

```yaml
---
title: 在 QEMU 中查看内核日志
date: 2026-01-24
---
```

- **新文章**只需填写 `title` 和 `date`。首次发布时，首页使用首发日期作为更新日期。
- **修改正文**后保存并刷新预览，或运行构建。生成器比较 YAML 信息区之后的 Markdown 正文，正文有变化时采用本机时区的文件修改日。只改标题、字体、模板或重复构建会沿用已记录的日期。撤销到当前提交中的正文，也会恢复那一版的日期。
- **日期记录**保存在 `src/post-dates.json`，由构建器生成。请随文章、生成页面一起提交，让新检出和后续构建沿用同一日期。首次收录取首发日期；导入已有历史修订日期的文章时，可以在首次构建前填写 `updated`。
- **站名、个人介绍和分页**由 `scripts/config.py` 的 `site_title`、`profile_name`、`profile_intro` 和 `posts_per_page` 控制。首页展示介绍和第一页文章，后续列表页由构建器生成在 `archive/`。所有页面共用 `src/templates/header.html` 的左上角首页链接。
- **首页**按首发日期从新到旧排列，同一天按文章路径排列。标题后自动显示「发布日期 · 更新于 实际更新日期 · N words」。统计正文时每个汉字计一字，英文单词或连续数字计一词，包含行内代码，跳过整段代码块。文章页保留首发日期，有后续修订时也显示更新日期。
- **长文目录**在文章头部设置 `toc: true` 即可启用。目录链接由 Markdown 二级标题（`##`）自动生成。
- **文章链接**由文件路径生成。改标题可直接编辑 `title`；若必须更改文件名，请在 `scripts/config.py` 的 `LEGACY_POSTS` 中保留原地址，并在构建后测试旧链接。

文字排版统一在 `src/static/css/style.css` 中维护。正文和标题优先使用 Goudy。行内代码沿用正文字体，配淡暖灰底。文章标题、章节目录和行内代码中的 ASCII 短横线（`-`）用 JetBrains Mono 显示为水平笔画，代码块整段使用 JetBrains Mono。首页和文章页的结构在 `src/templates/` 中维护，其中 `post-item.html` 控制单条文章链接和更新日期。

确认预览效果后，将源文件和自动生成的变更一起提交。发布沿用当前 Pages 分支设置。

## 隐私检查

在新检出的仓库中配置公开署名，并启用仓库自带的 Git hooks。

```sh
git config --local user.name doogle-1975
git config --local user.email 101008927+doogle-1975@users.noreply.github.com
git config --local core.hooksPath scripts/git-hooks
```

提交前会检查暂存内容和署名，推送前会检查待推送分支的历史。也可以手动运行
`python3 scripts/check_privacy.py HEAD`。GitHub Actions 会再次检查发往 `main` 的提交。

写文章时使用示例身份、相对路径或 `$HOME`。发布邮件、补丁或截图前，另行检查它们是否
会关联到私人身份。
