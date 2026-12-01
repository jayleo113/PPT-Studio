<#
.SYNOPSIS
    Apply motion_spec.json to a .pptx file via PowerPoint COM TimeLine.MainSequence.
#>
param(
    [Parameter(Mandatory = $true)][string]$PptxPath,
    [Parameter(Mandatory = $true)][string]$MotionSpecPath
)

$ErrorActionPreference = "Stop"
$resolvedPptx = (Resolve-Path $PptxPath).Path
$spec = Get-Content $MotionSpecPath -Raw -Encoding UTF8 | ConvertFrom-Json

$pptApp = $null
$pres = $null
$appliedTotal = 0
$perSlide = @()

try {
    $pptApp = New-Object -ComObject PowerPoint.Application
    $pres = $pptApp.Presentations.Open($resolvedPptx, $false, $false, $false)

    foreach ($sm in $spec.slides) {
        $slideIdx = [int]$sm.slide_index
        if ($slideIdx -lt 1 -or $slideIdx -gt $pres.Slides.Count) { continue }
        $slide = $pres.Slides.Item($slideIdx)
        $seq = $slide.TimeLine.MainSequence

        foreach ($st in $sm.steps) {
            $targetShape = $null
            foreach ($sh in $slide.Shapes) {
                if ($sh.Name -eq $st.shape_name) {
                    $targetShape = $sh
                    break
                }
            }
            if ($targetShape -eq $null) { continue }

            # 10 = msoAnimEffectFade, 1 = msoAnimEffectAppear, 22 = msoAnimEffectWipe
            $effectId = if ($st.effect -eq "appear") { 1 } elseif ($st.effect -eq "wipe") { 22 } else { 10 }
            # 1 = msoAnimTriggerOnPageClick, 2 = msoAnimTriggerWithPrevious
            $triggerId = if ($st.trigger -eq "with_previous") { 2 } else { 1 }

            $eff = $seq.AddEffect($targetShape, $effectId, 0, $triggerId)
            $eff.Timing.Duration = [single]$st.duration_s
            $appliedTotal++
        }

        $perSlide += @{
            slide_index = $slideIdx
            main_sequence_count = $seq.Count
        }
    }

    $pres.Save()
    @{
        status = "ok"
        pptx = $resolvedPptx
        applied_effects = $appliedTotal
        slides = $perSlide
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
