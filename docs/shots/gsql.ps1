# 数据层核对：三张表的行数（SQL 走标准输入，避免引号转义问题）
Set-Location $PSScriptRoot\..\..
$sql = @"
SELECT 'students' AS t, COUNT(*) AS n FROM students
UNION ALL SELECT 'courses', COUNT(*) FROM courses
UNION ALL SELECT 'enrollments', COUNT(*) FROM enrollments;
"@
$tmp = Join-Path $env:TEMP "counts.sql"
Set-Content -Path $tmp -Value $sql -Encoding utf8
Get-Content $tmp -Raw | docker exec -i course-db `
    env LD_LIBRARY_PATH=/usr/local/opengauss/lib /usr/local/opengauss/bin/gsql `
    -d postgres -U gaussdb -W OpenGauss@2026
