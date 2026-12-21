import re

from django import forms

from .models import BlogPost, Tag


class PostForm(forms.ModelForm):
    # 自定义标签：勾选已有标签之外，还可以直接输入新标签名（多个用逗号 / 顿号 / 空格分隔）
    new_tags = forms.CharField(
        label="自定义标签",
        required=False,
        max_length=200,
        widget=forms.TextInput(
            attrs={"placeholder": "输入新标签，多个用逗号或空格分隔，例如：旅行, 摄影"}
        ),
        help_text="可以勾选上面的已有标签，也可以在这里输入新标签；多个标签用逗号、顿号或空格分隔。",
    )

    class Meta:
        model = BlogPost
        # owner 不在表单里，由服务端从 request.user 取；
        # tags / new_tags / image / is_pinned 是加分功能新增的字段
        fields = ["title", "text", "tags", "new_tags", "image", "is_pinned"]
        widgets = {
            "text": forms.Textarea(
                attrs={
                    "rows": 14,
                    "placeholder": "正文支持 Markdown：## 小标题、**加粗**、- 列表、`代码`、[链接](https://example.com)",
                }
            ),
            "tags": forms.CheckboxSelectMultiple,
        }

    def clean_new_tags(self):
        """拆分输入：去空、去重，单个标签不超过 50 个字符；返回逗号拼接的规范字符串。"""
        raw = self.cleaned_data.get("new_tags", "") or ""
        names = []
        for name in re.split(r"[,，、;；\s]+", raw):
            name = name.strip()
            if not name:
                continue
            if len(name) > 50:
                raise forms.ValidationError(f"单个标签不能超过 50 个字符：“{name[:20]}…”")
            if name not in names:
                names.append(name)
        return ",".join(names)


def apply_new_tags(form, post):
    """把表单中填写的自定义标签逐个 get_or_create，并关联到文章上。"""
    names = [n for n in (form.cleaned_data.get("new_tags") or "").split(",") if n]
    for name in names:
        tag, _ = Tag.objects.get_or_create(name=name)
        post.tags.add(tag)
