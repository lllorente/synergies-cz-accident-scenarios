# Paquete `esmini` · SYNERGIES

Este directorio contiene una versión preparada para probar los escenarios con **esmini**.

## Qué contiene

```text
esmini/
  xosc/
    s01_alcance_urbano_esmini.xosc
    s02_frontolateral_interseccion_urbano_esmini.xosc
    s03_atropello_urbano_esmini.xosc
    s04_frontal_interurbana_esmini.xosc
    s05_salida_de_via_interurbana_esmini.xosc

  xodr/
    synergies_straight_road.xodr
    synergies_cross_intersection.xodr
    synergies_interurban_curve.xodr

  run_all_esmini.bat
  run_all_esmini.ps1

md/
  README de descripción funcional de cada accidente

py/
  scripts Python/CARLA originales usados como referencia
```

## Importante

Estos `.xosc` son una **versión ejecutable/simplificada para esmini**, no una conversión 1:1 de CARLA.  
CARLA y esmini no comparten el mismo motor físico ni los mismos mapas. Por eso he incluido también los `.xodr` mínimos necesarios para que esmini tenga una red vial sobre la que reproducir los actores.

La finalidad de esta carpeta es:

1. abrir cada escenario con esmini;
2. comprobar que el caso se entiende visualmente;
3. entregar a partners un paquete autocontenido `.xosc + .xodr`;
4. mantener trazabilidad con los scripts Python/CARLA originales.

## Requisito

Tener esmini instalado, por ejemplo en:

```powershell
C:\esmini\bin\esmini.exe
```

## Validar que los XML están bien formados

Desde la carpeta `esmini`:

```powershell
python .\validate_xml_wellformed.py
```

Esto comprueba XML bien formado, no validación XSD completa de OpenSCENARIO.

## Ejecutar un escenario

Ejemplo con S03:

```powershell
C:\esmini\bin\esmini.exe --window 60 60 1200 700 --pause --osc .\xosc\s03_atropello_urbano_esmini.xosc
```

Ejemplo con S04:

```powershell
C:\esmini\bin\esmini.exe --window 60 60 1200 700 --pause --osc .\xosc\s04_frontal_interurbana_esmini.xosc
```

## Ejecutarlos todos

Con CMD:

```bat
run_all_esmini.bat
```

Con PowerShell:

```powershell
.\run_all_esmini.ps1
```

## Procedimiento recomendado para partners

1. Descomprimir `esmini.zip`.
2. Entrar en la carpeta `esmini`.
3. Ejecutar:

```powershell
python .\validate_xml_wellformed.py
```

4. Ejecutar un escenario:

```powershell
C:\esmini\bin\esmini.exe --window 60 60 1200 700 --pause --osc .\xosc\s01_alcance_urbano_esmini.xosc
```

5. Revisar visualmente:
   - posición inicial de actores;
   - movimiento;
   - punto de conflicto;
   - fin de escenario.

6. Si el partner usa otro runner, tomar estos `.xosc` como base ejecutable y ajustar:
   - catálogos de vehículos;
   - geometría OpenDRIVE;
   - controladores;
   - criterios de fin;
   - colisiones físicas.

## Escenarios

| Fichero | Accidente |
|---|---|
| `s01_alcance_urbano_esmini.xosc` | Alcance trasero urbano |
| `s02_frontolateral_interseccion_urbano_esmini.xosc` | Colisión frontolateral en intersección |
| `s03_atropello_urbano_esmini.xosc` | Atropello urbano |
| `s04_frontal_interurbana_esmini.xosc` | Frontal interurbana por adelantamiento |
| `s05_salida_de_via_interurbana_esmini.xosc` | Salida de vía interurbana |

## Nota técnica

Los movimientos principales se han implementado mediante `FollowTrajectoryAction` con `Polyline` y `WorldPosition`. Esta decisión hace los escenarios más reproducibles en esmini, porque no dependen de la búsqueda de waypoints de CARLA ni de los mapas `TownXX`.

Generado: 2026-07-09T11:41:39
