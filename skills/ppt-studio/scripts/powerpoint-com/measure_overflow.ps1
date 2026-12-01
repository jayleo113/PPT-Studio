<#
.SYNOPSIS
    Measure actual PowerPoint COM TextFrame2.TextRange.BoundHeight vs Shape.Height.
#>
param(
    [Parameter(Mandatory = $true)][string]$PptxPath
)

$ErrorActionPreference = "Stop"
$resolvedPptx = (Resolve-Path $PptxPath).Path
$pptApp = $null
$pres = $null
$issues = @()

try {
    $pptApp = New-Object -ComObject PowerPoint.Application
    $pres = $pptApp.Presentations.Open($resolvedPptx, $true, $false, $false)

    for ($i = 1; $i -le $pres.Slides.Count; $i++) {
        $slide = $pres.Slides.Item($i)
        foreach ($sh in $slide.Shapes) {
            if ($sh.HasTextFrame -eq -1 -and $sh.TextFrame2.HasText -eq -1) {
                $boundH = [double]$sh.TextFrame2.TextRange.BoundHeight
                $boxH = [double]$sh.Height
                if ($boundH -gt ($boxH + 4.0)) {
                    $issues += @{
                        slide = $i
                        shape_name = $sh.Name
                        bound_height_pt = [math]::Round($boundH, 2)
                        box_height_pt = [math]::Round($boxH, 2)
                    }
                }
            }
        }
    }

    @{
        status = if ($issues.Count -eq 0) { "PASS" } else { "WARN" }
        slide_count = $pres.Slides.Count
        issues = $issues
    } | ConvertTo-Json -Compress -Depth 4
}
finally {
    if ($pres -ne $null) {
        try { $pres.Close() } catch {}
        [System.Runtime.Interopservices.Marshal]::ReleaseComObject($pres) | Out-Null
    }
    if ($pptApp -ne $null) {
        try { $pptApp.Quit() } catch {}
        [System.Runtime.Interopservices.Marshal]::ReleaseComObject($pptApp) | Out-Null
    }
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
}
