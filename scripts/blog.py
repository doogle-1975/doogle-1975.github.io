"""本地写作与预览入口。"""
import argparse
from datetime import date
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import subprocess
import sys
from threading import Lock

import yaml

from config import CONFIG

ROOT = Path(__file__).resolve().parents[1]


def new_post(title, filename):
    title = title.strip()
    name = (filename or title).strip()
    if not title or not name or name in {".", ".."} or any(c in name for c in '/\\\0'):
        raise ValueError("请填写标题，并用 --name 指定不含路径分隔符的文章文件名")
    if not name.endswith(".md"):
        name += ".md"
    path = ROOT / CONFIG["posts_dir"] / name
    metadata = yaml.safe_dump({"title": title, "date": date.today()},
                              allow_unicode=True, sort_keys=False)
    with path.open("x", encoding="utf-8") as article:
        article.write(f"---\n{metadata}---\n\n")
    print(path)


def source_version():
    files = list((ROOT / "scripts").glob("*.py"))
    files.extend(p for p in (ROOT / "src").rglob("*") if p.is_file())
    version = {}
    for path in files:
        stat = path.stat()
        version[path] = (stat.st_mtime_ns, stat.st_size)
    return version


def preview(port):
    last_build = None
    lock = Lock()

    def rebuild():
        nonlocal last_build
        version = source_version()
        if version != last_build:
            subprocess.run([sys.executable, str(ROOT / "scripts/build.py")], check=True)
            last_build = version

    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=ROOT / CONFIG["output_dir"], **kwargs)

        def end_headers(self):
            self.send_header("Cache-Control", "no-store")
            super().end_headers()

        def serve(self, method):
            with lock:
                try:
                    rebuild()
                except (OSError, subprocess.CalledProcessError):
                    self.send_error(503, "Build failed. Check the terminal, then refresh.")
                    return
                if "If-Modified-Since" in self.headers:
                    del self.headers["If-Modified-Since"]
                method()

        def do_GET(self):
            self.serve(super().do_GET)

        def do_HEAD(self):
            self.serve(super().do_HEAD)

    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        print(f"本地预览 http://127.0.0.1:{server.server_port}/ （保存后刷新）", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    new = commands.add_parser("new", help="创建 Markdown 文章，自动填写首发日期")
    new.add_argument("title", help="文章标题")
    new.add_argument("--name", help="指定文件名，默认使用标题")
    serve = commands.add_parser("preview", help="本地预览，刷新时自动构建变更")
    serve.add_argument("--port", type=int, default=8766)
    args = parser.parse_args()
    if args.command == "new":
        try:
            new_post(args.title, args.name)
        except (ValueError, OSError) as error:
            parser.exit(1, f"{error}\n")
    else:
        preview(args.port)
