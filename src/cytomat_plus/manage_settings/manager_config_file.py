from tkinter import *
import json
from re import match
from cytomat_plus.db import DB
#from cytomat_plus.scripts.setup_cytomat_plus import get_config_dir

class ManagerConfigFile():
    __root: Frame
    __db: DB
    def __init__(self, root, config_directory_path, data, db: DB) -> None:
        self.__root = root
        self.__data = data
        self.__db = db
        print(data)
        self.__config_directory_path = config_directory_path
        self.create_overview()
        
    def create_header_config(self):
        self.__header_config = Label(self.__root, text = "Set specific parameters for the Cytomat", font=('Helvetica', 20), pady = 1, padx = 1)
        self.__header_config.grid(row = 0, column = 0, sticky = 'ns', columnspan = 3)
    
    def create_overview(self):
        self.create_header_config()
        self.create_row_obejcts()
    
    def create_warning_message(self):
        pass
    
    def determine_use_case(self, key):
        if 'slot' in key:
            return 'slot'
        
        if key == 'COM_port':
            return 'COM_port'
        
        return 'parameter'
    
    def create_row_obejcts(self):
        self.__root.grid_columnconfigure(0, weight=2)
        self.__root.grid_columnconfigure(1, weight=2)
        self.__root.grid_columnconfigure(2, weight=1)
        for index, (key, value) in enumerate(self.__data.items()):
            use_case = self.determine_use_case(key)
            ConfigFileRow(root = self.__root, key = key, value = value,
                          type = type(value), row_idx = index + 1, data = self.__data, 
                          file_path = self.__config_directory_path, use_case= use_case, db = self.__db)
        
class ConfigFileRow():
    __root: Frame
    __db: DB
    def __init__(self, root: Frame, file_path, key, value, type, row_idx, data, db, use_case):
        self.__key = key
        self.__value = value
        self.__type = type
        self.__root = root
        self.__row_idx = row_idx
        self.__data = data
        self.__use_case = use_case
        self.__file_path = file_path
        self.__db = db
        self.__used_slots = self.__db.get_slots()
        self.create_row()

    def create_row(self):
        if self.__use_case == 'slot':
            self.update_db(new_slot = self.__value, old_slot=self.__value)
        
        self.__root.rowconfigure(self.__row_idx, weight =1)
        self.create_label()
        self.create_entry()
        self.create_enter_button()

    def create_label(self):
        self.__row_label = Label(self.__root, text = str(self.__key), font=('Helvetica', 14), relief='solid',  pady = 5, padx = 1)
        self.__row_label.grid(row=self.__row_idx, column = 0, sticky='nsew', ipadx = len(str(self.__value)))

    def create_entry(self):
        entry_text = StringVar(value = self.__value)
        self.__row_entry = Entry(self.__root, textvariable = entry_text)
        self.__row_entry.grid(row = self.__row_idx, column = 1, sticky='nsew', ipadx = len(str(self.__value)))

    def create_enter_button(self):
        self.enter_button = Button(self.__root, text = "Enter", command = self.enter_button_callback)
        self.enter_button.grid(row = self.__row_idx, column = 2, sticky='nsew', ipadx = len('entry'))
        
    def enter_button_callback(self):
        self.entry = self.__row_entry.get()
        if not self.is_entry_vaild(entry = self.entry):
            self.__row_entry.delete(0, END)
            self.__row_entry.insert(0, self.__value)
            return
        
        if self.__use_case == 'slot':
            self.update_db(new_slot = self.entry, old_slot= self.__value)
            
        self.__value = self.entry
        self.__data[self.__key] = self.__value
        self.write_into_json_file(self.__data)
        
        print(f"""  entry: {self.entry}
                    entry is digit: {self.entry.isdigit()}
                    row type: {self.__type}""")
   
    """
    """
    def is_entry_vaild(self, entry: str):
        if self.__use_case == 'parameter':
            return self.is_entry_valid_parameter(entry)
            
        if self.__use_case == 'slot':
            return self.is_entry_valid_slot(entry)
        
        if self.__use_case == 'COM_port':
            return self.is_entry_valid_comport(entry)
        
    def is_entry_valid_parameter(self, entry: str):
        if entry.isdigit() and not self.__type is int:
            print("g")
            return
        
        if not entry.isdigit() and self.__type is int:
            print("f")
            return
        
        if entry.isdigit() and self.__type is int:
            entry = int(entry)
            
        return True
    
    def is_entry_valid_slot(self, entry):
        if entry == 'None' or entry == 'none':
            self.entry = None
            return True
            
        if not entry.isdigit() and entry != None:
            return
            
        entry = int(entry)
        if entry in self.__used_slots:
            return

        return True
        
    def is_entry_valid_comport(self, entry):
        #regular expression if the entry is for the COMPort: COM'int'
        comp = r"^COM\d+$" 
            
        if not bool(match(comp, entry)):
            print("invalid COMport")
            return
        
        return True
            
    """
    """
    def write_into_json_file(self, data):
        with open(self.__file_path / 'config.json', 'w') as file:
            json.dump(data, file, indent=4)

    def update_db(self, new_slot, old_slot):
        if old_slot == 0 or old_slot == None:
            
            self.__db.insert_new_row(slot = new_slot, role = 1)
        else:
            self.__db.update_slot(new_slot = new_slot, old_slot=old_slot)
        
        self.__used_slots = self.__db.get_slots()