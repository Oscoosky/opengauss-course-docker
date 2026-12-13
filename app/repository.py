"""仓储层（Repository）：只放 SQL，把「表」映射成业务能用的结构。"""

from __future__ import annotations

from typing import Any

import db

# ---------------------------------------------------------------- 学生


def list_students() -> list[dict[str, Any]]:
    return db.fetch_all(
        """
        SELECT s.id, s.student_no, s.name, s.major, s.grade,
               COUNT(e.id) AS course_count
        FROM students s
        LEFT JOIN enrollments e ON e.student_id = s.id
        GROUP BY s.id, s.student_no, s.name, s.major, s.grade
        ORDER BY s.student_no
        """
    )


def get_student(student_id: int) -> dict[str, Any] | None:
    return db.fetch_one(
        "SELECT id, student_no, name, major, grade FROM students WHERE id = %s",
        (student_id,),
    )


def create_student(student_no: str, name: str, major: str, grade: int) -> int:
    return db.insert_returning_id(
        """
        INSERT INTO students (student_no, name, major, grade)
        VALUES (%s, %s, %s, %s) RETURNING id
        """,
        (student_no, name, major, grade),
    )


def delete_student(student_id: int) -> int:
    return db.execute("DELETE FROM students WHERE id = %s", (student_id,))


def count_students() -> int:
    row = db.fetch_one("SELECT COUNT(*) AS n FROM students")
    return int(row["n"]) if row else 0


# ---------------------------------------------------------------- 课程


def list_courses() -> list[dict[str, Any]]:
    return db.fetch_all(
        """
        SELECT c.id, c.code, c.title, c.teacher, c.credits, c.capacity,
               COUNT(e.id) AS enrolled
        FROM courses c
        LEFT JOIN enrollments e ON e.course_id = c.id
        GROUP BY c.id, c.code, c.title, c.teacher, c.credits, c.capacity
        ORDER BY c.code
        """
    )


def get_course(course_id: int) -> dict[str, Any] | None:
    return db.fetch_one(
        "SELECT id, code, title, teacher, credits, capacity FROM courses WHERE id = %s",
        (course_id,),
    )


def create_course(code: str, title: str, teacher: str, credits: float, capacity: int) -> int:
    return db.insert_returning_id(
        """
        INSERT INTO courses (code, title, teacher, credits, capacity)
        VALUES (%s, %s, %s, %s, %s) RETURNING id
        """,
        (code, title, teacher, credits, capacity),
    )


def delete_course(course_id: int) -> int:
    return db.execute("DELETE FROM courses WHERE id = %s", (course_id,))


def count_courses() -> int:
    row = db.fetch_one("SELECT COUNT(*) AS n FROM courses")
    return int(row["n"]) if row else 0


# ---------------------------------------------------------------- 选课


def list_enrollments_by_course(course_id: int) -> list[dict[str, Any]]:
    return db.fetch_all(
        """
        SELECT e.id, e.student_id, s.student_no, s.name AS student_name,
               e.score, e.enrolled_at
        FROM enrollments e
        JOIN students s ON s.id = e.student_id
        WHERE e.course_id = %s
        ORDER BY s.student_no
        """,
        (course_id,),
    )


def list_enrollments_by_student(student_id: int) -> list[dict[str, Any]]:
    return db.fetch_all(
        """
        SELECT e.id, e.course_id, c.code AS course_code, c.title AS course_title,
               c.credits, c.teacher, e.score, e.enrolled_at
        FROM enrollments e
        JOIN courses c ON c.id = e.course_id
        WHERE e.student_id = %s
        ORDER BY c.code
        """,
        (student_id,),
    )


def get_enrollment(enrollment_id: int) -> dict[str, Any] | None:
    return db.fetch_one(
        "SELECT id, student_id, course_id, score FROM enrollments WHERE id = %s",
        (enrollment_id,),
    )


def find_enrollment(student_id: int, course_id: int) -> dict[str, Any] | None:
    return db.fetch_one(
        "SELECT id, score FROM enrollments WHERE student_id = %s AND course_id = %s",
        (student_id, course_id),
    )


def count_enrolled(course_id: int) -> int:
    row = db.fetch_one(
        "SELECT COUNT(*) AS n FROM enrollments WHERE course_id = %s", (course_id,)
    )
    return int(row["n"]) if row else 0


def create_enrollment(student_id: int, course_id: int) -> int:
    return db.insert_returning_id(
        """
        INSERT INTO enrollments (student_id, course_id)
        VALUES (%s, %s) RETURNING id
        """,
        (student_id, course_id),
    )


def delete_enrollment(enrollment_id: int) -> int:
    return db.execute("DELETE FROM enrollments WHERE id = %s", (enrollment_id,))


def update_score(enrollment_id: int, score: float | None) -> int:
    return db.execute(
        "UPDATE enrollments SET score = %s WHERE id = %s", (score, enrollment_id)
    )


# ---------------------------------------------------------------- 统计（多表连接 + 聚合）


def course_stats() -> list[dict[str, Any]]:
    return db.fetch_all(
        """
        SELECT c.id, c.code, c.title, c.teacher, c.credits, c.capacity,
               COUNT(e.id) AS enrolled,
               COALESCE(ROUND(COUNT(e.id) * 100.0 / c.capacity, 1), 0) AS fill_rate,
               ROUND(AVG(e.score), 2) AS avg_score,
               MIN(e.score) AS min_score,
               MAX(e.score) AS max_score,
               COUNT(CASE WHEN e.score >= 60 THEN 1 END) AS passed
        FROM courses c
        LEFT JOIN enrollments e ON e.course_id = c.id
        GROUP BY c.id, c.code, c.title, c.teacher, c.credits, c.capacity
        ORDER BY c.code
        """
    )


def student_transcript(student_id: int) -> dict[str, Any]:
    rows = db.fetch_all(
        """
        SELECT c.code, c.title, c.credits, e.score,
               CASE WHEN e.score >= 60 THEN c.credits ELSE 0 END AS earned_credits
        FROM enrollments e
        JOIN courses c ON c.id = e.course_id
        WHERE e.student_id = %s
        ORDER BY c.code
        """,
        (student_id,),
    )
    graded = [r for r in rows if r["score"] is not None]
    total_credits = sum(float(r["credits"]) for r in graded)
    weighted = (
        sum(float(r["credits"]) * float(r["score"]) for r in graded) / total_credits
        if total_credits
        else None
    )
    return {
        "courses": rows,
        "graded_courses": len(graded),
        "total_credits": total_credits,
        "earned_credits": sum(float(r["earned_credits"]) for r in rows),
        "weighted_average": round(weighted, 2) if weighted is not None else None,
    }
