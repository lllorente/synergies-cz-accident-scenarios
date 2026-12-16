import time
import math
import carla


# =========================
# CONFIGURACIÓN FIJA
# =========================

CROSSWALK_INDEX = 19

# Ajustes visuales
EGO_DISTANCE_BEFORE_CROSSWALK = 38.0
EGO_LATERAL_OFFSET = 1  # positivo = ego un poco más a la derecha
VAN_DISTANCE_BEFORE_CROSSWALK = 9.0
VAN_LATERAL_OFFSET = 1.00
PEDESTRIAN_START_RIGHT_OFFSET = 2.50
PEDESTRIAN_LONGITUDINAL_OFFSET = -5.20

# Peatón
PEDESTRIAN_CROSS_SPEED = 3.55
PEDESTRIAN_START_TIME = 0.80
PEDESTRIAN_END_TIME = 8.00

# Ego: velocidad objetivo fija antes de la frenada
TARGET_SPEED_KMH = 50.0
TARGET_SPEED_MS = TARGET_SPEED_KMH / 3.6

# Controlador simple para mantener velocidad objetivo
EGO_MAX_THROTTLE = 0.80
EGO_CRUISE_THROTTLE = 0.25
EGO_SPEED_TOLERANCE_KMH = 2.0

# Frenada tardía
EGO_BRAKE_START_TIME = 6.20
EGO_FULL_BRAKE_TIME = 7.20

# Duración de cada repetición
SCENE_DURATION = 9.5
SECONDS_BETWEEN_REPLAYS = 1.5

# Colisión: CARLA no modela peatones como cuerpos humanos realistas.
# Para evitar que el coche salga volando por la física del walker,
# detenemos el ego en cuanto el sensor detecta impacto.
STOP_EGO_ON_COLLISION = True
COLLISION_FREEZE_SECONDS = 2.5

# Modo demo: evita dejar que la física de CARLA resuelva el impacto peatón-coche,
# porque los walkers pueden provocar rebotes irreales del vehículo.
# En su lugar, detecta el contacto visual justo antes del choque y congela la escena.
USE_VISUAL_IMPACT_TRIGGER = False
VISUAL_IMPACT_FRONT_GAP_METERS = 1.20
VISUAL_IMPACT_LATERAL_GAP_METERS = 1.35

# Corte manual por tiempo:
# Actívalo para congelar la escena en un segundo fijo.
# Ajusta MANUAL_FREEZE_TIME_SECONDS hasta dejar el coche justo antes del impacto.
USE_MANUAL_FREEZE_TIME = True
MANUAL_FREEZE_TIME_SECONDS = 2
MANUAL_FREEZE_SECONDS = 3.0

# Cámara
CAMERA_BACK = 22.0
CAMERA_SIDE = -11.0
CAMERA_HEIGHT = 15.0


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


def make_tf(location, yaw, z=0.45):
    return carla.Transform(
        carla.Location(location.x, location.y, location.z + z),
        carla.Rotation(pitch=0.0, yaw=yaw, roll=0.0)
    )


def get_speed_kmh(actor):
    """Devuelve la velocidad actual del actor en km/h."""
    v = actor.get_velocity()
    return 3.6 * math.sqrt(v.x ** 2 + v.y ** 2 + v.z ** 2)


def stop_vehicle_immediately(vehicle):
    """
    Detiene el vehículo de forma robusta para evitar rebotes irreales tras impacto.
    """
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


def stop_walker_immediately(walker):
    """
    Detiene el peatón para congelar visualmente el instante de impacto.
    """
    try:
        walker.apply_control(
            carla.WalkerControl(
                direction=carla.Vector3D(0.0, 0.0, 0.0),
                speed=0.0,
                jump=False
            )
        )
    except Exception:
        pass

    try:
        walker.set_target_velocity(carla.Vector3D(0.0, 0.0, 0.0))
    except Exception:
        pass


def is_visual_impact(ego, pedestrian, forward, right):
    """
    Detecta un impacto visual sin esperar a que la física de CARLA colisione.

    Calcula:
    - distancia longitudinal del peatón respecto al centro del ego;
    - distancia del peatón al frontal del ego;
    - separación lateral respecto al eje del vehículo.

    Devuelve True cuando el peatón está justo delante del morro y lateralmente
    dentro de la trayectoria del vehículo.
    """
    ego_loc = ego.get_location()
    ped_loc = pedestrian.get_location()

    dx = ped_loc.x - ego_loc.x
    dy = ped_loc.y - ego_loc.y

    longitudinal = dx * forward.x + dy * forward.y
    lateral = abs(dx * right.x + dy * right.y)

    ego_front_extent = ego.bounding_box.extent.x
    front_gap = longitudinal - ego_front_extent

    return (
        -0.40 <= front_gap <= VISUAL_IMPACT_FRONT_GAP_METERS
        and lateral <= VISUAL_IMPACT_LATERAL_GAP_METERS
    )


def grouped_crosswalk_centers(crosswalk_points):
    points = list(crosswalk_points)
    centers = []
    used = set()

    for i, p in enumerate(points):
        if i in used:
            continue

        group = [p]
        used.add(i)

        changed = True
        while changed:
            changed = False
            for j, q in enumerate(points):
                if j in used:
                    continue
                if any(q.distance(g) < 10.0 for g in group):
                    group.append(q)
                    used.add(j)
                    changed = True

        if len(group) >= 2:
            centers.append(
                carla.Location(
                    x=sum(g.x for g in group) / len(group),
                    y=sum(g.y for g in group) / len(group),
                    z=sum(g.z for g in group) / len(group)
                )
            )

    return centers


def get_rightmost_driving_lane(waypoint):
    current = waypoint

    for _ in range(4):
        try:
            candidate = current.get_right_lane()
        except Exception:
            break

        if candidate is None:
            break

        if candidate.lane_type == carla.LaneType.Driving:
            current = candidate
        else:
            break

    return current


def try_spawn_triplet(world, ego_bp, van_bp, ped_bp, ego_tf, van_tf, ped_tf):
    actors = []

    try:
        ego = world.try_spawn_actor(ego_bp, ego_tf)
        if ego is None:
            return False
        actors.append(ego)

        van = world.try_spawn_actor(van_bp, van_tf)
        if van is None:
            return False
        actors.append(van)

        ped = world.try_spawn_actor(ped_bp, ped_tf)
        if ped is None:
            return False
        actors.append(ped)

        return True

    finally:
        for actor in actors:
            try:
                actor.destroy()
            except Exception:
                pass
        time.sleep(0.05)


def build_scene_for_crosswalk(world, ego_bp, van_bp, ped_bp, crosswalk_index):
    carla_map = world.get_map()
    crosswalk_points = carla_map.get_crosswalks()
    centers = grouped_crosswalk_centers(crosswalk_points)

    print("Número de pasos de cebra detectados:", len(centers))

    if crosswalk_index >= len(centers):
        raise RuntimeError(f"El paso {crosswalk_index} no existe. Máximo índice disponible: {len(centers)-1}")

    center = centers[crosswalk_index]
    print(f"Usando PASO {crosswalk_index}: x={center.x:.3f}, y={center.y:.3f}, z={center.z:.3f}")

    cw_wp = carla_map.get_waypoint(
        center,
        project_to_road=True,
        lane_type=carla.LaneType.Driving
    )

    if cw_wp is None:
        raise RuntimeError("No se pudo obtener waypoint del paso de cebra.")

    cw_wp = get_rightmost_driving_lane(cw_wp)

    candidate_approaches = []

    try:
        for wp in cw_wp.previous(EGO_DISTANCE_BEFORE_CROSSWALK):
            candidate_approaches.append(("previous", wp))
    except Exception:
        pass

    try:
        for wp in cw_wp.next(EGO_DISTANCE_BEFORE_CROSSWALK):
            candidate_approaches.append(("next", wp))
    except Exception:
        pass

    for direction_name, ego_wp in candidate_approaches:
        ego_wp = get_rightmost_driving_lane(ego_wp)

        yaw = ego_wp.transform.rotation.yaw
        forward, right = forward_right_from_yaw(yaw)

        cw_loc = cw_wp.transform.location
        # Ego: mismo waypoint de aproximación, pero ligeramente desplazado a la derecha
        ego_loc = add(ego_wp.transform.location, right, EGO_LATERAL_OFFSET)

        # Furgoneta: antes del paso, lateral derecho, actuando como oclusor
        van_loc = add(cw_loc, forward, -VAN_DISTANCE_BEFORE_CROSSWALK)
        van_loc = add(van_loc, right, VAN_LATERAL_OFFSET)

        # Peatón: lado derecho del paso, oculto por la furgoneta
        ped_start = add(cw_loc, right, PEDESTRIAN_START_RIGHT_OFFSET)
        ped_start = add(ped_start, forward, PEDESTRIAN_LONGITUDINAL_OFFSET)

        ego_tf = make_tf(ego_loc, yaw, z=0.45)
        van_tf = make_tf(van_loc, yaw, z=0.45)
        ped_tf = make_tf(ped_start, yaw - 90.0, z=0.75)

        if try_spawn_triplet(world, ego_bp, van_bp, ped_bp, ego_tf, van_tf, ped_tf):
            print("Escena válida encontrada en dirección:", direction_name)
            print("  Ego:", ego_tf.location, "yaw:", yaw)
            print("  Van:", van_tf.location)
            print("  Ped:", ped_tf.location)

            return {
                "cw_loc": cw_loc,
                "ego_tf": ego_tf,
                "van_tf": van_tf,
                "ped_tf": ped_tf,
                "yaw": yaw,
                "forward": forward,
                "right": right
            }

    raise RuntimeError("No se pudo montar una escena válida para el PASO 19. Habría que retocar offsets.")


def draw_debug_scene(world, scene):
    world.debug.draw_string(scene["ego_tf"].location + carla.Location(z=2.0), "EGO", life_time=12.0)
    world.debug.draw_string(scene["van_tf"].location + carla.Location(z=2.0), "FURGONETA", life_time=12.0)
    world.debug.draw_string(scene["ped_tf"].location + carla.Location(z=2.0), "PEATON", life_time=12.0)
    world.debug.draw_string(scene["cw_loc"] + carla.Location(z=2.0), "PASO 19", life_time=12.0)


def attach_collision_sensor(world, ego, collision_state):
    bp_lib = world.get_blueprint_library()
    collision_bp = bp_lib.find("sensor.other.collision")

    collision_sensor = world.spawn_actor(
        collision_bp,
        carla.Transform(carla.Location(x=0.0, y=0.0, z=0.0)),
        attach_to=ego
    )

    def on_collision(event):
        other = event.other_actor
        impulse = event.normal_impulse
        intensity = math.sqrt(impulse.x ** 2 + impulse.y ** 2 + impulse.z ** 2)
        collision_state["has_collision"] = True
        collision_state["other_actor"] = other.type_id if other is not None else "unknown"
        collision_state["intensity"] = intensity
        print(f"COLISIÓN DETECTADA contra {collision_state['other_actor']} | intensidad={intensity:.2f}")

    collision_sensor.listen(on_collision)
    return collision_sensor


def set_camera(world, scene):
    yaw = scene["yaw"]
    forward = scene["forward"]
    right = scene["right"]
    cw_loc = scene["cw_loc"]

    camera_loc = add(cw_loc, forward, -CAMERA_BACK)
    camera_loc = add(camera_loc, right, CAMERA_SIDE)
    camera_loc.z += CAMERA_HEIGHT

    camera_rot = carla.Rotation(
        pitch=-43.0,
        yaw=yaw + 28.0,
        roll=0.0
    )

    spectator = world.get_spectator()
    spectator.set_transform(carla.Transform(camera_loc, camera_rot))

    return camera_loc, camera_rot


def run_one_iteration(world, ego_bp, van_bp, ped_bp, scene, iteration):
    print(f"Reproduciendo escena. Iteración {iteration}")

    ego = None
    van = None
    ped = None
    collision_sensor = None

    try:
        ego = world.spawn_actor(ego_bp, scene["ego_tf"])
        van = world.spawn_actor(van_bp, scene["van_tf"])
        ped = world.spawn_actor(ped_bp, scene["ped_tf"])

        # Velocidad inicial: el ego arranca ya a la velocidad objetivo.
        # Esto evita que empiece desde 0 km/h y acelere durante los primeros segundos.
        forward = scene["forward"]
        initial_velocity = carla.Vector3D(
            x=forward.x * TARGET_SPEED_MS,
            y=forward.y * TARGET_SPEED_MS,
            z=0.0
        )
        ego.set_target_velocity(initial_velocity)

        collision_state = {
            "has_collision": False,
            "other_actor": None,
            "intensity": 0.0
        }

        visual_impact_state = {
            "has_visual_impact": False
        }

        collision_sensor = attach_collision_sensor(world, ego, collision_state)

        # draw_debug_scene(world, scene)

        yaw = scene["yaw"]
        right = scene["right"]

        van.set_simulate_physics(True)
        van.apply_control(
            carla.VehicleControl(
                throttle=0.0,
                brake=1.0,
                hand_brake=True
            )
        )

        ego.set_simulate_physics(True)

        # Muy importante para que NO atraviese:
        # antes movíamos el peatón con set_location, que teletransporta y puede parecer transparente.
        # ahora lo movemos con WalkerControl, que respeta mejor la física de CARLA.
        ped.set_simulate_physics(True)

        camera_loc, camera_rot = set_camera(world, scene)

        pedestrian_crossing_dir = carla.Vector3D(
            x=-right.x,
            y=-right.y,
            z=0.0
        )

        start = time.time()
        max_speed_kmh = 0.0
        last_speed_print_second = -1

        while True:
            elapsed = time.time() - start
            current_speed_kmh = get_speed_kmh(ego)
            max_speed_kmh = max(max_speed_kmh, current_speed_kmh)

            # Telemetria ligera: imprime velocidad aprox. una vez por segundo
            current_second = int(elapsed)
            if current_second != last_speed_print_second:
                print(f"t={elapsed:4.1f}s | ego={current_speed_kmh:5.1f} km/h")
                last_speed_print_second = current_second

            # Ego: arranca ya a la velocidad objetivo gracias al set_target_velocity inicial.
            # Después NO forzamos set_target_velocity en cada tick, porque al colisionar
            # puede inyectar energía y provocar rebotes irreales.
            # Aquí solo usamos acelerador/freno suave para mantener unos 43 km/h.
            if elapsed < EGO_BRAKE_START_TIME:
                speed_error = TARGET_SPEED_KMH - current_speed_kmh

                if speed_error > 4.0:
                    throttle = 0.25
                    brake = 0.0
                elif speed_error < -4.0:
                    throttle = 0.0
                    brake = 0.10
                else:
                    throttle = 0.06
                    brake = 0.0

                ego.apply_control(
                    carla.VehicleControl(
                        throttle=throttle,
                        brake=brake,
                        steer=0.0
                    )
                )

            elif elapsed < EGO_FULL_BRAKE_TIME:
                # Frenada tardía: empieza a reaccionar demasiado tarde.
                ego.apply_control(
                    carla.VehicleControl(
                        throttle=0.0,
                        brake=0.35,
                        steer=0.0
                    )
                )
            else:
                ego.apply_control(
                    carla.VehicleControl(
                        throttle=0.0,
                        brake=1.0,
                        steer=0.0
                    )
                )

            # Peatón cruza usando control físico, no teleport.
            if PEDESTRIAN_START_TIME < elapsed < PEDESTRIAN_END_TIME:
                ped.apply_control(
                    carla.WalkerControl(
                        direction=pedestrian_crossing_dir,
                        speed=PEDESTRIAN_CROSS_SPEED,
                        jump=False
                    )
                )
            else:
                ped.apply_control(
                    carla.WalkerControl(
                        direction=carla.Vector3D(0.0, 0.0, 0.0),
                        speed=0.0,
                        jump=False
                    )
                )

            world.get_spectator().set_transform(carla.Transform(camera_loc, camera_rot))

            if world.get_settings().synchronous_mode:
                world.tick()
            else:
                time.sleep(0.05)

            # Corte manual por tiempo: congela la escena en el segundo elegido.
            # Útil para dejar el coche justo antes del impacto sin activar la física rara del atropello.
            if USE_MANUAL_FREEZE_TIME and elapsed >= MANUAL_FREEZE_TIME_SECONDS:
                print(f"CORTE MANUAL EN t={elapsed:.2f}s | ego={current_speed_kmh:.1f} km/h")
                print(f"Velocidad máxima de la iteración: {max_speed_kmh:.1f} km/h")
                stop_vehicle_immediately(ego)
                stop_walker_immediately(ped)
                time.sleep(MANUAL_FREEZE_SECONDS)
                break

            # Modo demo: antes de que el solver físico de CARLA haga rebotar el vehículo,
            # detectamos el impacto visual y congelamos la escena.
            if (
                USE_VISUAL_IMPACT_TRIGGER
                and not visual_impact_state["has_visual_impact"]
                and elapsed > 1.5
                and is_visual_impact(ego, ped, forward, right)
            ):
                visual_impact_state["has_visual_impact"] = True
                print(f"IMPACTO VISUAL DETECTADO | ego={current_speed_kmh:.1f} km/h")
                print(f"Velocidad máxima de la iteración: {max_speed_kmh:.1f} km/h")
                stop_vehicle_immediately(ego)
                stop_walker_immediately(ped)
                time.sleep(COLLISION_FREEZE_SECONDS)
                break

            # Si aun así llega a saltar el sensor físico, detenemos igualmente.
            if collision_state["has_collision"] and elapsed > 2.0:
                print(f"COLISIÓN FÍSICA DETECTADA | ego={current_speed_kmh:.1f} km/h")
                print(f"Velocidad máxima de la iteración: {max_speed_kmh:.1f} km/h")

                if STOP_EGO_ON_COLLISION:
                    stop_vehicle_immediately(ego)
                    stop_walker_immediately(ped)

                time.sleep(COLLISION_FREEZE_SECONDS)
                break

            if elapsed > SCENE_DURATION:
                print(f"Sin colisión. Velocidad máxima de la iteración: {max_speed_kmh:.1f} km/h")
                break

        print("Iteración terminada. Reiniciando escena...")

    finally:
        actors_to_destroy = [collision_sensor, ego, van, ped]
        for actor in actors_to_destroy:
            if actor is not None:
                try:
                    actor.destroy()
                except Exception:
                    pass

        time.sleep(SECONDS_BETWEEN_REPLAYS)


def main():
    client = carla.Client("localhost", 2000)
    client.set_timeout(20)

    world = client.get_world()
    bp_lib = world.get_blueprint_library()

    print("Mapa actual:", world.get_map().name)

    destroy_existing_actors(world)

    ego_bp = bp_lib.find("vehicle.tesla.model3")
    van_bp = bp_lib.find("vehicle.volkswagen.t2")
    ped_bp = list(bp_lib.filter("walker.pedestrian.*"))[0]

    if ego_bp.has_attribute("color"):
        ego_bp.set_attribute("color", "0,0,255")

    if van_bp.has_attribute("color"):
        van_bp.set_attribute("color", "255,255,255")

    print("Blueprint ego:", ego_bp.id)
    print("Blueprint furgoneta:", van_bp.id)
    print("Blueprint peaton:", ped_bp.id)

    scene = build_scene_for_crosswalk(world, ego_bp, van_bp, ped_bp, CROSSWALK_INDEX)

    print("")
    print("ESCENA FINAL EN BUCLE:")
    print(f"- Ego arranca directamente a velocidad objetivo: {TARGET_SPEED_KMH:.0f} km/h antes de la frenada.")
    print("- Furgoneta parada a la derecha, antes del paso.")
    print(f"- Ego desplazado ligeramente a la derecha: {EGO_LATERAL_OFFSET:.2f} m.")
    print("- Peatón oculto por la furgoneta.")
    print("- Peatón cruza usando WalkerControl, no set_location.")
    print("- Hay sensor de colisión en el ego.")
    print("- Usa corte manual por tiempo para congelar justo antes del impacto.")
    print(f"- Corte manual actual: t={MANUAL_FREEZE_TIME_SECONDS:.2f}s.")
    print("- Pulsa CTRL + C para parar la demo.")
    print("")

    iteration = 1

    try:
        while True:
            run_one_iteration(world, ego_bp, van_bp, ped_bp, scene, iteration)
            iteration += 1

    except KeyboardInterrupt:
        print("")
        print("Demo parada por el usuario.")
        destroy_existing_actors(world)
        print("Fin. Actores destruidos.")


if __name__ == "__main__":
    main()
