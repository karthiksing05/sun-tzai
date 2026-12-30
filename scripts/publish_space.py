"""Upload just the tracked static app from a clean Git checkout."""
from pathlib import Path
import argparse, subprocess
from huggingface_hub import HfApi

root = Path("release/space")
p = argparse.ArgumentParser(description=__doc__)
p.add_argument("repo", help="Existing static Space in your account, e.g. username/sun-tzai")
p.add_argument("--publish", action="store_true", help="Commit the listed files to the Space")
args = p.parse_args()
names = subprocess.check_output(["git", "ls-files", "-z", str(root)]).decode().strip("\0").split("\0")
if not all(Path(n).is_file() and not Path(n).is_symlink() and
           Path(n).suffix in {".md",".html",".json",".mjs",".py",".js",".svg",".sh",".webp",".woff2",".css",".txt"} or
           n == "release/space/server/.vercelignore" and not Path(n).is_symlink() for n in names):
    p.error("Unexpected file type in site. Review the tracked files.")
if subprocess.check_output(["git","status","--porcelain","--",str(root)]):
    p.error("Commit the site changes before deploying.")
paths = [str(Path(n).relative_to(root)) for n in names]
print(args.repo,*paths,sep="\n")
if args.publish:
    api = HfApi()
    if args.repo.split("/")[0] != api.whoami()["name"]:
        p.error("Space must belong to the signed-in user.")
    current = api.space_info(args.repo)
    if current.id != args.repo or current.sdk != "static":
        p.error("Expected a static Space at the given repository ID.")
    print(api.upload_folder(repo_id=args.repo,repo_type="space",folder_path=root,allow_patterns=paths,
          parent_commit=current.sha,commit_message="Publish Sun TzAI from GitHub source"))
