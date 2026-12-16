# S04 · Colisión frontal interurbana por adelantamiento imprudente en curva

**Nombre normalizado:** `s04_frontal_interurbana`  
**Severidad:** Grave  
**Tipo de accidente:** Head-on collision / colisión frontal  
**Entorno:** Interurbano  
**Mapa CARLA recomendado:** `Town04_Opt`  

## Descripción ejecutiva

En una carretera convencional interurbana con curva y visibilidad limitada, una Mercedes Sprinter circula como vehículo líder por el carril derecho. El vehículo ego circula detrás y decide adelantar al inicio de la zona de curva, invadiendo el carril contrario. Un vehículo azul circula por el carril izquierdo/opuesto siguiendo una trayectoria manual ajustada a la curva. La maniobra genera un conflicto frontal o frontolateral en el carril contrario.

## Objetivo del escenario

Este escenario forma parte del paquete de casos SYNERGIES para evaluación, demostración y comunicación técnica de accidentes relevantes para sistemas ADAS, simulación y generación de escenarios. El objetivo no es únicamente reproducir una animación visual, sino documentar de forma estructurada:

- el contexto vial;
- los actores implicados;
- la secuencia causal;
- las condiciones de riesgo;
- los parámetros relevantes;
- los criterios de éxito esperados;
- la trazabilidad hacia una definición OpenSCENARIO reutilizable por partners.

## Actores

| Actor OpenSCENARIO | Blueprint / tipo CARLA | Rol |
|---|---|---|
| `LeadVehicle` | `vehicle.mercedes.sprinter` | Vehículo líder lento/medio que condiciona el adelantamiento. |
| `EgoVehicle` | `vehicle.tesla.model3` | Vehículo que inicia el adelantamiento imprudente. |
| `OncomingVehicle` | `vehicle.audi.tt` | Vehículo contrario situado en el carril izquierdo/opuesto. |

## Parámetros relevantes

Estos parámetros aparecen también dentro del XML en:

```xml
OpenSCENARIO/FileHeader/Property
OpenSCENARIO/ParameterDeclarations/ParameterDeclaration
```

| Parámetro | Valor |
|---|---|
| `road_context` | `interurban_conventional_road_curve` |
| `manual_start_x` | `311.043` |
| `manual_start_y` | `-116.736` |
| `manual_yaw_deg` | `86.631` |
| `right_lane_offset_m` | `2.85` |
| `left_lane_manual_path` | `provided_as_polyline_properties` |
| `oncoming_x_shift_m` | `-7.9` |
| `oncoming_y_shift_m` | `-4.8` |
| `leader_vehicle` | `vehicle.mercedes.sprinter` |
| `leader_speed_kmh` | `46` |
| `ego_initial_speed_kmh` | `48` |
| `ego_overtake_speed_kmh` | `76` |
| `oncoming_speed_kmh` | `58` |
| `overtake_start_time_s` | `0.20` |
| `primary_conflict` | `unsafe_overtaking_in_curve_with_oncoming_vehicle` |

## Secuencia del accidente

1. LeadVehicle travels ahead of EgoVehicle on a conventional interurban road.
2. The road geometry includes a curve with reduced visibility.
3. EgoVehicle initiates an overtaking manoeuvre early and moves to the opposite lane.
4. OncomingVehicle is already occupying the opposite lane and approaches along the curve.
5. The vehicles reach a frontal/frontolateral conflict in the opposite lane.

## Criterios de aceptación

- EgoVehicle crosses into the opposite lane during overtaking.
- OncomingVehicle is present in the invaded lane.
- The conflict is caused by unsafe overtaking with insufficient visibility.

## Relevancia para ADAS / automatización

- AEB
- FCW
- lane_keeping
- overtaking_assist
- oncoming_vehicle_detection
- curve_speed_assist

## Dónde ver las características relevantes en el XML

Las características relevantes del accidente están duplicadas en dos zonas para facilitar su consumo por herramientas y revisión humana:

1. **Metadatos del escenario:**

```xml
<OpenSCENARIO>
  <FileHeader ...>
    <Property name="scenario_id" .../>
    <Property name="scenario_slug" .../>
    <Property name="severity" .../>
    <Property name="accident_type" .../>
    <Property name="road_environment" .../>
    <Property name="accident_summary" .../>
    <Property name="adas_relevance" .../>
    <Property name="story_phases" .../>
    <Property name="success_criteria" .../>
  </FileHeader>
</OpenSCENARIO>
```

2. **Parámetros operativos del caso:**

```xml
<ParameterDeclarations>
  <ParameterDeclaration name="..." parameterType="string" value="..."/>
</ParameterDeclarations>
```

3. **Roles de actores:**

```xml
<Entities>
  <ScenarioObject name="...">
    <Vehicle ...>
      <Properties>
        <Property name="carla_blueprint" .../>
        <Property name="role_description" .../>
      </Properties>
    </Vehicle>
  </ScenarioObject>
</Entities>
```

## Nota de implementación

El XML se entrega como una definición OpenSCENARIO 1.0 estructurada y portable. Algunos comportamientos concretos de la demo CARLA original se han representado como propiedades y acciones conceptuales (`CustomCommandAction`) para preservar trazabilidad y permitir que cada partner adapte el controlador, el motor de simulación o el catálogo de maniobras a su propia herramienta.

## Trayectoria manual relevante

| Punto | x | y | yaw |
|---:|---:|---:|---:|
| 1 | 314.934 | -121.681 | 94.631 |
| 2 | 314.530 | -116.697 | 94.631 |
| 3 | 314.127 | -111.714 | 94.631 |
| 4 | 313.319 | -101.746 | 94.631 |
| 5 | 312.916 | -96.763 | 94.631 |
| 6 | 312.512 | -91.779 | 86.631 |
| 7 | 312.806 | -86.788 | 78.631 |
| 8 | 313.792 | -81.886 | 78.631 |
| 9 | 315.450 | -77.169 | 70.631 |
| 10 | 317.748 | -72.728 | 54.631 |
| 11 | 321.182 | -69.094 | 38.631 |
| 12 | 325.484 | -66.546 | 30.631 |
| 13 | 330.099 | -64.622 | 14.631 |
| 14 | 334.937 | -63.359 | 6.631 |
| 15 | 339.904 | -62.782 | 6.631 |

