"""博客自定义模板过滤器。"""
import markdown as md
from django import template

register = template.Library()


@register.filter(name="markdown")
def markdown_filter(value):
    """把 Markdown 文本渲染成 HTML（模板里配合 |safe 使用）。"""
    return md.markdown(
        value or "",
        extensions=["extra", "sane_lists", "nl2br"],
    )
