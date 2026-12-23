"""Utilidades de entorno para el render de pósters: navegador y ffmpeg.

Playwright intenta primero su Chromium propio; si no está instalado (en
Windows la descarga puede fallar) cae a un navegador del sistema (Edge/Chrome).
ffmpeg se busca en el PATH y, si no está, en el paquete `imageio_ffmpeg`.
"""
import shutil

FALLBACK_CHANNELS = ("msedge", "chrome")


def launch_browser(playwright):
    """Abre un navegador headless; lanza RuntimeError con el motivo si ninguno sirve."""
    errors = []
    for channel in (None, *FALLBACK_CHANNELS):
        try:
            if channel is None:
                return playwright.chromium.launch()
            return playwright.chromium.launch(channel=channel)
        except Exception as exc:  # playwright no expone una excepción más específica
            errors.append(f"{channel or 'chromium'}: {str(exc).splitlines()[0][:90]}")
    raise RuntimeError("No hay navegador utilizable para renderizar -> " + " | ".join(errors))


def ffmpeg_exe():
    """Ruta del ejecutable ffmpeg, o RuntimeError si no hay ninguno."""
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError as exc:
        raise RuntimeError("ffmpeg no está en el PATH y falta imageio_ffmpeg "
                           "(pip install imageio-ffmpeg)") from exc
