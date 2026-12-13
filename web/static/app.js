/* 表示层脚本：只做「取数据 / 渲染 / 发请求」，不含业务规则 */
const $ = (s) => document.querySelector(s);

const state = { students: [], courses: [], stats: [] };

/* ---------------------------------------------------------------- 工具 */

async function api(path, options = {}) {
  const res = await fetch(`/api${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (res.status === 204) return null;
  const text = await res.text();
  const data = text ? JSON.parse(text) : null;
  if (!res.ok) {
    const detail = data && data.detail;
    throw new Error(
      typeof detail === "string"
        ? detail
        : detail
        ? JSON.stringify(detail)
        : `请求失败 (${res.status})`
    );
  }
  return data;
}

function esc(v) {
  return String(v ?? "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));
}

let toastTimer;
function toast(msg, kind = "ok") {
  const el = $("#toast");
  el.textContent = msg;
  el.className = `toast ${kind}`;
  el.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (el.hidden = true), kind === "err" ? 5200 : 2600);
}

function fmt(v, digits = 1) {
  if (v === null || v === undefined || v === "") return "—";
  const n = Number(v);
  return Number.isFinite(n) ? n.toFixed(digits).replace(/\.0$/, "") : String(v);
}

/* ---------------------------------------------------------------- 渲染 */

function renderStudents() {
  $("#student-count").textContent = state.students.length;
  $("#student-body").innerHTML = state.students
    .map(
      (s) => `
      <tr>
        <td>${esc(s.student_no)}</td>
        <td>${esc(s.name)}</td>
        <td class="muted">${esc(s.major)}</td>
        <td class="num">${esc(s.course_count)}</td>
        <td style="white-space:nowrap">
          <button class="btn btn-mini" data-transcript="${s.id}" data-name="${esc(s.name)}">成绩单</button>
          <button class="btn btn-mini btn-danger" data-del-student="${s.id}">删除</button>
        </td>
      </tr>`
    )
    .join("") || `<tr><td colspan="5" class="muted">暂无学生</td></tr>`;

  $("#student-select").innerHTML = state.students
    .map((s) => `<option value="${s.id}">${esc(s.student_no)} ${esc(s.name)}</option>`)
    .join("");
}

function renderCourses() {
  $("#course-count").textContent = state.courses.length;
  $("#course-body").innerHTML = state.courses
    .map(
      (c) => `
      <tr>
        <td>${esc(c.code)}</td>
        <td>${esc(c.title)}</td>
        <td class="muted">${esc(c.teacher)}</td>
        <td class="num">${fmt(c.credits)}</td>
        <td class="num">${esc(c.enrolled)}/${esc(c.capacity)}</td>
        <td style="white-space:nowrap">
          <button class="btn btn-mini" data-roster="${c.id}" data-title="${esc(c.title)}">名单</button>
          <button class="btn btn-mini btn-danger" data-del-course="${c.id}">删除</button>
        </td>
      </tr>`
    )
    .join("") || `<tr><td colspan="6" class="muted">暂无课程</td></tr>`;

  $("#course-select").innerHTML = state.courses
    .map((c) => `<option value="${c.id}">${esc(c.code)} ${esc(c.title)}</option>`)
    .join("");
}

function renderStats() {
  $("#stats-body").innerHTML = state.stats
    .map(
      (s) => `
      <tr>
        <td>${esc(s.code)}</td>
        <td>${esc(s.title)}</td>
        <td class="num">${fmt(s.credits)}</td>
        <td class="num">${esc(s.enrolled)}/${esc(s.capacity)}</td>
        <td class="num">${fmt(s.fill_rate)}%</td>
        <td class="num">${fmt(s.avg_score, 2)}</td>
        <td class="num">${fmt(s.min_score, 1)}</td>
        <td class="num">${fmt(s.max_score, 1)}</td>
        <td class="num">${esc(s.passed)}</td>
      </tr>`
    )
    .join("") || `<tr><td colspan="9" class="muted">暂无数据</td></tr>`;
}

/* ---------------------------------------------------------------- 详情 */

async function showTranscript(studentId, name) {
  const data = await api(`/students/${studentId}/transcript`);
  const rows = data.courses
    .map(
      (c) => `
      <tr>
        <td>${esc(c.code)}</td>
        <td>${esc(c.title)}</td>
        <td class="num">${fmt(c.credits)}</td>
        <td class="num">${
          c.score === null
            ? '<span class="muted">未出分</span>'
            : `<span class="${Number(c.score) >= 60 ? "score-ok" : "score-bad"}">${fmt(c.score, 1)}</span>`
        }</td>
      </tr>`
    )
    .join("");
  $("#detail").innerHTML = `
    <h3>${esc(name)} 的成绩单</h3>
    <div class="kv">
      <span>已修 ${data.graded_courses} 门</span>
      <span>加权平均 ${fmt(data.weighted_average, 2)}</span>
      <span>已获学分 ${fmt(data.earned_credits, 1)}</span>
    </div>
    <div class="table-wrap"><table>
      <thead><tr><th>课程号</th><th>课程名</th><th>学分</th><th>成绩</th></tr></thead>
      <tbody>${rows || '<tr><td colspan="4" class="muted">还没有选课</td></tr>'}</tbody>
    </table></div>`;
}

async function showRoster(courseId, title) {
  const rows = (await api(`/courses/${courseId}/enrollments`))
    .map(
      (e) => `
      <tr>
        <td>${esc(e.student_no)}</td>
        <td>${esc(e.student_name)}</td>
        <td class="num">
          <input type="number" min="0" max="100" step="0.5" value="${e.score ?? ""}"
                 data-score-input="${e.id}" style="width:74px;padding:4px 6px;border:1px solid #e3e8ef;border-radius:6px" />
        </td>
        <td style="white-space:nowrap">
          <button class="btn btn-mini" data-save-score="${e.id}">保存</button>
          <button class="btn btn-mini btn-danger" data-drop="${e.id}">退课</button>
        </td>
      </tr>`
    )
    .join("");
  $("#detail").innerHTML = `
    <h3>《${esc(title)}》选课名单</h3>
    <div class="table-wrap"><table>
      <thead><tr><th>学号</th><th>姓名</th><th>成绩</th><th></th></tr></thead>
      <tbody>${rows || '<tr><td colspan="4" class="muted">还没有人选这门课</td></tr>'}</tbody>
    </table></div>`;
}

/* ---------------------------------------------------------------- 加载 */

async function loadAll() {
  try {
    const [students, courses, stats] = await Promise.all([
      api("/students"),
      api("/courses"),
      api("/stats/courses"),
    ]);
    state.students = students;
    state.courses = courses;
    state.stats = stats;
    renderStudents();
    renderCourses();
    renderStats();
  } catch (err) {
    toast(err.message, "err");
  }
}

async function checkHealth() {
  const pill = $("#status");
  try {
    const data = await api("/health");
    const ok = data.status === "ok";
    pill.className = `pill ${ok ? "pill-ok" : "pill-bad"}`;
    pill.textContent = ok ? "服务正常 · 数据库已连接" : "数据库异常";
  } catch (err) {
    pill.className = "pill pill-bad";
    pill.textContent = "服务不可用";
  }
}

/* ---------------------------------------------------------------- 事件 */

$("#student-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const f = new FormData(e.target);
  try {
    await api("/students", {
      method: "POST",
      body: JSON.stringify({
        student_no: f.get("student_no").trim(),
        name: f.get("name").trim(),
        major: f.get("major").trim(),
        grade: Number(f.get("grade")),
      }),
    });
    e.target.reset();
    e.target.grade.value = 2026;
    toast("学生已添加");
    await loadAll();
  } catch (err) {
    toast(err.message, "err");
  }
});

$("#course-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const f = new FormData(e.target);
  try {
    await api("/courses", {
      method: "POST",
      body: JSON.stringify({
        code: f.get("code").trim(),
        title: f.get("title").trim(),
        teacher: f.get("teacher").trim(),
        credits: Number(f.get("credits")),
        capacity: Number(f.get("capacity")),
      }),
    });
    e.target.reset();
    e.target.credits.value = 3;
    e.target.capacity.value = 40;
    toast("课程已添加");
    await loadAll();
  } catch (err) {
    toast(err.message, "err");
  }
});

$("#enroll-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const f = new FormData(e.target);
  try {
    const r = await api("/enrollments", {
      method: "POST",
      body: JSON.stringify({
        student_id: Number(f.get("student_id")),
        course_id: Number(f.get("course_id")),
      }),
    });
    toast(`${r.student_name} 已选上《${r.course_title}》`);
    await loadAll();
  } catch (err) {
    toast(err.message, "err");
  }
});

document.addEventListener("click", async (e) => {
  const t = e.target.closest("button");
  if (!t) return;

  try {
    if (t.dataset.transcript) {
      await showTranscript(t.dataset.transcript, t.dataset.name);
    } else if (t.dataset.roster) {
      await showRoster(t.dataset.roster, t.dataset.title);
    } else if (t.dataset.delStudent) {
      if (!confirm("删除该学生？其选课记录会级联删除。")) return;
      await api(`/students/${t.dataset.delStudent}`, { method: "DELETE" });
      toast("学生已删除");
      await loadAll();
    } else if (t.dataset.delCourse) {
      if (!confirm("删除该课程？其选课记录会级联删除。")) return;
      await api(`/courses/${t.dataset.delCourse}`, { method: "DELETE" });
      toast("课程已删除");
      await loadAll();
    } else if (t.dataset.drop) {
      await api(`/enrollments/${t.dataset.drop}`, { method: "DELETE" });
      toast("已退课");
      await loadAll();
      t.closest("table")?.parentElement && $("#detail").querySelector("[data-roster]")?.click();
    } else if (t.dataset.saveScore) {
      const input = document.querySelector(`[data-score-input="${t.dataset.saveScore}"]`);
      const raw = input.value.trim();
      await api(`/enrollments/${t.dataset.saveScore}`, {
        method: "PATCH",
        body: JSON.stringify({ score: raw === "" ? null : Number(raw) }),
      });
      toast("成绩已更新");
      await loadAll();
    }
  } catch (err) {
    toast(err.message, "err");
  }
});

$("#refresh").addEventListener("click", async () => {
  await Promise.all([checkHealth(), loadAll()]);
  toast("已刷新");
});

/* ---------------------------------------------------------------- 启动 */

checkHealth();
loadAll();
setInterval(checkHealth, 30000);
