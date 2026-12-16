# S02 · Colisión frontolateral en intersección urbana

**Nombre normalizado:** `s02_frontolateral_interseccion_urbano`  
**Severidad:** Grave  
**Tipo de accidente:** Frontolateral collision / side-impact at intersection  
**Entorno:** Urbano  
**Mapa CARLA recomendado:** `Town10HD_Opt`

## Descripción ejecutiva

Dos vehículos se aproximan a una intersección urbana desde trayectorias aproximadamente perpendiculares. El caso representa un fallo de prioridad, percepción lateral o sincronización incorrecta en el cruce. Ambos vehículos llegan casi simultáneamente al punto de conflicto y se produce una colisión frontolateral.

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
| `EgoVehicle` | `vehicle.tesla.model3` | Vehículo que circula por la vía principal o de aproximación seleccionada. |
| `LateralVehicle` | `vehicle.audi.tt` | Vehículo que aparece desde una vía lateral/perpendicular. |

## Parámetros relevantes

Estos parámetros aparecen también dentro del XML en:

```xml
OpenSCENARIO/FileHeader/Property
OpenSCENARIO/ParameterDeclarations/ParameterDeclaration
```

| Parámetro | Valor |
|---|---|
| `road_context` | `urban_intersection` |
| `ego_speed_kmh` | `40` |
| `lateral_speed_kmh` | `32` |
| `intersection_angle_deg_range` | `65-115` |
| `ego_distance_to_conflict_m_range` | `24-48` |
| `lateral_distance_to_conflict_m_range` | `18-42` |
| `max_ttc_difference_s` | `0.65` |
| `primary_conflict` | `simultaneous_arrival_to_intersection_conflict_point` |

## Secuencia del accidente

1. EgoVehicle approaches an urban intersection.
2. LateralVehicle approaches from a lateral/perpendicular road.
3. Both vehicles reach the conflict point with similar time-to-collision.
4. A frontolateral impact occurs at or near the intersection centre.

## Criterios de aceptación

- Impact angle is approximately lateral/perpendicular.
- Both vehicles arrive at the conflict area nearly simultaneously.
- The conflict is representative of priority/perception errors at urban intersections.

## Relevancia para ADAS / automatización

- AEB_intersection
- cross_traffic_alert
- intersection_assist
- FCW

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

