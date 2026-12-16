import time
import math
import carla


"""
SYNERGIES S01 - Colision trasera urbana con misma escena base que S04

Escenario:
- Es literalmente la escena S04: paso 19, furgoneta oclusora, peatón oculto y paso de cebra.
- La diferencia es que el vehículo que antes era el ego ahora es el VEHÍCULO LÍDER.
- El líder alcanza a ver al peatón y frena bruscamente.
- Un segundo vehículo, el EGO/SEGUIDOR, circula detrás con poca distancia de seguridad.
- El ego/seguidor no reacciona a tiempo y alcanza al líder por detrás.

Este script usa CARLA API directa para demo visual robusta.
No usa ScenarioRunner ni XML.

Pensado para CARLA 0.9.15 con Town10HD_Opt cargado.
"""


# =========================
# CONFIGURACIÓN FIJA
# =========================

CROSSWALK_INDEX = 19

# Misma escena base que S04
LEAD_DISTANCE_BEFORE_CROSSWALK = 38.0
LEAD_LATERAL_OFFSET = 1.0

VAN_DISTANCE_BEFORE_CROSSWALK = 9.0
VAN_LATERAL_OFFSET = 1.00

PEDESTRIAN_START_RIGHT_OFFSET = 2.50
PEDESTRIAN_LONGITUDINAL_OFFSET = -5.20

# Ego/seguidor detrás del líder.
# Distancia corta para provocar alcance tras la frenada brusca.
FOLLOWER_GAP_BEHIND_LEAD = 8.0
FOLLOWER_LATERAL_OFFSET = 1.0

# Peatón igual que S04
PEDESTRIAN_CROSS_SPEED = 3.55
PEDESTRIAN_START_TIME = 0.80
PEDESTRIAN_END_TIME = 8.00

# Velocidades
LEAD_TARGET_SPEED_KMH = 50.0
LEAD_TARGET_SPEED_MS = LEAD_TARGET_SPEED_KMH / 3.6

FOLLOWER_TARGET_SPEED_KMH = 58.0
FOLLOWER_TARGET_SPEED_MS = FOLLOWER_TARGET_SPEED_KMH / 3.6

# Frenada MUY brusca del líder para evitar al peatón.
# El objetivo es que el líder NO atropelle al peatón, sino que se detenga antes.
LEAD_BRAKE_START_TIME = 4.00
LEAD_FULL_STOP_TIME = 4.70

# El ego/seguidor reacciona tarde
FOLLOWER_REACTION_TIME = 3.30
FOLLOWER_BRAKE_STRENGTH_AFTER_REACTION = 0.05

# Duración y bucle
SCENE_DURATION = 8.5
SECONDS_BETWEEN_REPLAYS = 1.5

# Congelar al detectar colisión trasera
FREEZE_AFTER_COLLISION_SECONDS = 3.5

# Corte manual opcional
USE_MANUAL_FREEZE_TIME = False
MANUAL_FREEZE_TIME_SECONDS = 3.00
MANUAL_FREEZE_SECONDS = 4.0

# Cámara: misma lógica de S04, pero un poco más atrás para ver líder + seguidor + furgoneta
CAMERA_BACK = 27.0
CAMERA_SIDE = -11.0
CAMERA_HEIGHT = 16.0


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


def stop_walker(walker):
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


def distance_between(a, b):
    return a.get_location().distance(b.get_location())


def lead_too_close_to_pedestrian(lead, ped):
    """
    Seguridad visual: si el líder se aproxima demasiado al peatón,
    lo detenemos inmediatamente para evitar que el resultado sea atropello.
    En este escenario el accidente buscado es alcance trasero.
    """
    return distance_between(lead, ped) < 0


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


def try_spawn_scene(world, lead_bp, follower_bp, van_bp, ped_bp, lead_tf, follower_tf, van_tf, ped_tf):
    actors = []

    try:
        lead = world.try_spawn_actor(lead_bp, lead_tf)
        if lead is None:
            return False
        actors.append(lead)

        follower = world.try_spawn_actor(follower_bp, follower_tf)
        if follower is None:
            return False
        actors.append(follower)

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


def build_scene_for_crosswalk(world, lead_bp, follower_bp, van_bp, ped_bp, crosswalk_index):
    carla_map = world.get_map()
    centers = grouped_crosswalk_centers(carla_map.get_crosswalks())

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
        for wp in cw_wp.previous(LEAD_DISTANCE_BEFORE_CROSSWALK):
            candidate_approaches.append(("previous", wp))
    except Exception:
        pass

    try:
        for wp in cw_wp.next(LEAD_DISTANCE_BEFORE_CROSSWALK):
            candidate_approaches.append(("next", wp))
    except Exception:
        pass

    for direction_name, lead_wp in candidate_approaches:
        lead_wp = get_rightmost_driving_lane(lead_wp)

        yaw = lead_wp.transform.rotation.yaw
        forward, right = forward_right_from_yaw(yaw)

        cw_loc = cw_wp.transform.location

        # Líder: MISMA posición que el ego de S04.
        lead_loc = add(lead_wp.transform.location, right, LEAD_LATERAL_OFFSET)

        # Ego/seguidor: detrás del líder, mismo carril.
        follower_loc = add(lead_loc, forward, -FOLLOWER_GAP_BEHIND_LEAD)
        follower_loc = add(follower_loc, right, FOLLOWER_LATERAL_OFFSET - LEAD_LATERAL_OFFSET)

        # Furgoneta: MISMA posición que S04, oclusor a la derecha antes del paso.
        van_loc = add(cw_loc, forward, -VAN_DISTANCE_BEFORE_CROSSWALK)
        van_loc = add(van_loc, right, VAN_LATERAL_OFFSET)

        # Peatón: MISMA posición que S04.
        ped_start = add(cw_loc, right, PEDESTRIAN_START_RIGHT_OFFSET)
        ped_start = add(ped_start, forward, PEDESTRIAN_LONGITUDINAL_OFFSET)

        lead_tf = make_tf(lead_loc, yaw, z=0.45)
        follower_tf = make_tf(follower_loc, yaw, z=0.45)
        van_tf = make_tf(van_loc, yaw, z=0.45)
        ped_tf = make_tf(ped_start, yaw - 90.0, z=0.75)

        if try_spawn_scene(world, lead_bp, follower_bp, van_bp, ped_bp, lead_tf, follower_tf, van_tf, ped_tf):
            print("Escena válida encontrada en dirección:", direction_name)
            print("  Líder:", lead_tf.location, "yaw:", yaw)
            print("  Ego/seguidor:", follower_tf.location)
            print("  Furgoneta:", van_tf.location)
            print("  Peatón:", ped_tf.location)

            return {
                "cw_loc": cw_loc,
                "lead_tf": lead_tf,
                "follower_tf": follower_tf,
                "van_tf": van_tf,
                "ped_tf": ped_tf,
                "yaw": yaw,
                "forward": forward,
                "right": right
            }

    raise RuntimeError("No se pudo montar una escena válida para el paso elegido.")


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
            f"COLISIÓN DETECTADA por {name} contra {state['other_actor']} "
            f"| intensidad={intensity:.2f}"
        )

    sensor.listen(on_collision)
    return sensor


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

    world.get_spectator().set_transform(carla.Transform(camera_loc, camera_rot))

    return camera_loc, camera_rot


def run_one_iteration(world, lead_bp, follower_bp, van_bp, ped_bp, scene, iteration):
    print(f"Reproduciendo escena S01. Iteración {iteration}")

    lead = None
    follower = None
    van = None
    ped = None
    lead_sensor = None
    follower_sensor = None

    try:
        lead = world.spawn_actor(lead_bp, scene["lead_tf"])
        follower = world.spawn_actor(follower_bp, scene["follower_tf"])
        van = world.spawn_actor(van_bp, scene["van_tf"])
        ped = world.spawn_actor(ped_bp, scene["ped_tf"])

        lead.set_simulate_physics(True)
        follower.set_simulate_physics(True)
        van.set_simulate_physics(True)
        ped.set_simulate_physics(True)

        collision_state = {
            "has_collision": False,
            "actor": None,
            "other_actor": None,
            "intensity": 0.0
        }

        lead_sensor = attach_collision_sensor(world, lead, collision_state, "lider")
        follower_sensor = attach_collision_sensor(world, follower, collision_state, "ego_seguidor")

        forward = scene["forward"]
        right = scene["right"]

        # Velocidades iniciales desde el primer frame.
        apply_target_velocity(lead, forward, LEAD_TARGET_SPEED_MS)
        apply_target_velocity(follower, forward, FOLLOWER_TARGET_SPEED_MS)

        # Furgoneta parada como oclusor.
        van.apply_control(
            carla.VehicleControl(
                throttle=0.0,
                brake=1.0,
                steer=0.0,
                hand_brake=True
            )
        )

        camera_loc, camera_rot = set_camera(world, scene)

        pedestrian_crossing_dir = carla.Vector3D(
            x=-right.x,
            y=-right.y,
            z=0.0
        )

        start = time.time()
        last_print_second = -1
        max_lead_speed = 0.0
        max_follower_speed = 0.0

        while True:
            elapsed = time.time() - start

            lead_speed = get_speed_kmh(lead)
            follower_speed = get_speed_kmh(follower)

            max_lead_speed = max(max_lead_speed, lead_speed)
            max_follower_speed = max(max_follower_speed, follower_speed)

            current_second = int(elapsed)
            if current_second != last_print_second:
                print(
                    f"t={elapsed:4.1f}s | líder={lead_speed:5.1f} km/h "
                    f"| ego/seguidor={follower_speed:5.1f} km/h"
                )
                last_print_second = current_second

            # Líder: al principio avanza; cuando el peatón aparece, frena bruscamente.
            if elapsed < LEAD_BRAKE_START_TIME:
                apply_target_velocity(lead, forward, LEAD_TARGET_SPEED_MS)
                lead.apply_control(carla.VehicleControl(throttle=0.0, brake=0.0, steer=0.0))
            elif elapsed < LEAD_FULL_STOP_TIME:
                lead.apply_control(carla.VehicleControl(throttle=0.0, brake=1.0, steer=0.0))
            else:
                stop_vehicle(lead)

            # Protección del escenario: el líder debe evitar al peatón.
            # Si se acerca demasiado al peatón, lo detenemos ya.
            if lead_too_close_to_pedestrian(lead, ped):
                stop_vehicle(lead)

            # Ego/seguidor: mantiene velocidad y reacciona tarde, por eso alcanza al líder.
            if elapsed < FOLLOWER_REACTION_TIME:
                apply_target_velocity(follower, forward, FOLLOWER_TARGET_SPEED_MS)
                follower.apply_control(carla.VehicleControl(throttle=0.0, brake=0.0, steer=0.0))
            else:
                follower.apply_control(
                    carla.VehicleControl(
                        throttle=0.0,
                        brake=FOLLOWER_BRAKE_STRENGTH_AFTER_REACTION,
                        steer=0.0
                    )
                )

            # Peatón cruza como en S04, justificando el frenazo.
            if PEDESTRIAN_START_TIME < elapsed < PEDESTRIAN_END_TIME:
                ped.apply_control(
                    carla.WalkerControl(
                        direction=pedestrian_crossing_dir,
                        speed=PEDESTRIAN_CROSS_SPEED,
                        jump=False
                    )
                )
            else:
                stop_walker(ped)

            world.get_spectator().set_transform(carla.Transform(camera_loc, camera_rot))

            if world.get_settings().synchronous_mode:
                world.tick()
            else:
                time.sleep(0.05)

            if USE_MANUAL_FREEZE_TIME and elapsed >= MANUAL_FREEZE_TIME_SECONDS:
                print(f"CORTE MANUAL EN t={elapsed:.2f}s")
                stop_vehicle(lead)
                stop_vehicle(follower)
                stop_walker(ped)
                time.sleep(MANUAL_FREEZE_SECONDS)
                break

            if collision_state["has_collision"]:
                print("Colisión trasera registrada.")
                print(
                    f"Max líder={max_lead_speed:.1f} km/h "
                    f"| Max ego/seguidor={max_follower_speed:.1f} km/h"
                )
                stop_vehicle(lead)
                stop_vehicle(follower)
                stop_walker(ped)
                time.sleep(FREEZE_AFTER_COLLISION_SECONDS)
                break

            if elapsed > SCENE_DURATION:
                print("Fin por duración sin colisión.")
                print(
                    f"Max líder={max_lead_speed:.1f} km/h "
                    f"| Max ego/seguidor={max_follower_speed:.1f} km/h"
                )
                break

        print("Iteración terminada. Reiniciando escena...")

    finally:
        for actor in [lead_sensor, follower_sensor, lead, follower, van, ped]:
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

    # Líder: el vehículo que ve al peatón y frena.
    lead_bp = bp_lib.find("vehicle.tesla.model3")

    # Ego/seguidor: vehículo que alcanza al líder por detrás.
    follower_bp = bp_lib.find("vehicle.audi.tt")

    # Furgoneta oclusora igual que S04.
    van_bp = bp_lib.find("vehicle.volkswagen.t2")

    # Peatón igual que S04.
    ped_bp = list(bp_lib.filter("walker.pedestrian.*"))[0]

    if lead_bp.has_attribute("color"):
        lead_bp.set_attribute("color", "0,0,255")

    if follower_bp.has_attribute("color"):
        follower_bp.set_attribute("color", "255,0,0")

    if van_bp.has_attribute("color"):
        van_bp.set_attribute("color", "255,255,255")

    print("Blueprint líder:", lead_bp.id)
    print("Blueprint ego/seguidor:", follower_bp.id)
    print("Blueprint furgoneta:", van_bp.id)
    print("Blueprint peatón:", ped_bp.id)

    scene = build_scene_for_crosswalk(world, lead_bp, follower_bp, van_bp, ped_bp, CROSSWALK_INDEX)

    print("")
    print("ESCENA S01 EN BUCLE:")
    print("- Misma escena base que S04: paso de cebra, furgoneta oclusora y peatón.")
    print("- El vehículo líder ve al peatón y frena MUY bruscamente para evitar atropellarlo.")
    print("- El ego/seguidor circula detrás con poca distancia de seguridad.")
    print("- Resultado buscado: el ego/seguidor alcanza al líder por detrás, NO atropello.")
    print("- Pulsa CTRL + C para parar.")
    print("")

    iteration = 1

    try:
        while True:
            run_one_iteration(world, lead_bp, follower_bp, van_bp, ped_bp, scene, iteration)
            iteration += 1

    except KeyboardInterrupt:
        print("")
        print("Demo parada por el usuario.")
        destroy_existing_actors(world)
        print("Fin. Actores destruidos.")


if __name__ == "__main__":
    main()
