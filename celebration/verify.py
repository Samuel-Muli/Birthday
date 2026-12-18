"""Short, non-interactive packaged startup check for local builds and CI."""

from .media import prepare_photo


def smoke_test(app):
    cfg = app.config
    app.root.update_idletasks()
    app.view.draw()
    if "start" not in app.canvas.buttons:
        raise RuntimeError("The welcome screen did not render")
    for image in cfg.photos:
        prepare_photo(image, (256, 256))
    for path in (cfg.music, cfg.video):
        if path and (not path.is_file() or path.stat().st_size == 0):
            raise FileNotFoundError(path)
    app.show("count")
    app.advance()
    app.show("finale")
    app.root.update_idletasks()
    if "replay" not in app.canvas.buttons:
        raise RuntimeError("The finale did not render")
