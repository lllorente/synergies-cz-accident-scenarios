@echo off
set ESMINI_EXE=C:\esmini\bin\esmini.exe

if not exist "%ESMINI_EXE%" (
  echo No encuentro esmini en %ESMINI_EXE%
  echo Edita esta variable dentro de run_all_esmini.bat si lo tienes en otra ruta.
  pause
  exit /b 1
)

echo.
echo Ejecutando S01...
"%ESMINI_EXE%" --window 60 60 1200 700 --pause --osc ".\xosc\s01_alcance_urbano_esmini.xosc"

echo.
echo Ejecutando S02...
"%ESMINI_EXE%" --window 60 60 1200 700 --pause --osc ".\xosc\s02_frontolateral_interseccion_urbano_esmini.xosc"

echo.
echo Ejecutando S03...
"%ESMINI_EXE%" --window 60 60 1200 700 --pause --osc ".\xosc\s03_atropello_urbano_esmini.xosc"

echo.
echo Ejecutando S04...
"%ESMINI_EXE%" --window 60 60 1200 700 --pause --osc ".\xosc\s04_frontal_interurbana_esmini.xosc"

echo.
echo Ejecutando S05...
"%ESMINI_EXE%" --window 60 60 1200 700 --pause --osc ".\xosc\s05_salida_de_via_interurbana_esmini.xosc"

pause
