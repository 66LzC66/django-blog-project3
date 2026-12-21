from django import forms

from .models import BlogPost


class PostForm(forms.ModelForm):
    class Meta:
        model = BlogPost
        # owner 不在表单里，由服务端从 request.user 取；
        # tags / image / is_pinned 是加分功能新增的字段
        fields = ["title", "text", "tags", "image", "is_pinned"]
        widgets = {
            "text": forms.Textarea(
                attrs={
                    "rows": 14,
                    "placeholder": "正文支持 Markdown：## 小标题、**加粗**、- 列表、`代码`、[链接](https://example.com)",
                }
            ),
            "tags": forms.CheckboxSelectMultiple,
        }
