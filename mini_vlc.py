#!/usr/bin/env python3
"""Mini-VLC — مشغّل وسائط بسيط: تشغيل/إيقاف، شريط تقدم، تحكّم بالسرعة بدون تقطيع."""
import gi
gi.require_version('Gtk', '3.0')
gi.require_version('Gst', '1.0')
from gi.repository import Gtk, Gst, GLib, Gdk
import os

class MiniVLC(Gtk.Window):
    def __init__(self):
        super().__init__(title="Mini-VLC")
        self.set_default_size(900, 560)
        self.connect("destroy", Gtk.main_quit)

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.add(vbox)

        # شريط علوي
        topbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        topbar.set_margin_top(8); topbar.set_margin_bottom(4)
        vbox.pack_start(topbar, False, False, 0)

        self.open_btn = Gtk.Button(label="📂 فتح ملف")
        self.open_btn.connect("clicked", self.on_open)
        topbar.pack_start(self.open_btn, False, False, 0)

        self.file_label = Gtk.Label(label="لم يُفتح ملف")
        self.file_label.set_halign(Gtk.Align.START)
        topbar.pack_start(self.file_label, True, True, 0)

        self.speed_lbl = Gtk.Label(label="السرعة: 1.00×")
        topbar.pack_start(self.speed_lbl, False, False, 0)

        # منطقة الفيديو
        self.video_area = Gtk.Box()
        vbox.pack_start(self.video_area, True, True, 0)

        # شريط التحكم
        controls = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        controls.set_margin_top(6); controls.set_margin_bottom(8)
        vbox.pack_start(controls, False, False, 0)

        self.play_btn = Gtk.Button(label="▶ تشغيل")
        self.play_btn.set_size_request(120, -1)
        self.play_btn.connect("clicked", self.on_play)
        controls.pack_start(self.play_btn, False, False, 0)

        self.progress = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
        self.progress.connect("change-value", self.on_seek)
        controls.pack_start(self.progress, True, True, 0)

        # لوحة السرعة
        speed_panel = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        speed_panel.set_margin_bottom(8)
        vbox.pack_start(speed_panel, False, False, 0)

        self.speed_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 25, 200, 1)
        self.speed_scale.set_value(100)
        self.speed_scale.connect("value-changed", self.on_speed_scale)
        speed_panel.pack_start(self.speed_scale, True, True, 0)

        self.slow_btn = Gtk.Button(label="🐢 إبطاء")
        self.slow_btn.connect("clicked", self.on_slow)
        speed_panel.pack_start(self.slow_btn, False, False, 0)

        self._playing = False
        self._loaded = False
        self.speed = 1.0

        # ===== الفيديو =====
        Gst.init(None)
        self.playbin = Gst.ElementFactory.make("playbin", "playbin")

        # ===== Video (Gtk.Bin + glimagesink) =====
        vsink = Gst.ElementFactory.make("glsink", "glsink")
        if not vsink:
            vsink = Gst.ElementFactory.make("gvideosink", "gvideosink")
        if vsink:
            self.playbin.set_property("video-sink", vsink)
        self.videowidget = Gtk.Box()
        self.video_area.pack_start(self.videowidget, True, True, 0)

        GLib.timeout_add(250, self.update_progress)

    def on_open(self, btn):
        dlg = Gtk.FileChooserDialog(title="اختر ملف وسائط",
            action=Gtk.FileChooserAction.OPEN, transient_for=self)
        dlg.add_buttons("إلغاء", Gtk.ResponseType.CANCEL,
                        "فتح", Gtk.ResponseType.OK)
        if dlg.run() == Gtk.ResponseType.OK:
            self._load(dlg.get_filename())
        dlg.destroy()

    def _load(self, path):
        self.file_label.set_text(os.path.basename(path))
        self.playbin.set_property("uri", "file://" + path)
        self._loaded = True
        self._apply_rate()
        if not self._playing:
            self.playbin.set_state(Gst.State.PLAYING)
            self._playing = True
            self.play_btn.set_label("⏸ إيقاف")

    def on_play(self, btn):
        if not self._loaded:
            return
        if self._playing:
            self.playbin.set_state(Gst.State.PAUSED)
            self._playing = False
            btn.set_label("▶ تشغيل")
        else:
            self.playbin.set_state(Gst.State.PLAYING)
            self._playing = True
            btn.set_label("⏸ إيقاف")

    def on_seek(self, scale, scroll, step):
        dur = self.playbin.get_property("duration")
        if dur:
            self.playbin.seek_position(int(scroll * dur),
                Gst.SeekFlags.FLUSH | Gst.SeekType.SET)

    def on_speed_scale(self, scale):
        self.speed = scale.get_value() / 100.0
        self.speed_lbl.set_text("السرعة: %.2f×" % self.speed)
        self._apply_rate()

    def on_slow(self, btn):
        self.speed = 0.5
        self.speed_scale.set_value(50)
        self.speed_lbl.set_text("السرعة: %.2f×" % self.speed)
        self._apply_rate()

    def _apply_rate(self):
        if self.playbin:
            self.playbin.set_property("rate", int(self.speed * 1000))

    def update_progress(self):
        if self._loaded and self.playbin:
            dur = self.playbin.get_property("duration")
            if dur and dur > 0:
                pos = self.playbin.get_property("position")
                self.progress.set_value(int(pos / dur * 100))
        return True

def main():
    w = MiniVLC()
    w.show_all()
    Gtk.main()

if __name__ == "__main__":
    main()
