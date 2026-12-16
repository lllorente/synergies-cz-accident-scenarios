# S03 · Atropello urbano por peatón oculto en paso de cebra

**Nombre normalizado:** `s03_atropello_urbano`  
**Severidad:** Grave  
**Tipo de accidente:** Vehicle-pedestrian collision / atropello  
**Entorno:** Urbano  
**Mapa CARLA recomendado:** `Town10HD_Opt`  

## Descripción ejecutiva

Un vehículo se aproxima a un paso de peatones urbano. Una furgoneta situada antes del paso actúa como oclusor y reduce la visibilidad del peatón. El peatón inicia el cruce desde la zona oculta. El conductor/vehículo detecta tarde el riesgo y la frenada no evita el conflicto, produciéndose un atropello o un casi atropello congelado visualmente en el instante crítico.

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
| `EgoVehicle` | `vehicle.tesla.model3` | Vehículo que se aproxima al paso de peatones. |
| `OccludingVan` | `vehicle.mercedes.sprinter` | Furgoneta oclusora antes del paso de cebra. |
| `Pedestrian` | `walker.pedestrian.0001` | Peatón que cruza desde la zona oculta. |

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
| `ego_speed_kmh` | `50` |
| `pedestrian_cross_speed_mps` | `3.55` |
| `pedestrian_start_time_s` | `0.80` |
| `van_distance_before_crosswalk_m` | `9.0` |
| `ego_distance_before_crosswalk_m` | `38.0` |
| `occlusion` | `van_blocks_pedestrian_visibility` |
| `primary_conflict` | `late_detection_of_occluded_pedestrian` |

## Secuencia del accidente

1. EgoVehicle approaches a crosswalk at urban speed.
2. OccludingVan blocks the view of the pedestrian waiting/crossing area.
3. Pedestrian starts crossing from behind the occlusion.
4. EgoVehicle brakes late and reaches the pedestrian conflict point.
5. The scenario ends at impact or at a manually frozen critical pre-impact moment.

## Criterios de aceptación

- Pedestrian enters the path of EgoVehicle from an occluded area.
- EgoVehicle has insufficient time/distance to avoid the conflict.
- The key hazard is vulnerable road user occlusion at a crosswalk.

## Relevancia para ADAS / automatización

- AEB_VRU
- pedestrian_detection
- FCW
- occlusion_handling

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

