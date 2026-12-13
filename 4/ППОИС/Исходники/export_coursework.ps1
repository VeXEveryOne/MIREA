param([string]$Document = '4/ППОИС/КР_АлбахтинИВ.docx')
$ErrorActionPreference = 'Stop'
$taskInput = (Resolve-Path -LiteralPath $Document).Path
# Word may reuse an already-open document/PDF at the canonical path. Render a
# fresh staged package, then publish both files only after successful export.
$taskRepoRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\..'))
$taskStageDir = Join-Path $taskRepoRoot ('.cache/ppois-coursework-review/word-export/' + [guid]::NewGuid().ToString('N'))
[void](New-Item -ItemType Directory -Path $taskStageDir -Force)
$taskStageDocx = Join-Path $taskStageDir ([IO.Path]::GetFileName($taskInput))
Copy-Item -LiteralPath $taskInput -Destination $taskStageDocx
$taskWord = New-Object -ComObject Word.Application
$taskWord.Visible = $false
$taskWord.DisplayAlerts = 0
$taskWord.AutomationSecurity = 3
try {
    Write-Output 'Opening document'
    $taskDoc = $taskWord.Documents.Open($taskStageDocx, $false, $false, $false)
    Write-Output 'Preparing table of contents'
    $taskRange = $taskDoc.Content
    if ($taskRange.Find.Execute('[[TOC]]')) {
        $taskRange.Text = ''
        [void]$taskDoc.TablesOfContents.Add($taskRange, $true, 1, 3, $false, '', $true, $true, '', $true, $true, $true)
    }
    foreach ($taskName in @(-20,-21,-22)) {
        Write-Output "Formatting TOC style $taskName"
        $taskStyle = $taskDoc.Styles.Item([int]$taskName)
        $taskStyle.Font.Name = 'Times New Roman'
        $taskStyle.Font.Size = 14
        $taskStyle.Font.Bold = 0
        $taskStyle.ParagraphFormat.LineSpacingRule = 0
        $taskStyle.ParagraphFormat.SpaceBefore = 0
        $taskStyle.ParagraphFormat.SpaceAfter = 4
    }
    Write-Output 'Updating fields'
    $taskDoc.Repaginate()
    foreach ($taskToc in $taskDoc.TablesOfContents) { $taskToc.Update() }
    [void]$taskDoc.Fields.Update()
    foreach ($taskSection in $taskDoc.Sections) {
        foreach ($taskFooter in $taskSection.Footers) { [void]$taskFooter.Range.Fields.Update() }
    }
    $taskDoc.Repaginate()
    foreach ($taskToc in $taskDoc.TablesOfContents) { $taskToc.UpdatePageNumbers() }
    $taskDoc.Save()
    Write-Output 'Rendering PDF'
    $taskPdf = [IO.Path]::ChangeExtension($taskInput, '.pdf')
    $taskStagePdf = [IO.Path]::ChangeExtension($taskStageDocx, '.pdf')
    $taskDoc.ExportAsFixedFormat($taskStagePdf, 17)
    $taskPages = $taskDoc.ComputeStatistics(2)
    $taskDoc.Close(0)
    $taskDoc = $null
    if (-not (Test-Path -LiteralPath $taskStagePdf) -or (Get-Item -LiteralPath $taskStagePdf).Length -eq 0) {
        throw 'Word did not produce the staged PDF.'
    }
    Copy-Item -LiteralPath $taskStageDocx -Destination $taskInput -Force
    Copy-Item -LiteralPath $taskStagePdf -Destination $taskPdf -Force
    if ((Get-FileHash -LiteralPath $taskStagePdf).Hash -ne (Get-FileHash -LiteralPath $taskPdf).Hash) {
        throw 'The canonical PDF differs from the completed staged export.'
    }
    [PSCustomObject]@{Pages=$taskPages; DOCX=$taskInput; PDF=$taskPdf}
} finally {
    if ($taskDoc) { $taskDoc.Close(0) }
    $taskWord.Quit()
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($taskWord)
}
