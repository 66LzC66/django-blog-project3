# 个人博客（Django 5.2）

一个用 Django 搭建的个人博客（站点名：**lzc 的个人博客**，页面带渐变背景与卡片式装饰）：首页有个人介绍，任何人都能阅读全部文章；作者可以发布新文章、修改自己的文章；**每篇文章只能由它的作者修改**。

## 环境要求

- Python 3.10 及以上（开发环境：Windows + Python 3.14.7）
- Django 5.2.x（本项目使用 5.2.20）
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

## 演示数据

仓库已自带 `db.sqlite3`，其中包含**两个普通账号 + 两篇示例文章**，克隆后按上面步骤迁移、启动即可直接演示：

| 账号 | 密码 | 角色 |
|---|---|---|
| `admin` | `blogdemo2026` | 超级用户（管理后台） |
| `lzc` | `lzc2026pw` | 普通用户（博主本人，示例文章作者） |
| `kai` | `kai2026pw` | 普通用户（用于演示权限拒绝） |

**从头重建演示数据**（不使用自带 db.sqlite3 时）：

```powershell
python manage.py migrate
python manage.py createsuperuser     # 按提示输入管理员账号密码
```

然后在 <http://127.0.0.1:8000/admin/> 用超级用户登录：

1. 在 **Users** 中添加两个普通用户 `lzc`、`kai`（普通密码即可）；
2. 在 **Blog posts** 中添加两篇文章，Author 分别选 `lzc` 和 `kai`。

## 功能与路径

| 动作 | 路径 | 允许谁 |
|---|---|---|
| 首页（个人介绍 + 按日期倒序的文章列表） | `/` | 任何人 |
| 阅读文章全文 | `/posts/<id>/` | 任何人 |
| 写新文章 | `/posts/new/` | 登录用户 |
| 编辑文章 | `/posts/<id>/edit/` | 仅文章作者 |
| 登录 | `/accounts/login/` | — |
| 退出登录（POST） | `/accounts/logout/` | 登录用户 |
| 管理后台 | `/admin/` | 超级用户 |

## 权限演示流程（验收场景）

1. **游客**：打开首页，可看到个人介绍和全部文章；点标题可看全文；
   直接访问 `/posts/new/` 会被重定向到登录页（302）。
2. **lzc 登录**：点右上角"写文章"发布一篇，首页文章数 +1，作者为 lzc；
   打开自己的文章 →"编辑这篇文章"→ 改标题保存 → 同一篇文章显示新标题（总数不变）。
3. **kai 登录**：访问 lzc 文章的编辑页 → **403 拒绝**，原标题不变。

权限判断在**服务端视图**中完成：`edit_post` 在处理表单之前检查
`post.owner != request.user`，不满足则 `raise PermissionDenied`。

## 运行测试

```powershell
python manage.py test
```

`blogs/tests.py` 包含 14 个测试，覆盖公开阅读、登录要求、新增/编辑表单、所有权判断、排序与 404。

## 项目结构

```
manage.py              # Django 命令入口
db.sqlite3             # SQLite 数据库（文章、用户）
Blog/                  # 全站配置包（settings.py / urls.py）
blogs/                 # 博客应用
  models.py            # BlogPost 模型
  views.py             # home / detail / new_post / edit_post 视图
  forms.py             # PostForm
  admin.py             # 管理后台注册
  urls.py              # 应用路由
  tests.py             # 自动化验收测试
  templates/           # 模板（blogs/…、registration/login.html、403.html）
```

## 参考资料

- Python Crash Course 练习 19-1 / 19-5
- [MDN Django Tutorial](https://developer.mozilla.org/en-US/docs/Learn_web_development/Extensions/Server-side/Django)
- [Django 官方文档](https://docs.djangoproject.com/en/5.2/)
