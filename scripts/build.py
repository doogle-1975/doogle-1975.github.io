#!/usr/bin/env python3
# scripts/build.py
import hashlib
import os
import shutil
from datetime import date
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote
import yaml
import markdown

from config import CONFIG, LEGACY_POSTS
from post_dates import PostDates
from word_count import count_words

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 工具函数：创建目录（不存在则创建）
def create_dir(path):
    if not os.path.exists(path):
        os.makedirs(path)

# 工具函数：读取文件内容
def read_file(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

# 工具函数：写入文件内容
def write_file(path, content):
    create_dir(os.path.dirname(path))  # 自动创建父目录
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

# 步骤1：复制静态资源（CSS）到输出目录
def copy_static_files(output_dir):
    shutil.copytree(CONFIG["static_dir"], os.path.join(output_dir, "static"))
    print("✅ 静态资源复制完成")

def asset_url(path):
    asset = Path(CONFIG["static_dir"]) / path
    version = hashlib.sha256(asset.read_bytes()).hexdigest()[:12]
    return f"static/{path}?v={version}"


def read_page_template(name):
    template = read_file(Path(CONFIG["templates_dir"]) / name)
    return (template.replace("{{ stylesheet }}", asset_url("css/style.css"))
            .replace("{{ favicon }}", asset_url("icons/favicon-512.png")))


def site_header(site_root):
    template = read_file(os.path.join(CONFIG["templates_dir"], "header.html"))
    return (template.strip().replace("{{ site_root }}", site_root)
            .replace("{{ site_title }}", escape(CONFIG["site_title"])))


def post_date(value, field, path):
    text = str(value)
    try:
        parsed = date.fromisoformat(text)
        if parsed.isoformat() == text:
            return text
    except ValueError:
        pass
    raise ValueError(f"{path}: {field} 应填写 YYYY-MM-DD 格式的日期")


# 步骤2：遍历所有Markdown文章，生成文章页 + 收集文章元信息
def process_all_posts(output_dir, dates):
    all_posts = []  # 存储所有文章的元信息（用于生成首页）
    post_template = read_page_template("post.html")
    posts_dir = CONFIG["posts_dir"]

    # 遍历posts目录下所有.md文件（包括子目录，若有）
    for root, _, files in os.walk(posts_dir):
        for file in files:
            if file.endswith(".md"):
                # 1. 读取并解析Markdown文件
                md_path = os.path.join(root, file)
                md_content = read_file(md_path)
                
                lines = md_content.splitlines(keepends=True)
                try:
                    if not lines or lines[0].strip() != "---":
                        raise ValueError("文章必须以 YAML 信息区开头")
                    end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
                    meta = yaml.safe_load("".join(lines[1:end]))
                except (ValueError, StopIteration, yaml.YAMLError) as error:
                    raise ValueError(f"{md_path}: 请检查 YAML 信息区及其中的日期") from error
                if not isinstance(meta, dict) or not isinstance(meta.get("title"), str) or not meta["title"].strip():
                    raise ValueError(f"{md_path}: 需要填写文章标题 title")
                md_body = "".join(lines[end + 1:]).strip("\n")
                published = post_date(meta.get("date"), "date", md_path)
                initial_date = post_date(meta.get("updated", published), "updated", md_path)
                if initial_date < published:
                    raise ValueError(f"{md_path}: updated 不能早于 date")
                source_path = Path(md_path)
                key = source_path.relative_to(posts_dir).as_posix()
                updated = dates.resolve(key, md_body, source_path, published, initial_date)
                update_note = ""
                if updated != published:
                    update_note = f' · 更新于 <time datetime="{updated}">{updated}</time>'

                # 2. Markdown转HTML（========== 核心修改：强化代码块解析 ==========）
                renderer = markdown.Markdown(
                    extensions=[
                        "fenced_code",  # 解析```包裹的代码块（核心）
                        "codehilite",   # 新增：代码语法高亮（依赖pygments）
                        "tables",       # 表格支持
                        "toc",          # 目录（可选）
                        "md_in_html"    # HTML混合MD
                    ],
                    # 新增：codehilite配置（适配你的样式风格）
                    extension_configs={
                        "toc": {"toc_depth": "2-2"} if meta.get("toc") is True else {},
                        "codehilite": {
                            "linenums": False,  # 不显示行号（和你的极简风格一致）
                            "guess_lang": True, # 自动识别代码语言（bash/python等）
                            "css_class": "highlight" # 统一高亮样式类名
                        }
                    }
                )
                
                html_content = renderer.convert(md_body)
                contents = ""
                if meta.get("toc") is True and renderer.toc_tokens:
                    contents = ('<nav class="article-toc" aria-label="章节目录">'
                                '<strong>章节目录</strong>' + renderer.toc + '</nav>\n')

                # 3. 生成文章页输出路径（保持原文件名，改后缀为.html）
                rel_path = os.path.relpath(md_path, posts_dir)  # 相对路径
                html_filename = rel_path.replace(".md", ".html")
                post_output_path = os.path.join(output_dir, "posts", html_filename)
                site_root = "../" * (html_filename.count(os.sep) + 1)
                
                # 4. 读取文章模板，替换变量
                final_html = post_template.replace("{{ site_name }}", CONFIG["site_name"]) \
                                          .replace("{{ header }}", site_header(site_root)) \
                                          .replace("{{ author }}", CONFIG["author"]) \
                                          .replace("{{ footer_text }}", CONFIG["footer_text"]) \
                                          .replace("{{ site_root }}", site_root) \
                                          .replace("{{ title }}", escape(meta["title"])) \
                                          .replace("{{ date }}", published) \
                                          .replace("{{ update_note }}", update_note) \
                                          .replace("{{ content }}", contents + html_content)
                
                # 5. 写入文章页HTML文件
                write_file(post_output_path, final_html)
                print(f"✅ 生成文章页：{meta['title']}")
                
                # 6. 收集文章元信息（用于首页）
                post_url = f"posts/{html_filename.replace(os.sep, '/')}"  # 相对于首页的文章路径
                all_posts.append({
                    "title": meta["title"],
                    "date": published,
                    "updated": updated,
                    "words": count_words(html_content),
                    "url": post_url
                })
    
    # 按日期倒序排序（最新文章在前）
    all_posts.sort(key=lambda post: post["url"])
    all_posts.sort(key=lambda post: post["date"], reverse=True)
    return all_posts

def index_path(page):
    return "index.html" if page == 1 else f"archive/page-{page}.html"


def pagination(page, total, site_root):
    if total == 1:
        return ""
    links = []
    if page > 1:
        links.append(f'<a href="{site_root}index.html">返回首页</a>')
        links.append(f'<a rel="prev" href="{site_root}{index_path(page - 1)}">上一页</a>')
    links.append(f'<span aria-current="page">第 {page} / {total} 页</span>')
    if page < total:
        links.append(f'<a rel="next" href="{site_root}{index_path(page + 1)}">下一页</a>')
    return '<nav class="pagination" aria-label="文章列表分页">' + " ".join(links) + '</nav>'


def generate_index(all_posts, output_dir):
    directory = Path(CONFIG["templates_dir"])
    template = read_page_template("index.html")
    item = read_file(directory / "post-item.html").strip()
    profile = (read_file(directory / "profile.html").strip()
               .replace("{{ github_url }}", escape(CONFIG["github_url"]))
               .replace("{{ profile_name }}", escape(CONFIG["profile_name"]))
               .replace("{{ profile_intro }}", escape(CONFIG["profile_intro"])))
    size = CONFIG["posts_per_page"]
    if type(size) is not int or size < 1:
        raise ValueError("posts_per_page 必须是正整数")
    total = max(1, (len(all_posts) + size - 1) // size)
    for page in range(1, total + 1):
        root = "" if page == 1 else "../"
        start = (page - 1) * size
        items = []
        for post in all_posts[start:start + size]:
            items.append(item.replace("{{ url }}", root + quote(post["url"]))
                         .replace("{{ date }}", post["date"])
                         .replace("{{ updated }}", post["updated"])
                         .replace("{{ words }}", str(post["words"]))
                         .replace("{{ title }}", escape(post["title"])))
        title = CONFIG["site_title"]
        if page > 1:
            title = f"文章列表 · 第 {page} 页 · {title}"
        html = (template.replace("{{ page_title }}", escape(title, quote=False))
                .replace("{{ site_root }}", root)
                .replace("{{ header }}", site_header(root))
                .replace("{{ profile }}", profile if page == 1 else "")
                .replace("{{ heading }}", "h2" if page == 1 else "h1")
                .replace("{{ pagination }}", pagination(page, total, root))
                .replace("{{ footer_text }}", escape(CONFIG["footer_text"]))
                .replace("{{ post_list }}", "\n".join(items)))
        html = "\n".join(line.rstrip() for line in html.split("\n"))
        write_file(os.path.join(output_dir, index_path(page)), html)
    print(f"✅ 生成 {total} 页文章列表")


def publish(output_dir, destination):
    create_dir(destination)
    shutil.copy2(os.path.join(output_dir, "index.html"), destination)
    for name in ("posts", "static"):
        target = os.path.join(destination, name)
        if os.path.isdir(target):
            shutil.rmtree(target)
        shutil.copytree(os.path.join(output_dir, name), target)

    archive = Path(destination) / "archive"
    generated = Path(output_dir) / "archive"
    new_pages = {p.name for p in generated.glob("page-*.html")}
    if new_pages:
        archive.mkdir(exist_ok=True)
    for name in new_pages:
        shutil.copy2(generated / name, archive / name)
    for path in archive.glob("page-*.html"):
        if path.stem.removeprefix("page-").isdigit() and path.name not in new_pages:
            path.unlink()


if __name__ == "__main__":
    os.chdir(project_root)
    with TemporaryDirectory() as output_dir:
        os.makedirs(os.path.join(output_dir, "posts"))
        copy_static_files(output_dir)
        dates = PostDates()
        all_posts = process_all_posts(output_dir, dates)
        generate_index(all_posts, output_dir)
        for old_name, current_name in LEGACY_POSTS.items():
            shutil.copyfile(
                os.path.join(output_dir, "posts", current_name),
                os.path.join(output_dir, "posts", old_name),
            )
        publish(output_dir, CONFIG["output_dir"])
        publish(output_dir, project_root)
        dates.save()
    print("🎉 博客构建完成，已生成根目录和 docs/ 两份发布文件")
