from django.contrib import messages
from django.contrib.auth import login as auth_login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import F, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import PostForm, apply_new_tags
from .models import BlogPost, Comment, Like, Tag


def home(request):
    """首页：搜索 + 置顶优先排序 + 每页 10 篇分页（任何人都可看）。"""
    posts = BlogPost.objects.order_by("-is_pinned", "-date_added", "-pk").prefetch_related("tags")
    q = request.GET.get("q", "").strip()          # 顶部搜索框关键词
    if q:
        # 搜索：标题或正文包含关键词（用 Q 组合 OR 条件）
        posts = posts.filter(Q(title__icontains=q) | Q(text__icontains=q))
    paginator = Paginator(posts, 10)              # 分页：每页 10 篇
    page_obj = paginator.get_page(request.GET.get("page"))
    context = {
        "posts": page_obj,
        "page_obj": page_obj,
        "q": q,                                    # 结果页保留关键词
        "total_count": BlogPost.objects.count(),   # 首页统计：全站文章总数
        "result_count": paginator.count,           # 当前搜索结果数（复用分页器计数，避免重复查询）
        "tags": Tag.objects.all().order_by("name"),
    }
    return render(request, "blogs/home.html", context)


def about(request):
    """关于我：静态介绍页（任何人都可看）。"""
    return render(request, "blogs/about.html")


def archive(request):
    """归档：按“年-月”分组列出全部文章（模板用 {% regroup %} 分组）。"""
    posts = BlogPost.objects.order_by("-date_added", "-pk")
    return render(request, "blogs/archive.html", {"posts": posts, "total_count": posts.count()})


def tag_posts(request, pk):
    """按标签筛选文章列表（任何人都可看，同样分页）。"""
    tag = get_object_or_404(Tag, pk=pk)
    posts = tag.posts.order_by("-is_pinned", "-date_added", "-pk").prefetch_related("tags")
    paginator = Paginator(posts, 10)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(
        request,
        "blogs/tag_posts.html",
        {"tag": tag, "posts": page_obj, "page_obj": page_obj, "total_count": posts.count()},
    )


def detail(request, pk):
    """文章详情：公开可读；每次访问阅读量 +1；展示 Markdown 正文、标签、配图、评论、点赞。"""
    post = get_object_or_404(BlogPost.objects.prefetch_related("tags"), pk=pk)
    # 阅读量 +1：用 F 表达式在数据库里自增，避免读-改-写覆盖
    BlogPost.objects.filter(pk=post.pk).update(view_count=F("view_count") + 1)
    post.refresh_from_db()
    comments = post.comments.select_related("owner").all()
    like_count = post.likes.count()
    liked = request.user.is_authenticated and post.likes.filter(user=request.user).exists()
    return render(
        request,
        "blogs/detail.html",
        {"post": post, "comments": comments, "like_count": like_count, "liked": liked},
    )


@login_required
@require_POST
def add_comment(request, pk):
    """发表评论：仅登录用户可发，POST 后重定向回详情页。"""
    post = get_object_or_404(BlogPost, pk=pk)
    if request.method == "POST":
        text = request.POST.get("text", "").strip()
        if text:
            Comment.objects.create(post=post, owner=request.user, text=text)
            messages.success(request, "评论发表成功。")
        else:
            messages.error(request, "评论内容不能为空。")
    return redirect("blogs:detail", pk=post.pk)


@login_required
@require_POST
def delete_comment(request, pk):
    """删除评论：只有评论作者本人可以删（服务端校验，不靠前端隐藏按钮）。"""
    comment = get_object_or_404(Comment, pk=pk)
    if comment.owner != request.user:
        raise PermissionDenied
    post_pk = comment.post_id
    if request.method == "POST":
        comment.delete()
        messages.success(request, "评论已删除。")
    return redirect("blogs:detail", pk=post_pk)


@login_required
@require_POST
def toggle_like(request, pk):
    """点赞 / 取消点赞：同一用户对同一篇文章只保留一条点赞记录。"""
    post = get_object_or_404(BlogPost, pk=pk)
    if request.method == "POST":
        like, created = Like.objects.get_or_create(post=post, user=request.user)
        if not created:
            like.delete()
    return redirect("blogs:detail", pk=post.pk)


@login_required
def new_post(request):
    """新增：POST 合法则保存一条新记录，owner = 当前登录用户。"""
    if request.method == "POST":
        form = PostForm(request.POST, request.FILES)
        if form.is_valid():
            post = form.save(commit=False)
            post.owner = request.user
            post.save()
            form.save_m2m()          # 保存标签（多对多关系）
            apply_new_tags(form, post)  # 自定义标签：自动创建并关联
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
        form = PostForm(request.POST, request.FILES, instance=post)   # instance=post：更新这一条
        if form.is_valid():
            post = form.save()
            apply_new_tags(form, post)  # 自定义标签：自动创建并关联
            return redirect("blogs:detail", pk=post.pk)
    else:
        form = PostForm(instance=post)      # GET：载入原值
    return render(request, "blogs/edit_post.html", {"form": form, "post": post})


def register(request):
    """注册：UserCreationForm，注册成功后自动登录并跳转首页。"""
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            auth_login(request, user)       # 注册成功 → 自动登录
            messages.success(request, f"欢迎加入，{user.username}！")
            return redirect("blogs:home")
    else:
        form = UserCreationForm()
    return render(request, "registration/register.html", {"form": form})
