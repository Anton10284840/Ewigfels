"""Ganzkörper-Montagen im Animationsbaum der Spielfigur (SandboxCharacter_CMC_ABP), einmalig, mehrfach ausführbar.

1. Der UpperBody-Slot bekommt als Grundlage die Pose NACH dem DefaultSlot. Vorher nahm er die Laufpose, darum blieb der
   Oberkörper bei Rolle und Treffern aufrecht.
2. Fuß-Automatik (FootPlacement, LegIK) aus, solange die Kurve "EwigfelsLiegt" 1 ist: sie zog die Hüfte im Liegen hoch.
"""
import unreal

ABP = "/Game/Blueprints/SandboxCharacter_CMC_ABP"
CACHE = "EwigfelsGanzkoerper"
KURVE = "EwigfelsLiegt"
ROLLEN = ["/Game/Animations/Combat/AM_Rolle_" + r for r in ("Vor", "Links", "Rechts", "Zurueck")]
IN, OUT = unreal.EdGraphPinDirection.EGPD_INPUT, unreal.EdGraphPinDirection.EGPD_OUTPUT


def pin(node, name):
    return next(p for p in node.list_all_pins() if p.get_pin_direction() == IN and str(p.get_pin_name()) == name)


def out_pose(node):
    return next(p for p in node.list_all_pins() if p.get_pin_direction() == OUT)


def verbinde(a, b):
    if not a.try_create_connection(b):
        raise RuntimeError("Verbindung fehlgeschlagen: %s" % b.get_pin_name())


def liegt_kurve(seq):
    """Kurve = 1 über die ganze Bewegung; Ein- und Ausblenden macht die Montage."""
    lib = unreal.AnimationLibrary
    if lib.does_curve_exist(seq, KURVE, unreal.RawCurveTrackTypes.RCT_FLOAT):
        lib.remove_curve(seq, KURVE)
    lib.add_curve(seq, KURVE)
    lib.add_float_curve_keys(seq, KURVE, [0.0, seq.get_play_length()], [1.0, 1.0])


def main():
    abp = unreal.load_asset(ABP)
    ed = unreal.BlueprintGraphEditor.get_graph_editor(unreal.BlueprintEditorLibrary.find_graph(abp, "AnimGraph"))
    knoten = ed.list_all_nodes()
    slots = {str(s.get_editor_property("node").get_editor_property("slot_name")): s for s in knoten if isinstance(s, unreal.AnimGraphNode_Slot)}
    ganz, oben = slots["DefaultSlot"], slots["UpperBody"]
    if not any(isinstance(n, unreal.AnimGraphNode_SaveCachedPose) and str(n.get_editor_property("cache_name")) == CACHE for n in knoten):
        basis = out_pose(ganz).list_connected_pins()[0]
        quelle = pin(oben, "Source")
        pos = ganz.get_node_pos()
        out_pose(ganz).break_single_pin_link(basis)
        quelle.list_connected_pins()[0].break_single_pin_link(quelle)
        alle = [x for x in ed.list_available_nodes([]) if "CachedPose" in x or "Cached Pose" in x]
        unreal.log("GANZ %s" % alle)
        neu = next(x for x in alle if "'" not in x and "EwigfelsVorSlot" not in x)   # Name hängt von der Editorsprache ab
        save = ed.create_node_from_name(neu, unreal.Vector2D(pos.x + 250, pos.y - 200), [], None)
        save.set_editor_property("cache_name", CACHE)
        verbinde(out_pose(ganz), [p for p in save.list_all_pins() if p.get_pin_direction() == IN][0])
        name = [x for x in ed.list_available_nodes([]) if "CachedPoses" in x and CACHE in x][0]
        for i, ziel in enumerate((basis, quelle)):
            verbinde(out_pose(ed.create_node_from_name(name, unreal.Vector2D(pos.x, pos.y + 100 + 200 * i), [], None)), ziel)
    for n in knoten:
        if isinstance(n, (unreal.AnimGraphNode_FootPlacement, unreal.AnimGraphNode_LegIK)):
            k = n.get_editor_property("node")
            k.import_text('(AlphaInputType=Curve,AlphaCurveName="%s",AlphaScaleBiasClamp=(Scale=-1.0,Bias=1.0,bClampResult=True))' % KURVE)
            n.set_editor_property("node", k)
            pin(n, "AlphaCurveName").set_pin_value(KURVE)      # der sichtbare Anschluss schlägt den Wert im Knoten
            unreal.log("GANZ %s %s" % (n.get_name(), k.export_text()[-420:]))
    unreal.BlueprintEditorLibrary.compile_blueprint(abp)
    unreal.EditorAssetLibrary.save_loaded_asset(abp, only_if_is_dirty=False)
    for r in ROLLEN:
        spur = unreal.load_asset(r).get_editor_property("slot_anim_tracks")[0].get_editor_property("anim_track")
        seq = spur.get_editor_property("anim_segments")[0].get_editor_property("anim_reference")
        liegt_kurve(seq)
        unreal.EditorAssetLibrary.save_loaded_asset(seq)
        unreal.log("GANZ Kurve %s" % seq.get_name())
    unreal.log("GANZ fertig")


if __name__ == "__main__":
    main()
