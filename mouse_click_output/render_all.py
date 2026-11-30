import os
import sys
import subprocess

path = os.path.dirname(os.path.abspath(__file__))

render_script = os.path.join(path, "render_single_motion.py")
output_dir = os.path.join(path, "rendered")

os.makedirs(output_dir, exist_ok=True)

npz_files = sorted([
    file
    for file in os.listdir(path)
    if file.endswith(".npz")
])

print(f"Found {len(npz_files)} npz files.")

for i, out_model in enumerate(npz_files):

    input_file = os.path.join(path, out_model)

    output_name = os.path.splitext(out_model)[0] + ".mp4"
    output_file = os.path.join(output_dir, output_name)

    print()
    print("========================================")
    print(f"Rendering {i + 1}/{len(npz_files)}")
    print(f"Input:  {out_model}")
    print(f"Output: {output_name}")
    print("========================================")

    env = os.environ.copy()
    env["PATH"] = "/usr/bin:" + env["PATH"]
    
    result = subprocess.run([
        sys.executable,
        render_script,
        input_file,
        output_file
    ], env=env)

    if result.returncode != 0:
        print(f"ERROR while rendering {out_model}")
    else:
        print(f"Finished rendering {out_model}")

print()
print("All motions processed.")