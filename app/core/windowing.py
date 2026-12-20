import sys


def set_titlebar_color(window_handle, hex_color, dark=True):
    """Tint the Windows titlebar using an HWND (Qt winId); no-op elsewhere."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        from ctypes import wintypes

        if not window_handle:
            return False
        color = hex_color.lstrip("#")
        red, green, blue = (int(color[index:index + 2], 16) for index in (0, 2, 4))
        colorref = ctypes.c_int((blue << 16) | (green << 8) | red)
        hwnd = wintypes.HWND(int(window_handle))
        user32 = ctypes.windll.user32
        hwnd = wintypes.HWND(user32.GetAncestor(hwnd, 2))
        if not hwnd:
            return False
        dwm = ctypes.windll.dwmapi
        dark_flag = ctypes.c_int(1 if dark else 0)
        for attribute in (20, 19):
            if dwm.DwmSetWindowAttribute(
                hwnd, attribute, ctypes.byref(dark_flag), ctypes.sizeof(dark_flag)
            ) == 0:
                break
        for attribute in (35, 34):
            dwm.DwmSetWindowAttribute(
                hwnd, attribute, ctypes.byref(colorref), ctypes.sizeof(colorref)
            )
        user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, 0x0027)
        return True
    except (AttributeError, OSError, ValueError):
        return False