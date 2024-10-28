import sys
#sys.path.insert(1,'C:/labhub/Repos/smartlab-network/open-cytomat/src/cytomat')


from cytomat.scripts import setup_cytomat
from cytomat_plus.scripts import setup_cytomat_plus
from cytomat_plus.cytomat_gui_v2 import GUI
import time

print(3)
time.sleep(2)

setup_cytomat.post_install()
setup_cytomat_plus.post_install()

#gui = GUI()
"""
gui.create_overview()
root = gui.get_root()
root.mainloop()"""

print("running")