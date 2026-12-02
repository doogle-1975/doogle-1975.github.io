#!/usr/bin/env python3
# scripts/build.py
import os
import shutil
from tempfile import TemporaryDirectory
import yaml
import markdown

from config import CONFIG, LEGACY_POSTS

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 工具函数：创建目录（不存在则创建）
def create_dir(path):
    if not os.path.exists(path):
        os.makedirs(path)

# 工具函数：读取文件内容
def read_file(path):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    return ""

# 工具函数：写入文件内容
def write_file(path, content):
    create_dir(os.path.dirname(path))  # 自动创建父目录
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

# 步骤1：复制静态资源（CSS）到输出目录
def copy_static_files(output_dir):
    shutil.copytree(CONFIG["static_dir"], os.path.join(output_dir, "static"))
    print("✅ 静态资源复制完成")

# 步骤2：遍历所有Markdown文章，生成文章页 + 收集文章元信息
def process_all_posts(output_dir):
    all_posts = []  # 存储所有文章的元信息（用于生成首页）
    posts_dir = CONFIG["posts_dir"]

    # 遍历posts目录下所有.md文件（包括子目录，若有）
    for root, _, files in os.walk(posts_dir):
        for file in files:
            if file.endswith(".md"):
                # 1. 读取并解析Markdown文件
                md_path = os.path.join(root, file)
                md_content = read_file(md_path)
                
                # 分割YAML元信息和文章正文
                try:
                    meta_str, md_body = md_content.split("---", 2)[1], md_content.split("---", 2)[2].strip()
                    meta = yaml.safe_load(meta_str)
                except IndexError:
                    print(f"⚠️ 文章 {file} 缺少YAML元信息，跳过")
                    continue
                
                # 补全默认值（避免元信息缺失报错）
                meta["title"] = meta.get("title", "无标题")
                meta["date"] = str(meta.get("date", "无日期"))  # 强制转字符串
                meta["slug"] = meta.get("slug", file.replace(".md", ""))  # 文章唯一标识
                
                # 2. Markdown转HTML（========== 核心修改：强化代码块解析 ==========）
                html_content = markdown.markdown(
                    md_body,
                    extensions=[
                        "fenced_code",  # 解析```包裹的代码块（核心）
                        "codehilite",   # 新增：代码语法高亮（依赖pygments）
                        "tables",       # 表格支持
                        "toc",          # 目录（可选）
                        "md_in_html"    # HTML混合MD
                    ],
                    # 新增：codehilite配置（适配你的样式风格）
                    extension_configs={
                        "codehilite": {
                            "linenums": False,  # 不显示行号（和你的极简风格一致）
                            "guess_lang": True, # 自动识别代码语言（bash/python等）
                            "css_class": "highlight" # 统一高亮样式类名
                        }
                    }
                )
                
                # 3. 生成文章页输出路径（保持原文件名，改后缀为.html）
                rel_path = os.path.relpath(md_path, posts_dir)  # 相对路径
                html_filename = rel_path.replace(".md", ".html")
                post_output_path = os.path.join(output_dir, "posts", html_filename)
                site_root = "../" * (html_filename.count(os.sep) + 1)
                
                # 4. 读取文章模板，替换变量
                post_template = read_file(os.path.join(CONFIG["templates_dir"], "post.html"))
                final_html = post_template.replace("{{ site_name }}", CONFIG["site_name"]) \
                                          .replace("{{ site_title }}", CONFIG["site_title"]) \
                                          .replace("{{ author }}", CONFIG["author"]) \
                                          .replace("{{ footer_text }}", CONFIG["footer_text"]) \
                                          .replace("{{ site_root }}", site_root) \
                                          .replace("{{ title }}", meta["title"]) \
                                          .replace("{{ date }}", meta["date"]) \
                                          .replace("{{ content }}", html_content)
                
                # 5. 写入文章页HTML文件
                write_file(post_output_path, final_html)
                print(f"✅ 生成文章页：{meta['title']}")
                
                # 6. 收集文章元信息（用于首页）
                post_url = f"posts/{html_filename.replace(os.sep, '/')}"  # 相对于首页的文章路径
                all_posts.append({
                    "title": meta["title"],
                    "date": meta["date"],
                    "url": post_url
                })
    
    # 按日期倒序排序（最新文章在前）
    all_posts.sort(key=lambda x: x["date"], reverse=True)
    return all_posts

# 步骤3：生成首页（自动列出所有文章）
def generate_index(all_posts, output_dir):
    index_template = read_file(os.path.join(CONFIG["templates_dir"], "index.html"))
    
    # 自动生成文章列表HTML
    post_list_html = ""
    for post in all_posts:
        post_list_html += f"""
        <li class="post-item">
            <a href="{post['url']}" class="post-link">{post['title']}</a>
            <span class="post-date">{post['date']}</span>
        </li>
        """
    
    # 替换首页模板变量
    final_html = index_template.replace("{{ site_name }}", CONFIG["site_name"]) \
                              .replace("{{ site_title }}", CONFIG["site_title"]) \
                              .replace("{{ author }}", CONFIG["author"]) \
                              .replace("{{ footer_text }}", CONFIG["footer_text"]) \
                              .replace("{{ post_list }}", post_list_html)
    
    # 写入首页HTML文件
    index_output_path = os.path.join(output_dir, "index.html")
    write_file(index_output_path, "\n".join(line.rstrip() for line in final_html.split("\n")))
    print("✅ 首页生成完成")

def publish(output_dir, destination):
    create_dir(destination)
    shutil.copy2(os.path.join(output_dir, "index.html"), destination)
    for name in ("posts", "static"):
        target = os.path.join(destination, name)
        if os.path.isdir(target):
            shutil.rmtree(target)
        shutil.copytree(os.path.join(output_dir, name), target)


if __name__ == "__main__":
    os.chdir(project_root)
    with TemporaryDirectory() as output_dir:
        os.makedirs(os.path.join(output_dir, "posts"))
        copy_static_files(output_dir)
        all_posts = process_all_posts(output_dir)
        generate_index(all_posts, output_dir)
        for old_name, current_name in LEGACY_POSTS.items():
            shutil.copyfile(
                os.path.join(output_dir, "posts", current_name),
                os.path.join(output_dir, "posts", old_name),
            )
        publish(output_dir, CONFIG["output_dir"])
        publish(output_dir, project_root)
    print("🎉 博客构建完成，已生成根目录和 docs/ 两份发布文件")
