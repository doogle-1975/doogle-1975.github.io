"""Count words in the rendered article body, before applying the page template."""
import re
from html.parser import HTMLParser


HAN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\U00020000-\U0002fa1f\U00030000-\U0003347f]")
WORD = re.compile(r"[^\W_]+(?:[-_'’][^\W_]+)*")
BLOCKS = set("p div h1 h2 h3 h4 h5 h6 li blockquote td th br hr dl dt dd section".split())
SKIP = {"pre", "script", "style", "template"}


class ArticleText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.skip_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in SKIP:
            self.skip_depth += 1
        if tag in BLOCKS or tag in SKIP:
            self.parts.append(" ")

    def handle_endtag(self, tag):
        if tag in SKIP:
            self.skip_depth = max(0, self.skip_depth - 1)
        if tag in BLOCKS:
            self.parts.append(" ")

    def handle_data(self, data):
        if not self.skip_depth:
            self.parts.append(data)


def count_words(html):
    parser = ArticleText()
    parser.feed(html)
    parser.close()
    other_text, han_count = HAN.subn(" ", "".join(parser.parts))
    return han_count + len(WORD.findall(other_text))
