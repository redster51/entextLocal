"""Text-to-speech pronunciation backed by pyttsx3."""
import threading

try:
    import pyttsx3
except ImportError:
    pyttsx3 = None

_engine_lock = threading.Lock()


def speak(text):
    """Pronounce text off the UI thread; silently no-op when unavailable."""
    if not pyttsx3 or not text:
        return
    text = text.replace("\r\n", " ").replace("\n", " ").replace("\r", " ").strip()
    if not text:
        return
    threading.Thread(target=_speak, args=(text,), daemon=True).start()


def _speak(text):
    with _engine_lock:
        pythoncom = None
        try:
            import pythoncom
            pythoncom.CoInitialize()
            engine = pyttsx3.init()
            engine.say(text)
            engine.runAndWait()
        except Exception:
            pass
        finally:
            if pythoncom is not None:
                try:
                    pythoncom.CoUninitialize()
                except Exception:
                    pass