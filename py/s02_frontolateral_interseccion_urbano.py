import time
import math
import carla


"""
SYNERGIES S02 - Colision frontolateral en interseccion

Escenario:
- Ego se aproxima a una interseccion.
- Un segundo vehiculo aparece desde una via lateral/perpendicular.
- Hay conflicto de prioridad/percepcion lateral.
- Los dos vehiculos llegan casi a la vez al punto de conflicto.
- Se produce o casi se produce una colision frontolateral.

Este script NO usa ScenarioRunner ni XML.
Usa CARLA API directa para una demo visual robusta.

Pensado para CARLA 0.9.15 con Town10HD_Opt cargado.
"""


# =========================
# CONFIGURACION
# =========================

# Mapa recomendado para esta demo
PREFERRED_MAP = "Town10HD_Opt"
AUTO_LOAD_PREFERRED_MAP = True


# Velocidades objetivo aproximadas
EGO_TARGET_SPEED_KMH = 40.0
OTHER_TARGET_SPEED_KMH = 32.0

EGO_TARGET_SPEED_MS = EGO_TARGET_SPEED_KMH / 3.6
OTHER_TARGET_SPEED_MS = OTHER_TARGET_SPEED_KMH / 3.6

# Rango de busqueda del punto de conflicto, en metros por delante de cada vehiculo
MIN_EGO_DISTANCE_TO_CONFLICT = 24.0
MAX_EGO_DISTANCE_TO_CONFLICT = 48.0

MIN_OTHER_DISTANCE_TO_CONFLICT = 18.0
MAX_OTHER_DISTANCE_TO_CONFLICT = 42.0

# Tolerancia para que ambos lleguen casi a la vez
MAX_TIME_TO_CONFLICT_DIFFERENCE = 0.65

# Angulo aproximado entre trayectorias para considerar interseccion lateral
MIN_INTERSECTION_ANGLE_DEG = 65.0
MAX_INTERSECTION_ANGLE_DEG = 115.0

# Duracion y bucle
SCENE_DURATION = 8.5
SECONDS_BETWEEN_REPLAYS = 1.5

# Si quieres congelar justo antes del choque manualmente, activalo y ajusta el segundo.
USE_MANUAL_FREEZE_TIME = False
MANUAL_FREEZE_TIME_SECONDS = 3.2
MANUAL_FREEZE_SECONDS = 4.0

# Si hay colision fisica, congela un instante antes de reiniciar.
FREEZE_AFTER_COLLISION_SECONDS = 3.0

# Camara
CAMERA_BACK = 28.0
CAMERA_SIDE = -22.0
CAMERA_HEIGHT = 22.0


def destroy_existing_actors(world):
    actors = (
        list(world.get_actors().filter("vehicle.*"))
        + list(world.get_actors().filter("walker.pedestrian.*"))
        + list(world.get_actors().filter("controller.ai.walker"))
        + list(world.get_actors().filter("sensor.*"))
    )

    print("Actores previos a destruir:", len(actors))

    for actor in actors:
        try:
            actor.destroy()
        except Exception:
            pass

    time.sleep(1)


def get_forward_right(yaw_degrees):
    yaw = math.radians(yaw_degrees)

    forward = carla.Vector3D(
        x=math.cos(yaw),
        y=math.sin(yaw),
        z=0.0
    )

    right = carla.Vector3D(
        x=math.cos(yaw + math.pi / 2.0),
        y=math.sin(yaw + math.pi / 2.0),
        z=0.0
    )

    return forward, right


def add(location, vector, scale):
    return carla.Location(
        x=location.x + vector.x * scale,
        y=location.y + vector.y * scale,
        z=location.z + vector.z * scale
    )


def get_speed_kmh(actor):
    v = actor.get_velocity()
    return 3.6 * math.sqrt(v.x ** 2 + v.y ** 2 + v.z ** 2)


def angle_diff_deg(a, b):
    diff = abs((a - b + 180.0) % 360.0 - 180.0)
    return diff


def ray_intersection_2d(p1, f1, p2, f2):
    """
    Calcula interseccion de dos rayos 2D:
    p1 + t*f1
    p2 + u*f2

    Devuelve (t, u, location) si existe, o None si son casi paralelos.
    """
    det = f1.x * (-f2.y) - f1.y * (-f2.x)

    if abs(det) < 1e-4:
        return None

    dx = p2.x - p1.x
    dy = p2.y - p1.y

    t = (dx * (-f2.y) - dy * (-f2.x)) / det
    u = (f1.x * dy - f1.y * dx) / det

    loc = carla.Location(
        x=p1.x + f1.x * t,
        y=p1.y + f1.y * t,
        z=(p1.z + p2.z) / 2.0
    )

    return t, u, loc


def make_tf_from_location(location, yaw, z_offset=0.45):
    return carla.Transform(
        carla.Location(location.x, location.y, location.z + z_offset),
        carla.Rotation(pitch=0.0, yaw=yaw, roll=0.0)
    )


def validate_spawn_pair(world, ego_bp, other_bp, ego_tf, other_tf):
    actors = []

    try:
        ego = world.try_spawn_actor(ego_bp, ego_tf)
        if ego is None:
            return False
        actors.append(ego)

        other = world.try_spawn_actor(other_bp, other_tf)
        if other is None:
            return False
        actors.append(other)

        return True

    finally:
        for actor in actors:
            try:
                actor.destroy()
            except Exception:
                pass

        time.sleep(0.05)


def find_intersection_scene(world, ego_bp, other_bp):
    spawn_points = world.get_map().get_spawn_points()

    print("Spawn points disponibles:", len(spawn_points))

    best = None
    best_score = 999999.0

    for i, ego_tf_base in enumerate(spawn_points):
        ego_yaw = ego_tf_base.rotation.yaw
        ego_forward, ego_right = get_forward_right(ego_yaw)

        for j, other_tf_base in enumerate(spawn_points):
            if i == j:
                continue

            other_yaw = other_tf_base.rotation.yaw
            other_forward, _ = get_forward_right(other_yaw)

            angle = angle_diff_deg(ego_yaw, other_yaw)

            if angle < MIN_INTERSECTION_ANGLE_DEG or angle > MAX_INTERSECTION_ANGLE_DEG:
                continue

            intersection = ray_intersection_2d(
                ego_tf_base.location,
                ego_forward,
                other_tf_base.location,
                other_forward
            )

            if intersection is None:
                continue

            ego_dist, other_dist, conflict_loc = intersection

            if not (MIN_EGO_DISTANCE_TO_CONFLICT <= ego_dist <= MAX_EGO_DISTANCE_TO_CONFLICT):
                continue

            if not (MIN_OTHER_DISTANCE_TO_CONFLICT <= other_dist <= MAX_OTHER_DISTANCE_TO_CONFLICT):
                continue

            ego_ttc = ego_dist / EGO_TARGET_SPEED_MS
            other_ttc = other_dist / OTHER_TARGET_SPEED_MS
            ttc_diff = abs(ego_ttc - other_ttc)

            if ttc_diff > MAX_TIME_TO_CONFLICT_DIFFERENCE:
                continue

            # Evitar conflictos raros lejos de la carretera: proyectamos al waypoint
            conflict_wp = world.get_map().get_waypoint(
                conflict_loc,
                project_to_road=True,
                lane_type=carla.LaneType.Driving
            )

            if conflict_wp is None:
                continue

            # Validar spawn real de los dos vehiculos.
            ego_tf = carla.Transform(
                carla.Location(
                    ego_tf_base.location.x,
                    ego_tf_base.location.y,
                    ego_tf_base.location.z + 0.30
                ),
                ego_tf_base.rotation
            )

            other_tf = carla.Transform(
                carla.Location(
                    other_tf_base.location.x,
                    other_tf_base.location.y,
                    other_tf_base.location.z + 0.30
                ),
                other_tf_base.rotation
            )

            if not validate_spawn_pair(world, ego_bp, other_bp, ego_tf, other_tf):
                continue

            # Score: preferimos llegadas muy sincronizadas y distancias medias.
            score = ttc_diff * 10.0 + abs(ego_dist - 35.0) * 0.1 + abs(other_dist - 28.0) * 0.1

            if score < best_score:
                best_score = score
                best = {
                    "ego_tf": ego_tf,
                    "other_tf": other_tf,
                    "conflict_loc": conflict_loc,
                    "ego_yaw": ego_yaw,
                    "other_yaw": other_yaw,
                    "ego_forward": ego_forward,
                    "ego_right": ego_right,
                    "other_forward": other_forward,
                    "ego_dist": ego_dist,
                    "other_dist": other_dist,
                    "ego_ttc": ego_ttc,
                    "other_ttc": other_ttc,
                    "angle": angle,
                    "spawn_i": i,
                    "spawn_j": j
                }

    if best is None:
        raise RuntimeError(
            "No he encontrado una interseccion valida. "
            "Prueba a cargar Town10HD_Opt de nuevo o relajar los umbrales de distancia/angulo."
        )

    print("Escena seleccionada:")
    print("  Spawn ego:", best["spawn_i"])
    print("  Spawn lateral:", best["spawn_j"])
    print("  Angulo:", f"{best['angle']:.1f} deg")
    print("  Dist ego a conflicto:", f"{best['ego_dist']:.1f} m")
    print("  Dist lateral a conflicto:", f"{best['other_dist']:.1f} m")
    print("  TTC ego:", f"{best['ego_ttc']:.2f} s")
    print("  TTC lateral:", f"{best['other_ttc']:.2f} s")
    print("  Punto conflicto:", best["conflict_loc"])

    return best


def attach_collision_sensor(world, actor, state, name):
    bp_lib = world.get_blueprint_library()
    collision_bp = bp_lib.find("sensor.other.collision")

    sensor = world.spawn_actor(
        collision_bp,
        carla.Transform(carla.Location(x=0.0, y=0.0, z=0.0)),
        attach_to=actor
    )

    def on_collision(event):
        other = event.other_actor
        impulse = event.normal_impulse
        intensity = math.sqrt(impulse.x ** 2 + impulse.y ** 2 + impulse.z ** 2)

        state["has_collision"] = True
        state["actor"] = name
        state["other_actor"] = other.type_id if other is not None else "unknown"
        state["intensity"] = intensity

        print(
            f"COLISION DETECTADA por {name} contra {state['other_actor']} "
            f"| intensidad={intensity:.2f}"
        )

    sensor.listen(on_collision)
    return sensor


def stop_vehicle(vehicle):
    try:
        vehicle.apply_control(
            carla.VehicleControl(
                throttle=0.0,
                brake=1.0,
                steer=0.0,
                hand_brake=True
            )
        )
    except Exception:
        pass

    try:
        vehicle.set_target_velocity(carla.Vector3D(0.0, 0.0, 0.0))
    except Exception:
        pass

    try:
        vehicle.set_target_angular_velocity(carla.Vector3D(0.0, 0.0, 0.0))
    except Exception:
        pass


def apply_target_velocity(vehicle, forward, speed_ms):
    vehicle.set_target_velocity(
        carla.Vector3D(
            x=forward.x * speed_ms,
            y=forward.y * speed_ms,
            z=0.0
        )
    )


def set_camera(world, scene):
    conflict = scene["conflict_loc"]
    ego_forward = scene["ego_forward"]
    ego_right = scene["ego_right"]
    yaw = scene["ego_yaw"]

    camera_loc = add(conflict, ego_forward, -CAMERA_BACK)
    camera_loc = add(camera_loc, ego_right, CAMERA_SIDE)
    camera_loc.z += CAMERA_HEIGHT

    camera_rot = carla.Rotation(
        pitch=-48.0,
        yaw=yaw + 35.0,
        roll=0.0
    )

    world.get_spectator().set_transform(carla.Transform(camera_loc, camera_rot))

    return camera_loc, camera_rot


def draw_debug(world, scene):
    conflict = scene["conflict_loc"]
    world.debug.draw_string(conflict + carla.Location(z=2.5), "PUNTO CONFLICTO", life_time=10.0)
    world.debug.draw_string(scene["ego_tf"].location + carla.Location(z=2.5), "EGO", life_time=10.0)
    world.debug.draw_string(scene["other_tf"].location + carla.Location(z=2.5), "VEHICULO LATERAL", life_time=10.0)


def run_one_iteration(world, ego_bp, other_bp, scene, iteration):
    print(f"Reproduciendo escena S02. Iteracion {iteration}")

    ego = None
    other = None
    ego_sensor = None
    other_sensor = None

    try:
        ego = world.spawn_actor(ego_bp, scene["ego_tf"])
        other = world.spawn_actor(other_bp, scene["other_tf"])

        ego.set_simulate_physics(True)
        other.set_simulate_physics(True)

        collision_state = {
            "has_collision": False,
            "actor": None,
            "other_actor": None,
            "intensity": 0.0
        }

        ego_sensor = attach_collision_sensor(world, ego, collision_state, "ego")
        other_sensor = attach_collision_sensor(world, other, collision_state, "vehiculo_lateral")

        # Velocidad inicial desde el primer frame.
        apply_target_velocity(ego, scene["ego_forward"], EGO_TARGET_SPEED_MS)
        apply_target_velocity(other, scene["other_forward"], OTHER_TARGET_SPEED_MS)

        camera_loc, camera_rot = set_camera(world, scene)

        start = time.time()
        last_print_second = -1
        max_ego_speed = 0.0
        max_other_speed = 0.0

        while True:
            elapsed = time.time() - start

            ego_speed = get_speed_kmh(ego)
            other_speed = get_speed_kmh(other)

            max_ego_speed = max(max_ego_speed, ego_speed)
            max_other_speed = max(max_other_speed, other_speed)

            current_second = int(elapsed)
            if current_second != last_print_second:
                print(
                    f"t={elapsed:4.1f}s | ego={ego_speed:5.1f} km/h "
                    f"| lateral={other_speed:5.1f} km/h"
                )
                last_print_second = current_second

            # Movimiento: mantener velocidad objetivo hasta colision o corte.
            apply_target_velocity(ego, scene["ego_forward"], EGO_TARGET_SPEED_MS)
            apply_target_velocity(other, scene["other_forward"], OTHER_TARGET_SPEED_MS)

            # Controles neutros para no meter direccion.
            ego.apply_control(carla.VehicleControl(throttle=0.0, brake=0.0, steer=0.0))
            other.apply_control(carla.VehicleControl(throttle=0.0, brake=0.0, steer=0.0))

            world.get_spectator().set_transform(carla.Transform(camera_loc, camera_rot))

            if world.get_settings().synchronous_mode:
                world.tick()
            else:
                time.sleep(0.05)

            if USE_MANUAL_FREEZE_TIME and elapsed >= MANUAL_FREEZE_TIME_SECONDS:
                print(f"CORTE MANUAL EN t={elapsed:.2f}s")
                print(f"Max ego={max_ego_speed:.1f} km/h | Max lateral={max_other_speed:.1f} km/h")
                stop_vehicle(ego)
                stop_vehicle(other)
                time.sleep(MANUAL_FREEZE_SECONDS)
                break

            if collision_state["has_collision"]:
                print("Colision fisica registrada.")
                print(f"Max ego={max_ego_speed:.1f} km/h | Max lateral={max_other_speed:.1f} km/h")
                stop_vehicle(ego)
                stop_vehicle(other)
                time.sleep(FREEZE_AFTER_COLLISION_SECONDS)
                break

            if elapsed > SCENE_DURATION:
                print("Fin por duracion sin colision.")
                print(f"Max ego={max_ego_speed:.1f} km/h | Max lateral={max_other_speed:.1f} km/h")
                break

        print("Iteracion terminada. Reiniciando escena...")

    finally:
        for actor in [ego_sensor, other_sensor, ego, other]:
            if actor is not None:
                try:
                    actor.destroy()
                except Exception:
                    pass

        time.sleep(SECONDS_BETWEEN_REPLAYS)


def main():
    client = carla.Client("localhost", 2000)
    client.set_timeout(120)

    world = client.get_world()

    if AUTO_LOAD_PREFERRED_MAP and PREFERRED_MAP not in world.get_map().name:
        print(f"Cargando mapa recomendado: {PREFERRED_MAP}")
        world = client.load_world(PREFERRED_MAP)
        time.sleep(2.0)

    bp_lib = world.get_blueprint_library()

    print("Mapa actual:", world.get_map().name)

    destroy_existing_actors(world)

    ego_bp = bp_lib.find("vehicle.tesla.model3")
    other_bp = bp_lib.find("vehicle.audi.tt")

    if ego_bp.has_attribute("color"):
        ego_bp.set_attribute("color", "0,0,255")

    if other_bp.has_attribute("color"):
        other_bp.set_attribute("color", "255,0,0")

    print("Blueprint ego:", ego_bp.id)
    print("Blueprint vehiculo lateral:", other_bp.id)

    scene = find_intersection_scene(world, ego_bp, other_bp)

    print("")
    print("ESCENA S02 EN BUCLE:")
    print("- Ego se aproxima a una interseccion.")
    print("- Vehiculo lateral aparece desde via perpendicular.")
    print("- Ambos llegan casi a la vez al punto de conflicto.")
    print("- Caso: colision frontolateral / fallo de prioridad o percepcion lateral.")
    print("- Pulsa CTRL + C para parar.")
    print("")

    iteration = 1

    try:
        while True:
            run_one_iteration(world, ego_bp, other_bp, scene, iteration)
            iteration += 1

    except KeyboardInterrupt:
        print("")
        print("Demo parada por el usuario.")
        destroy_existing_actors(world)
        print("Fin. Actores destruidos.")


if __name__ == "__main__":
    main()
