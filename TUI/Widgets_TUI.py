"""Widget visual reusable untuk layar TUI Smart Home.

Widget di sini hanya menangani tampilan dan event UI; tidak mengakses backend.
"""

from __future__ import annotations

import random

from rich.text import Text
from textual import events
from textual.message import Message
from textual.screen import ModalScreen
from textual.widgets import Static

from TUI.Components_TUI import (
    WARNA_BORDER,
    WARNA_DIM,
    WARNA_ERROR,
    WARNA_OFF,
    WARNA_ON,
    WARNA_STATIC,
    WARNA_STATIC_TERANG,
    WARNA_TEKS,
)


class MenuButton(Static):
    """Item menu teks yang menampilkan prefiks ``>>`` saat fokus atau hover."""

    can_focus = True
    FOCUS_ON_CLICK = True

    class Pressed(Message):
        """Dikirim saat item menu diklik atau ditekan Enter/Spasi."""

        def __init__(self, button: "MenuButton") -> None:
            self.button = button
            super().__init__()

        @property
        def control(self) -> "MenuButton":
            return self.button

    def __init__(
        self,
        label: str,
        *,
        hint: str = "",
        id: str | None = None,
    ) -> None:
        super().__init__(id=id)
        self._label = label
        self._hint = hint

    def set_hint(self, hint: str) -> None:
        self._hint = hint
        self.refresh()

    def watch_mouse_hover(self, hover: bool) -> None:
        self.refresh()

    def on_focus(self) -> None:
        self.refresh()

    def on_blur(self) -> None:
        self.refresh()

    def on_click(self) -> None:
        self.focus()
        self.post_message(self.Pressed(self))

    def on_key(self, event: events.Key) -> None:
        if self.disabled:
            return
        if event.key in ("enter", "space"):
            event.stop()
            self.post_message(self.Pressed(self))

    def render(self) -> Text:
        aktif = self.has_focus or self.mouse_hover
        teks = Text(no_wrap=True, overflow="ellipsis")
        teks.append(">> " if aktif else "   ", style=f"bold {WARNA_ON}" if aktif else WARNA_BORDER)
        teks.append(self._label, style=f"bold {WARNA_TEKS}" if aktif else "#C8C8C8")
        if self._hint:
            teks.append("\n   ")
            teks.append(self._hint, style=WARNA_DIM)
        return teks


class ActionButton(Static):
    """Tombol aksi satu baris untuk grid kontrol (tanpa ``line-pad`` Button)."""

    can_focus = True
    FOCUS_ON_CLICK = True

    class Pressed(Message):
        """Dikirim saat tombol aksi diklik atau ditekan Enter/Spasi."""

        def __init__(self, button: "ActionButton") -> None:
            self.button = button
            super().__init__()

        @property
        def control(self) -> "ActionButton":
            return self.button

    def __init__(
        self,
        label: str,
        *,
        id: str | None = None,
        disabled: bool = False,
    ) -> None:
        super().__init__(Text(label), id=id, disabled=disabled)
        self._label = label

    def set_label(self, label: str) -> None:
        self._label = label
        self.update(Text(label))

    def watch_mouse_hover(self, hover: bool) -> None:
        self.refresh()

    def on_focus(self) -> None:
        self.refresh()

    def on_blur(self) -> None:
        self.refresh()

    def on_click(self) -> None:
        if self.disabled:
            return
        self.focus()
        self.post_message(self.Pressed(self))

    def on_key(self, event: events.Key) -> None:
        if self.disabled:
            return
        if event.key in ("enter", "space"):
            event.stop()
            self.post_message(self.Pressed(self))


class CCTVMonitorPanel(Static):
    """Bingkai feed CCTV bergaya gelap (CAM label, REC berkedip, timer)."""

    TICK = 0.7
    LEBAR_DALAM = 36

    def __init__(self, id: str | None = None) -> None:
        super().__init__(id=id)
        self._room_name = ""
        self._cam_label = "CAM 01"
        self._device_name = ""
        self._aktif = False
        self._merekam = False
        self._timer = "--:--"
        self._blink = True
        self._noise = self._buat_noise()

    def on_mount(self) -> None:
        self.set_interval(self.TICK, self._tick)

    def _tick(self) -> None:
        if not self.is_mounted:
            return
        if isinstance(self.app.screen, ModalScreen):
            return
        self._blink = not self._blink
        self._noise = self._buat_noise()
        self.refresh()

    def _buat_noise(self) -> str:
        karakter = " ░▒▓█"
        return "".join(random.choice(karakter) for _ in range(self.LEBAR_DALAM - 2))

    def update_state(
        self,
        *,
        room_name: str,
        cam_label: str,
        device_name: str,
        aktif: bool,
        merekam: bool,
        timer: str,
    ) -> None:
        self._room_name = room_name
        self._cam_label = cam_label
        self._device_name = device_name
        self._aktif = aktif
        self._merekam = merekam
        self._timer = timer
        self.refresh()

    def _tepi(self, isi: str = "", gaya: str = WARNA_DIM) -> Text:
        teks = Text()
        teks.append("│ ", style=WARNA_BORDER)
        teks.append(isi.ljust(self.LEBAR_DALAM - 2)[: self.LEBAR_DALAM - 2], style=gaya)
        teks.append(" │\n", style=WARNA_BORDER)
        return teks

    def render(self) -> Text:
        lebar = self.LEBAR_DALAM
        judul = f"{self._cam_label} - {self._room_name}".upper()
        teks = Text(no_wrap=True)
        teks.append("┌" + "─" * lebar + "┐\n", style=WARNA_BORDER)
        teks.append_text(self._tepi(judul, f"bold {WARNA_TEKS}"))
        teks.append_text(self._tepi(self._device_name, WARNA_DIM))
        teks.append("├" + "─" * lebar + "┤\n", style=WARNA_BORDER)

        if not self._aktif:
            status = Text("STANDBY", style=WARNA_OFF)
            indikator = "  [OFF]"
        elif self._merekam:
            status = Text("● REC", style=f"bold {WARNA_ERROR}") if self._blink else Text("     ")
            indikator = f"  TIMER {self._timer}"
        else:
            status = Text("STANDBY", style=WARNA_DIM)
            indikator = f"  TIMER {self._timer}"

        baris_status = Text()
        baris_status.append_text(status)
        baris_status.append(indikator, style=WARNA_DIM)

        # Baris status disusun manual agar warna tetap terjaga.
        teks.append("│ ", style=WARNA_BORDER)
        isi_status = baris_status
        lebar_status = self.LEBAR_DALAM - 2
        padding = max(0, lebar_status - len(isi_status.plain))
        teks.append_text(isi_status)
        teks.append(" " * padding)
        teks.append(" │\n", style=WARNA_BORDER)

        teks.append_text(self._tepi(self._buat_noise(), WARNA_STATIC))
        teks.append_text(self._tepi(self._noise, WARNA_STATIC_TERANG))
        teks.append("└" + "─" * lebar + "┘\n", style=WARNA_BORDER)
        return teks
