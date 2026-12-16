$EsminiExe = "C:\esmini\bin\esmini.exe"

if (!(Test-Path $EsminiExe)) {
    Write-Host "No encuentro esmini en $EsminiExe"
    Write-Host "Edita `$EsminiExe en run_all_esmini.ps1 si lo tienes en otra ruta."
    exit 1
}

$scenarios = @(
    ".\xosc\s01_alcance_urbano_esmini.xosc",
    ".\xosc\s02_frontolateral_interseccion_urbano_esmini.xosc",
    ".\xosc\s03_atropello_urbano_esmini.xosc",
    ".\xosc\s04_frontal_interurbana_esmini.xosc",
    ".\xosc\s05_salida_de_via_interurbana_esmini.xosc"
)

foreach ($osc in $scenarios) {
    Write-Host ""
    Write-Host "Ejecutando $osc"
    & $EsminiExe --window 60 60 1200 700 --pause --osc $osc
}
