# 抓取真实终端窗口截图：移到左上角 + 抢前台 + 屏幕截取（不用渲染）
param(
    [Parameter(Mandatory = $true)][string]$Out,
    [Parameter(Mandatory = $true)][string]$Command,
    [string]$WorkDir = "X:\",
    [string]$Tag = "shot",
    [int]$Cols = 74,
    [int]$Rows = 16,
    [int]$WaitSeconds = 10,
    [int]$WinWidth = 1400,
    [int]$WinHeight = 0
)

Add-Type -AssemblyName System.Drawing

if (-not ("RealApi" -as [type])) {
    Add-Type @"
using System;
using System.Text;
using System.Runtime.InteropServices;
public class RealApi {
    public delegate bool EnumProc(IntPtr h, IntPtr l);
    [StructLayout(LayoutKind.Sequential)]
    public struct RECT { public int Left, Top, Right, Bottom; }
    [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr l);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
    [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool f);
    [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool MoveWindow(IntPtr h, int x, int y, int w, int hh, bool repaint);
    [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint msg, IntPtr w, IntPtr l);
    public static void CloseAll(string part) {
        EnumWindows((h, l) => {
            if (!IsWindowVisible(h)) return true;
            var sb = new StringBuilder(512);
            GetWindowText(h, sb, 512);
            if (sb.ToString().IndexOf(part, StringComparison.OrdinalIgnoreCase) >= 0) PostMessage(h, 0x0010, IntPtr.Zero, IntPtr.Zero);
            return true;
        }, IntPtr.Zero);
    }
    public static IntPtr FindContains(string part) {
        IntPtr found = IntPtr.Zero;
        EnumWindows((h, l) => {
            if (!IsWindowVisible(h)) return true;
            var sb = new StringBuilder(512);
            GetWindowText(h, sb, 512);
            if (sb.ToString().IndexOf(part, StringComparison.OrdinalIgnoreCase) >= 0) { found = h; return false; }
            return true;
        }, IntPtr.Zero);
        return found;
    }
    public static void ForceForeground(IntPtr h) {
        uint fgPid;
        IntPtr fg = GetForegroundWindow();
        uint fgThread = GetWindowThreadProcessId(fg, out fgPid);
        uint myThread = GetCurrentThreadId();
        AttachThreadInput(myThread, fgThread, true);
        ShowWindow(h, 9);
        BringWindowToTop(h);
        SetForegroundWindow(h);
        AttachThreadInput(myThread, fgThread, false);
    }
}
"@
}

[RealApi]::CloseAll("shot-")
Start-Sleep -Milliseconds 500

$inner = "`$Host.UI.RawUI.WindowTitle='$Tag'; mode con cols=$Cols lines=$Rows | Out-Null; $Command"
Start-Process -FilePath "powershell.exe" -WorkingDirectory $WorkDir `
    -ArgumentList @("-NoExit", "-NoProfile", "-Command", $inner) | Out-Null

$h = [IntPtr]::Zero
for ($i = 0; $i -lt 40; $i++) {
    Start-Sleep -Milliseconds 400
    $h = [RealApi]::FindContains($Tag)
    if ($h -ne [IntPtr]::Zero) { break }
}
if ($h -eq [IntPtr]::Zero) { Write-Host "没找到窗口：$Tag"; exit 1 }

if ($WinHeight -le 0) { $WinHeight = 80 + $Rows * 34 }
[RealApi]::MoveWindow($h, 60, 40, $WinWidth, $WinHeight, $true) | Out-Null
[RealApi]::ForceForeground($h) | Out-Null

# 等命令跑完，并再抢一次前台（防止被别的窗口抢走）
Start-Sleep -Seconds $WaitSeconds
[RealApi]::ForceForeground($h) | Out-Null
Start-Sleep -Milliseconds 800

$r = New-Object RealApi+RECT
[RealApi]::GetWindowRect($h, [ref]$r) | Out-Null
$pad = 8
$w = $r.Right - $r.Left - 2 * $pad
$ht = $r.Bottom - $r.Top - 2 * $pad

# 先空拍一帧丢掉，避免抓到重绘中的残影
$tmp = New-Object System.Drawing.Bitmap $w, $ht
$g0 = [System.Drawing.Graphics]::FromImage($tmp)
$g0.CopyFromScreen($r.Left + $pad, $r.Top + $pad, 0, 0, $tmp.Size)
$g0.Dispose(); $tmp.Dispose()
Start-Sleep -Milliseconds 1500
[RealApi]::ForceForeground($h) | Out-Null
Start-Sleep -Milliseconds 500

$bmp = New-Object System.Drawing.Bitmap $w, $ht
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($r.Left + $pad, $r.Top + $pad, 0, 0, $bmp.Size)
$g.Dispose()
# 裁掉窗口圆角处露出的背景
$cropTop = 30; $cropLeft = 12
$rect = New-Object System.Drawing.Rectangle $cropLeft, $cropTop, ($w - $cropLeft), ($ht - $cropTop)
$crop = $bmp.Clone($rect, $bmp.PixelFormat)
$bmp.Dispose()
$crop.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png)
$crop.Dispose()
Write-Host "已保存 $Out ($($rect.Width) x $($rect.Height))"

[RealApi]::CloseAll("shot-")
