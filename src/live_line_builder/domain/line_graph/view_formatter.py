"""ノードベースのAudioPatchSysytemをQtで扱いやすい木構造に成形するための関数群。
"""

from collections.abc import Iterable

from .audio_patch import (
    AudioPatchSystem,
    EquipmentInstance,
    PortDirection,
    PortInstance,
)


def _get_reachable_upstream_equipment_ids(
    sys: AudioPatchSystem, starting: EquipmentInstance
) -> set[str]:
    reachable = {starting.id}

    for port in sys.ports.values():
        if port.equipment_id == starting.id and port.direction == PortDirection.IN:
            reachable.update(
                sys.ports[port_id].equipment_id
                for port_id in sys.get_upstream_ports(port.id)
            )

    return reachable


def set_format_to_model(
    sys: AudioPatchSystem,
    starting: EquipmentInstance | Iterable[EquipmentInstance],
) -> EquipmentLayer | list[EquipmentLayer] | None:
    """指定された起点機材だけを根として上流階層を生成する。

    単一起点では1つのEquipmentLayerを、複数起点では起点ごとの
    EquipmentLayerリストを返す。
    """
    multiple_starts = not isinstance(starting, EquipmentInstance)

    if multiple_starts:
        startings = list(starting)
    else:
        startings = [starting]

    valid_startings = [
        equipment for equipment in startings if equipment.id in sys.equipments
    ]
    if not valid_startings:
        return [] if multiple_starts else None

    # 計算前に検索範囲を絞り、重複を削除する
    effective_startings: list[EquipmentInstance] = []
    for index, equipment in enumerate(valid_startings):
        blockers = [
            other
            for other in valid_startings
            if other.id != equipment.id
            and equipment.id in _get_reachable_upstream_equipment_ids(sys, other)
        ]
        if blockers:
            reciprocal_blockers = [
                other
                for other in blockers
                if equipment.id in _get_reachable_upstream_equipment_ids(sys, other)
                and other.id in _get_reachable_upstream_equipment_ids(sys, equipment)
            ]
            if reciprocal_blockers:
                blocker_indices = [
                    valid_index
                    for valid_index, candidate in enumerate(valid_startings)
                    if any(
                        candidate.id == blocker.id for blocker in reciprocal_blockers
                    )
                ]
                if index >= min(blocker_indices):
                    continue
            else:
                continue

        if not any(existing.id == equipment.id for existing in effective_startings):
            effective_startings.append(equipment)

    roots: list[EquipmentLayer] = []
    equipment_layers: dict[str, EquipmentLayer] = {}
    processed_equipment_ids: set[str] = set()

    # portの接続から機材ごとに算出する
    for starting_equipment in effective_startings:
        if starting_equipment.id in processed_equipment_ids:
            continue

        root = EquipmentLayer(starting_equipment, 0)
        roots.append(root)
        equipment_layers[starting_equipment.id] = root
        processed_equipment_ids.add(starting_equipment.id)

        root.upstream_ports.extend(
            port
            for port in sys.ports.values()
            if port.equipment_id == starting_equipment.id
            and port.direction == PortDirection.IN
        )

        for starting_port in root.upstream_ports:
            parent = root

            for port_id in sys.get_upstream_ports(starting_port.id):
                port = sys.ports[port_id]
                equipment = sys.equipments[port.equipment_id]

                if equipment.id == starting_equipment.id:
                    continue

                layer = equipment_layers.get(equipment.id)
                if equipment.id in processed_equipment_ids:
                    if layer is not None and port not in layer.upstream_ports:
                        layer.upstream_ports.append(port)
                    break

                layer = EquipmentLayer(equipment, parent.depth + 1)
                equipment_layers[equipment.id] = layer
                processed_equipment_ids.add(equipment.id)
                layer.upstream_ports.append(port)
                parent.children.append(layer)
                parent = layer

    if multiple_starts:
        return roots
    return roots[0] if roots else None


class EquipmentLayer:
    """AudioPatchSystemの機材情報を層状に表現する中間表現
    
    port情報は起点の機材に近い方を取得する。
    """

    def __init__(self, equipment: EquipmentInstance, depth: int):
        self.equipment = equipment
        self.depth = depth
        self.children: list[EquipmentLayer] = []
        self.upstream_ports: list[PortInstance] = []
        self.upsteam_ports = self.upstream_ports
