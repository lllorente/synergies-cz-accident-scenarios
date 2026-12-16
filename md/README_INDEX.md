# SYNERGIES · Paquete de escenarios OpenSCENARIO

Este paquete contiene cinco escenarios normalizados para entrega a partners:

| ID | Nombre normalizado | Tipo |
|---|---|---|
| S01 | `s01_alcance_urbano` | Alcance trasero urbano |
| S02 | `s02_frontolateral_interseccion_urbano` | Colisión frontolateral en intersección |
| S03 | `s03_atropello_urbano` | Atropello urbano por peatón oculto |
| S04 | `s04_frontal_interurbana` | Colisión frontal interurbana por adelantamiento |
| S05 | `s05_salida_de_via_interurbana` | Salida de vía interurbana |

## Dónde consultar las características relevantes en cada XML

En todos los `.xosc`, las características clave están en:

```xml
<OpenSCENARIO>
  <FileHeader ...>
    <Property name="scenario_id" .../>
    <Property name="scenario_slug" .../>
    <Property name="scenario_title" .../>
    <Property name="severity" .../>
    <Property name="accident_type" .../>
    <Property name="road_environment" .../>
    <Property name="carla_map" .../>
    <Property name="accident_summary" .../>
    <Property name="adas_relevance" .../>
    <Property name="story_phases" .../>
    <Property name="success_criteria" .../>
  </FileHeader>
</OpenSCENARIO>
```

Los parámetros operativos están en:

```xml
<ParameterDeclarations>
  <ParameterDeclaration name="..." parameterType="string" value="..."/>
</ParameterDeclarations>
```

Los actores y su rol están en:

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

## Nombres de entrega

- `s01_alcance_urbano.xosc`
- `s02_frontolateral_interseccion_urbano.xosc`
- `s03_atropello_urbano.xosc`
- `s04_frontal_interurbana.xosc`
- `s05_salida_de_via_interurbana.xosc`

Cada XML tiene un README asociado con el mismo nombre.
