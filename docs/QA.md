# Desktop audit and release checks

The original program used different waiting and celebration windows, kept every animation callback ID, and allowed skipped countdown jobs to advance the next stage. Photos were loaded from the process working directory. The old spec bundled three of the six photos. Installing the Python VLC binding without the native library could prevent startup.

The current window shares one stage controller. A named timer replaces its previous job. A single worker prepares photos and Tk creates the displayed images on its own thread. The spec reads the same settings as the application. The optional playlist helper has window-local shortcuts.

## Before distribution

1. Run the model and Tk tests with the supplied files before substituting custom media. Exercise the optional VLC test on a machine with VLC.
2. Build on the target OS and run the executable with `--smoke-test` from a different, writable directory. Check the exit code and log.
3. Launch normally. Check minimum window size, fullscreen, Tab navigation, reduced motion, stats, and the date at local midnight.
4. Start a preview. Pause a photo for longer than its configured duration. Navigate in both directions, resume, and skip during a transition.
5. Confirm audible music, verify it stops for the film, change the volume, and test pause, natural completion, replay, and exit during playback.
6. If distributing a bundle with VLC, test on a clean Windows computer without a system VLC installation. Confirm the video displays and sound reaches the intended output.

Automated decoding with a silent output cannot establish speaker quality. The Windows workflow checks the default executable. The optional bundled VLC configuration and macOS presentation need separate device checks.
