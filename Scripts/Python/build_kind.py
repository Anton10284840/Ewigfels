"""Kinderfigur für den Prolog: /Game/Characters/Player/Kind/SK_Spieler_Kind aus dem Kostüm SK_Body_K_Kind.

Dasselbe Skelett wie die Spielfigur, damit jede Animation passt. Klein wird die Figur über ChildScale (EwigfelsAppearanceComponent),
die Kinderproportionen (großer Kopf, schmale Schultern, dünne Arme) setzt ABP_Kind nach jeder Animation auf die Knochen; der eigene Kopf folgt.
Im Editor: py Scripts/Python/build_kind.py   (vorher build_figur.py import nur=SK_Body_K_Kind)
"""
import unreal

ZIEL = "/Game/Characters/Player/Kind"
VORLAGE = "/Game/Characters/UEFN_Mannequin/Rigs/ABP_UEFN_Mannequin_PostProcess"    # Kette aus fünf "Knochen verändern"
KNOCHEN = [("head", 1.27), ("clavicle_l", 0.87), ("clavicle_r", 0.87), ("hand_l", 1.08), ("hand_r", 1.08)]
eal = unreal.EditorAssetLibrary


def neu(quelle, ziel):
    if eal.does_asset_exist(ziel):
        eal.delete_asset(ziel)
    return eal.duplicate_asset(quelle, ziel)


netz, abp = ZIEL + "/SK_Spieler_Kind", ZIEL + "/ABP_Kind"
if eal.does_asset_exist(netz):
    eal.delete_asset(netz)
bp = neu(VORLAGE, abp)
ed = unreal.BlueprintGraphEditor.get_graph_editor(unreal.BlueprintEditorLibrary.find_graph(bp, "AnimGraph"))
knoten = [n for n in ed.list_all_nodes() if isinstance(n, unreal.AnimGraphNode_ModifyBone)]
assert len(knoten) == len(KNOCHEN), len(knoten)
for n, (b, g) in zip(knoten, KNOCHEN):
    k = n.get_editor_property("node")
    k.import_text('(BoneToModify=(BoneName="%s"),Scale=(X=%f,Y=%f,Z=%f),ScaleMode=BMM_Replace)' % (b, g, g, g))
    n.set_editor_property("node", k)
    for p in n.list_all_pins():
        if str(p.get_pin_name()) == "Scale":        # der sichtbare Anschluss schlägt den Wert im Knoten
            p.set_pin_value("%f,%f,%f" % (g, g, g))
        unreal.log("KIND %s %s = %s" % (b, p.get_pin_name(), p.get_pin_value()))
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
eal.save_loaded_asset(bp, only_if_is_dirty=False)
m = eal.duplicate_asset("/Game/Characters/Player/Body/SK_Body_K_Kind", netz)
m.set_editor_property("post_process_anim_blueprint", bp.generated_class())
eal.save_loaded_asset(m, only_if_is_dirty=False)
unreal.log("KIND fertig %s" % m.get_editor_property("post_process_anim_blueprint"))
