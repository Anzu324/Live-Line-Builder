from .audio_patch import (
    AudioPatchSystem,
    PortID,
)

# ==========================================
# 3. 表示専用関数 (Output & Visualization)
# ==========================================


def print_visual_patch_flow(sys: AudioPatchSystem):
    """【表示機能 1】横並びで回線のフローをビジュアル表示する"""
    print("\n=== ビジュアル回線フロー ===")

    def build_chain(out_id: PortID, in_id: PortID) -> str:
        out_p = sys.ports[out_id]
        in_p = sys.ports[in_id]
        out_eq = sys.equipments[out_p.equipment_id]
        in_eq = sys.equipments[in_p.equipment_id]

        conv = sys.get_required_conversion(out_id, in_id)
        arrow = f" --[{conv}]--> " if conv else " ----> "
        chain_str = f"[{out_eq.name}:{out_p.name}]{arrow}[{in_eq.name}:{in_p.name}]"

        # 下流ポートがあれば再帰的に繋ぐ
        for next_out_id in sys._get_next_downstream_ports(in_id):
            for next_in_id in sys.forward_edges.get(next_out_id, []):
                chain_str += "\n      └─ " + build_chain(next_out_id, next_in_id)
        return chain_str

    is_empty = True
    for out_id, in_ids in sys.forward_edges.items():
        if not sys._get_next_upstream_ports(out_id):
            for in_id in in_ids:
                print(build_chain(out_id, in_id))
                is_empty = False

    if is_empty:
        print("結線がありません。")


def print_all_connections(sys: AudioPatchSystem):
    """【表示機能 2】全てのパッチ（結線）リストを列挙表示する"""
    print("=== 現在のパッチリスト ===")
    for out_id, in_ids in sys.forward_edges.items():
        out_p = sys.ports[out_id]
        out_eq = sys.equipments[out_p.equipment_id]

        for in_id in in_ids:
            in_p = sys.ports[in_id]
            in_eq = sys.equipments[in_p.equipment_id]
            print(
                f"OUT: {out_eq.name} ({out_p.name}) => IN: {in_eq.name} ({in_p.name})"
            )
