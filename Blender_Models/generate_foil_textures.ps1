# Generates crisp high-resolution pharmaceutical foil textures (PNG) for Blender UV mapping
# Matches the finalized designs and reference photos for all 5 medicines.

Add-Type -AssemblyName System.Drawing

$outDir = Join-Path $PSScriptRoot "textures"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

function New-BrushGrad($rect, $c1, $c2, $angle = 35) {
    return New-Object System.Drawing.Drawing2D.LinearGradientBrush($rect, $c1, $c2, $angle)
}

function Draw-RoundedRectPath($x, $y, $w, $h, $r) {
    $path = New-Object System.Drawing.Drawing2D.GraphicsPath
    $d = $r * 2
    $path.AddArc($x, $y, $d, $d, 180, 90)
    $path.AddArc($x + $w - $d, $y, $d, $d, 270, 90)
    $path.AddArc($x + $w - $d, $y + $h - $d, $d, $d, 0, 90)
    $path.AddArc($x, $y + $h - $d, $d, $d, 90, 90)
    $path.CloseFigure()
    return $path
}

function Draw-QRBlock($g, $qx, $qy, $cell) {
    $brush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(240, 17, 17, 17))
    for ($r = 0; $r -lt 14; $r++) {
        for ($c = 0; $c -lt 14; $c++) {
            $isCorner = (($r -lt 4 -and $c -lt 4) -or ($r -lt 4 -and $c -ge 10) -or ($r -ge 10 -and $c -lt 4))
            if ($isCorner -or ((($r * 7 + $c * 11 + $r * $c) % 3) -eq 0)) {
                $g.FillRectangle($brush, [float]($qx + $c * $cell), [float]($qy + $r * $cell), [float]($cell - 0.8), [float]($cell - 0.8))
            }
        }
    }
    $brush.Dispose()
}

function Draw-PocketImpressions($g, $W, $H, $cols, $rows, $spX, $spY, $faceW, $faceH, $rxWorld, $ryWorld, $skipMiddleRows, $darkCol, $lightCol) {
    $totalW = ($cols - 1) * $spX
    $totalH = ($rows - 1) * $spY
    $penDark = New-Object System.Drawing.Pen($darkCol, 3.0)
    $penLight = New-Object System.Drawing.Pen($lightCol, 2.0)

    for ($r = 0; $r -lt $rows; $r++) {
        for ($c = 0; $c -lt $cols; $c++) {
            if ($skipMiddleRows -and $c -eq 1 -and ($r -eq 1 -or $r -eq 2)) { continue }
            $wx = -$totalW / 2.0 + $c * $spX
            $wy = -$totalH / 2.0 + $r * $spY
            # On Back UV: X mirrored, Y flipped to canvas top-down
            $u = 0.5 - ($wx / $faceW)
            $v = 0.5 - ($wy / $faceH)
            $cx = $u * $W
            $cy = $v * $H
            $rx = ($rxWorld / $faceW) * $W
            $ry = ($ryWorld / $faceH) * $H
            $g.DrawEllipse($penDark, [float]($cx - $rx), [float]($cy - $ry), [float]($rx * 2), [float]($ry * 2))
            $g.DrawEllipse($penLight, [float]($cx - $rx + 3), [float]($cy - $ry + 3), [float]($rx * 2 - 6), [float]($ry * 2 - 6))
        }
    }
    $penDark.Dispose()
    $penLight.Dispose()
}

# 1. Shared Bump Maps (knurled aluminium foil textures)
$bBmp = New-Object System.Drawing.Bitmap(512, 512)
$bg = [System.Drawing.Graphics]::FromImage($bBmp)
$bg.Clear([System.Drawing.Color]::FromArgb(255, 128, 128, 128))
$bHi = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 195, 195, 195))
$bLo = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 85, 85, 85))
for ($y = 2; $y -lt 512; $y += 6) {
    $off = if (($y % 12) -eq 2) { 2 } else { 5 }
    for ($x = $off; $x -lt 512; $x += 6) {
        $bg.FillRectangle($bHi, $x, $y, 2, 2)
        $bg.FillRectangle($bLo, $x + 1, $y + 1, 1, 1)
    }
}
$bHi.Dispose(); $bLo.Dispose(); $bg.Dispose()
$bBmp.Save((Join-Path $outDir "knurl_bump.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$bBmp.Dispose()

function Setup-Graphics($bmp) {
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    return $g
}

function Draw-SilverBase($g, $W, $H, $c1, $c2, $cols, $rows) {
    $rect = New-Object System.Drawing.Rectangle(0, 0, $W, $H)
    $br = New-BrushGrad $rect $c1 $c2 32
    $g.FillRectangle($br, $rect)
    $br.Dispose()

    $pShine = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(30, 255, 255, 255), 1.5)
    for ($x = -$H; $x -lt ($W + $H); $x += 14) {
        $g.DrawLine($pShine, $x, 0, $x + $H, $H)
    }
    $pShine.Dispose()

    $pGrid = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(45, 50, 65, 85), 1.5)
    $pGrid.DashStyle = [System.Drawing.Drawing2D.DashStyle]::Dash
    for ($c = 1; $c -lt $cols; $c++) {
        $gx = [float](($W / $cols) * $c)
        $g.DrawLine($pGrid, $gx, 18, $gx, $H - 18)
    }
    for ($r = 1; $r -lt $rows; $r++) {
        $gy = [float](($H / $rows) * $r)
        $g.DrawLine($pGrid, 18, $gy, $W - 18, $gy)
    }
    $pGrid.Dispose()
}

# ==============================================================================
#  1. ACEMIZ (5x2 horizontal, silver foil + horizontal silver divider + blue/red print)
# ==============================================================================
$W = 1024; $H = 640
$cSilv1 = [System.Drawing.Color]::FromArgb(255, 224, 232, 240)
$cSilv2 = [System.Drawing.Color]::FromArgb(255, 198, 208, 220)

# Acemiz Front
$bmp = New-Object System.Drawing.Bitmap($W, $H)
$g = Setup-Graphics $bmp
Draw-SilverBase $g $W $H $cSilv1 $cSilv2 5 2
# Horizontal bright silver band
$sb = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(140, 245, 248, 252))
$g.FillRectangle($sb, 0, [int]($H * 0.47), $W, [int]($H * 0.06))
$sb.Dispose()
$g.Dispose()
$bmp.Save((Join-Path $outDir "acemiz_front.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()

# Acemiz Back
$bmp = New-Object System.Drawing.Bitmap($W, $H)
$g = Setup-Graphics $bmp
Draw-SilverBase $g $W $H $cSilv1 $cSilv2 5 2
Draw-PocketImpressions $g $W $H 5 2 1.46 1.18 7.73 2.68 0.56 0.30 $false ([System.Drawing.Color]::FromArgb(70,60,75,95)) ([System.Drawing.Color]::FromArgb(130,255,255,255))

$fBold = New-Object System.Drawing.Font("Arial", 24, [System.Drawing.FontStyle]::Bold)
$fMed  = New-Object System.Drawing.Font("Arial", 14, [System.Drawing.FontStyle]::Bold)
$fSm   = New-Object System.Drawing.Font("Arial", 10.5, [System.Drawing.FontStyle]::Regular)
$brNavy = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 24, 58, 122))
$brDark = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 22, 30, 42))
$brRed  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 200, 30, 40))
$brWht  = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::White)

foreach ($by in @(48, 355)) {
    $g.DrawString("Acemiz", $fBold, $brNavy, 68, $by)
    $g.DrawString("Aceclofenac Tablets", $fMed, $brDark, 68, $by + 36)
    $g.DrawString("Each film-coated tablet contains:", $fSm, $brDark, 68, $by + 62)
    $g.DrawString("Colours: Sunset Yellow FCF & Titanium Dioxide IP", $fSm, $brDark, 68, $by + 80)
    $g.DrawString("Dosage: As directed by the Physician.", $fSm, $brDark, 68, $by + 98)
    $g.DrawString("Store protected from light & moisture.", $fSm, $brDark, 68, $by + 116)
    $g.DrawString("Marketed by: LUPIN LTD.", $fMed, $brNavy, 68, $by + 144)

    $g.FillRectangle($brRed, 460, $by + 58, 380, 56)
    $g.DrawString("SCHEDULE H PRESCRIPTION DRUG - CAUTION", (New-Object System.Drawing.Font("Arial", 11, [System.Drawing.FontStyle]::Bold)), $brDark, 470, $by + 64)
    $g.DrawString("Not to be sold by retail without the prescription", $fSm, $brDark, 470, $by + 82)
    $g.DrawString("of a Registered Medical Practitioner.", $fSm, $brDark, 470, $by + 98)
}
# Silver divider strip across center
$brBand = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(230, 232, 238, 246))
$g.FillRectangle($brBand, 40, 294, $W - 80, 40)
$sfCenter = New-Object System.Drawing.StringFormat; $sfCenter.Alignment = [System.Drawing.StringAlignment]::Center
$g.DrawString("ACEMIZ   ·   FILM-COATED TABLETS", $fMed, $brNavy, ($W / 2), 304, $sfCenter)
$brBand.Dispose(); $sfCenter.Dispose(); $fBold.Dispose(); $fMed.Dispose(); $fSm.Dispose()
$brNavy.Dispose(); $brDark.Dispose(); $brRed.Dispose(); $brWht.Dispose()
$g.Dispose()
$bmp.Save((Join-Path $outDir "acemiz_back.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()

# ==============================================================================
#  2. MEFTAL 250 DT (4-2-4 portrait 3x4: silver front, gold/yellow printed back)
# ==============================================================================
$MW = 768; $MH = 840
$bmp = New-Object System.Drawing.Bitmap($MW, $MH)
$g = Setup-Graphics $bmp
Draw-SilverBase $g $MW $MH $cSilv1 $cSilv2 3 4
$g.Dispose()
$bmp.Save((Join-Path $outDir "meftal_front.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()

$bmp = New-Object System.Drawing.Bitmap($MW, $MH)
$g = Setup-Graphics $bmp
$cGold1 = [System.Drawing.Color]::FromArgb(255, 226, 198, 96)
$cGold2 = [System.Drawing.Color]::FromArgb(255, 202, 172, 68)
Draw-SilverBase $g $MW $MH $cGold1 $cGold2 3 4
Draw-PocketImpressions $g $MW $MH 3 4 1.48 1.18 4.62 5.04 0.54 0.28 $true ([System.Drawing.Color]::FromArgb(85,105,78,10)) ([System.Drawing.Color]::FromArgb(120,255,248,200))

function Draw-MeftalPanel($g, $cx, $topY, $sc) {
    $st = $g.Save()
    $g.TranslateTransform($cx, $topY)
    $g.ScaleTransform($sc, $sc)
    $brBlk = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 17, 17, 17))
    $brRed = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 200, 34, 38))
    $penBlk = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 17, 17, 17), 2.5)
    $fSm  = New-Object System.Drawing.Font("Arial", 8.5)
    $fB8  = New-Object System.Drawing.Font("Arial", 8.5, [System.Drawing.FontStyle]::Bold)
    $fB14 = New-Object System.Drawing.Font("Arial", 14, [System.Drawing.FontStyle]::Bold)
    $fB18 = New-Object System.Drawing.Font("Arial", 18, [System.Drawing.FontStyle]::Bold)
    $sfC  = New-Object System.Drawing.StringFormat; $sfC.Alignment = [System.Drawing.StringAlignment]::Center

    $lx = -110
    $g.DrawString("Dosage : As prescribed by the Physician.", $fSm, $brBlk, $lx, 10)
    $g.DrawString("Store protected from light and moisture", $fSm, $brBlk, $lx, 22)
    $g.DrawString("at a temperature not exceeding 30°C.", $fSm, $brBlk, $lx, 34)
    $g.DrawString("Keep out of reach of children.", $fSm, $brBlk, $lx, 46)

    $fB75 = New-Object System.Drawing.Font("Arial", 7.4, [System.Drawing.FontStyle]::Bold)
    $g.FillRectangle($brRed, $lx, 60, 224, 38)
    $g.DrawString("SCHEDULE H PRESCRIPTION DRUG - CAUTION", $fB75, $brBlk, $lx + 4, 64)
    $g.DrawString("Not to be sold by retail without prescription", $fSm, $brBlk, $lx + 4, 76)
    $g.DrawString("of a Registered Medical Practitioner.", $fSm, $brBlk, $lx + 4, 87)
    $fB75.Dispose()

    $g.DrawString("BLUE CROSS LABORATORIES PVT. LTD.", $fB8, $brBlk, $lx, 106)
    $g.DrawString("Rx Mefenamic Acid", $fB14, $brBlk, $lx, 126)
    $g.DrawString("Dispersible Tablets", $fB14, $brBlk, $lx, 146)

    $path = Draw-RoundedRectPath $lx 168 220 34 6
    $g.DrawPath($penBlk, $path)
    $path.Dispose()
    $g.DrawString("MEFTAL - 250 DT", $fB18, $brBlk, 0, 172, $sfC)

    $g.DrawString("Each Dispersible Uncoated Tablet Contains:", $fB8, $brBlk, $lx, 210)
    $g.DrawString("Mefenamic Acid IP .......... 250 mg", $fSm, $brBlk, $lx, 224)
    $g.DrawString("Excipients ......................... q.s.", $fSm, $brBlk, $lx, 236)
    $g.DrawString("Colour : Tartrazine", $fSm, $brBlk, $lx, 248)
    $g.DrawString("Tablets are Sweetened and Flavoured", $fSm, $brBlk, $lx, 262)
    $g.DrawString("Disperse in water immediately before use", $fSm, $brBlk, $lx, 274)

    $sfC.Dispose(); $fSm.Dispose(); $fB8.Dispose(); $fB14.Dispose(); $fB18.Dispose()
    $brBlk.Dispose(); $brRed.Dispose(); $penBlk.Dispose()
    $g.Restore($st)
}

Draw-MeftalPanel $g ($MW / 2) 252 1.0
Draw-MeftalPanel $g ($MW * 0.175) 56 0.78
Draw-MeftalPanel $g ($MW * 0.825) 56 0.78
Draw-MeftalPanel $g ($MW * 0.175) 470 0.78
Draw-MeftalPanel $g ($MW * 0.825) 470 0.78

$brBlk2 = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 17, 17, 17))
$fVert = New-Object System.Drawing.Font("Arial", 11, [System.Drawing.FontStyle]::Bold)
$sfC2 = New-Object System.Drawing.StringFormat; $sfC2.Alignment = [System.Drawing.StringAlignment]::Center
foreach ($vx in @([int]($MW / 3), [int](2 * $MW / 3))) {
    $st = $g.Save()
    $g.TranslateTransform($vx, $MH / 2)
    $g.RotateTransform(-90)
    $g.DrawString("MEFTAL - 250 DT     ·     MEFTAL - 250 DT     ·     MEFTAL - 250 DT", $fVert, $brBlk2, 0, -8, $sfC2)
    $g.Restore($st)
}
$sfC2.Dispose(); $fVert.Dispose(); $brBlk2.Dispose()
$g.Dispose()
$bmp.Save((Join-Path $outDir "meftal_back.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()

# ==============================================================================
#  3. MELECOBALAMINE (3x5 = 15 tablets: dark maroon-red + horizontal silver stripe front, silver + red/blue back)
# ==============================================================================
$bmp = New-Object System.Drawing.Bitmap($W, $H)
$g = Setup-Graphics $bmp
$rect = New-Object System.Drawing.Rectangle(0, 0, $W, $H)
$brRedBg = New-BrushGrad $rect ([System.Drawing.Color]::FromArgb(255, 134, 18, 38)) ([System.Drawing.Color]::FromArgb(255, 108, 12, 28)) 30
$g.FillRectangle($brRedBg, $rect); $brRedBg.Dispose()

# Distinctive horizontal silver stripe across upper-middle band (matching ref photo)
$sY = [int]($H * 0.34); $sH = [int]($H * 0.13)
$sRect = New-Object System.Drawing.Rectangle(0, $sY, $W, $sH)
$brSilv = New-BrushGrad $sRect ([System.Drawing.Color]::FromArgb(255, 206, 214, 224)) ([System.Drawing.Color]::FromArgb(255, 240, 244, 248)) 12
$g.FillRectangle($brSilv, $sRect); $brSilv.Dispose()

# Knurled embossing grid
$bHiF = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(42, 255, 255, 255))
for ($y = 4; $y -lt $H; $y += 8) {
    $off = if (($y % 16) -eq 4) { 4 } else { 8 }
    for ($x = $off; $x -lt $W; $x += 8) { $g.FillRectangle($bHiF, $x, $y, 3, 3) }
}
$bHiF.Dispose(); $g.Dispose()
$bmp.Save((Join-Path $outDir "melecobalamine_front.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()

$bmp = New-Object System.Drawing.Bitmap($W, $H)
$g = Setup-Graphics $bmp
Draw-SilverBase $g $W $H $cSilv1 $cSilv2 5 3
Draw-PocketImpressions $g $W $H 5 3 1.22 1.12 6.54 3.80 0.44 0.38 $false ([System.Drawing.Color]::FromArgb(90,55,65,80)) ([System.Drawing.Color]::FromArgb(145,255,255,255))

$brRedTxt = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 200, 30, 43))
$brBluBox = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 29, 84, 184))
$brBlkTxt = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 31, 41, 55))
$brWhtTxt = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::White)
$penBox   = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 51, 65, 85), 2.0)
$fT = New-Object System.Drawing.Font("Arial", 20, [System.Drawing.FontStyle]::Bold)
$fB = New-Object System.Drawing.Font("Arial", 12, [System.Drawing.FontStyle]::Bold)
$fS = New-Object System.Drawing.Font("Arial", 10.5)
$sfC = New-Object System.Drawing.StringFormat; $sfC.Alignment = [System.Drawing.StringAlignment]::Center

foreach ($px in @(165, 512, 859)) {
    $st = $g.Save()
    $g.TranslateTransform($px, [float]($H * 0.56))
    $g.RotateTransform(-90)
    $g.DrawString("Melecobalamine", $fT, $brRedTxt, -155, -52)
    $path = Draw-RoundedRectPath 45 -52 108 24 6
    $g.FillPath($brBluBox, $path); $path.Dispose()
    $g.DrawString("15 TABLETS", $fB, $brWhtTxt, 99, -49, $sfC)
    $g.DrawString("Each film-coated tablet · Store in a cool, dry place", $fS, $brBlkTxt, -155, -20)
    $g.DrawRectangle($penBox, -155, 2, 310, 40)
    $g.DrawString("Protect from direct light and moisture.", $fS, $brBlkTxt, -145, 7)
    $g.DrawString("Keep all medicines out of reach of children.", $fS, $brBlkTxt, -145, 23)
    $g.Restore($st)
}
$brTopSt = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(185, 30, 41, 120))
$g.FillRectangle($brTopSt, 72, 42, $W - 144, 16)
$g.FillRectangle($brRedTxt, 72, $H - 52, 180, 9)
$g.FillRectangle($brRedTxt, $W - 252, $H - 52, 180, 9)
$brTopSt.Dispose(); $sfC.Dispose(); $fT.Dispose(); $fB.Dispose(); $fS.Dispose()
$brRedTxt.Dispose(); $brBluBox.Dispose(); $brBlkTxt.Dispose(); $brWhtTxt.Dispose(); $penBox.Dispose()
$g.Dispose()
$bmp.Save((Join-Path $outDir "melecobalamine_back.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()

# ==============================================================================
#  4. MONTAIR (3x5 = 15 tablets Alu-Alu: metallic silver front & printed black/red back)
# ==============================================================================
$bmp = New-Object System.Drawing.Bitmap($W, $H)
$g = Setup-Graphics $bmp
Draw-SilverBase $g $W $H $cSilv1 $cSilv2 5 3
$g.Dispose()
$bmp.Save((Join-Path $outDir "montair_front.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()

$bmp = New-Object System.Drawing.Bitmap($W, $H)
$g = Setup-Graphics $bmp
Draw-SilverBase $g $W $H $cSilv1 $cSilv2 5 3
Draw-PocketImpressions $g $W $H 5 3 1.18 1.18 6.51 3.86 0.43 0.43 $false ([System.Drawing.Color]::FromArgb(85,65,75,90)) ([System.Drawing.Color]::FromArgb(135,255,255,255))

$brBlk = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 17, 17, 17))
$brRed = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 200, 30, 40))
$fBig  = New-Object System.Drawing.Font("Arial", 18, [System.Drawing.FontStyle]::Bold)
$fBr   = New-Object System.Drawing.Font("Arial", 24, [System.Drawing.FontStyle]::Bold)
$fTxt  = New-Object System.Drawing.Font("Arial", 10.5)
$fBold = New-Object System.Drawing.Font("Arial", 10.5, [System.Drawing.FontStyle]::Bold)

for ($bx = 90; $bx -lt 700; $bx += 155) { $g.DrawString("montair - LC", $fBold, $brRed, $bx, $H - 28) }
foreach ($by in @(190, 430)) {
    $g.DrawString("Montelukast Sodium and Levocetirizine", $fBig, $brBlk, 54, $by - 58)
    $g.DrawString("Hydrochloride Tablets IP", $fBig, $brBlk, 54, $by - 32)
    $g.DrawString("montair - LC", $fBr, $brRed, 54, $by - 2)
    $g.DrawString("Each uncoated bilayered tablet contains:", $fTxt, $brBlk, 54, $by + 36)
    $g.DrawString("Montelukast Sodium IP eq. to Montelukast ... 10 mg", $fTxt, $brBlk, 54, $by + 52)
    $g.DrawString("Levocetirizine Hydrochloride IP ................... 5 mg", $fTxt, $brBlk, 54, $by + 68)
    $g.DrawString("Colours: Yellow Oxide of Iron & Red Oxide of Iron", $fTxt, $brBlk, 54, $by + 84)
    $g.DrawString("Dosage: As directed by the Physician.", $fTxt, $brBlk, 425, $by + 36)
    $g.DrawString("Store protected from light & moisture", $fTxt, $brBlk, 425, $by + 52)
    $g.DrawString("at a temperature not exceeding 30°C.", $fTxt, $brBlk, 425, $by + 68)
    $g.DrawString("Keep out of reach of children.", $fTxt, $brBlk, 425, $by + 84)
}
# Vertical Red Schedule H warning box
$st = $g.Save()
$g.FillRectangle($brRed, 720, 145, 74, 345)
$g.TranslateTransform(757, 318); $g.RotateTransform(-90)
$sfC = New-Object System.Drawing.StringFormat; $sfC.Alignment = [System.Drawing.StringAlignment]::Center
$fSH = New-Object System.Drawing.Font("Arial", 9.5, [System.Drawing.FontStyle]::Bold)
$g.DrawString("SCHEDULE H PRESCRIPTION DRUG - CAUTION", $fSH, $brBlk, 0, -24, $sfC)
$g.DrawString("Not to be sold by retail without the prescription", $fTxt, $brBlk, 0, -6, $sfC)
$g.DrawString("of a Registered Medical Practitioner.", $fTxt, $brBlk, 0, 10, $sfC)
$fSH.Dispose()
$g.Restore($st)

# Holographic stripe
$hH = $H - 32
$hRect = New-Object System.Drawing.Rectangle(808, 16, 44, $hH)
$hBr = New-BrushGrad $hRect ([System.Drawing.Color]::FromArgb(120, 147, 197, 253)) ([System.Drawing.Color]::FromArgb(120, 244, 114, 182)) 90
$g.FillRectangle($hBr, $hRect); $hBr.Dispose()
$st = $g.Save(); $g.TranslateTransform(830, $H / 2); $g.RotateTransform(-90)
$g.DrawString("Cipla     ·     montair-LC     ·     Cipla", $fBold, $brBlk, 0, -8, $sfC)
$g.Restore($st)

# Right margin print
$st = $g.Save(); $g.TranslateTransform(906, [float]($H * 0.62)); $g.RotateTransform(-90)
$g.DrawString("RS. 407.08 FOR 15 TABS.", (New-Object System.Drawing.Font("Arial", 14, [System.Drawing.FontStyle]::Bold)), $brBlk, -45, -24)
$g.DrawString("B.NO.5SN0220", (New-Object System.Drawing.Font("Arial", 13, [System.Drawing.FontStyle]::Bold)), $brBlk, -45, 0)
$g.DrawString("MFD.JAN.25 EXP.DEC.26", (New-Object System.Drawing.Font("Arial", 13, [System.Drawing.FontStyle]::Bold)), $brBlk, -45, 22)
$g.Restore($st)
Draw-QRBlock $g 878 510 5

$sfC.Dispose(); $fBig.Dispose(); $fBr.Dispose(); $fTxt.Dispose(); $fBold.Dispose(); $brBlk.Dispose(); $brRed.Dispose()
$g.Dispose()
$bmp.Save((Join-Path $outDir "montair_back.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()

# ==============================================================================
#  5. ZINCOVIT (3x5 = 15 tablets Alu-Alu: diagonal Zincovit/apex front, full table back)
# ==============================================================================
$bmp = New-Object System.Drawing.Bitmap($W, $H)
$g = Setup-Graphics $bmp
Draw-SilverBase $g $W $H $cSilv1 $cSilv2 5 3
$brDiag1 = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(205, 36, 44, 52))
$fDiag1  = New-Object System.Drawing.Font("Arial", 14, [System.Drawing.FontStyle]::Bold)
$fDiag2  = New-Object System.Drawing.Font("Arial", 11, [System.Drawing.FontStyle]::Bold)
$sfC = New-Object System.Drawing.StringFormat; $sfC.Alignment = [System.Drawing.StringAlignment]::Center
# Diagonal Zincovit & apex branding placed cleanly in the open flat spaces between the 3x5 blister domes
$colGaps = @(205, 410, 614, 819)
$rowGaps = @(213, 427)
foreach ($fy in $rowGaps) {
    foreach ($fx in $colGaps) {
        $st = $g.Save()
        $g.TranslateTransform($fx, $fy)
        $g.RotateTransform(-35)
        $g.DrawString("Zincovit", $fDiag1, $brDiag1, 0, -13, $sfC)
        $g.DrawString("apex", $fDiag2, $brDiag1, 0, 5, $sfC)
        $g.Restore($st)
    }
}
$sfC.Dispose(); $fDiag1.Dispose(); $fDiag2.Dispose(); $brDiag1.Dispose(); $g.Dispose()
$bmp.Save((Join-Path $outDir "zincovit_front.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()

$bmp = New-Object System.Drawing.Bitmap($W, $H)
$g = Setup-Graphics $bmp
Draw-SilverBase $g $W $H $cSilv1 $cSilv2 5 3
Draw-PocketImpressions $g $W $H 5 3 1.18 1.18 6.51 3.86 0.43 0.43 $false ([System.Drawing.Color]::FromArgb(85,65,75,90)) ([System.Drawing.Color]::FromArgb(135,255,255,255))

$brRed = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 185, 28, 28))
$brBlk = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 17, 17, 17))
$brWht = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::White)
$brBlu = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 2, 104, 181))
$brGrn = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 21, 128, 61))
$penBlk = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 17, 17, 17), 1.6)
$penGrn = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 21, 128, 61), 2.5)
$sfC = New-Object System.Drawing.StringFormat; $sfC.Alignment = [System.Drawing.StringAlignment]::Center

$ribCols = @(
    [System.Drawing.Color]::FromArgb(255, 29, 78, 216),
    [System.Drawing.Color]::FromArgb(255, 21, 128, 61),
    [System.Drawing.Color]::FromArgb(255, 234, 179, 8),
    [System.Drawing.Color]::FromArgb(255, 234, 88, 12)
)
foreach ($dx in @(185, 560)) {
    $pts = @([System.Drawing.Point]::new($dx - 130, 22), [System.Drawing.Point]::new($dx + 140, 22), [System.Drawing.Point]::new($dx + 140, 175))
    $g.FillPolygon($brRed, $pts)
    for ($ri = 0; $ri -lt 4; $ri++) {
        $pRib = New-Object System.Drawing.Pen($ribCols[$ri], 9.0)
        $g.DrawLine($pRib, $dx - 120 + $ri * 14, 24, $dx + 128 + $ri * 14, 165)
        $pRib.Dispose()
    }
    $st = $g.Save(); $g.TranslateTransform($dx + 22, 74); $g.RotateTransform(28.5)
    $g.FillRectangle($brWht, -100, -16, 200, 30)
    $g.DrawString("Zincovit", (New-Object System.Drawing.Font("Arial", 20, [System.Drawing.FontStyle]::Bold)), $brBlk, 0, -14, $sfC)
    $g.Restore($st)

    $st = $g.Save(); $g.TranslateTransform($dx - 24, 124); $g.RotateTransform(28.5)
    $fSub = New-Object System.Drawing.Font("Arial", 10, [System.Drawing.FontStyle]::Bold)
    $g.DrawString("Multivitamin, Multimineral with", $fSub, $brBlk, 0, -10, $sfC)
    $g.DrawString("Grape Seed Extract Tablets", $fSub, $brBlk, 0, 4, $sfC)
    $g.DrawString("NUTRACEUTICAL", $fSub, $brBlk, 0, 22, $sfC)
    $fSub.Dispose(); $g.Restore($st)
}

# Blue Zincovit® + 15 Tablets + Green Veg symbol
$g.DrawString("Zincovit®", (New-Object System.Drawing.Font("Arial", 28, [System.Drawing.FontStyle]::Bold)), $brBlu, 742, 42)
$g.DrawString("15 Tablets", (New-Object System.Drawing.Font("Arial", 13, [System.Drawing.FontStyle]::Bold)), $brBlk, 746, 84)
$g.DrawRectangle($penGrn, 862, 82, 22, 22)
$g.FillEllipse($brGrn, 867, 87, 12, 12)

# Nutritional table
$tx = 320; $ty = 205; $tw = 640; $th = 278
$brTblBg = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(165, 235, 240, 245))
$g.FillRectangle($brTblBg, $tx, $ty, $tw, $th); $brTblBg.Dispose()
$g.DrawRectangle($penBlk, $tx, $ty, $tw, $th)
$g.DrawLine($penBlk, $tx, $ty + 26, $tx + $tw, $ty + 26)
$g.DrawLine($penBlk, $tx + 210, $ty, $tx + 210, $ty + 205)
$g.DrawLine($penBlk, $tx + 425, $ty, $tx + 425, $ty + 205)
$g.DrawLine($penBlk, $tx, $ty + 205, $tx + $tw, $ty + 205)

$fTH = New-Object System.Drawing.Font("Arial", 9.5, [System.Drawing.FontStyle]::Bold)
$fTC = New-Object System.Drawing.Font("Arial", 9.0)
$g.DrawString("Nutritional Information (Approx.)", $fTH, $brBlk, $tx + 6, $ty + 5)
$g.DrawString("Vitamins & Minerals / Tablet", $fTH, $brBlk, $tx + 216, $ty + 5)
$g.DrawString("Essential Micronutrients", $fTH, $brBlk, $tx + 431, $ty + 5)

$c1 = @("Energy .................. 2.5 kcal","Protein ................... 0.1 g","Carbohydrate ............ 0.5 g","Vitamin C ............... 80 mg","Grape Seed Extract ...... 50 mg","Vitamin B3 .............. 18 mg","Vitamin E ............... 10 mg")
$c2 = @("Zinc .................... 17 mg","Magnesium ................ 3 mg","Vitamin B5 ............... 3 mg","Vitamin B2 .............. 2.5 mg","Vitamin B6 .............. 2.4 mg","Vitamin B1 .............. 1.8 mg","Vitamin A ............. 1000 ug")
$c3 = @("Folic Acid ............. 150 ug","Iodine ................. 140 ug","Chromium ................ 50 ug","Selenium ................ 40 ug","Biotin .................. 30 ug","Copper .................. 30 ug","Vitamin D3 / B12 ... 5 ug / 2 ug")
for ($r = 0; $r -lt 7; $r++) {
    $ry = $ty + 34 + $r * 23
    $g.DrawString($c1[$r], $fTC, $brBlk, $tx + 8, $ry)
    $g.DrawString($c2[$r], $fTC, $brBlk, $tx + 218, $ry)
    $g.DrawString($c3[$r], $fTC, $brBlk, $tx + 433, $ry)
}
$g.DrawString("Ingredients: Sugar, Vitamins, Grape Seed Extract, Minerals, Glazing & Binding Agents.", $fTH, $brBlk, $tx + 8, $ty + 214)
$g.DrawString("Serving size: One tablet daily. NOT FOR MEDICINAL USE. Store below 30°C in a dry place.", $fTC, $brBlk, $tx + 8, $ty + 234)
$g.DrawString("Protect from direct sunlight. Keep out of reach of children.", $fTC, $brBlk, $tx + 8, $ty + 252)

$g.DrawString("Net Quantity: 15 Tablets", (New-Object System.Drawing.Font("Arial", 12, [System.Drawing.FontStyle]::Bold)), $brBlk, 48, 222)
$g.DrawString("apex®", (New-Object System.Drawing.Font("Arial", 28, [System.Drawing.FontStyle]::Bold)), $brRed, 48, 248)
$g.DrawString("Manufactured & Marketed in India by:", $fTH, $brBlk, 48, 294)
$g.DrawString("apex laboratories private limited", $fTC, $brBlk, 48, 312)
$g.DrawString("SIDCO Pharmaceutical Complex,", $fTC, $brBlk, 48, 327)
$g.DrawString("Alathur - 603110, Tamil Nadu.", $fTC, $brBlk, 48, 342)
$fsBoldItalic = [System.Drawing.FontStyle]([int][System.Drawing.FontStyle]::Bold -bor [int][System.Drawing.FontStyle]::Italic)
$g.DrawString("fssai", (New-Object System.Drawing.Font("Arial", 18, $fsBoldItalic)), $brBlk, 48, 372)
$g.DrawString("Lic. No. 10016042002450", $fTH, $brBlk, 48, 402)
Draw-QRBlock $g 216 368 4.5

$fBatch = New-Object System.Drawing.Font("Consolas", 13, [System.Drawing.FontStyle]::Bold)
$g.DrawString("B.No. ZVT25035     MFG.DATE FEB.2025     EXP.DATE JUL.2026", $fBatch, $brBlk, 64, 534)
$g.DrawString("M.R.P. Rs. 115.00 (INCL. OF ALL TAXES)   UNIT SALE PRICE Rs. 7.67/TABLET", $fBatch, $brBlk, 64, 566)

$fBatch.Dispose(); $fTH.Dispose(); $fTC.Dispose(); $sfC.Dispose()
$brRed.Dispose(); $brBlk.Dispose(); $brWht.Dispose(); $brBlu.Dispose(); $brGrn.Dispose(); $penBlk.Dispose(); $penGrn.Dispose()
$g.Dispose()
$bmp.Save((Join-Path $outDir "zincovit_back.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()

# ==============================================================================
#  6. DEFAULT SAMPLE FOIL (blank pharmaceutical silver foil, no brand name)
# ==============================================================================
$bmp = New-Object System.Drawing.Bitmap($W, $H)
$g = Setup-Graphics $bmp
Draw-SilverBase $g $W $H $cSilv1 $cSilv2 5 2
$g.Dispose()
$bmp.Save((Join-Path $outDir "sample_front.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Save((Join-Path $outDir "sample_back.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()

Write-Host "Generated all pharmaceutical foil PNG textures in $outDir"
