# Guía rápida de inspección por consola

Para ver las características relevantes de un XML desde consola, busca estos bloques:

## 1. Características generales del accidente

```bat
findstr /C:"scenario_title" /C:"severity" /C:"accident_type" /C:"road_environment" s04_frontal_interurbana.xosc
```

## 2. Resumen causal, ADAS y criterios

```bat
findstr /C:"accident_summary" /C:"adas_relevance" /C:"story_phases" /C:"success_criteria" s04_frontal_interurbana.xosc
```

## 3. Parámetros operativos

```bat
findstr /C:"ParameterDeclaration" s04_frontal_interurbana.xosc
```

## 4. Actores y blueprints CARLA

```bat
findstr /C:"ScenarioObject" /C:"carla_blueprint" /C:"role_description" s04_frontal_interurbana.xosc
```

La ubicación XML exacta es:

```xml
OpenSCENARIO/FileHeader/Property
OpenSCENARIO/ParameterDeclarations/ParameterDeclaration
OpenSCENARIO/Entities/ScenarioObject/*/Properties/Property
```
