"""业务逻辑层（Service）：校验规则、事务边界、跨表协作都在这里。

表示层只认识「HTTP 状态码 + JSON」，数据库只认识 SQL，中间的规则由本文件承担。
"""

from __future__ import annotations

import re
from typing import Any

import psycopg2
from psycopg2.extras import RealDictCursor

import db
import repository as repo


class DomainError(Exception):
    """业务异常基类，由 API 层翻译成 HTTP 状态码。"""

    status_code = 400


class NotFound(DomainError):
    status_code = 404


class Conflict(DomainError):
    status_code = 409


class InvalidInput(DomainError):
    status_code = 422


STUDENT_NO_RE = re.compile(r"^[0-9]{6,20}$")
COURSE_CODE_RE = re.compile(r"^[A-Z]{1,6}[0-9]{2,4}$")


# ---------------------------------------------------------------- 学生


def list_students() -> list[dict[str, Any]]:
    return repo.list_students()


def create_student(student_no: str, name: str, major: str, grade: int) -> dict[str, Any]:
    student_no = (student_no or "").strip()
    name = (name or "").strip()
    major = (major or "").strip()

    if not STUDENT_NO_RE.match(student_no):
        raise InvalidInput("学号必须是 6~20 位数字")
    if not name:
        raise InvalidInput("姓名不能为空")
    if not major:
        raise InvalidInput("专业不能为空")
    if not (2000 <= grade <= 2100):
        raise InvalidInput("入学年份应在 2000~2100 之间")

    try:
        new_id = repo.create_student(student_no, name, major, grade)
    except psycopg2.errors.UniqueViolation as exc:
        raise Conflict(f"学号 {student_no} 已存在") from exc
    return repo.get_student(new_id) or {}


def delete_student(student_id: int) -> None:
    if repo.delete_student(student_id) == 0:
        raise NotFound(f"学生 {student_id} 不存在")


# ---------------------------------------------------------------- 课程


def list_courses() -> list[dict[str, Any]]:
    return repo.list_courses()


def create_course(
    code: str, title: str, teacher: str, credits: float, capacity: int
) -> dict[str, Any]:
    code = (code or "").strip().upper()
    title = (title or "").strip()
    teacher = (teacher or "").strip()

    if not COURSE_CODE_RE.match(code):
        raise InvalidInput("课程号格式应为 1~6 位大写字母 + 2~4 位数字，如 C01")
    if not title:
        raise InvalidInput("课程名称不能为空")
    if not teacher:
        raise InvalidInput("任课教师不能为空")
    if not (0 < credits <= 10):
        raise InvalidInput("学分应在 0~10 之间")
    if not (0 < capacity <= 500):
        raise InvalidInput("容量应在 1~500 之间")

    try:
        new_id = repo.create_course(code, title, teacher, credits, capacity)
    except psycopg2.errors.UniqueViolation as exc:
        raise Conflict(f"课程号 {code} 已存在") from exc
    return repo.get_course(new_id) or {}


def delete_course(course_id: int) -> None:
    if repo.delete_course(course_id) == 0:
        raise NotFound(f"课程 {course_id} 不存在")


# ---------------------------------------------------------------- 选课（核心业务）


def enroll(student_id: int, course_id: int) -> dict[str, Any]:
    """选课：在一个事务里完成 学生校验 → 课程加锁 → 重复校验 → 容量校验 → 落库。

    `SELECT ... FOR UPDATE` 锁住课程行，避免并发下超选；唯一约束是最后一道防线。
    """
    with db.transaction() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT id, name FROM students WHERE id = %s", (student_id,))
            student = cur.fetchone()
            if not student:
                raise NotFound(f"学生 {student_id} 不存在")

            cur.execute(
                "SELECT id, code, title, capacity FROM courses WHERE id = %s FOR UPDATE",
                (course_id,),
            )
            course = cur.fetchone()
            if not course:
                raise NotFound(f"课程 {course_id} 不存在")

            cur.execute(
                "SELECT id FROM enrollments WHERE student_id = %s AND course_id = %s",
                (student_id, course_id),
            )
            if cur.fetchone():
                raise Conflict(f"{student['name']} 已经选过《{course['title']}》")

            cur.execute(
                "SELECT COUNT(*) AS n FROM enrollments WHERE course_id = %s", (course_id,)
            )
            enrolled = int(cur.fetchone()["n"])
            if enrolled >= int(course["capacity"]):
                raise Conflict(
                    f"《{course['title']}》已满（{enrolled}/{course['capacity']}），无法选课"
                )

            cur.execute(
                "INSERT INTO enrollments (student_id, course_id) VALUES (%s, %s) RETURNING id",
                (student_id, course_id),
            )
            enrollment_id = int(cur.fetchone()["id"])

    row = repo.get_enrollment(enrollment_id) or {}
    row["student_name"] = student["name"]
    row["course_title"] = course["title"]
    return row


def drop_course(enrollment_id: int) -> None:
    if repo.delete_enrollment(enrollment_id) == 0:
        raise NotFound(f"选课记录 {enrollment_id} 不存在")


def set_score(enrollment_id: int, score: float | None) -> dict[str, Any]:
    if score is not None and not (0 <= float(score) <= 100):
        raise InvalidInput("成绩必须在 0~100 之间")
    enrollment = repo.get_enrollment(enrollment_id)
    if not enrollment:
        raise NotFound(f"选课记录 {enrollment_id} 不存在")
    repo.update_score(enrollment_id, score)
    return repo.get_enrollment(enrollment_id) or {}


# ---------------------------------------------------------------- 查询


def course_enrollments(course_id: int) -> list[dict[str, Any]]:
    if not repo.get_course(course_id):
        raise NotFound(f"课程 {course_id} 不存在")
    return repo.list_enrollments_by_course(course_id)


def student_courses(student_id: int) -> list[dict[str, Any]]:
    if not repo.get_student(student_id):
        raise NotFound(f"学生 {student_id} 不存在")
    return repo.list_enrollments_by_student(student_id)


def course_stats() -> list[dict[str, Any]]:
    return repo.course_stats()


def transcript(student_id: int) -> dict[str, Any]:
    student = repo.get_student(student_id)
    if not student:
        raise NotFound(f"学生 {student_id} 不存在")
    data = repo.student_transcript(student_id)
    return {"student": student, **data}


def summary() -> dict[str, Any]:
    return {
        "students": repo.count_students(),
        "courses": repo.count_courses(),
        "db": db.db_health(),
    }
