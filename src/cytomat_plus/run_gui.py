import subprocess
import sys
sys.path.insert(0,"C:\\labhub\\Repos\\smartlab-network\\open-cytomat-plus\\src")
sys.path.insert(1,"C:\\labhub\\Repos\\smartlab-network\\open-cytomat\\src")
import time



print("running")

#time.sleep(2)

from cytomat_plus.cytomat_gui_v2 import GUI

gui = GUI()
gui.create_overview()
root = gui.get_root()
root.mainloop()