# -*- mode: python ; coding: utf-8 -*-
import sys
import subprocess
import importlib.util
import os


#The .exe need the sample_config.json from cytomat package to run post_instal´l. The following code makes sure that the cytomat package is installed so that the sample_config.json can be included

def check_and_install_package(package_name, instalation_name):
    if importlib.util.find_spec(package_name) is None:
        print(f"installing: {package_name}")
    else:
        print(f"upgrade {package_name}")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "--upgrade", instalation_name])

check_and_install_package("cytomat", "cytomat-tests")


def get_data_file_path(package_name, sub_folder, filename):
    spec = importlib.util.find_spec(package_name)
    if spec is None or spec.origin is None:
        raise ImportError(f"Das Paket '{package_name}' konnte nicht gefunden werden.")
    
    package_dir = os.path.dirname(spec.origin)
    data_file_path = os.path.join(package_dir, sub_folder, filename)
    
    if not os.path.exists(data_file_path):
        raise FileNotFoundError(f"The '{filename}' was not found in: '{package_name}'.")
    
    return data_file_path

config_json_path = get_data_file_path("cytomat", "data", "sample_config.json")

block_cipher = None

a = Analysis(
    ['run_gui.py'],
    pathex=[],
    binaries=[],
    datas=[(config_json_path, '.')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='run_gui',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon = "C:/Users/Labhub/Downloads/IMG_9441.ico",
)
