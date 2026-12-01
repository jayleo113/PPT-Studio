<#
.SYNOPSIS
    Native Microsoft PowerPoint COM renderer for PPT-Studio.
.DESCRIPTION
    Opens a .pptx file via PowerPoint.Application COM interface, exports PDF and
    per-slide 1920x1080 PNG images, and guarantees COM cleanup.
#>
param(
    [Parameter(Mandatory = $true)][string]$PptxPath,
    [Parameter(Mandatory = $true)][string]$OutDir,
    [int]$Width = 1920,
    [int]$Height = 1080,
    [switch]$ExportPdf
)

$ErrorActionPreference = "Stop"

$resolvedPptx = (Resolve-Path $PptxPath).Path
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$resolvedOut = (Resolve-Path $OutDir).Path

$pptApp = $null
$pres = $null

try {
    $pptApp = New-Object -ComObject PowerPoint.Application
    # WithWindow=$false keeps rendering headless when permitted by Office
    $pres = $pptApp.Presentations.Open($resolvedPptx, $true, $false, $false)

    if ($ExportPdf) {
        $pdfPath = Join-Path $resolvedOut "deck.pdf"
        # 32 = ppFixedFormatTypePDF
        $pres.SaveAs($pdfPath, 32)
    }

    $slideCount = $pres.Slides.Count
    for ($i = 1; $i -le $slideCount; $i++) {
        $slide = $pres.Slides.Item($i)
        $pngName = ("slide-{0:D2}.png" -f $i)
        $pngPath = Join-Path $resolvedOut $pngName
        $slide.Export($pngPath, "PNG", $Width, $Height)
    }

    $result = @{
        status      = "ok"
        renderer    = "powerpoint-com"
        pptx        = $resolvedPptx
        out_dir     = $resolvedOut
        slide_count = $slideCount
        width       = $Width
        height      = $Height
    }
    $result | ConvertTo-Json -Compress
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
