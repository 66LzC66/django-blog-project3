# 个人博客（Django 5.2）

一个用 Django 搭建的个人博客（站点名：**lzc 的个人博客**，页面带渐变背景与卡片式装饰）：
- 首页有个人介绍，任何人都能阅读全部文章；
- 作者可以发布新文章、修改自己的文章，**每篇文章只能由它的作者修改**；
- 在「项目三」基础功能之上，还实现了标签、分页、搜索、归档、RSS、Markdown 排版、图片上传、评论、点赞、注册、阅读量统计等加分功能（详见下文「加分功能」）；
- 演示数据可通过 `python manage.py loaddata demo` 一键导入（`fixtures/demo.json`）。

## 环境要求

- Python 3.10 及以上（开发环境：Windows + Python 3.14.7）
- Django 5.2.x（本项目使用 5.2.20）
- Markdown（渲染文章正文，本项目使用 3.11.4）
- Pillow（处理上传的文章配图，本项目使用 13.0.0）
- WhiteNoise（生产环境提供静态文件，`whitenoise>=6.6`，本项目使用 6.12.0）
- nh3（Markdown 渲染后的 HTML 消毒，过滤 `<script>` 等危险内容，`nh3>=0.2`，本项目使用 0.3.8）
- coverage（可选，仅用于本地统计测试覆盖率，本项目使用 7.18.0，不写入 requirements.txt）
- 数据库：SQLite（Django 自带，无需额外安装）

## 安装与运行

```powershell
# 1. 创建并激活虚拟环境
py -m venv .venv
.\.venv\Scripts\Activate.ps1        # 激活报错时先执行：Set-ExecutionPolicy -Scope Process RemoteSigned

# 2. 安装依赖
python -m pip install -r requirements.txt

# 3. 迁移数据库（首次运行必须执行）
python manage.py migrate

# 4. 启动开发服务器
python manage.py runserver
```

浏览器打开 <http://127.0.0.1:8000/> 即可访问。

`manage.py` 默认使用开发配置 `Blog.settings.dev`（`DEBUG=True`）；
生产配置为 `Blog.settings.prod`，用法见下文「部署到 PythonAnywhere」与「本地以生产配置冒烟」。

## 演示数据

`db.sqlite3` 数据库文件不再纳入版本跟踪（本地保留、不提交）。新环境用 `python manage.py migrate` + `python manage.py loaddata fixtures/demo.json` 恢复演示数据，其中包含**三个账号 + 13 篇文章（含标签、评论、点赞、一篇带配图）**，克隆后按上面步骤迁移、导入、启动即可演示：

| 账号 | 密码 | 角色 |
|---|---|---|
| `admin` | `blogdemo2026` | 超级用户（管理后台） |
| `lzc` | `lzc2026pw` | 超级用户（博主本人，拥有管理后台权限，示例文章作者） |
| `kai` | `kai2026pw` | 普通用户（用于演示权限拒绝 / 评论 / 点赞） |

**从头重建演示数据**，推荐用 fixture 一键导入：

```powershell
python manage.py migrate
python manage.py loaddata demo     # 从 fixtures/demo.json 导入 3 个用户 + 13 篇文章 + 标签/评论/点赞
```

`fixtures/demo.json` 已在全新空库上验证可成功导入 36 个对象（含三个账号与 lzc 的演示密码）。也可以手动重建：

```powershell
python manage.py migrate
python manage.py createsuperuser     # 按提示输入管理员账号密码
```

然后在 <http://127.0.0.1:8000/admin/> 用超级用户登录：

1. 在 **Users** 中添加两个普通用户 `lzc`、`kai`（普通密码即可）；
2. 在 **Blog posts** 中添加文章，Author 分别选 `lzc` 和 `kai`；
3. 在 **Tags** 中添加标签（学习笔记 / 读书心得 / 生活随笔 / 技术 / 校园），并在文章里勾选；
4. 上传的配图保存在 `media/posts/images/`（开发环境由 Django 自动提供访问）。

## 功能与路径

| 动作 | 路径 | 方法 | 允许谁 |
|---|---|---|---|
| 首页（个人介绍 + 文章列表，支持 `?q=` 搜索与 `?page=` 分页，置顶文章在最前） | `/` | GET | 任何人 |
| 关于我 | `/about/` | GET | 任何人 |
| 文章归档（按年月分组） | `/archive/` | GET | 任何人 |
| RSS 订阅（最新 20 篇） | `/rss/` | GET | 任何人 |
| 按标签筛选文章 | `/tags/<id>/` | GET | 任何人 |
| 阅读文章全文（Markdown 渲染、阅读量 +1、评论列表、点赞数） | `/posts/<id>/` | GET | 任何人 |
| 注册（成功后自动登录） | `/accounts/register/` | GET/POST | 游客 |
| 写新文章（可勾选标签、上传配图、设置置顶） | `/posts/new/` | GET/POST | 登录用户 |
| 编辑文章 | `/posts/<id>/edit/` | GET/POST | 仅文章作者 |
| 发表评论 | `/posts/<id>/comment/` | POST | 登录用户 |
| 删除评论 | `/comments/<id>/delete/` | POST | 仅评论作者 |
| 点赞 / 取消点赞（切换） | `/posts/<id>/like/` | POST | 登录用户 |
| 登录 | `/accounts/login/` | GET/POST | — |
| 退出登录 | `/accounts/logout/` | POST | 登录用户 |
| 管理后台 | `/admin/` | GET | 超级用户 |

所有会修改数据的操作都用 **POST + CSRF 校验**；权限判断都在视图里完成（未登录跳转登录、非作者返回 403）。

## 加分功能（18 项）

| # | 功能 | 实现要点 | 页面/入口 |
|---|---|---|---|
| 1 | 标签（支持自定义） | `Tag` 模型 + `BlogPost.tags` 多对多；写/编辑文章时既可勾选已有标签，也可在「自定义标签」输入框直接输入新标签（逗号、顿号或空格分隔），保存时自动创建并关联；详情页显示标签，点击进入筛选页 | `/tags/<id>/`、详情页、写文章表单 |
| 2 | 分页 | `Paginator` 每页 10 篇，页码保留当前搜索词；13 篇演示文章 → 2 页 | 首页底部 |
| 3 | 关于我 | 简单静态介绍页 | `/about/` |
| 4 | 文章摘要 | 列表只显示正文前 120 字（`truncatechars`） | 首页卡片 |
| 5 | 置顶 | `BlogPost.is_pinned`，排序 `-is_pinned, -date_added` | 首页、标签页 |
| 6 | 文章统计 | 首页显示「共 N 篇文章」，搜索时显示命中数 | 首页 |
| 7 | 空状态 | 没有文章 / 搜索无结果时给出友好提示 | 首页、标签页 |
| 8 | 日期格式 | 统一 `Y-m-d H:i`，配合 `TIME_ZONE="Asia/Shanghai"` | 列表、详情、评论 |
| 9 | 注册 | `UserCreationForm`，成功后自动登录并回首页 | `/accounts/register/` |
| 10 | 评论 | `Comment` 模型；登录后可评论，仅评论作者可删 | 详情页底部 |
| 11 | 点赞 | `Like` 模型 + `UniqueConstraint`，同一个用户对同一篇只能赞一次，可再次点击取消 | 详情页 |
| 12 | 搜索 | 按标题或正文关键字（`icontains`）搜索，输入框保留关键字 | `/?q=关键字` |
| 13 | Markdown | 正文用 `markdown` 库渲染（extra / sane_lists / nl2br），模板中 `|safe` | 文章详情 |
| 14 | 图片上传（含首页缩略图） | `ImageField`（依赖 Pillow），表单 `enctype="multipart/form-data"`，保存在 `media/posts/images/`；首页 / 标签页文章卡片显示 200×120 缩略图（`object-fit: cover`），详情页显示原图 | 新增/编辑表单、首页卡片、详情页 |
| 15 | 阅读量 | 每次打开详情页 `view_count + 1`（`F()` 表达式），列表和详情都显示 | 首页、详情页 |
| 16 | 归档 | 按「年-月」分组列出所有文章及其链接 | `/archive/` |
| 17 | RSS | `LatestEntriesFeed(Feed)`，最新 20 篇，标准 XML | `/rss/` |
| 18 | 部署说明 | 见下文「部署到 PythonAnywhere」 | README |

每个功能的「页面 → 数据 → 权限 → 请求流程 → 截图」素材见 [报告素材-加分功能.md](报告素材-加分功能.md)，对应截图在 `证据截图/加分功能/`。

## 权限演示流程（验收场景）

1. **游客**：打开首页，可看到个人介绍和全部文章；点标题可看全文；
   直接访问 `/posts/new/` 会被重定向到登录页（302）；在文章页点「写评论」会跳转登录。
2. **lzc 登录**：点右上角「写文章」发布一篇（可加标签、配图、置顶），首页文章数 +1，作者为 lzc；
   打开自己的文章 →「编辑这篇文章」→ 改标题保存 → 同一篇文章显示新标题（总数不变）；
   在自己的评论下方可以看到「删除」按钮，别人的评论没有。
3. **kai 登录**：访问 lzc 文章的编辑页 → **403 拒绝**，原标题不变；
   在 lzc 的文章下评论、点赞、取消点赞，均正常生效。

权限判断在**服务端视图**中完成：`edit_post` 在处理表单之前检查
`post.owner != request.user`，不满足则 `raise PermissionDenied`；
`delete_comment` 同样只允许评论作者删除，且全部写操作只接受 POST。

## 运行测试

```powershell
python manage.py test
```

`blogs/tests.py` 共 **47 个测试**：原有 14 个（公开阅读、登录要求、新增/编辑表单、所有权判断、排序与 404）+ 新增 29 个（标签与自定义标签、分页、关于我、摘要、置顶、统计、空状态、日期格式、注册自动登录、评论、点赞唯一性、搜索、Markdown、图片上传与首页缩略图、阅读量、归档、RSS）+ 本次补充 4 个（新增评论 / 删除评论 / 点赞三个视图仅接受 POST，GET 返回 405；Markdown 消毒过滤 `<script>`）。

覆盖率统计（可选，需要先 `pip install coverage`）：

```powershell
python -m coverage run --source=blogs manage.py test
python -m coverage report -m
```

本项目实测 **47 个测试全部通过**，`blogs/` 应用语句覆盖率 **TOTAL 99%**（546 条语句，7 条未覆盖），明细截图见 `证据截图/补充测试与覆盖率.png`。

## 部署到 PythonAnywhere（加分功能 18）

1. 在 PythonAnywhere 的 **Files** 里打开 Bash 控制台，克隆仓库：
   ```bash
   git clone https://github.com/66LzC66/django-blog-project3.git
   cd django-blog-project3
   ```
2. 创建虚拟环境并安装依赖（PythonAnywhere 自带 Python 3.10+）：
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
3. 在 **Web** 页新建一个 Web App：选择 **Manual configuration** + **Python 3.10**（或更高）；
   在 **Virtualenv** 一栏填 `/home/<你的用户名>/django-blog-project3/.venv`。
4. 打开 Web 页里的 **WSGI configuration file**，改成：
   ```python
   import os
   import sys

   path = "/home/<你的用户名>/django-blog-project3"
   if path not in sys.path:
       sys.path.append(path)

   os.environ["DJANGO_SETTINGS_MODULE"] = "Blog.settings.prod"
   os.environ["DJANGO_SECRET_KEY"] = "<生产密钥，随机 50 位以上>"
   os.environ["DJANGO_ALLOWED_HOSTS"] = "<你的用户名>.pythonanywhere.com"

   from django.core.wsgi import get_wsgi_application
   application = get_wsgi_application()
   ```
5. 在项目目录的 Bash 控制台执行迁移并收集静态文件：
   ```bash
   python manage.py migrate
   python manage.py collectstatic --noinput --settings=Blog.settings.prod
   ```
6. 注意：
   - 生产配置 `Blog.settings.prod` 已设置 `DEBUG=False`；`DJANGO_SECRET_KEY` 与 `DJANGO_ALLOWED_HOSTS` 是必填环境变量，缺失会直接报错；
   - PythonAnywhere 使用 HTTPS，生产配置默认开启 HTTPS 安全项（`DJANGO_HTTPS` 默认 `1`）；
   - 上传的图片（媒体文件）需在 PythonAnywhere 的 **Static files** 配置：URL `/media/` 指向 `/home/<你的用户名>/django-blog-project3/media`；URL `/static/` 指向 `/home/<你的用户名>/django-blog-project3/staticfiles`；
   - Django 自带的 admin 静态文件由 `collectstatic` 收集到 `staticfiles/`，由 WhiteNoise 提供；
   - 修改完代码后在 Web 页点 **Reload** 生效。

## 本地以生产配置冒烟（可选）

```powershell
$env:DJANGO_SECRET_KEY = (.\.venv\Scripts\python.exe -c "import secrets;print(secrets.token_urlsafe(50))")
$env:DJANGO_ALLOWED_HOSTS = "127.0.0.1,localhost"
$env:DJANGO_HTTPS = "0"          # 本地 HTTP 调试时关闭 HTTPS 重定向/安全 Cookie
$env:DJANGO_SERVE_MEDIA = "1"    # 没有 Nginx 时让 Django 提供 /media/（可选）
.\.venv\Scripts\python.exe manage.py collectstatic --noinput --settings=Blog.settings.prod
.\.venv\Scripts\python.exe manage.py runserver --settings=Blog.settings.prod
```

生产配置中静态文件由 `collectstatic` 收集到项目根目录的 `staticfiles/` 后交给 WhiteNoise 提供；
媒体文件（上传图片）在正式部署时建议由 Nginx / PythonAnywhere 的 Static files 映射提供，或设置 `DJANGO_SERVE_MEDIA=1` 交给 Django 提供。

## 项目结构

```
manage.py              # Django 命令入口
db.sqlite3             # SQLite 数据库（本地文件，不纳入版本跟踪；用 migrate + loaddata 恢复）
requirements.txt       # 依赖：Django、markdown、Pillow、whitenoise、nh3
fixtures/
  demo.json            # 演示数据 fixture（3 个用户 + 13 篇文章 + 标签/评论/点赞，loaddata demo 导入）
Blog/                  # 项目包
  settings/            # 配置拆分：base.py / dev.py / prod.py
  urls.py              # 全站路由
blogs/                 # 博客应用
  models.py            # BlogPost / Tag / Comment / Like 模型
  views.py             # home / about / archive / tag_posts / detail / new_post / edit_post
                       #   / register / add_comment / delete_comment / toggle_like
  forms.py             # PostForm（标题、正文、标签、配图、置顶）
  feeds.py             # RSS 订阅 Feed
  admin.py             # 管理后台注册
  urls.py              # 应用路由
  tests.py             # 47 个自动化测试
  templatetags/
    blog_extras.py     # {{ 正文|markdown }} 模板过滤器（渲染 + nh3 消毒）
  templates/           # 模板（blogs/…、registration/login.html、register.html、403.html、404.html、500.html）
  migrations/          # 0001_initial、0002_…（标签 / 配图 / 置顶 / 阅读量）
media/posts/images/    # 演示配图 welcome.png
证据截图/              # 原 7 张验收截图
证据截图/加分功能/     # 加分功能 16 组 HTML + 截图
证据截图/补充测试与覆盖率.png  # 测试与覆盖率输出截图
报告素材-加分功能.md   # 加分功能报告素材（页面/数据/权限/流程/截图）
```

## 参考资料

- Python Crash Course 练习 19-1 / 19-5
- [MDN Django Tutorial](https://developer.mozilla.org/en-US/docs/Learn_web_development/Extensions/Server-side/Django)
- [Django 官方文档](https://docs.djangoproject.com/en/5.2/)
- [Django 分页文档](https://docs.djangoproject.com/en/5.2/topics/pagination/)
- [Django Syndication Feed 文档](https://docs.djangoproject.com/en/5.2/ref/contrib/syndication/)
- [Python-Markdown 文档](https://python-markdown.github.io/)
