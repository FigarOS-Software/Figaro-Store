                                               
from __future__ import annotations

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, Gio

from core.i18n import tr

class AboutPage(Gtk.Box):
\
\
\
\
\
       
    __gtype_name__ = "AboutPage"

    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)

        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.set_vexpand(True)
        self.append(scroller)

        clamp = Adw.Clamp()
        clamp.set_maximum_size(560)
        clamp.set_margin_top(8)
        clamp.set_margin_bottom(32)
        clamp.set_margin_start(16)
        clamp.set_margin_end(16)
        scroller.set_child(clamp)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20)
        clamp.set_child(content)

        status = Adw.StatusPage()
        status.set_title(tr("about_title"))
        status.set_description(f"{tr('about_version')} 1.0")

        from backend import store
        pixbuf = store.get_app_pixbuf(size=96)
        if pixbuf is not None:
            from gi.repository import Gdk
            texture = Gdk.Texture.new_for_pixbuf(pixbuf)
            status.set_paintable(texture)
        else:
            status.set_icon_name("system-software-install-symbolic")

        content.append(status)

        desc_group = Adw.PreferencesGroup()
        desc_row = Adw.ActionRow()
        desc_label = Gtk.Label(label=tr("about_description"))
        desc_label.set_wrap(True)
        desc_label.set_xalign(0.5)
        desc_label.set_margin_top(12)
        desc_label.set_margin_bottom(12)
        desc_label.set_margin_start(12)
        desc_label.set_margin_end(12)
        desc_row.set_child(desc_label)
        desc_group.add(desc_row)
        content.append(desc_group)

        info_group = Adw.PreferencesGroup()

        info_group.add(self._info_row(
            "text-plain-symbolic", tr("about_license_label"), tr("about_license_value")
        ))
        info_group.add(self._info_row(
            "emblem-shared-symbolic", tr("about_copyleft_label"), tr("about_copyleft_value")
        ))
        info_group.add(self._info_row(
            "system-users-symbolic", tr("about_authors_label"), tr("about_authors_value")
        ))

        source_row = self._info_row(
            "applications-internet-symbolic", tr("about_source_label"), tr("about_source")
        )
        source_row.set_activatable(True)
        source_row.connect("activated", lambda _r: Gio.AppInfo.launch_default_for_uri(
            "https://figaros.github.io", None
        ))
        info_group.add(source_row)

        info_group.add(self._info_row(
            "emblem-favorite-symbolic", tr("about_credits_label"), tr("about_credits_value")
        ))

        content.append(info_group)

        footer = Gtk.Label(label=tr("about_footer"))
        footer.set_wrap(True)
        footer.set_justify(Gtk.Justification.CENTER)
        footer.add_css_class("caption")
        footer.add_css_class("dim-label")
        content.append(footer)

    def _info_row(self, icon_name: str, title: str, subtitle: str) -> Adw.ActionRow:
        row = Adw.ActionRow(title=title)
        row.set_subtitle(subtitle)
        row.add_prefix(Gtk.Image.new_from_icon_name(icon_name))
        return row
