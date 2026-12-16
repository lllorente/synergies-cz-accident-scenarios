import time
import math
import carla


"""
SYNERGIES S04 - Base Sprinter con la misma trayectoria del S05

Base que ha pasado el usuario:
Trayectoria recta visual / eje de aproximación:
- x=311.043, y=-116.736, z=28.000, yaw=86.631
- x=311.631, y=-106.753, z=28.000, yaw=86.631
- x=312.218, y=-96.770,  z=28.000, yaw=86.631
- x=312.512, y=-91.779,  z=28.000, yaw=86.631
- x=312.806, y=-86.788,  z=28.000, yaw=86.631

Interpretación:
- La Mercedes Sprinter aparece desde abajo, en el carril derecho.
- Avanza siguiendo ese eje hacia la curva.
- Toma la curva con la misma trayectoria manual de referencia.
- Esta versión conserva la trayectoria base para usarla como punto de partida.

Este script NO busca curvas automáticamente.
Este script NO usa ranking de waypoints.
Usa las coordenadas manuales para ubicar el inicio y la cámara.
"""


# =========================
# MAPA
# =========================

PREFERRED_MAP = "Town04_Opt"
AUTO_LOAD_PREFERRED_MAP = True


# =========================
# POSICIÓN MANUAL DEL USUARIO
# =========================

# Punto inicial de la trayectoria que has pasado.
START_X = 311.043
START_Y = -116.736
START_Z = 0.0

# Punto visual central de la curva/cámara.
CAMERA_REF_X = 312.512
CAMERA_REF_Y = -91.779

# Yaw de tu explorador manual.
MANUAL_YAW = 86.631

# Carril / lateral
# Si aparece en el carril contrario, cambia el signo.
EGO_LATERAL_OFFSET = 0.85

# Si el coche mira al revés, pon True.
REVERSE_YAW = False


# =========================
# DINÁMICA DEL ACCIDENTE
# =========================

TARGET_SPEED_KMH = 92.0
TARGET_SPEED_MS = TARGET_SPEED_KMH / 3.6

# Primera fase: avanza recto desde abajo hacia la curva.
STRAIGHT_APPROACH_TIME = 1.05

# Segunda fase: intenta coger la curva de forma visible.
# Punto medio: más giro que la v2, pero bastante menos que la primera versión.
# En CARLA: steer negativo = izquierda, positivo = derecha.
CURVE_STEER = -0.16
CURVE_FOLLOW_TIME = 1.55

# Tercera fase: subviraje/control lateral insuficiente.
# Sigue girando a izquierdas, pero menos de lo necesario, por eso se abre.
UNDERSTEER_STEER = -0.045

# Empuje lateral muy suave para reforzar la salida hacia exterior.
# Si queda artificial, baja a 0.0.
LATERAL_PUSH_START_TIME = 2.45
LATERAL_PUSH_DURATION = 1.25
LATERAL_PUSH_STRENGTH = 1.55

# Exterior buscado: salida por el lado derecho / naturaleza, no hacia el carril izquierdo.
# Si se sale hacia el lado contrario, cambia el signo: -1.0 -> 1.0
EXTERIOR_SIDE_SIGN = -1.0

THROTTLE_APPROACH = 0.58
THROTTLE_CURVE = 0.46
THROTTLE_UNDERSTEER = 0.38
BRAKE_AFTER_EXIT = 1.0

SCENE_DURATION = 9.0
SECONDS_BETWEEN_REPLAYS = 1.5


# =========================
# DETECCIÓN / CONGELADO
# =========================

OFFROAD_DISTANCE_FROM_CENTER_FACTOR = 0.95
OFFROAD_MIN_SECONDS = 0.45

FREEZE_AFTER_OFFROAD_SECONDS = 4.0
FREEZE_AFTER_COLLISION_SECONDS = 3.0


# =========================
# CÁMARA
# =========================

# Cámara fija basada en tu vista.
USE_FIXED_CAMERA = True

CAMERA_X = CAMERA_REF_X
CAMERA_Y = CAMERA_REF_Y
CAMERA_Z = 28.0
CAMERA_PITCH = -35.0
CAMERA_YAW = MANUAL_YAW
CAMERA_ROLL = 0.0

# Cámara de seguimiento alternativa.
# Si no ves el coche, pon USE_FIXED_CAMERA = False.
FOLLOW_CAMERA_BACK = 18.0
FOLLOW_CAMERA_SIDE = -8.0
FOLLOW_CAMERA_HEIGHT = 10.0
FOLLOW_CAMERA_PITCH = -28.0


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

    time.sleep(1.0)

    try:
        if world.get_settings().synchronous_mode:
            world.tick()
        else:
            world.wait_for_tick(seconds=2.0)
    except Exception:
        pass


def forward_right_from_yaw(yaw_degrees):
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


def apply_target_velocity(actor, forward, speed_ms):
    actor.set_target_velocity(
        carla.Vector3D(
            x=forward.x * speed_ms,
            y=forward.y * speed_ms,
            z=0.0
        )
    )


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


def build_scene(world):
    yaw = MANUAL_YAW + (180.0 if REVERSE_YAW else 0.0)
    forward, right = forward_right_from_yaw(yaw)

    start_loc = carla.Location(
        x=START_X,
        y=START_Y,
        z=START_Z
    )

    # Proyectamos al waypoint más cercano solo para obtener z/carril,
    # pero mantenemos el yaw manual que has pasado.
    carla_map = world.get_map()
    wp = carla_map.get_waypoint(
        start_loc,
        project_to_road=True,
        lane_type=carla.LaneType.Driving
    )

    if wp is not None:
        spawn_loc = wp.transform.location
    else:
        spawn_loc = start_loc

    spawn_loc = add(spawn_loc, right, EGO_LATERAL_OFFSET)

    ego_tf = carla.Transform(
        carla.Location(
            x=spawn_loc.x,
            y=spawn_loc.y,
            z=spawn_loc.z + 0.65
        ),
        carla.Rotation(
            pitch=0.0,
            yaw=yaw,
            roll=0.0
        )
    )

    print("")
    print("ESCENA MANUAL S04 BASE SPRINTER:")
    print(f"- Inicio manual: x={START_X:.3f}, y={START_Y:.3f}, yaw={MANUAL_YAW:.3f}")
    print(f"- Spawn usado: x={ego_tf.location.x:.3f}, y={ego_tf.location.y:.3f}, z={ego_tf.location.z:.3f}, yaw={ego_tf.rotation.yaw:.3f}")
    if wp is not None:
        print(f"- Waypoint cercano: road={wp.road_id}, lane={wp.lane_id}")
    print(f"- Offset lateral: {EGO_LATERAL_OFFSET:.2f}")
    print("")

    return {
        "ego_tf": ego_tf,
        "yaw": yaw,
        "forward": forward,
        "right": right,
    }


def spawn_vehicle_with_retries(world, vehicle_bp, base_tf, scene):
    forward = scene["forward"]
    right = scene["right"]

    attempts = [
        (0.0, 0.0, 0.70),
        (-2.0, 0.0, 0.80),
        (2.0, 0.0, 0.80),
        (0.0, -0.8, 0.85),
        (0.0, 0.8, 0.85),
        (-2.0, -0.8, 0.90),
        (-2.0, 0.8, 0.90),
    ]

    for longitudinal_offset, lateral_offset, z_extra in attempts:
        loc = carla.Location(
            x=base_tf.location.x,
            y=base_tf.location.y,
            z=base_tf.location.z
        )

        loc = add(loc, forward, longitudinal_offset)
        loc = add(loc, right, lateral_offset)
        loc.z = z_extra

        tf = carla.Transform(
            loc,
            carla.Rotation(
                pitch=base_tf.rotation.pitch,
                yaw=base_tf.rotation.yaw,
                roll=base_tf.rotation.roll
            )
        )

        actor = world.try_spawn_actor(vehicle_bp, tf)

        if actor is not None:
            if longitudinal_offset != 0.0 or lateral_offset != 0.0:
                print(
                    "Spawn ajustado automáticamente:",
                    f"longitudinal={longitudinal_offset:.1f} m, lateral={lateral_offset:.1f} m, z={z_extra:.1f} m"
                )
            return actor

        time.sleep(0.1)

    return None


def attach_collision_sensor(world, actor, state):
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
        state["other_actor"] = other.type_id if other is not None else "unknown"
        state["intensity"] = intensity

        print(f"COLISIÓN DETECTADA contra {state['other_actor']} | intensidad={intensity:.2f}")

    sensor.listen(on_collision)
    return sensor


def set_camera(world, ego=None):
    if USE_FIXED_CAMERA:
        world.get_spectator().set_transform(
            carla.Transform(
                carla.Location(x=CAMERA_X, y=CAMERA_Y, z=CAMERA_Z),
                carla.Rotation(
                    pitch=CAMERA_PITCH,
                    yaw=CAMERA_YAW,
                    roll=CAMERA_ROLL
                )
            )
        )
        return

    if ego is None:
        return

    ego_tf = ego.get_transform()
    yaw = ego_tf.rotation.yaw
    forward, right = forward_right_from_yaw(yaw)

    camera_loc = add(ego_tf.location, forward, -FOLLOW_CAMERA_BACK)
    camera_loc = add(camera_loc, right, FOLLOW_CAMERA_SIDE)
    camera_loc.z += FOLLOW_CAMERA_HEIGHT

    camera_rot = carla.Rotation(
        pitch=FOLLOW_CAMERA_PITCH,
        yaw=yaw + 30.0,
        roll=0.0
    )

    world.get_spectator().set_transform(carla.Transform(camera_loc, camera_rot))


def is_offroad(world, vehicle):
    carla_map = world.get_map()
    loc = vehicle.get_location()

    wp = carla_map.get_waypoint(
        loc,
        project_to_road=True,
        lane_type=carla.LaneType.Driving
    )

    if wp is None:
        return True, None, None

    distance_to_center = loc.distance(wp.transform.location)
    threshold = max(2.2, wp.lane_width * OFFROAD_DISTANCE_FROM_CENTER_FACTOR)

    return distance_to_center > threshold, distance_to_center, threshold


def run_one_iteration(world, vehicle_bp, scene, iteration):
    print(f"Reproduciendo S05 trayectoria manual. Iteración {iteration}")

    ego = None
    collision_sensor = None

    try:
        ego = spawn_vehicle_with_retries(world, vehicle_bp, scene["ego_tf"], scene)

        if ego is None:
            raise RuntimeError(
                "No se pudo spawnear el ego. Cambia EGO_LATERAL_OFFSET o START_X/START_Y ligeramente."
            )

        ego.set_simulate_physics(True)

        collision_state = {
            "has_collision": False,
            "other_actor": None,
            "intensity": 0.0
        }

        collision_sensor = attach_collision_sensor(world, ego, collision_state)

        apply_target_velocity(ego, scene["forward"], TARGET_SPEED_MS)

        set_camera(world, ego)

        start = time.time()
        last_print_second = -1
        max_speed = 0.0
        offroad_since = None

        while True:
            elapsed = time.time() - start
            speed = get_speed_kmh(ego)
            max_speed = max(max_speed, speed)

            current_second = int(elapsed)
            if current_second != last_print_second:
                offroad, dist, thr = is_offroad(world, ego)

                if dist is not None:
                    print(
                        f"t={elapsed:4.1f}s | ego={speed:5.1f} km/h "
                        f"| offroad={offroad} | dist_centro={dist:.2f} m | umbral={thr:.2f} m"
                    )
                else:
                    print(f"t={elapsed:4.1f}s | ego={speed:5.1f} km/h | offroad=True")

                last_print_second = current_second

            # 1) Sale desde abajo recto.
            if elapsed < STRAIGHT_APPROACH_TIME:
                steer = 0.0
                throttle = THROTTLE_APPROACH

            # 2) Intenta coger la curva.
            elif elapsed < STRAIGHT_APPROACH_TIME + CURVE_FOLLOW_TIME:
                steer = CURVE_STEER
                throttle = THROTTLE_CURVE

            # 3) Se queda corto de giro: subviraje.
            else:
                steer = UNDERSTEER_STEER
                throttle = THROTTLE_UNDERSTEER

            ego.apply_control(
                carla.VehicleControl(
                    throttle=throttle,
                    brake=0.0,
                    steer=steer
                )
            )

            # Empuje lateral suave hacia exterior.
            if LATERAL_PUSH_START_TIME <= elapsed <= LATERAL_PUSH_START_TIME + LATERAL_PUSH_DURATION:
                vel = ego.get_velocity()

                exterior = carla.Vector3D(
                    x=scene["right"].x * EXTERIOR_SIDE_SIGN,
                    y=scene["right"].y * EXTERIOR_SIDE_SIGN,
                    z=0.0
                )

                ego.set_target_velocity(
                    carla.Vector3D(
                        x=vel.x + exterior.x * LATERAL_PUSH_STRENGTH,
                        y=vel.y + exterior.y * LATERAL_PUSH_STRENGTH,
                        z=vel.z
                    )
                )

            set_camera(world, ego)

            if world.get_settings().synchronous_mode:
                world.tick()
            else:
                time.sleep(0.05)

            offroad, dist, thr = is_offroad(world, ego)

            if offroad:
                if offroad_since is None:
                    offroad_since = elapsed
                elif elapsed - offroad_since >= OFFROAD_MIN_SECONDS:
                    print("")
                    print(f"SALIDA DE VÍA DETECTADA en t={elapsed:.2f}s | velocidad={speed:.1f} km/h")
                    if dist is not None:
                        print(f"Distancia al centro de carril: {dist:.2f} m | umbral: {thr:.2f} m")
                    print(f"Velocidad máxima de la iteración: {max_speed:.1f} km/h")

                    ego.apply_control(
                        carla.VehicleControl(
                            throttle=0.0,
                            brake=BRAKE_AFTER_EXIT,
                            steer=0.0,
                            hand_brake=True
                        )
                    )

                    time.sleep(FREEZE_AFTER_OFFROAD_SECONDS)
                    break
            else:
                offroad_since = None

            if collision_state["has_collision"] and elapsed > 0.8:
                print("")
                print(f"IMPACTO TRAS SALIDA/PÉRDIDA DE CONTROL en t={elapsed:.2f}s | velocidad={speed:.1f} km/h")
                print(f"Contra: {collision_state['other_actor']} | intensidad={collision_state['intensity']:.2f}")
                print(f"Velocidad máxima de la iteración: {max_speed:.1f} km/h")

                stop_vehicle(ego)
                time.sleep(FREEZE_AFTER_COLLISION_SECONDS)
                break

            if elapsed > SCENE_DURATION:
                print("")
                print(f"Fin por duración. Velocidad máxima: {max_speed:.1f} km/h")
                print("Si no se ha salido de vía, sube TARGET_SPEED_KMH o LATERAL_PUSH_STRENGTH.")
                break

        print("Iteración terminada. Reiniciando escena...")

    finally:
        for actor in [collision_sensor, ego]:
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

    print("Mapa actual:", world.get_map().name)

    destroy_existing_actors(world)

    bp_lib = world.get_blueprint_library()

    vehicle_bp = bp_lib.find("vehicle.mercedes.sprinter")

    if vehicle_bp.has_attribute("color"):
        vehicle_bp.set_attribute("color", "255,255,255")

    print("Blueprint ego:", vehicle_bp.id)

    scene = build_scene(world)

    set_camera(world, None)

    print("")
    print("ESCENA S04 BASE SPRINTER EN BUCLE:")
    print("- Mercedes Sprinter usando exactamente la trayectoria manual del S05.")
    print("- Misma dinámica/controles que el código base que te gustaba.")
    print(f"- Velocidad objetivo: {TARGET_SPEED_KMH:.0f} km/h.")
    print("- Objetivo: no invadir carril izquierdo; salida por el exterior derecho hacia naturaleza.")
    print("- Si se sale al lado contrario, cambia EXTERIOR_SIDE_SIGN.")
    print("- Pulsa CTRL + C para parar.")
    print("")

    iteration = 1

    try:
        while True:
            run_one_iteration(world, vehicle_bp, scene, iteration)
            iteration += 1

    except KeyboardInterrupt:
        print("")
        print("Demo parada por el usuario.")
        destroy_existing_actors(world)
        print("Fin. Actores destruidos.")


if __name__ == "__main__":
    main()
