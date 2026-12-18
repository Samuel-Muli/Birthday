"""Launch Birthday Surprise from source or a windowed PyInstaller bundle."""

import sys


def main():
    try:
        import tkinter as tk
        from tkinter import messagebox
    except ImportError:
        sys.exit("Tkinter is required. Install Python with Tcl/Tk support.")
    try:
        root = tk.Tk()
    except tk.TclError as error:
        sys.exit(f"Cannot open the birthday window. Check your graphical session. {error}")

    try:
        from celebration.app import BirthdayApp
        from celebration.model import load_settings

        app = BirthdayApp(root, load_settings())
    except (ValueError, OSError, ImportError, tk.TclError) as error:
        if "--smoke-test" in sys.argv:
            root.destroy()
            raise
        root.withdraw()
        messagebox.showerror(
            "Birthday Surprise",
            f"Could not start. Check settings.json, assets and Pillow.\n\n{error}",
            parent=root,
        )
        root.destroy()
        return 1

    if "--smoke-test" in sys.argv:
        from celebration.verify import smoke_test

        try:
            smoke_test(app)
        finally:
            app.close()
        return 0

    try:
        root.mainloop()
    except KeyboardInterrupt:
        app.close()
    return 0


if __name__ == "__main__":
    if "--smoke-test" in sys.argv:
        # A windowed PyInstaller failure dialog can otherwise block unattended builds.
        import traceback
        from pathlib import Path

        report = Path("birthday-smoke.log")
        try:
            report.write_text("Starting packaged checks.\n", encoding="utf-8")
            result = main()
        except Exception:  # noqa: BLE001 - report any uncaught startup failure to CI
            report.write_text(traceback.format_exc(), encoding="utf-8")
            sys.exit(1)
        report.write_text("Packaged checks finished.\n", encoding="utf-8")
        sys.exit(result)
    sys.exit(main())
