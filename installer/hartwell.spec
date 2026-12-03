# PyInstaller recipe for the player build (run from the project root):
#   python -m PyInstaller --noconfirm --clean --distpath build/pyinstaller/dist \
#       --workpath build/pyinstaller/work installer/hartwell.spec
# Bundles: the Python runtime, every library, the twenty/ backend, the SQL
# migrations and the static page from `nuxt generate`.
# NOT bundled: .env, settings.json, any key, tests/, reports/, databases.
import os

from PyInstaller.utils.hooks import collect_data_files, collect_submodules, copy_metadata

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))
PAGE = os.path.join(ROOT, "frontend", ".output", "public")
if not os.path.isfile(os.path.join(PAGE, "index.html")):
    raise SystemExit("Build the page first:  cd frontend && npm install && npm run generate")

hiddenimports = (
    ["twenty.api", "twenty.launcher", "langchain_openai", "tkinter"]
    + collect_submodules("uvicorn")
    + collect_submodules("tiktoken_ext")
)

datas = [
    (os.path.join(ROOT, "twenty", "migrations"), os.path.join("twenty", "migrations")),
    (PAGE, "frontend"),
]
datas += collect_data_files("certifi")
for package in ("langchain-core", "langchain-openai", "openai", "fastapi", "pydantic", "uvicorn", "tiktoken"):
    try:
        datas += copy_metadata(package)
    except Exception:
        pass

a = Analysis(
    [os.path.join(SPECPATH, "launch.py")],
    pathex=[ROOT],
    hiddenimports=hiddenimports,
    datas=datas,
    excludes=["pytest", "tests", "twenty.report", "IPython", "matplotlib"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="HartwellHouse",
    console=False,                      # the launcher shows its own small window
    icon=os.path.join(SPECPATH, "assets", "icon.ico"),
)
coll = COLLECT(exe, a.binaries, a.datas, name="HartwellHouse")
