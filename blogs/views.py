from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

from .models import BlogPost
from .forms import PostForm


def home(request):
    """首页：按日期倒序列出全部文章（任何人都可看）。"""
    posts = BlogPost.objects.order_by("-date_added", "-pk")
    return render(request, "blogs/home.html", {"posts": posts})


def detail(request, pk):
    """文章详情：公开可读；不存在返回 404。"""
    post = get_object_or_404(BlogPost, pk=pk)
    return render(request, "blogs/detail.html", {"post": post})


@login_required
def new_post(request):
    """新增：POST 合法则保存一条新记录，owner = 当前登录用户。"""
    if request.method == "POST":
        form = PostForm(request.POST)
        if form.is_valid():
            post = form.save(commit=False)
            post.owner = request.user
            post.save()
            return redirect("blogs:detail", pk=post.pk)
    else:
        form = PostForm()
    return render(request, "blogs/new_post.html", {"form": form})


@login_required
def edit_post(request, pk):
    """编辑：先核对作者身份，再处理表单；只更新同一条记录。"""
    post = get_object_or_404(BlogPost, pk=pk)
    if post.owner != request.user:          # 处理表单之前检查所有权
        raise PermissionDenied              # → 403，拒绝非作者
    if request.method == "POST":
        form = PostForm(request.POST, instance=post)   # instance=post：更新这一条
        if form.is_valid():
            form.save()
            return redirect("blogs:detail", pk=post.pk)
    else:
        form = PostForm(instance=post)      # GET：载入原值
    return render(request, "blogs/edit_post.html", {"form": form, "post": post})
