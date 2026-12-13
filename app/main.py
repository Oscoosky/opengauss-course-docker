"""表示层之外的一层：HTTP 接口（FastAPI）。

职责边界：解析请求 → 调用 service → 统一错误映射。这里不写 SQL、不写业务规则。
"""

from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

import bootstrap
import db
import service
from service import DomainError

logging.basicConfig(
    level=getattr(logging, os.getenv("LOG_LEVEL", "INFO").upper(), logging.INFO),
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
log = logging.getLogger("app.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    log.info("启动：连接 openGauss 并初始化表结构")
    db.init_pool()
    bootstrap.init_database()
    yield
    log.info("关闭：释放连接池")
    db.close_pool()


app = FastAPI(
    title="学生选课系统 API",
    version="1.0.0",
    description="三层架构示例：Nginx（表示层）/ FastAPI（业务层）/ openGauss（数据层）",
    lifespan=lifespan,
)


# ---------------------------------------------------------------- 错误处理


@app.exception_handler(DomainError)
async def domain_error_handler(_: Request, exc: DomainError):
    return JSONResponse(status_code=exc.status_code, content={"detail": str(exc)})


# ---------------------------------------------------------------- 模型


class StudentIn(BaseModel):
    student_no: str = Field(..., examples=["20230109"])
    name: str = Field(..., examples=["李想"])
    major: str = Field(..., examples=["数据科学与大数据技术"])
    grade: int = Field(..., examples=[2023])


class CourseIn(BaseModel):
    code: str = Field(..., examples=["DB301"])
    title: str = Field(..., examples=["分布式数据库"])
    teacher: str = Field(..., examples=["王立新"])
    credits: float = Field(..., examples=[3.0])
    capacity: int = Field(..., examples=[40])


class EnrollmentIn(BaseModel):
    student_id: int
    course_id: int


class ScoreIn(BaseModel):
    score: float | None = Field(None, ge=0, le=100)


# ---------------------------------------------------------------- 健康检查


@app.get("/health", tags=["运维"])
def health():
    info = db.db_health()
    payload = {"status": "ok" if info["ok"] else "degraded", "db": info}
    if not info["ok"]:
        return JSONResponse(status_code=503, content=payload)
    return payload


@app.get("/api/health", tags=["运维"])
def api_health():
    return {"status": "ok", "db": db.db_health()}


@app.get("/api/summary", tags=["运维"])
def summary():
    return service.summary()


# ---------------------------------------------------------------- 学生


@app.get("/api/students", tags=["学生"])
def get_students():
    return service.list_students()


@app.post("/api/students", status_code=201, tags=["学生"])
def post_student(payload: StudentIn):
    return service.create_student(
        payload.student_no, payload.name, payload.major, payload.grade
    )


@app.delete("/api/students/{student_id}", status_code=204, tags=["学生"])
def delete_student(student_id: int):
    service.delete_student(student_id)


@app.get("/api/students/{student_id}/courses", tags=["学生"])
def get_student_courses(student_id: int):
    return service.student_courses(student_id)


@app.get("/api/students/{student_id}/transcript", tags=["学生"])
def get_transcript(student_id: int):
    return service.transcript(student_id)


# ---------------------------------------------------------------- 课程


@app.get("/api/courses", tags=["课程"])
def get_courses():
    return service.list_courses()


@app.post("/api/courses", status_code=201, tags=["课程"])
def post_course(payload: CourseIn):
    return service.create_course(
        payload.code, payload.title, payload.teacher, payload.credits, payload.capacity
    )


@app.delete("/api/courses/{course_id}", status_code=204, tags=["课程"])
def delete_course(course_id: int):
    service.delete_course(course_id)


@app.get("/api/courses/{course_id}/enrollments", tags=["课程"])
def get_course_enrollments(course_id: int):
    return service.course_enrollments(course_id)


# ---------------------------------------------------------------- 选课


@app.post("/api/enrollments", status_code=201, tags=["选课"])
def post_enrollment(payload: EnrollmentIn):
    return service.enroll(payload.student_id, payload.course_id)


@app.delete("/api/enrollments/{enrollment_id}", status_code=204, tags=["选课"])
def delete_enrollment(enrollment_id: int):
    service.drop_course(enrollment_id)


@app.patch("/api/enrollments/{enrollment_id}", tags=["选课"])
def patch_score(enrollment_id: int, payload: ScoreIn):
    return service.set_score(enrollment_id, payload.score)


# ---------------------------------------------------------------- 统计


@app.get("/api/stats/courses", tags=["统计"])
def get_course_stats():
    return service.course_stats()
