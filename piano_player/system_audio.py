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
