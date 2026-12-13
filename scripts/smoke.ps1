# 冒烟测试：验证三层链路（Nginx → FastAPI → openGauss）与核心业务规则
# 用法：powershell -ExecutionPolicy Bypass -File scripts/smoke.ps1
# 兼容 Windows PowerShell 5.1 与 PowerShell 7
param([string]$BaseUrl = "http://localhost:8080")

$OutputEncoding = [Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$script:pass = 0
$script:fail = 0

function Check($name, $cond, $detail = "") {
    if ($cond) {
        $script:pass++
        Write-Host ("  [PASS] " + $name) -ForegroundColor Green
    } else {
        $script:fail++
        Write-Host ("  [FAIL] " + $name + "  " + $detail) -ForegroundColor Red
    }
}

function New-Result($status, $content) {
    $json = $null
    if ($content) {
        $t = $content.TrimStart()
        if ($t.StartsWith("{") -or $t.StartsWith("[")) {
            try { $json = $content | ConvertFrom-Json } catch { $json = $null }
        }
    }
    return [pscustomobject]@{ Status = [int]$status; Text = [string]$content; Json = $json }
}

function Invoke-Api {
    param([string]$Method = "GET", [string]$Path = "/", $Body = $null)
    $uri = "$BaseUrl$Path"
    try {
        if ($null -ne $Body) {
            $json = $Body | ConvertTo-Json -Depth 5 -Compress
            $r = Invoke-WebRequest -Uri $uri -Method $Method -UseBasicParsing -TimeoutSec 20 `
                -ContentType "application/json; charset=utf-8" `
                -Body ([System.Text.Encoding]::UTF8.GetBytes($json))
        } else {
            $r = Invoke-WebRequest -Uri $uri -Method $Method -UseBasicParsing -TimeoutSec 20
        }
        $content = [System.Text.Encoding]::UTF8.GetString($r.RawContentStream.ToArray())
        return New-Result $r.StatusCode $content
    } catch {
        $resp = $_.Exception.Response
        if ($null -eq $resp) { return New-Result 0 "" }
        $status = [int]$resp.StatusCode
        $stream = $resp.GetResponseStream()
        $reader = New-Object System.IO.StreamReader($stream, [System.Text.Encoding]::UTF8)
        $content = $reader.ReadToEnd()
        $reader.Close()
        return New-Result $status $content
    }
}

Write-Host "`n=== 1. 表示层 ===" -ForegroundColor Cyan
$page = Invoke-Api -Path "/"
Check "首页返回 200" ($page.Status -eq 200) "status=$($page.Status)"
Check "首页 HTML 含标题" ($page.Text -match "学生选课系统")

$docs = Invoke-Api -Path "/docs"
Check "API 文档 /docs 可访问（反向代理生效）" ($docs.Status -eq 200) "status=$($docs.Status)"

Write-Host "`n=== 2. 业务层 + 数据层连通 ===" -ForegroundColor Cyan
$health = Invoke-Api -Path "/api/health"
Check "健康检查 200" ($health.Status -eq 200) "status=$($health.Status)"
Check "数据库已连接" ($health.Json.status -eq "ok")
Check "版本是 openGauss" ($health.Json.db.version -match "openGauss") $health.Json.db.version

Write-Host "`n=== 3. 查询 ===" -ForegroundColor Cyan
$students = Invoke-Api -Path "/api/students"
Check "学生列表返回数组" ($students.Json -is [array])
Check "种子学生 >= 20" ($students.Json.Count -ge 20) "count=$($students.Json.Count)"

$courses = Invoke-Api -Path "/api/courses"
$db101 = $courses.Json | Where-Object { $_.code -eq "C01" }
Check "课程列表含 C01（中文未乱码）" ($db101.title -eq "课程01") $db101.title
Check "C01 容量 = 6" ($db101.capacity -eq 6) "capacity=$($db101.capacity)"

$stats = Invoke-Api -Path "/api/stats/courses"
Check "统计接口返回聚合结果" ($stats.Json.Count -ge 11)
Check "统计含平均分字段" ($null -ne $stats.Json[0].avg_score)

Write-Host "`n=== 4. 写入与校验规则 ===" -ForegroundColor Cyan
$no = "2026" + (Get-Random -Minimum 1000 -Maximum 9999)
$newStu = Invoke-Api -Method POST -Path "/api/students" -Body @{
    student_no = $no; name = "冒烟测试"; major = "软件工程"; grade = 2026
}
Check "新增学生 201" ($newStu.Status -eq 201) "status=$($newStu.Status)"
$newStudentId = $newStu.Json.id

$dupNo = Invoke-Api -Method POST -Path "/api/students" -Body @{
    student_no = $no; name = "重复学号"; major = "软件工程"; grade = 2026
}
Check "重复学号被拒 409" ($dupNo.Status -eq 409) "status=$($dupNo.Status)"

$badNo = Invoke-Api -Method POST -Path "/api/students" -Body @{
    student_no = "abc"; name = "非法学号"; major = "软件工程"; grade = 2026
}
Check "非法学号 422" ($badNo.Status -eq 422) "status=$($badNo.Status)"

Write-Host "`n=== 5. 选课业务规则 ===" -ForegroundColor Cyan
$dupEnroll = Invoke-Api -Method POST -Path "/api/enrollments" -Body @{ student_id = 1; course_id = 1 }
Check "重复选课被拒 409" ($dupEnroll.Status -eq 409) "status=$($dupEnroll.Status)"

$capCourse = Invoke-Api -Method POST -Path "/api/courses" -Body @{
    code = "TST901"; title = "容量测试课"; teacher = "测试"; credits = 1.0; capacity = 1
}
Check "新增容量=1 的课程 201" ($capCourse.Status -eq 201) "status=$($capCourse.Status)"
$capId = $capCourse.Json.id

$e1 = Invoke-Api -Method POST -Path "/api/enrollments" -Body @{ student_id = 5; course_id = $capId }
Check "第 1 个学生选课成功 201" ($e1.Status -eq 201) "status=$($e1.Status)"

$e2 = Invoke-Api -Method POST -Path "/api/enrollments" -Body @{ student_id = 6; course_id = $capId }
Check "第 2 个学生超容量被拒 409" ($e2.Status -eq 409) "status=$($e2.Status)"

$missing = Invoke-Api -Method POST -Path "/api/enrollments" -Body @{ student_id = 999999; course_id = $capId }
Check "不存在的学生 404" ($missing.Status -eq 404) "status=$($missing.Status)"

Write-Host "`n=== 6. 成绩与统计 ===" -ForegroundColor Cyan
$enrollId = $e1.Json.id
$patch = Invoke-Api -Method PATCH -Path "/api/enrollments/$enrollId" -Body @{ score = 88 }
Check "录入成绩 200" ($patch.Status -eq 200) "status=$($patch.Status)"
Check "成绩已写入" ($patch.Json.score -eq 88) "score=$($patch.Json.score)"

$badScore = Invoke-Api -Method PATCH -Path "/api/enrollments/$enrollId" -Body @{ score = 150 }
Check "越界成绩 422" ($badScore.Status -eq 422) "status=$($badScore.Status)"

$tr = Invoke-Api -Path "/api/students/5/transcript"
Check "成绩单含加权平均" ($null -ne $tr.Json.weighted_average)

Write-Host "`n=== 7. 清理 ===" -ForegroundColor Cyan
$delE = Invoke-Api -Method DELETE -Path "/api/enrollments/$enrollId"
Check "退课 204" ($delE.Status -eq 204) "status=$($delE.Status)"
$delC = Invoke-Api -Method DELETE -Path "/api/courses/$capId"
Check "删除测试课程 204（级联删除选课）" ($delC.Status -eq 204) "status=$($delC.Status)"
$delS = Invoke-Api -Method DELETE -Path "/api/students/$newStudentId"
Check "删除测试学生 204" ($delS.Status -eq 204) "status=$($delS.Status)"

Write-Host "`n----------------------------------------"
Write-Host ("通过 {0} 项，失败 {1} 项" -f $script:pass, $script:fail) -ForegroundColor $(if ($script:fail -eq 0) { "Green" } else { "Red" })
if ($script:fail -ne 0) { exit 1 }
