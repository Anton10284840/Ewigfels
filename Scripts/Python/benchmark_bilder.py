"""
Bilder der Grafik-Szene ohne Handarbeit: öffnet eine Map unsichtbar, stellt Kameras hin und speichert Bilder.
  UnrealEditor.exe Ewigfels.uproject -ExecCmds="py <Pfad>/benchmark_bilder.py" -RenderOffscreen -unattended -nosplash
Umgebungsvariablen:
  EWIGFELS_BILD_ZIEL    Ordner für die Bilder (Standard: Saved/Screenshots/Benchmark)
  EWIGFELS_BILD_NAME    Vorsilbe, z. B. gold
  EWIGFELS_BILD_MAP     Standard /Game/Maps/L_Benchmark_Hof
  EWIGFELS_BILD_GROESSE Standard 3840x2160 (danach verkleinern = saubere Kanten)
  EWIGFELS_BILD_KAMERAS andere Kamera-Datei, z. B. Saved/Kesselbrunn_Kameras.json (schreibt build_kesselbrunn.py)
  EWIGFELS_BILD_KAMERA  nur diese Kameras (Komma-Liste), sonst alle aus Benchmark_Kameras.json
Die Map wird nicht gespeichert.
"""
import json
import os
import traceback
import unreal

OUT = os.environ.get("EWIGFELS_BILD_ZIEL", os.path.abspath(os.path.join(unreal.Paths.project_saved_dir(), "Screenshots", "Benchmark")))
NAME = os.environ.get("EWIGFELS_BILD_NAME", "bild")
MAP = os.environ.get("EWIGFELS_BILD_MAP", "/Game/Maps/L_Benchmark_Hof")
W, H = (int(x) for x in os.environ.get("EWIGFELS_BILD_GROESSE", "3840x2160").split("x"))
ONLY = [x for x in os.environ.get("EWIGFELS_BILD_KAMERA", "").split(",") if x]
WARMUP, BETWEEN = 420, 160  # Editor-Bilder: Shader/Streaming/Lumen/Belichtung einschwingen lassen


def cameras():
    path = os.environ.get("EWIGFELS_BILD_KAMERAS") or os.path.join(unreal.Paths.project_content_dir(), "Data", "World", "Benchmark_Kameras.json")
    with open(path, encoding="utf-8") as f:
        return [c for c in json.load(f)["kameras"] if not ONLY or c["name"] in ONLY]


class Shooter:
    def __init__(self):
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(MAP)
        self.eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        self.ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        self.todo = cameras()
        self.wait = WARMUP
        self.task = None
        self.cam = None
        self.ticks = 0
        os.makedirs(OUT, exist_ok=True)
        unreal.SystemLibrary.execute_console_command(None, "r.ScreenPercentage 100")
        for c in ("r.Nanite.Streaming.StreamingPoolSize 1536", "r.Nanite.MaxPixelsPerEdge 1", "r.Streaming.PoolSize 4000"):
            unreal.SystemLibrary.execute_console_command(None, c)
        self.place()
        self.handle = unreal.register_slate_post_tick_callback(self.tick)

    def place(self):
        c = self.todo[0]
        loc = unreal.Vector(*c["loc"])
        rot = unreal.Rotator(roll=0.0, pitch=c["rot"][0], yaw=c["rot"][1])
        if self.cam:
            self.eas.destroy_actor(self.cam)
        self.cam = self.eas.spawn_actor_from_class(unreal.CameraActor, loc, rot)
        cc = self.cam.camera_component
        cc.set_editor_property("field_of_view", c.get("fov", 74.0))
        cc.set_editor_property("constrain_aspect_ratio", False)
        self.ues.set_level_viewport_camera_info(loc, rot)

    def tick(self, _dt):
        try:
            self.ticks += 1
            if self.ticks > 6000:
                raise RuntimeError("Zeit abgelaufen")
            if self.task:
                if self.task.is_task_done():
                    unreal.log("[Ewigfels Bild] %s" % self.todo[0]["name"])
                    self.task = None
                    self.todo.pop(0)
                    if not self.todo:
                        return self.end()
                    self.place()
                    self.wait = BETWEEN
                return
            self.wait -= 1
            if self.wait <= 0:
                path = os.path.join(OUT, "%s_%s.png" % (NAME, self.todo[0]["name"]))
                self.task = unreal.AutomationLibrary.take_high_res_screenshot(W, H, path, self.cam)
        except Exception:
            unreal.log_error("[Ewigfels Bild] FEHLER\n" + traceback.format_exc())
            self.end()

    def end(self):
        unreal.unregister_slate_post_tick_callback(self.handle)
        unreal.SystemLibrary.quit_editor()


shooter = Shooter()
