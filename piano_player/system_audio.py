"""Read the live macOS output route, independently of PortAudio's device cache."""
import ctypes
from functools import lru_cache


class PropertyAddress(ctypes.Structure):
    _fields_ = [('selector', ctypes.c_uint32), ('scope', ctypes.c_uint32),
                ('element', ctypes.c_uint32)]


@lru_cache(maxsize=1)
def _core_audio():
    library = ctypes.CDLL('/System/Library/Frameworks/CoreAudio.framework/CoreAudio')
    library.AudioObjectGetPropertyData.argtypes = [
        ctypes.c_uint32, ctypes.POINTER(PropertyAddress), ctypes.c_uint32,
        ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32), ctypes.c_void_p]
    library.AudioObjectGetPropertyData.restype = ctypes.c_int32
    return library


def default_output_id():
    # AudioHardware.h: system object 1, default output 'dOut', global 'glob'.
    address = PropertyAddress(int.from_bytes(b'dOut', 'big'),
                              int.from_bytes(b'glob', 'big'), 0)
    device = ctypes.c_uint32()
    size = ctypes.c_uint32(ctypes.sizeof(device))
    status = _core_audio().AudioObjectGetPropertyData(
        1, ctypes.byref(address), 0, None, ctypes.byref(size), ctypes.byref(device))
    if status or not device.value:
        raise RuntimeError(f'Cannot read macOS system audio output (status {status})')
    return device.value


def output_transport(device):
    """Core Audio transport FourCC; missing route metadata is non-fatal."""
    if not isinstance(device, int):
        return ''
    address = PropertyAddress(int.from_bytes(b'tran', 'big'),
                              int.from_bytes(b'glob', 'big'), 0)
    value = ctypes.c_uint32()
    size = ctypes.c_uint32(ctypes.sizeof(value))
    try:
        status = _core_audio().AudioObjectGetPropertyData(
            device, ctypes.byref(address), 0, None, ctypes.byref(size), ctypes.byref(value))
        return value.value.to_bytes(4, 'big').decode('ascii') if not status else ''
    except (OSError, TypeError, UnicodeError):
        return ''


def visual_output_delay(reported_latency, transport='', name=''):
    """Use driver latency without double-counting wireless fallback estimates."""
    import math
    latency = float(reported_latency or 0)
    if not math.isfinite(latency) or latency < 0:
        latency = 0
    name = name.lower()
    if transport == 'airp' or 'airplay' in name:
        floor = 2.0
    elif transport in ('blue', 'blea') or 'airpods' in name or 'bluetooth' in name:
        floor = .2
    else:
        floor = 0
    return min(10.0, max(latency, floor))
