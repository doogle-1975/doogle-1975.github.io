# Blog of doogle-1975

[访问博客](https://doogle-1975.github.io/)

文章源文件在 `src/posts/`。激活 Python 虚拟环境后，运行以下命令。脚本会同时生成根目录和 `docs/` 下的首页、文章和静态资源，适用于 GitHub Pages 的两种发布目录。

```sh
python3 -m pip install Markdown PyYAML Pygments
python3 scripts/build.py
```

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
