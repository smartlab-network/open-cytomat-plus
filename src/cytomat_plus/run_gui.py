from cytomat.scripts import setup_cytomat
from cytomat_plus.scripts.setup_cytomat_plus import post_install
from cytomat_plus.cytomat_gui_v2 import GUI
import time

print(post_install)
time.sleep(5)

setup_cytomat.post_install()
post_install()

gui = GUI()
"""
gui.create_overview()
root = gui.get_root()
root.mainloop()"""

print("running")
