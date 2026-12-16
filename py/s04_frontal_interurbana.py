import time
import math
import carla


"""
SYNERGIES S04 - Adelantamiento temprano con trayectoria manual carril izquierdo

Idea de esta versión:
- No uso rutas/waypoints para el líder.
- Uso la misma trayectoria manual que nos funcionó en S05.
- Sprinter líder:
    - aparece en el carril derecho
    - va más rápida que antes
    - intenta tomar la curva de forma natural
- Ego:
    - aparece detrás
    - empieza a adelantar casi al principio
    - se mete al carril izquierdo pronto
- Vehículo contrario:
    - aparece en el carril izquierdo / contrario
    - viene de frente

Esta versión está pensada para que visualmente sea más clara y menos "robótica".
"""


# =========================
# MAPA
# =========================

PREFERRED_MAP = "Town04_Opt"
AUTO_LOAD_PREFERRED_MAP = True


# =========================
# BASE ESPACIAL MANUAL
# =========================

START_X = 311.043
START_Y = -116.736
START_Z = 0.0

CAMERA_REF_X = 312.512
CAMERA_REF_Y = -91.779

MANUAL_YAW = 86.631


# =========================
# CARRILES
# =========================

# El carril derecho que te gustaba en S05.
RIGHT_LANE_OFFSET = 2.85

# Carril izquierdo / contrario.
LEFT_LANE_OFFSET = -1.05

# Trayectoria manual que has pasado para el carril izquierdo.
# La uso para ubicar correctamente el vehículo del carril izquierdo.
LEFT_LANE_MANUAL_PATH = [
    (314.934, -121.681, 94.631),
    (314.530, -116.697, 94.631),
    (314.127, -111.714, 94.631),
    (313.319, -101.746, 94.631),
    (312.916, -96.763, 94.631),
    (312.512, -91.779, 86.631),
    (312.806, -86.788, 78.631),
    (313.792, -81.886, 78.631),
    (315.450, -77.169, 70.631),
    (317.748, -72.728, 54.631),
    (321.182, -69.094, 38.631),
    (325.484, -66.546, 30.631),
    (330.099, -64.622, 14.631),
    (334.937, -63.359, 6.631),
    (339.904, -62.782, 6.631),
]

# Para colisión frontal, el vehículo contrario recorre esa trayectoria al revés.
# Si quieres que vaya en el mismo sentido que el ego por el carril izquierdo, pon False.
ONCOMING_REVERSE_MANUAL_PATH = True

ONCOMING_MANUAL_LOOKAHEAD_INDEX = 3

# Ajuste fino del coche azul.
# Negativo = baja en el mapa, positivo = sube.
# Si aún lo quieres un poco más abajo, prueba -2.5 o -3.0.
ONCOMING_Y_SHIFT_METERS = -4.8

# Offset lateral fino del coche azul.
# Positivo = más a la derecha visualmente en esta zona.
# Si lo mueve al lado contrario, cambia el signo a negativo.
ONCOMING_X_SHIFT_METERS = -7.9





# =========================
# POSICIONES INICIALES
# =========================

# La Sprinter va delante, pero no demasiado lejos.
LEADER_FORWARD_METERS = 24.0

# Ego sale detrás y empieza a adelantar casi al principio de la trayectoria.
EGO_FORWARD_METERS = 7.0

# El vehículo contrario ya no se coloca con ONCOMING_FORWARD_METERS,
# sino con LEFT_LANE_MANUAL_PATH.
ONCOMING_FORWARD_METERS = 88.0


# =========================
# VELOCIDADES
# =========================

LEADER_SPEED_KMH = 46.0
EGO_INITIAL_SPEED_KMH = 48.0
EGO_OVERTAKE_SPEED_KMH = 76.0
ONCOMING_SPEED_KMH = 58.0

LEADER_SPEED_MS = LEADER_SPEED_KMH / 3.6
EGO_INITIAL_SPEED_MS = EGO_INITIAL_SPEED_KMH / 3.6
EGO_OVERTAKE_SPEED_MS = EGO_OVERTAKE_SPEED_KMH / 3.6
ONCOMING_SPEED_MS = ONCOMING_SPEED_KMH / 3.6


# =========================
# CONTROL LÍDER SPRINTER
# =========================

# Misma filosofía que S05: primero recto, luego curva.
LEADER_STRAIGHT_TIME = 0.95
LEADER_CURVE_STEER = -0.23
LEADER_CURVE_TIME = 2.90
LEADER_AFTER_CURVE_STEER = -0.16

LEADER_THROTTLE_APPROACH = 0.38
LEADER_THROTTLE_CURVE = 0.30
LEADER_THROTTLE_AFTER_CURVE = 0.24


# =========================
# CONTROL EGO ADELANTAMIENTO
# =========================

# Empieza casi desde el principio.
OVERTAKE_START_TIME = 0.20
OVERTAKE_LANE_CHANGE_DURATION = 1.70

# Componente lateral hacia carril izquierdo.
LANE_CHANGE_LATERAL_SPEED_MS = -3.90

# Una vez en carril contrario, mantiene trayectoria.
KEEP_LEFT_LATERAL_SPEED_MS = -0.10

# Giro visual del ego al iniciar adelantamiento.
EGO_LANE_CHANGE_STEER = -0.18
EGO_KEEP_LEFT_STEER = -0.02


# =========================
# CÁMARA / TIEMPOS
# =========================

USE_FIXED_CAMERA = True

CAMERA_X = CAMERA_REF_X
CAMERA_Y = CAMERA_REF_Y
CAMERA_Z = 32.0
CAMERA_PITCH = -40.0
CAMERA_YAW = MANUAL_YAW
CAMERA_ROLL = 0.0

FOLLOW_CAMERA_BACK = 26.0
FOLLOW_CAMERA_SIDE = -10.0
FOLLOW_CAMERA_HEIGHT = 13.0
FOLLOW_CAMERA_PITCH = -30.0

SCENE_DURATION = 8.5
SECONDS_BETWEEN_REPLAYS = 1.5
FREEZE_AFTER_COLLISION_SECONDS = 4.0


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


def set_velocity(actor, forward, right, forward_ms, lateral_ms=0.0):
    actor.set_target_velocity(
        carla.Vector3D(
            x=forward.x * forward_ms + right.x * lateral_ms,
            y=forward.y * forward_ms + right.y * lateral_ms,
            z=0.0
        )
    )


def stop_actor(actor):
    if actor is None:
        return

    try:
        actor.apply_control(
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
        actor.set_target_velocity(carla.Vector3D(0.0, 0.0, 0.0))
        actor.set_target_angular_velocity(carla.Vector3D(0.0, 0.0, 0.0))
    except Exception:
        pass


def make_transform(base_loc, yaw, forward, right, forward_m, lateral_m, z=0.85):
    loc = carla.Location(x=base_loc.x, y=base_loc.y, z=base_loc.z)
    loc = add(loc, forward, forward_m)
    loc = add(loc, right, lateral_m)

    return carla.Transform(
        carla.Location(x=loc.x, y=loc.y, z=z),
        carla.Rotation(pitch=0.0, yaw=yaw, roll=0.0)
    )


def try_spawn_with_offsets(world, bp, base_tf, forward, right, label):
    attempts = [
        (0.0, 0.0, 0.90),
        (-2.0, 0.0, 1.00),
        (2.0, 0.0, 1.00),
        (-4.0, 0.0, 1.10),
        (4.0, 0.0, 1.10),
        (0.0, -0.6, 1.00),
        (0.0, 0.6, 1.00),
        (-3.0, -0.6, 1.10),
        (-3.0, 0.6, 1.10),
    ]

    for lon, lat, z in attempts:
        loc = carla.Location(
            x=base_tf.location.x,
            y=base_tf.location.y,
            z=base_tf.location.z
        )

        loc = add(loc, forward, lon)
        loc = add(loc, right, lat)
        loc.z = z

        tf = carla.Transform(
            loc,
            carla.Rotation(
                pitch=base_tf.rotation.pitch,
                yaw=base_tf.rotation.yaw,
                roll=base_tf.rotation.roll
            )
        )

        actor = world.try_spawn_actor(bp, tf)

        if actor is not None:
            print(
                f"{label} spawn: x={loc.x:.2f}, y={loc.y:.2f}, z={loc.z:.2f}, "
                f"yaw={tf.rotation.yaw:.2f}, bp={bp.id}"
            )
            return actor

        time.sleep(0.05)

    raise RuntimeError(f"No se pudo spawnear {label}. Ajusta posiciones.")


def attach_collision_sensor(world, actor, state, actor_name):
    collision_bp = world.get_blueprint_library().find("sensor.other.collision")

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
        state["actor_name"] = actor_name
        state["other_actor"] = other.type_id if other is not None else "unknown"
        state["intensity"] = intensity

        print(
            f"COLISIÓN DETECTADA por {actor_name} contra {state['other_actor']} "
            f"| intensidad={intensity:.2f}"
        )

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
        yaw=yaw + 25.0,
        roll=0.0
    )

    world.get_spectator().set_transform(carla.Transform(camera_loc, camera_rot))


def make_transform_from_manual_path(path, reverse=False, z=0.85):
    """
    Crea el transform inicial desde la trayectoria manual del carril izquierdo.
    reverse=True: empieza al final de la trayectoria y va en sentido contrario,
    útil para simular vehículo que viene de frente por el carril izquierdo.

    Aplica ONCOMING_Y_SHIFT_METERS para bajar ligeramente el coche azul.
    """
    if reverse:
        x, y, yaw = path[-1]
        yaw = yaw + 180.0
    else:
        x, y, yaw = path[0]

    x = x + ONCOMING_X_SHIFT_METERS
    y = y + ONCOMING_Y_SHIFT_METERS

    return carla.Transform(
        carla.Location(x=x, y=y, z=z),
        carla.Rotation(pitch=0.0, yaw=yaw, roll=0.0)
    )


def get_manual_path_points(path, reverse=False):
    shifted_path = [
        (x + ONCOMING_X_SHIFT_METERS, y + ONCOMING_Y_SHIFT_METERS, yaw)
        for x, y, yaw in path
    ]

    if reverse:
        return list(reversed(shifted_path))

    return list(shifted_path)


def control_vehicle_follow_manual_path(actor, path_points, speed_ms, lookahead_index=3):
    """
    Control sencillo por trayectoria manual.
    No usa waypoints de CARLA.
    Calcula el punto manual más cercano y apunta al siguiente.
    """
    loc = actor.get_location()

    nearest_idx = 0
    nearest_dist = 999999.0

    for i, (x, y, yaw_ref) in enumerate(path_points):
        d = math.sqrt((loc.x - x) ** 2 + (loc.y - y) ** 2)
        if d < nearest_dist:
            nearest_dist = d
            nearest_idx = i

    target_idx = min(nearest_idx + lookahead_index, len(path_points) - 1)
    tx, ty, _ = path_points[target_idx]

    dx = tx - loc.x
    dy = ty - loc.y

    if abs(dx) < 0.001 and abs(dy) < 0.001:
        target_yaw = actor.get_transform().rotation.yaw
    else:
        target_yaw = math.degrees(math.atan2(dy, dx))

    forward, right = forward_right_from_yaw(target_yaw)

    actor.set_target_velocity(
        carla.Vector3D(
            x=forward.x * speed_ms,
            y=forward.y * speed_ms,
            z=0.0
        )
    )

    # Ajustamos orientación para que visualmente siga bien la trayectoria manual.
    tf = actor.get_transform()
    actor.set_transform(
        carla.Transform(
            tf.location,
            carla.Rotation(pitch=0.0, yaw=target_yaw, roll=0.0)
        )
    )

    actor.apply_control(
        carla.VehicleControl(
            throttle=0.34,
            brake=0.0,
            steer=0.0
        )
    )


def build_scene():
    yaw = MANUAL_YAW
    oncoming_yaw = yaw + 180.0

    forward, right = forward_right_from_yaw(yaw)

    base_loc = carla.Location(
        x=START_X,
        y=START_Y,
        z=START_Z
    )

    leader_tf = make_transform(
        base_loc,
        yaw,
        forward,
        right,
        LEADER_FORWARD_METERS,
        RIGHT_LANE_OFFSET,
        z=0.90
    )

    ego_tf = make_transform(
        base_loc,
        yaw,
        forward,
        right,
        EGO_FORWARD_METERS,
        RIGHT_LANE_OFFSET,
        z=0.85
    )

    oncoming_tf = make_transform_from_manual_path(
        LEFT_LANE_MANUAL_PATH,
        reverse=ONCOMING_REVERSE_MANUAL_PATH,
        z=0.85
    )

    print("")
    print("ESCENA S04 ALTERNATIVA V2:")
    print(f"- Base manual: x={START_X:.3f}, y={START_Y:.3f}, yaw={MANUAL_YAW:.3f}")
    print(f"- Sprinter leader forward: {LEADER_FORWARD_METERS:.1f} m")
    print(f"- Ego forward: {EGO_FORWARD_METERS:.1f} m")
    print("- Vehículo contrario usando trayectoria manual del carril izquierdo.")
    print(f"- ONCOMING_REVERSE_MANUAL_PATH: {ONCOMING_REVERSE_MANUAL_PATH}")
    print(f"- Carril derecho offset: {RIGHT_LANE_OFFSET:.2f}")
    print(f"- Carril izquierdo manual desplazado: X={ONCOMING_X_SHIFT_METERS:.1f} m, Y={ONCOMING_Y_SHIFT_METERS:.1f} m")
    print("")

    return {
        "yaw": yaw,
        "oncoming_yaw": oncoming_yaw,
        "forward": forward,
        "right": right,
        "base_loc": base_loc,
        "leader_tf": leader_tf,
        "ego_tf": ego_tf,
        "oncoming_tf": oncoming_tf,
        "oncoming_manual_path_points": get_manual_path_points(
            LEFT_LANE_MANUAL_PATH,
            reverse=ONCOMING_REVERSE_MANUAL_PATH
        ),
    }


def control_sprinter_leader(leader, scene, elapsed):
    # Velocidad constante visual + control de volante manual.
    set_velocity(leader, scene["forward"], scene["right"], LEADER_SPEED_MS, 0.0)

    if elapsed < LEADER_STRAIGHT_TIME:
        steer = 0.0
        throttle = LEADER_THROTTLE_APPROACH
    elif elapsed < LEADER_STRAIGHT_TIME + LEADER_CURVE_TIME:
        steer = LEADER_CURVE_STEER
        throttle = LEADER_THROTTLE_CURVE
    else:
        steer = LEADER_AFTER_CURVE_STEER
        throttle = LEADER_THROTTLE_AFTER_CURVE

    leader.apply_control(
        carla.VehicleControl(
            throttle=throttle,
            brake=0.0,
            steer=steer
        )
    )


def control_ego_overtake(ego, scene, elapsed):
    if elapsed < OVERTAKE_START_TIME:
        set_velocity(ego, scene["forward"], scene["right"], EGO_INITIAL_SPEED_MS, 0.0)

        ego.apply_control(
            carla.VehicleControl(
                throttle=0.30,
                brake=0.0,
                steer=0.0
            )
        )

    elif elapsed < OVERTAKE_START_TIME + OVERTAKE_LANE_CHANGE_DURATION:
        set_velocity(
            ego,
            scene["forward"],
            scene["right"],
            EGO_OVERTAKE_SPEED_MS,
            LANE_CHANGE_LATERAL_SPEED_MS
        )

        ego.apply_control(
            carla.VehicleControl(
                throttle=0.58,
                brake=0.0,
                steer=EGO_LANE_CHANGE_STEER
            )
        )

    else:
        set_velocity(
            ego,
            scene["forward"],
            scene["right"],
            EGO_OVERTAKE_SPEED_MS,
            KEEP_LEFT_LATERAL_SPEED_MS
        )

        ego.apply_control(
            carla.VehicleControl(
                throttle=0.48,
                brake=0.0,
                steer=EGO_KEEP_LEFT_STEER
            )
        )


def run_one_iteration(world, bp_lib, scene, iteration):
    print(f"Reproduciendo S04 alternativa. Iteración {iteration}")

    actors = []
    sensors = []

    try:
        leader_bp = bp_lib.find("vehicle.mercedes.sprinter")
        ego_bp = bp_lib.find("vehicle.tesla.model3")
        oncoming_bp = bp_lib.find("vehicle.audi.tt")

        if leader_bp.has_attribute("color"):
            leader_bp.set_attribute("color", "255,255,255")

        if ego_bp.has_attribute("color"):
            ego_bp.set_attribute("color", "255,0,0")

        if oncoming_bp.has_attribute("color"):
            oncoming_bp.set_attribute("color", "0,0,255")

        leader = try_spawn_with_offsets(
            world,
            leader_bp,
            scene["leader_tf"],
            scene["forward"],
            scene["right"],
            label="Mercedes Sprinter líder"
        )

        ego = try_spawn_with_offsets(
            world,
            ego_bp,
            scene["ego_tf"],
            scene["forward"],
            scene["right"],
            label="Ego adelantando"
        )

        oncoming_spawn_forward, oncoming_spawn_right = forward_right_from_yaw(
            scene["oncoming_tf"].rotation.yaw
        )

        oncoming = try_spawn_with_offsets(
            world,
            oncoming_bp,
            scene["oncoming_tf"],
            oncoming_spawn_forward,
            oncoming_spawn_right,
            label="Vehículo contrario carril izquierdo manual"
        )

        actors.extend([leader, ego, oncoming])

        for actor in actors:
            actor.set_simulate_physics(True)

        collision_state = {
            "has_collision": False,
            "actor_name": None,
            "other_actor": None,
            "intensity": 0.0
        }

        sensors.append(attach_collision_sensor(world, ego, collision_state, "Ego"))
        sensors.append(attach_collision_sensor(world, oncoming, collision_state, "Vehículo contrario"))

        set_camera(world, ego)

        start = time.time()
        last_print_second = -1
        overtaking_printed = False

        while True:
            elapsed = time.time() - start

            control_sprinter_leader(leader, scene, elapsed)
            control_ego_overtake(ego, scene, elapsed)

            control_vehicle_follow_manual_path(
                oncoming,
                scene["oncoming_manual_path_points"],
                ONCOMING_SPEED_MS,
                lookahead_index=ONCOMING_MANUAL_LOOKAHEAD_INDEX
            )

            if elapsed >= OVERTAKE_START_TIME and not overtaking_printed:
                print("")
                print("Ego inicia adelantamiento casi al principio de la trayectoria.")
                print("")
                overtaking_printed = True

            current_second = int(elapsed)
            if current_second != last_print_second:
                gap = ego.get_location().distance(leader.get_location())
                dist_oncoming = ego.get_location().distance(oncoming.get_location())

                print(
                    f"t={elapsed:4.1f}s | sprinter={get_speed_kmh(leader):5.1f} km/h "
                    f"| ego={get_speed_kmh(ego):5.1f} km/h "
                    f"| contrario={get_speed_kmh(oncoming):5.1f} km/h "
                    f"| gap={gap:5.1f} m | ego-contrario={dist_oncoming:5.1f} m"
                )

                last_print_second = current_second

            set_camera(world, ego)

            if world.get_settings().synchronous_mode:
                world.tick()
            else:
                time.sleep(0.05)

            if collision_state["has_collision"] and elapsed > 0.8:
                print("")
                print("COLISIÓN EN ADELANTAMIENTO")
                print(f"t={elapsed:.2f}s")
                print(f"Actor que detecta: {collision_state['actor_name']}")
                print(f"Contra: {collision_state['other_actor']}")
                print(f"Intensidad: {collision_state['intensity']:.2f}")

                for actor in actors:
                    stop_actor(actor)

                time.sleep(FREEZE_AFTER_COLLISION_SECONDS)
                break

            if elapsed > SCENE_DURATION:
                print("")
                print("Fin por duración.")
                print("Si no hay choque, baja ONCOMING_FORWARD_METERS o sube EGO_OVERTAKE_SPEED_KMH.")
                break

        print("Iteración terminada. Reiniciando escena...")

    finally:
        for sensor in sensors:
            try:
                sensor.destroy()
            except Exception:
                pass

        for actor in actors:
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

    scene = build_scene()

    set_camera(world, None)

    print("")
    print("ESCENA S04 ALTERNATIVA EN BUCLE:")
    print("- Sin waypoints.")
    print("- Mercedes Sprinter líder con trayectoria manual.")
    print("- Ego adelanta casi al principio.")
    print("- Vehículo contrario colocado con tu trayectoria manual del carril izquierdo.")
    print("- Pulsa CTRL + C para parar.")
    print("")

    iteration = 1

    try:
        while True:
            run_one_iteration(world, bp_lib, scene, iteration)
            iteration += 1

    except KeyboardInterrupt:
        print("")
        print("Demo parada por el usuario.")
        destroy_existing_actors(world)
        print("Fin. Actores destruidos.")


if __name__ == "__main__":
    main()
