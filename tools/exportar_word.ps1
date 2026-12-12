param([string]$Root = (Split-Path -Parent $PSScriptRoot))
$ErrorActionPreference = 'Stop'
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $paths = @((Join-Path $Root 'informes\Informe_Evaluacion_Sumativa_4_VetGestion.docx'))
    # Directorio de salida generado exclusivamente por generar_es4.py.
    $paths += [System.IO.Directory]::GetFiles((Join-Path $Root 'docs\pdf'), '*.docx')
    foreach ($path in $paths) {
        $doc = $word.Documents.Open($path, $false, $false)
        try {
            $doc.Fields.Update() | Out-Null
            foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
            $doc.Repaginate()
            foreach ($toc in $doc.TablesOfContents) { $toc.UpdatePageNumbers() }
            $doc.Save()
            $pdf = [System.IO.Path]::ChangeExtension($path, '.pdf')
            $doc.ExportAsFixedFormat($pdf, 17)
            "PDF generado: $([System.IO.Path]::GetFileName($pdf)) ($($doc.ComputeStatistics(2)) páginas)"
        } finally { $doc.Close(0) }
    }
} finally {
    $word.Quit()
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
}
