# play_input.ps1 : drive the Roblox player for reference play (Preston 2026-11-04: "you can just join a game open stuff
# up take screen shots"). Coordinates are in the 960-wide grab_screen.ps1 frame (scaled to the real screen).
#   -Click "x,y"   -Key W -Hold 1.5   -Type "text"   then optional -Shot <png>
param([string]$Click, [string]$Key, [double]$Hold = 0.1, [string]$Shot, [int]$Wait = 800)
Add-Type -AssemblyName System.Windows.Forms
Add-Type @"
using System; using System.Runtime.InteropServices;
public class P { [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
 [DllImport("user32.dll")] public static extern void mouse_event(uint f, uint x, uint y, uint d, UIntPtr e);
 [DllImport("user32.dll")] public static extern void keybd_event(byte v, byte s, uint f, UIntPtr e);
 [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h); }
"@
$p = Get-Process RobloxPlayerBeta | Where-Object MainWindowHandle -ne 0 | Select-Object -First 1
[P]::SetForegroundWindow($p.MainWindowHandle) | Out-Null
$k = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds.Width / 960
if ($Click) {
	# absolute MOVE events (Roblox ignores a click after a bare SetCursorPos jump), a small approach, then down / up
	$b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
	$xy = $Click.Split(",") | ForEach-Object { [double]$_ * $k }
	foreach ($d in 12, 6, 0) {
		$nx = [uint32](($xy[0] + $d) * 65535 / $b.Width); $ny = [uint32](($xy[1] + $d) * 65535 / $b.Height)
		[P]::mouse_event(0x8001, $nx, $ny, 0, [UIntPtr]::Zero); Start-Sleep -Milliseconds 60
	}
	[P]::mouse_event(2, 0, 0, 0, [UIntPtr]::Zero); Start-Sleep -Milliseconds 90; [P]::mouse_event(4, 0, 0, 0, [UIntPtr]::Zero)
}
if ($Key) {
	$vk = [byte][System.Windows.Forms.Keys]::$Key
	[P]::keybd_event($vk, 0, 0, [UIntPtr]::Zero); Start-Sleep -Milliseconds ([int]($Hold * 1000)); [P]::keybd_event($vk, 0, 2, [UIntPtr]::Zero)
}
Start-Sleep -Milliseconds $Wait
if ($Shot) { & "$PSScriptRoot\grab_screen.ps1" -Out $Shot }
