"""博客自定义模板过滤器。"""
import markdown as md
import nh3
from django import template

register = template.Library()

# 允许 Markdown 生成的常见安全标签与属性（见 nh3 文档）
ALLOWED_TAGS = {
    "p", "br", "hr",
    "h1", "h2", "h3", "h4", "h5", "h6",
    "a", "ul", "ol", "li",
    "strong", "em", "del", "ins", "sup", "sub",
    "code", "pre", "blockquote",
    "table", "thead", "tbody", "tr", "th", "td",
    "img",
}

ALLOWED_ATTRIBUTES = {
    "a": {"href", "title"},
    "img": {"src", "alt", "title"},
    "th": {"colspan", "rowspan"},
    "td": {"colspan", "rowspan"},
    "code": {"class"},
}


@register.filter(name="markdown")
def markdown_filter(value):
    """把 Markdown 文本渲染成 HTML，并过滤脚本等危险内容（模板里配合 |safe 使用）。"""
    html = md.markdown(
        value or "",
        extensions=["extra", "sane_lists", "nl2br"],
    )
    return nh3.clean(html, tags=ALLOWED_TAGS, attributes=ALLOWED_ATTRIBUTES)
