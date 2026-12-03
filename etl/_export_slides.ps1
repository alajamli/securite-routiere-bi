param(
    [string]$Pptx = "C:\Users\print-shop\p2-bi\docs\soutenance_point_avancement.pptx",
    [string]$OutDir = "C:\Users\print-shop\p2-bi\docs\img\slides"
)
$ErrorActionPreference = "Stop"
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
Get-ChildItem $OutDir -Filter *.png | Remove-Item -Force

$ppt = New-Object -ComObject PowerPoint.Application
try {
    $ppt.DisplayAlerts = 1
    $pres = $ppt.Presentations.Open($Pptx, $true, $false, $false)
    $i = 1
    foreach ($s in $pres.Slides) {
        $f = Join-Path $OutDir ("slide{0:D2}.png" -f $i)
        $s.Export($f, "PNG", 1600, 900)
        "  $f"
        $i++
    }
    $pres.Close()
} finally {
    $ppt.Quit()
    [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($ppt)
}
