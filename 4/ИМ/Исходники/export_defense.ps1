param(
    [Parameter(Mandatory=$true)][string]$SlidesDirectory,
    [Parameter(Mandatory=$true)][string]$DocumentsDirectory,
    [Parameter(Mandatory=$true)][string]$WorkingDirectory
)
$ErrorActionPreference='Stop'
$imBuild=[IO.Path]::GetFullPath($WorkingDirectory)
[void][IO.Directory]::CreateDirectory($imBuild)
$imLegacy=Join-Path $imBuild 'Для_СДО'
[void][IO.Directory]::CreateDirectory($imLegacy)
$imPowerPoint=New-Object -ComObject PowerPoint.Application
try {
    foreach($imFile in Get-ChildItem -LiteralPath $SlidesDirectory -Filter '*.pptx') {
        $imDeck=$null
        try {
            $imDeck=$imPowerPoint.Presentations.Open($imFile.FullName,-1,0,0)
            $imImages=Join-Path $imBuild $imFile.BaseName
            [void][IO.Directory]::CreateDirectory($imImages)
            $imDeck.Export($imImages,'PNG',1600,900)
            $imDeck.SaveAs((Join-Path $imBuild ($imFile.BaseName+'.pdf')),32)
            $imDeck.SaveAs((Join-Path $imLegacy ($imFile.BaseName+'.ppt')),1)
            [PSCustomObject]@{Presentation=$imFile.Name;Slides=$imDeck.Slides.Count;Legacy='ppt';Rendered=$imImages}
        } finally {
            if($imDeck){$imDeck.Close();[void][Runtime.InteropServices.Marshal]::ReleaseComObject($imDeck)}
        }
    }
} finally {
    $imPowerPoint.Quit();[void][Runtime.InteropServices.Marshal]::ReleaseComObject($imPowerPoint)
}
$imWord=New-Object -ComObject Word.Application
$imWord.Visible=$false;$imWord.DisplayAlerts=0;$imWord.AutomationSecurity=3
try {
    foreach($imFile in Get-ChildItem -LiteralPath $DocumentsDirectory -Filter 'ИМ_ПР*.docx') {
        $imDocument=$null
        try {
            $imDocument=$imWord.Documents.Open($imFile.FullName,$false,$true,$false)
            $imDocument.SaveAs2((Join-Path $imLegacy ($imFile.BaseName+'.doc')),0)
            [PSCustomObject]@{Document=$imFile.Name;Legacy='doc';Pages=$imDocument.ComputeStatistics(2)}
        } finally {
            if($imDocument){$imDocument.Close(0);[void][Runtime.InteropServices.Marshal]::ReleaseComObject($imDocument)}
        }
    }
} finally {
    $imWord.Quit();[void][Runtime.InteropServices.Marshal]::ReleaseComObject($imWord)
}
