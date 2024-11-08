from tkinter import *
from cytomat.utils import lazy_load_config_file
from cytomat.scripts.setup_cytomat import get_config_dir
from cytomat_plus.db import DB
from .manage_settings.manager_slots import ManagerSlots
from .manage_settings.manager_config_file import ManagerConfigFile

class ManagerSettings():
    def __init__(self):
        self.__root = Tk()
        self.__root.title('Setting Manager')
        self.__root.geometry('1920x1080')
 
        self.__db = DB()
        
        #from utils file
        self.__config_data_json = lazy_load_config_file()
        
        #from setup_cytomat file
        self.__config_path = get_config_dir()
        
    def get_root(self):
        return self.__root
    
    def setup_frames(self):
        self.__left_frame = Frame(self.__root)
        self.__left_frame.grid(row = 0, column = 0, sticky = 'nsew')
                
        self.__right_frame = Frame(self.__root, bg = 'lightblue')
        self.__right_frame.grid(row = 0, column = 1, sticky = 'nsew')
        
        self.__root.columnconfigure(0, weight=1)
        self.__root.columnconfigure(1, weight = 1)
        self.__root.rowconfigure(0, weight = 1)
   
    def create_frame_objects(self):
        ManagerConfigFile(root = self.__left_frame, data = self.__config_data_json, config_directory_path = self.__config_path, db=self.__db)
        ManagerSlots(root = self.__right_frame, db = self.__db)

    def create_overview(self):
        self.setup_frames()
        self.create_frame_objects()
        

        #Create Rows to Setup Slots
        
    def submit_callback(self):
        pass
    
mg = ManagerSettings()
mg.create_overview()
root = mg.get_root()
root.mainloop()