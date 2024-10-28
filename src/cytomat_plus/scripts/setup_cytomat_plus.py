import shutil
import os
import sys
from pathlib import Path

def get_config_dir():
    return Path.home() / 'AppData' / 'Local' / 'Cytomat'

def get_sample_path():
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        print("check")
        base_path = Path(sys._MEIPASS)
        temp_dir = Path(sys._MEIPASS)
        print(f"Inhalt des temporären Verzeichnisses: {temp_dir}")
        for item in temp_dir.iterdir():
            print(item)

    else:
        base_path = Path(__file__).parent.parent.parent

    sample_config_file = base_path / "sample_slots.db"
    return sample_config_file

def setupt_config_dir():
    config_dir = get_config_dir()
    db_file = config_dir / 'slots.db'
    sample_db_file = get_sample_path()

    print(f'sample file dir: {sample_db_file}')

    try: 
        if not config_dir.exists():
            os.mkdir(config_dir)
            print(f"Created: {config_dir}")
        else:
            print(f" allready exits: {config_dir}")

    except Exception as e:
        print(f"""  Path directory could not be created: {e}
                    -
                    Please Create manualy: {config_dir}""")
        
    try:
        if not db_file.exists():
            shutil.copy2(sample_db_file, db_file)
            print(f"copied sample DataBase to: {db_file}")
        else:
            print(f"DataBase file allready exits: {db_file}")

    except Exception as e:
        print(f"""  Error: {e}
                    -
                    please copy manualy the file: {sample_db_file}
                    to: {config_dir} and rename to : slots.db""")
        
def post_install():
    setupt_config_dir()

if __name__ == '__main__':
    post_install()