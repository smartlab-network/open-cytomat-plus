def run_gui():
    from cytomat_plus.scripts import setup_cytomat_plus
    from cytomat_plus.cytomat_gui_v2 import GUI
    print("startup")

    setup_cytomat_plus.post_install()

    gui = GUI()
    root = gui.get_root()
    gui.create_overview()
    root.mainloop()

    print("running")

def main():
    print("gui started")
    run_gui()