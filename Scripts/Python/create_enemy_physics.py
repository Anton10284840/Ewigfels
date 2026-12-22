"""Baut die Ragdoll-Körper der Gegner: /Game/Characters/Gegner/PA_Gideon.

Das mitgelieferte Physics Asset hat keinen Körper für das Becken, die Figur hinge beim Umfallen in der Luft.
Im Editor: py Scripts/Python/create_enemy_physics.py   (überschreibt nur das eigene Asset, nie das Original)
"""
import unreal

MESH = "/Game/ParagonGideon/Characters/Heroes/Gideon/Meshes/Gideon"
ZIEL = "/Game/Characters/Gegner/PA_Gideon"

TEMP = "/Game/Characters/Gegner/TMP_Gideon"

lib = unreal.EditorAssetLibrary
for pfad in (ZIEL, TEMP, TEMP + "_PhysicsAsset"):
    if lib.does_asset_exist(pfad):
        lib.delete_asset(pfad)
# Auf einer Kopie bauen: mit gleichem Namen würde der Editor das Original überschreiben
kopie = lib.duplicate_asset(MESH, TEMP)
neu = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem).create_physics_asset(kopie, False)
assert neu, "Physics Asset konnte nicht erzeugt werden"
assert lib.rename_asset(TEMP + "_PhysicsAsset", ZIEL)
neu = unreal.load_asset(ZIEL)
bones = []
for n in range(200):
    body = unreal.find_object(neu, "SkeletalBodySetup_%d" % n)
    if body:
        bones.append(str(body.get_editor_property("bone_name")))
unreal.log("RAGDOLL %d Koerper: %s" % (len(bones), ", ".join(bones)))
lib.save_asset(ZIEL, only_if_is_dirty=False)
lib.delete_asset(TEMP)
