"""Entry point of the installed game (the Start-menu / desktop shortcut).

1. Picks a port on 127.0.0.1 (8401, or a free one if it is busy).
2. Starts the game server in the background. It serves the built page and /api.
3. Opens the player's browser at it.
4. Shows a small window. Closing the window stops the game.

Nothing is printed or logged that could contain the API key.
"""
import os
import socket
import sys
import threading
import time
import webbrowser


def _free_port(preferred: int) -> int:
    for port in (preferred, 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind(("127.0.0.1", port))
                return sock.getsockname()[1]
            except OSError:
                continue
    raise RuntimeError("No free port on this computer.")


def _redirect_output() -> None:
    """A windowed build has no console: send stray output to a log file in the data folder."""
    if sys.stdout is not None and sys.stderr is not None:
        return
    from twenty import settings

    log = open(settings.data_dir() / "launcher.log", "a", encoding="utf-8", buffering=1)
    sys.stdout = sys.stdout or log
    sys.stderr = sys.stderr or log


def main() -> None:
    _redirect_output()
    port = _free_port(8401)
    url = f"http://127.0.0.1:{port}"
    os.environ["APP_URL"] = url          # used in password-reset links

    import uvicorn

    from twenty.api import app

    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning",
                                           access_log=False, log_config=None))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(100):                 # wait up to 10 s for the server to come up
        if server.started:
            break
        time.sleep(0.1)
    webbrowser.open(url)

    try:
        import tkinter as tk
    except Exception:                    # no Tk available: keep running until the process is stopped
        print(f"Hartwell House is running at {url}. Press Ctrl+C to stop.")
        try:
            thread.join()
        except KeyboardInterrupt:
            server.should_exit = True
        return

    root = tk.Tk()
    root.title("Hartwell House")
    root.configure(bg="#120e0b")
    root.resizable(False, False)
    tk.Label(root, text="HARTWELL HOUSE", fg="#e8dcc4", bg="#120e0b", font=("Courier", 18, "bold")).pack(padx=30, pady=(20, 4))
    tk.Label(root, text=f"The house is open at\n{url}", fg="#c9b99b", bg="#120e0b", font=("Courier", 11)).pack(padx=30)
    tk.Label(root, text="Close this window to stop the game.", fg="#8a7a66", bg="#120e0b",
             font=("Courier", 9)).pack(padx=30, pady=(8, 4))
    buttons = tk.Frame(root, bg="#120e0b")
    buttons.pack(pady=(6, 18))

    def stop() -> None:
        server.should_exit = True
        root.destroy()

    tk.Button(buttons, text="Open the game", command=lambda: webbrowser.open(url), width=16).pack(side="left", padx=6)
    tk.Button(buttons, text="Quit", command=stop, width=10).pack(side="left", padx=6)
    root.protocol("WM_DELETE_WINDOW", stop)
    root.mainloop()
    thread.join(timeout=5)


if __name__ == "__main__":
    main()
