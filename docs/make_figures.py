# -*- coding: utf-8 -*-
"""生成实验报告用的示意图（黑白版）：三层架构图、E-R 图，并把界面截图转灰度"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from PIL import Image, ImageEnhance

plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei"]
plt.rcParams["axes.unicode_minus"] = False

OUT = r"D:\college\00study\大三上学期\数据库原理（双语）\opengauss-course\docs"

INK = "#111111"
BODY = "#222222"
LINE = "#1A1A1A"
MUTED = "#4D4D4D"
FILL_BROWSER = "#FFFFFF"
FILL_WEB = "#F2F2F2"
FILL_APP = "#E4E4E4"
FILL_DB = "#CFCFCF"
FILL_VOL = "#FAFAFA"


def panel(ax, x, y, w, h, title, lines, face, tsize=13.5, bsize=10.4):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.008,rounding_size=0.016",
                                linewidth=1.4, edgecolor=LINE, facecolor=face, zorder=2))
    ax.text(x + w / 2, y + h - 0.030, title, ha="center", va="center", fontsize=tsize,
            color=INK, fontweight="bold", zorder=3)
    for i, ln in enumerate(lines):
        ax.text(x + w / 2, y + h - 0.074 - i * 0.045, ln, ha="center", va="center",
                fontsize=bsize, color=BODY, zorder=3)


def down_arrow(ax, y1, y2, label):
    ax.add_patch(FancyArrowPatch((0.5, y1 - 0.004), (0.5, y2 + 0.004), arrowstyle="-|>",
                                 mutation_scale=13, linewidth=1.3, color=LINE, zorder=1,
                                 shrinkA=0, shrinkB=0))
    ax.text(0.508, (y1 + y2) / 2, label, ha="left", va="center",
            fontsize=9.0, color=MUTED, zorder=4)


# ---------------------------------------------------------------- 图1 架构
fig, ax = plt.subplots(figsize=(8.0, 7.4), dpi=220)
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis("off")

panel(ax, 0.10, 0.896, 0.80, 0.090, "浏览器（Chrome / Edge）",
      ["HTML + CSS + 原生 JavaScript，同源访问"], FILL_BROWSER, 12.5, 10)

down_arrow(ax, 0.896, 0.840, "HTTP :8080")

panel(ax, 0.10, 0.638, 0.80, 0.202, "web 容器 · 表示层",
      ["Nginx 1.27（nginx-unprivileged，uid=101）",
       "职责：静态资源托管 + 反向代理 /api → app:8000",
       "不做：拼接 SQL、判断业务规则"], FILL_WEB)

down_arrow(ax, 0.638, 0.580, "/api/**（frontend 网络）")

panel(ax, 0.10, 0.378, 0.80, 0.202, "app 容器 · 业务逻辑层",
      ["Python 3.12 + FastAPI 0.115（uid=10001，非 root）",
       "main.py → service.py → repository.py → db.py",
       "职责：参数校验、事务边界、容量与重复校验"], FILL_APP)

down_arrow(ax, 0.378, 0.320, "TCP :5432（backend 网络）")

panel(ax, 0.10, 0.160, 0.575, 0.160, "db 容器 · 数据层",
      ["openGauss 5.0.1（privileged，共享内存 1GB）",
       "3 张表 · 主外键 · UNIQUE · CHECK · 聚合"], FILL_DB)

ax.add_patch(FancyBboxPatch((0.695, 0.166), 0.205, 0.148, boxstyle="round,pad=0.008,rounding_size=0.014",
                            linewidth=1.1, edgecolor=MUTED, facecolor=FILL_VOL,
                            linestyle="--", zorder=2))
ax.text(0.7975, 0.288, "命名数据卷", ha="center", va="center", fontsize=9.4, color=MUTED, fontweight="bold")
ax.text(0.7975, 0.246, "opengauss_course_data", ha="center", va="center", fontsize=8.0, color=BODY)
ax.text(0.7975, 0.206, "/var/lib/opengauss", ha="center", va="center", fontsize=8.0, color=BODY)
ax.plot([0.675, 0.695], [0.246, 0.246], color=MUTED, linewidth=1.0, linestyle="--", zorder=1)

ax.text(0.5, 0.098, "web、app 同属 frontend 网络；app、db 同属 backend 网络；db 不加入 frontend",
        ha="center", va="center", fontsize=9.2, color=MUTED)
ax.text(0.5, 0.052, "启动顺序：db healthy → app healthy → web（compose 的 depends_on 约束）",
        ha="center", va="center", fontsize=9.2, color=MUTED)

fig.savefig(f"{OUT}\\fig1_architecture.png", bbox_inches="tight", facecolor="white", pad_inches=0.05)
plt.close(fig)

# ---------------------------------------------------------------- 图2 E-R
fig, ax = plt.subplots(figsize=(6.0, 2.5), dpi=300)
ax.set_xlim(0, 1)
ax.set_ylim(0.22, 0.84)
ax.axis("off")


def entity(ax, x, w, name, fields, h):
    y = 0.52 - h / 2
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.005,rounding_size=0.010",
                                linewidth=1.3, edgecolor=LINE, facecolor="white", zorder=3))
    ax.text(x + w / 2, y + h - 0.055, name, ha="center", va="center", fontsize=10.5,
            color=INK, fontweight="bold", zorder=4)
    ax.plot([x + 0.008, x + w - 0.008], [y + h - 0.093, y + h - 0.093],
            color=LINE, linewidth=1.0, zorder=4)
    for i, f in enumerate(fields):
        ax.text(x + 0.012, y + h - 0.136 - i * 0.064, f, ha="left", va="center",
                fontsize=7.0, color=BODY, zorder=4)


entity(ax, 0.005, 0.300, "students 学生",
       ["id SERIAL PK", "student_no VARCHAR(20) UQ", "name VARCHAR(50)",
        "major VARCHAR(80)", "grade INTEGER", "created_at TIMESTAMP"], 0.486)

entity(ax, 0.360, 0.280, "enrollments 选课",
       ["id SERIAL PK", "student_id INTEGER FK", "course_id INTEGER FK",
        "score NUMERIC(5,2) NULL", "enrolled_at TIMESTAMP"], 0.422)

entity(ax, 0.695, 0.300, "courses 课程",
       ["id SERIAL PK", "code VARCHAR(20) UQ", "title VARCHAR(120)",
        "teacher VARCHAR(50)", "credits NUMERIC(3,1)", "capacity INTEGER"], 0.486)

ax.plot([0.305, 0.360], [0.545, 0.545], color=LINE, linewidth=1.3, zorder=2)
ax.plot([0.640, 0.695], [0.545, 0.545], color=LINE, linewidth=1.3, zorder=2)
for x, lab in ((0.315, "1"), (0.350, "N"), (0.650, "1"), (0.685, "N")):
    ax.text(x, 0.572, lab, fontsize=9.0, color=INK, fontweight="bold", ha="center", va="center")
# ax.text(0.3325, 0.640, "选修", fontsize=7.6, color=MUTED, ha="center", va="center")
# ax.text(0.6675, 0.640, "被选", fontsize=7.6, color=MUTED, ha="center", va="center")

fig.savefig(f"{OUT}\\fig2_er.png", bbox_inches="tight", facecolor="white", pad_inches=0.04)
plt.close(fig)

# ---------------------------------------------------------------- 图3 界面截图转灰度
src = Image.open(f"{OUT}\\screenshot.png").convert("L")
src = ImageEnhance.Contrast(src).enhance(1.18)
src.save(f"{OUT}\\fig3_ui_bw.png", optimize=True)
print("ok")
