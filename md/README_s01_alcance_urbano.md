# S01 · Alcance urbano por frenada brusca ante peatón oculto

**Nombre normalizado:** `s01_alcance_urbano`  
**Severidad:** Grave  
**Tipo de accidente:** Rear-end collision / alcance trasero  
**Entorno:** Urbano  
**Mapa CARLA recomendado:** `Town10HD_Opt`  

## Descripción ejecutiva

Un vehículo líder circula por una vía urbana y se aproxima a un paso de peatones. Una furgoneta estacionada/oclusora reduce la visibilidad lateral. Un peatón inicia el cruce. El líder detecta el riesgo y frena de forma brusca para evitar el atropello. El vehículo seguidor circula con distancia de seguridad insuficiente y no reacciona a tiempo, provocando un alcance trasero.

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
| `LeadVehicle` | `vehicle.tesla.model3` | Vehículo líder que frena por riesgo de atropello. |
| `EgoFollower` | `vehicle.audi.tt` | Vehículo seguidor que alcanza al líder por detrás. |
| `OccludingVan` | `vehicle.mercedes.sprinter` | Furgoneta oclusora junto al paso de peatones. |
| `Pedestrian` | `walker.pedestrian.0001` | Peatón que cruza por el paso de cebra. |

## Parámetros relevantes

Estos parámetros aparecen también dentro del XML en:

```xml
OpenSCENARIO/FileHeader/Property
OpenSCENARIO/ParameterDeclarations/ParameterDeclaration
```

| Parámetro | Valor |
|---|---|
| `road_context` | `urban_crosswalk` |
| `crosswalk_index` | `19` |
| `lead_speed_kmh` | `50` |
| `follower_speed_kmh` | `58` |
| `follower_gap_m` | `8` |
| `lead_brake_start_s` | `4.0` |
| `lead_full_stop_s` | `4.7` |
| `follower_reaction_time_s` | `3.3` |
| `occlusion` | `van_occludes_pedestrian` |
| `primary_conflict` | `insufficient_following_distance_after_lead_vehicle_braking` |

## Secuencia del accidente

1. LeadVehicle and EgoFollower approach an urban crosswalk.
2. OccludingVan blocks lateral visibility of Pedestrian.
3. Pedestrian starts crossing from the occluded side.
4. LeadVehicle performs an emergency braking manoeuvre.
5. EgoFollower reacts too late and collides with the rear of LeadVehicle.

## Criterios de aceptación

- Rear impact between EgoFollower and LeadVehicle.
- LeadVehicle avoids the pedestrian or stops before the pedestrian conflict area.
- The accident is caused by insufficient safety distance and delayed reaction.

## Relevancia para ADAS / automatización

- AEB
- FCW
- ACC
- driver_monitoring
- pedestrian_detection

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

