# WANDR–Unity TCP Bridge

This repository contains the connection scripts for using the [WANDR motion model](https://github.com/markos-diomataris/wandr) with an SMPL-X character in Unity. A mouse click in Unity selects a goal. Unity sends the goal and the character's current pose to a local Python server; WANDR generates a motion sequence and the server streams it back to Unity for playback.

This is an experimental research integration. The complete Unity project, scene, model weights and licensed SMPL-X assets are not part of this public bridge.

## Tested environment

- Ubuntu 22.04.5 LTS, with Unity and the WANDR server running on the same machine.
- [Unity 6000.5.6f1](https://unity.com/releases/editor/whats-new/6000.5.6f1#installers). Some older Unity versions have also worked; newer versions have not been tested.
- [WANDR](https://github.com/markos-diomataris/wandr), installed separately using its upstream instructions.

The Python and package versions used by the bridge are those in the WANDR environment. Other operating systems and remote connections have not been verified for this integration.

## Bridge files

| File | Role |
| --- | --- |
| `TCPserver_trans.py` | Receives Unity requests, converts coordinates, runs WANDR and streams generated frames. |
| `TCPManager.cs` | Opens the TCP connection and queues received frames. |
| `SMPLXController.cs` | Sends the current SMPL-X pose and applies generated frames to the character. |
| `mouseclick.cs` | Detects a click on a collider and sends its world position as a goal. |

WANDR itself and the SMPL-X for Unity package must be obtained separately.

## 1. Install WANDR

Follow the [official WANDR setup guide](https://github.com/markos-diomataris/wandr#readme). Obtain the SMPL-X v1.1 body model through the [official SMPL-X site](https://smpl-x.is.tue.mpg.de/). On Ubuntu, clone WANDR, place the downloaded SMPL-X archive in the checkout as directed by WANDR and run its setup and demo:

```bash
git clone https://github.com/markos-diomataris/wandr.git
cd wandr
# Place the downloaded SMPL-X v1.1 archive here before running setup.
sh scripts/setup.sh
source wandr_env/bin/activate
python demo.py
```

The demo should create `output.mp4`. Use WANDR's guide for the current download and dependency instructions. The SMPL-X download requires accepting its separate license.

Copy `TCPserver_trans.py` from this repository into the **root of the WANDR checkout**, next to `demo.py`. The server imports modules from WANDR's `models/`, `utils/`, `rendering/` and other directories, so the bridge script cannot run from this repository alone.

From the WANDR root, check that the checkpoint expected by this server exists at:

```text
model_weights/wandr.ckpt
```

The WANDR setup also needs its SMPL-X body model under `data/body_models/`. Obtain the checkpoint and body model according to their respective upstream instructions and licenses. The server uses relative paths, so run it **from the WANDR root**. Its current configuration uses CPU inference and the live pose received from Unity.

## 2. Prepare Unity

1. Create or open a Unity project. Install [SMPL-X for Unity](https://gitlab.tuebingen.mpg.de/jtesch/smplx-unity) according to that project's instructions and add one of its SMPL-X prefabs to the scene.
2. Copy `TCPManager.cs`, `SMPLXController.cs` and `mouseclick.cs` into the Unity project's `Assets/` directory. Rename `mouseclick.cs` to `MouseClick.cs` if Unity requires the script filename to match its `MouseClick` class exactly.
3. Attach `SMPLXController` to the **root GameObject of the SMPL-X character**. The component searches this object's children for the expected SMPL-X joint names.
4. Create an empty GameObject (for example, `TCPManager`) and attach the `TCPManager` component to it. Use only one active `TCPManager` in the scene.
5. Attach `MouseClick` to an active GameObject in the scene.
6. Tag the active camera `MainCamera` and add colliders to every surface that should accept goal clicks.

`MouseClick` uses Unity's `Input.GetMouseButtonDown(0)`. If the project uses only the newer Input System, enable the legacy Input Manager as well (for example, set **Active Input Handling** to **Both**) so this script receives mouse clicks.

## 3. Start the connection

Activate the WANDR environment, change to the WANDR root and start the server:

```bash
source wandr_env/bin/activate
python -c "from TCPserver_trans import start_server; start_server()"
```

Wait for `Waiting for Unity on 127.0.0.1:5005...`, then enter Play Mode in Unity. The Unity client connects once during `Start()`, so start Python first. The Python terminal should report a connection. Click a surface with a collider in Unity's Game view.

The expected sequence is:

1. Unity logs the raycast hit and sends the clicked position plus the character's current SMPL-X pose.
2. WANDR generates an eight-second motion sequence (240 frames at 30 FPS).
3. Python streams the generated frames over TCP; `SMPLXController` applies them to the Unity character.
4. Python saves the generated sequence as an `.npz` file under `mouse_click_output/` in the WANDR checkout.

Both processes currently use the loopback address `127.0.0.1` and port `5005`. If you change either, update both `TCPserver_trans.py` and `TCPManager.cs`.

### Repeated clicks and optional video rendering

The server saves an `.npz` motion file for **every** click. Keep the `# Save generated motion for analysis/debugging` block enabled. It is separate from the optional video rendering block headed `# Optional: render motion locally`. The video block, including `HeadlessRenderer()` and `render_motion(...)`, is already commented out in the supplied script.

To make several mouse clicks in one session, leave the **video rendering block commented out**. If you previously enabled video rendering, comment it out again for repeated-click use. Keep `model.rollout(...)`, the `.npz` save block and `send_motion_to_unity(conn, out_model)` enabled. A future `argparse` option could switch video rendering on or off without editing the script; no such option is implemented yet.

## Initial pose source

Unity sends its current root translation, root orientation and 55 local joint rotations with every click. WANDR only uses the root transform and the 21 body-joint rotations. The jaw, eyes, fingers, SMPL-X shape and expression parameters are not part of WANDR's initial state in this bridge.

The current `USE_LIVE_POSE_INITIALIZATION` setting near the top of `TCPserver_trans.py` controls which initial state WANDR uses:

| Setting | Translation | Root orientation | Body pose |
| --- | --- | --- | --- |
| `True` (default) | Current Unity position | Current Unity rotation | Current Unity body-joint rotations |
| `False` | Current Unity position | `deps/init_pose.npz` | `deps/init_pose.npz` |

The `False` mode still uses Unity's current translation. Selecting the source of translation, orientation and pose independently would require a code change; there are no separate command-line options for these fields yet. Combining values from different moments or different initial poses may produce discontinuities or unnatural motion.

## Current behavior and limitations

- The Unity click supplies the horizontal goal position. The server currently replaces the goal height with **1 m in WANDR coordinates**; it does not use the clicked point's full 3D height.
- The server generates 21 body-joint rotations. The returned SMPL-X frame also contains identity rotations for unsupported face and hand joints.
- Motion generation happens before frame streaming. Depending on the machine, there can be a pause between the click and the first animated frame.
- In the live-pose mode, successive goals have been observed to produce distorted motion after several clicks. This has not yet been resolved. Let a sequence finish before clicking again; a click made during the current sequence can carry a pose that is outdated by the time the server processes it.
- The current Unity client does not reconnect automatically. After a connection failure, restart Play Mode after starting the Python server.
- The server handles one Unity connection and uses fixed local paths, a fixed port and an eight-second rollout.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| `Could not find model at ./model_weights/wandr.ckpt` | Start Python from the WANDR root and check the checkpoint path. |
| Python import or SMPL-X model error | Complete and test the official WANDR installation with `python demo.py` first. |
| `TCP Error: Connection refused` in Unity | Start the Python server before entering Play Mode; check port `5005`. |
| Click does nothing | Use the Game view, a `MainCamera`, a clickable collider and compatible Input settings. Check Unity's Console for errors. |
| Motion becomes distorted after several goals | This is a known issue with successive clicks in live-pose mode. Wait for each sequence to finish and restart Play Mode if the character's state becomes unusable. |
| Unity reports a missing script | Check that the copied C# scripts compile; rename `mouseclick.cs` to `MouseClick.cs` if needed. |
| Character joints do not animate | Confirm that `SMPLXController` is on the prefab root and its expected joints exist beneath it. |

## License and citation

## Development note

Parts of the integration code and documentation were developed with AI assistance. The project maintainers are responsible for reviewing the published content.
