# config.py
# 核心配置（仅需修改这里的内容，其他文件无需动）
USERNAME = "doogle-1975"

CONFIG = {
    # 个人信息
    "site_name": USERNAME,             # 网页名称（浏览器标签显示）
    "site_title": "doogle's blog",  # 左上角站名
    "profile_name": "doogle",
    "github_url": f"https://github.com/{USERNAME}",
    "profile_intro": "我是 doogle，主要关注 C/C++、Linux、高性能计算、FPGA、业余无线电。博客主要记录开发和折腾日常。",
    "posts_per_page": 10,
    "author": USERNAME,                # 作者名
    "copyright_year": "2026",         # 版权年份
    "footer_text": f"© 2026 {USERNAME}", # 页脚文案
    
    # 路径配置（无需修改）
    "posts_dir": "src/posts/",        # Markdown文章目录
    "templates_dir": "src/templates/",# HTML模板目录
    "static_dir": "src/static/",      # 静态资源目录
    "output_dir": "docs/"             # 生成的静态页面输出目录
}

# 旧文章链接由构建脚本生成同一篇文章的副本。
LEGACY_POSTS = {
    "为Linux贡献.html": "Linux_upstream.html",
    "linux主线工作流.html": "Linux_upstream.html",
}
