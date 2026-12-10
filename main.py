"""Entry program for the Astral Age Sprint bounty.

Copies the pre-made still sheet (keyframes.jpg) to /output/entry.png
and prints its path. Standard library only.

The sheet is 1004x886 JPEG, 327,395 bytes -- inside the gate caps
(1024x1024 px, 1 MiB). The video it comes from is 1080x1920, 60 s,
H.264 + AAC, 35,488,852 bytes -- inside the 100 MiB repo cap.
"""
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    out = os.path.join(out_dir, "entry.png")
    os.makedirs(out_dir, exist_ok=True)
    shutil.copyfile(os.path.join(HERE, "keyframes.jpg"), out)
    print(out)


if __name__ == "__main__":
    main()
