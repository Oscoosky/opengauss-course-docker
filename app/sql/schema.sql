-- 学生选课系统：三张表，体现 1:N（学生-选课、课程-选课）与 M:N（学生-课程）
-- 脚本幂等，可重复执行（容器每次重建不必清库）

CREATE TABLE IF NOT EXISTS students (
    id          SERIAL PRIMARY KEY,
    student_no  VARCHAR(20)  NOT NULL UNIQUE,
    name        VARCHAR(50)  NOT NULL,
    major       VARCHAR(80)  NOT NULL,
    grade       INTEGER      NOT NULL,
    created_at  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS courses (
    id          SERIAL PRIMARY KEY,
    code        VARCHAR(20)   NOT NULL UNIQUE,
    title       VARCHAR(120)  NOT NULL,
    teacher     VARCHAR(50)   NOT NULL,
    credits     NUMERIC(3, 1) NOT NULL,
    capacity    INTEGER       NOT NULL,
    created_at  TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_courses_credits  CHECK (credits > 0 AND credits <= 10),
    CONSTRAINT ck_courses_capacity CHECK (capacity > 0 AND capacity <= 500)
);

CREATE TABLE IF NOT EXISTS enrollments (
    id          SERIAL PRIMARY KEY,
    student_id  INTEGER   NOT NULL REFERENCES students (id) ON DELETE CASCADE,
    course_id   INTEGER   NOT NULL REFERENCES courses  (id) ON DELETE CASCADE,
    score       NUMERIC(5, 2),
    enrolled_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    -- 同一学生同一课程只能选一次（数据库层的最后一道防线）
    CONSTRAINT uq_enrollment UNIQUE (student_id, course_id),
    CONSTRAINT ck_enrollment_score CHECK (score IS NULL OR (score >= 0 AND score <= 100))
);
