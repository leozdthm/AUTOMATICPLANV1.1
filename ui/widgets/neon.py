"""ui/widgets/neon.py — utilities to run subtle neon pulsing animations on widgets.

Only manipulates visual properties (`text_color`, padding) using `after` loops
so it is safe to add at runtime and removed when widgets are destroyed.
"""
import math


def _hex_to_rgb(h: str):
    h = h.lstrip('#')
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))


def _rgb_to_hex(rgb):
    return '#{:02X}{:02X}{:02X}'.format(*[max(0, min(255, int(c))) for c in rgb])


class NeonPulse:
    """Animate a widget with a looping neon-like color + subtle movement.

    Parameters:
    - widget: CTk widget supporting `configure(text_color=...)` and pack/grid config
    - color_a/color_b: hex strings, two neon colors to interpolate between
    - period_ms: total period of one loop in milliseconds
    - steps: number of animation steps per half-cycle
    - pad_delta: how many pixels to nudge padding for 3D motion
    """

    def __init__(self, widget, color_a='#7C3AED', color_b='#06B6D4', period_ms=2000, steps=40, pad_delta=6):
        self.widget = widget
        self.a = _hex_to_rgb(color_a)
        self.b = _hex_to_rgb(color_b)
        self.steps = max(4, steps)
        self.delay = max(10, int(period_ms / self.steps))
        self.pad_delta = pad_delta
        self._step = 0
        self._after_id = None
        # record original pad to restore
        try:
            mgr = widget.winfo_manager()
            if mgr == 'pack':
                info = widget.pack_info()
                self._orig_padx = int(info.get('padx', 0) or 0)
                self._orig_pady = int(info.get('pady', 0) or 0)
            elif mgr == 'grid':
                info = widget.grid_info()
                self._orig_padx = int(info.get('padx', 0) or 0)
                self._orig_pady = int(info.get('pady', 0) or 0)
            else:
                self._orig_padx = 0
                self._orig_pady = 0
        except Exception:
            self._orig_padx = 0
            self._orig_pady = 0

        self._running = True
        self._tick()

    def _tick(self):
        if not getattr(self.widget, 'winfo_exists', lambda: True)() or not self._running:
            return

        # smooth oscillation using sine
        t = (math.sin(2 * math.pi * (self._step / self.steps)) + 1) / 2  # 0..1
        rgb = [self.a[i] * (1 - t) + self.b[i] * t for i in range(3)]
        hexc = _rgb_to_hex(rgb)
        try:
            # apply color
            self.widget.configure(text_color=hexc)
        except Exception:
            pass

        # subtle 3D motion via padding offset (vertical) only if pad_delta>0
        if self.pad_delta and self.pad_delta > 0:
            try:
                mgr = self.widget.winfo_manager()
                offset = int(math.sin(2 * math.pi * (self._step / self.steps)) * self.pad_delta)
                if mgr == 'pack':
                    try:
                        self.widget.pack_configure(pady=(self._orig_pady + offset))
                    except Exception:
                        pass
                elif mgr == 'grid':
                    try:
                        self.widget.grid_configure(pady=self._orig_pady + offset)
                    except Exception:
                        pass
            except Exception:
                pass

        self._step = (self._step + 1) % self.steps
        self._after_id = self.widget.after(self.delay, self._tick)

    def stop(self):
        self._running = False
        try:
            if self._after_id:
                self.widget.after_cancel(self._after_id)
        except Exception:
            pass
        # restore original padding/color
        try:
            self.widget.configure(text_color=self.widget._orig_text_color if hasattr(self.widget, '_orig_text_color') else '')
        except Exception:
            pass
        try:
            mgr = self.widget.winfo_manager()
            if mgr == 'pack':
                self.widget.pack_configure(pady=self._orig_pady)
            elif mgr == 'grid':
                self.widget.grid_configure(pady=self._orig_pady)
        except Exception:
            pass
