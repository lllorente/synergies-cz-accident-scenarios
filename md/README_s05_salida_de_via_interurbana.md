# S05 · Salida de vía interurbana por control lateral insuficiente en curva

**Nombre normalizado:** `s05_salida_de_via_interurbana`  
**Severidad:** Grave  
**Tipo de accidente:** Run-off-road / salida de vía  
**Entorno:** Interurbano  
**Mapa CARLA recomendado:** `Town04_Opt`

## Descripción ejecutiva

Un vehículo circula por una carretera convencional interurbana y llega a una curva a velocidad inadecuada. El conductor o el sistema de control lateral no aplica suficiente giro para seguir el trazado. El vehículo subvira, se abre hacia el exterior y abandona la calzada, pudiendo impactar contra el entorno o quedar fuera de la vía.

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
| `EgoVehicle` | `vehicle.mercedes.sprinter` | Vehículo que pierde trayectoria y sale de la vía. |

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
| `camera_ref_x` | `312.512` |
| `camera_ref_y` | `-91.779` |
| `ego_lateral_offset_m` | `0.85` |
| `target_speed_kmh` | `92` |
| `straight_approach_time_s` | `1.05` |
| `curve_steer` | `-0.16` |
| `understeer_steer` | `-0.045` |
| `lateral_push_strength` | `1.55` |
| `primary_conflict` | `inadequate_speed_or_lateral_control_in_curve` |

## Secuencia del accidente

1. EgoVehicle approaches a curve on an interurban conventional road.
2. The vehicle enters the curve at excessive or inappropriate speed.
3. The steering input is insufficient to follow the road curvature.
4. The vehicle opens its trajectory towards the outside of the curve.
5. The scenario ends when EgoVehicle is detected off-road or at the critical departure moment.

## Criterios de aceptación

- EgoVehicle deviates from the lane centre beyond the off-road threshold.
- The departure occurs on the outside of the curve.
- The accident mechanism is excessive speed, low adherence or insufficient lateral control.

## Relevancia para ADAS / automatización

- ESC
- lane_departure_warning
- lane_keeping
- curve_speed_warning
- road_edge_detection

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

