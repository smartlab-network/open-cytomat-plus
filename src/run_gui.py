from serial.serialutil import SerialException
from cytomat.scripts import setup_cytomat
from cytomat_plus.scripts import setup_cytomat_plus
from cytomat_plus.cytomat_gui_v2 import GUI
print("startup")

setup_cytomat.post_install()
setup_cytomat_plus.post_install()

try:
    gui = GUI()
except SerialException:
    #TODO window to open update json Values and window to set slots
    print("Enter COMport")

gui.create_overview()
root = gui.get_root()
root.mainloop()

print("running")