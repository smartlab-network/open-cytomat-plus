import sys 
import sqlite3
import time
from inspect import signature
from tkinter import *
from ws_barcode_scanner import BarcodeScanner
#sys.path.insert(1,"C:\\labhub\\Repos\\smartlab-network\\open-cytomat-plus\\src")
sys.path.insert(0,"C:\\labhub\\Repos\\smartlab-network\\open-cytomat\\src")

from .cytomat_plus import CytomatPlus
from cytomat import parameters

class GUI():
    def __init__(self):
        self.root = Tk()
        self.root.title('Cytomat gui')
        self.root.geometry("1920x1080")
        self.conn = sqlite3.connect('C:\Labhub\Repos\smartlab-network\open-cytomat-plus\slots.db')
        self.cursor = self.conn.cursor()
        self.c = CytomatPlus(parameters.COM_port)
        self.executing = False
        self.busy_label = Label(self.root)
        self.scale_factor_x = 10
        #self.cy = Cytomat(parameters.COM_port)
        #self.status = self.c.overview_status()
        #self.scanner = BarcodeScanner("COM3")
        
    # Basic needs
    def commit_db(self):
        self.conn.commit()

    def close_db(self):
        self.conn.close()

    def loop_gui(self):
        self.root.mainloop()

    def fetch(self):
        pass





    # list translator stuff
    def list_of_columns_in_table(self, table_name: str = "slots")-> list[str]:
        self.conn = sqlite3.connect('C:\Labhub\Repos\smartlab-network\open-cytomat-plus\slots.db')
        self.cursor = self.conn.cursor()
        
        self.cursor.execute(f"PRAGMA table_info({table_name})")
        columns = self.cursor.fetchall()
        column_names = [column[1] for column in columns]

        return column_names
    
    def list_overview_coulmns(self):
        
        return self.list_of_columns_in_table + self.list_of_commands_key()

    
    def list_of_commands_key(self):
        dict_of_commands = self.dict_of_commands_in_overview()
        key_list = list(dict_of_commands.keys())
        
        return key_list
        
    def dict_of_commands_in_overview(self):
        dict_of_commands = {
            "Get Plate out": {"command": self.c.plate_handler.test2, "index": 0},  #self.c.plate_handler.move_plate_from_slot_to_transfer_station
            "Mediachange": {"command": self.c.plate_handler.test, "index": 1}, #self.c.plate_handler.do_media_change_from_slot
            "command 3": {"command": self.command_3, "index": 2}
            
        }
        return dict_of_commands
    





    def get_data_db(self):
        self.conn = sqlite3.connect('C:\Labhub\Repos\smartlab-network\open-cytomat-plus\slots.db')
        self.cursor = self.conn.cursor()
        
        self.cursor.execute("SELECT *, oid FROM slots")
        records = self.cursor.fetchall()
        
        return records
        
    def create_actions_label(self):
        self.actions_label = Label(self.root, text="Actions", font=("Helvetica", 24, "bold"))
        self.actions_label.grid(row=3, column=2, pady=20)
        
    def create_and_update_busy_label(self):
        print("func")
        if self.executing == True:
           self.busy_label.config(fg='red', text ="Currently Executing",font=("Helvetica", 24))
           print(self.executing)
        else:
            self.busy_label.config(fg='green', text="Available", font =("Helvetica", 24))
            print(self.executing)
        self.busy_label.grid(row = 3, column = 4, pady = 20)
        time.sleep(2)
        print("grid")
        #self.busy_label.destroy()












    def create_cell(self, col, row, cell_text, is_header = False, column_span = 1):
        
        relief_style = 'solid'
        border_width = 1 if not is_header else 2 
        back_ground = 'lightgray' if is_header else 'white'
        
        label = Label(self.root, text=cell_text, bg= back_ground, relief=relief_style, borderwidth= border_width, padx=5, pady = 5 )
        label.grid(column=col, row=row, padx = 1, pady = 1, sticky = 'nsew', columnspan= column_span, ipadx=len(str(cell_text)) * self.scale_factor_x)
        
    def create_overview_button(self, row, col, command, text):
        button = Button(text=text, command=command)
        button.grid(row = row, column=col, sticky='nsew')

        self.buttons[row]
        
        

    def create_overview(self):
        #Connect to Database and create cursor
        self.conn = sqlite3.connect('C:\Labhub\Repos\smartlab-network\open-cytomat-plus\slots.db')
        self.cursor = self.conn.cursor()
        
        #get several lists to do logic stuff
        column_list = self.list_of_columns_in_table()
        command_list_keys = self.list_of_commands_key()
        self.dict_commands = self.dict_of_commands_in_overview()
        
        self.check_list_slot, self.check_list_list, self.cmd_list = self.logic_lists(self.dict_commands, command_list_keys)

        
        #get all records from db
        records = self.get_data_db()
        
        #create headers
        for idx, column in enumerate(column_list):
            self.create_cell(col = idx, row = 0, is_header=True, cell_text=column)   
        self.create_cell(col = len(column_list), row = 0, is_header = True, cell_text = "commands", column_span = len(command_list_keys))
        
        self.buttons = [[None for _ in range(len(command_list_keys) +1)] for _ in range(len(records)+1)]

        #create all data cells
        for row_idx, row_data in enumerate(records):
            for column_idx, data in enumerate(row_data):
               self.create_cell(row = row_idx+1, col= column_idx, cell_text=data)
             
               
            slot = int(row_data[0])
            
            
        #create buttons
            for column_idx_btn, cmd_key in enumerate(command_list_keys):
                
                cmd = self.cmd_list[column_idx_btn]
                
                zipped_list =  list(zip(self.check_list_slot, self.check_list_list))
                match_v = zipped_list[column_idx_btn]
                match(match_v):
                    case(True,True):
                            self.create_overview_button(row = row_idx+1,
                                                        col = (len(column_list)+column_idx_btn),
                                                        text=cmd_key, 
                                                        command =  lambda cmd=cmd,
 slot=slot: self.c.execute(cmd(slot)))
                        
                    case(True, False):
                            self.create_overview_button(row = row_idx+1,
                                                        col = (len(column_list)+column_idx_btn), 
                                                        text=cmd_key, 
                                                        command = lambda cmd = cmd, slot = slot: self.c.execute(lambda slot = slot: cmd(slot)))
                        
                    case(False, True):
                            self.create_overview_button(row = row_idx+1,
                                                        col = (len(column_list)+column_idx_btn), 
                                                        text=cmd_key,
                                                        command = lambda cmd = cmd: self.c.execute(cmd()))
                        
                    case(False, False):
                            self.create_overview_button(row = row_idx+1,
                                                        col = (len(column_list)+column_idx_btn),
                                                        text=cmd_key,
                                                        command = lambda cmd = cmd: self.c.execute(lambda: cmd()))
            
                    
    def logic_lists(self, dict_commands, command_list_keys)->list[bool]:
        bool_list_ret = []
        bool_list_slot = []
        cmd_list = []
        
        for command_key in command_list_keys:
            command = dict_commands[command_key]['command']
            
            cmd_list.append(command)

            sig = signature(command)
            str_sig = (str(sig))
            is_slot = "slot" in str_sig
            
            bool_list_slot.append(is_slot)
            
            command_annotations = command.__annotations__
            return_type = command_annotations.get('return')
            
            if str(return_type) == "list[cytomat.status.OverviewStatus]":
                bool_list_ret.append(True)
            else: 
                bool_list_ret.append(False)
        
        return bool_list_slot, bool_list_ret, cmd_list
        

  
         
    def command_3(self,slot):
        print("command_3")
        print(slot)


         



       
gui = GUI()
gui.dict_of_commands_in_overview()
#gui.create_actions_label()
gui.create_overview()
#gui.create_and_update_busy_label()

#gui.update_overview()
gui.loop_gui()