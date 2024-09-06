from re import T
import sys 
import sqlite3
import time
from inspect import signature
from tkinter import ttk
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
        




    #insert boxes stuff 
    def create_insert_boxes(self):
        column_names = self.list_of_columns_in_table()

        for i, name in enumerate(column_names):

            setattr(self,f"{name}_var", StringVar())

            entry = Entry(self.root, textvariable=getattr(self, f"{name}_var"), width=40)
            setattr(self, f"{name}_entry", entry)
            entry.grid(row=1,column=i, sticky='nsew')

            label = Label(self.root, text=name)
            label.grid(row=0, column=i)

    def insert(self):
        self.conn = sqlite3.connect('C:\Labhub\Repos\smartlab-network\open-cytomat-plus\slots.db')
        self.cursor = self.conn.cursor()
        columns_in_table = self.list_of_columns_in_table()

        columns_to_insert = " "

        for name in columns_in_table:
            columns_to_insert = columns_to_insert + f":{name}, "

        values_to_insert = {name: getattr(self, f"{name}_entry").get() for name in columns_in_table}

        self.cursor.execute(f"INSERT INTO Slots VALUES ({columns_to_insert})", values_to_insert)
        self.commit_db()

    def submit_insert(self):
        self.conn = sqlite3.connect('C:\Labhub\Repos\smartlab-network\open-cytomat-plus\slots.db')
        self.cursor = self.conn.cursor()

        self.insert()
        self.update_overview()
        for name in self.list_of_columns_in_table():
            entry = getattr(self,f"{name}_entry")
            entry.delete(0,END)

        self.commit_db()

    def create_submit_btn(self):
        self.submit_btn = Button(self.root, text="Add to Database", command = self.submit_insert)
        self.submit_btn.grid(row=2, column=1, columnspan=3, pady=10, padx=10, ipadx=100)
   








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
        

    def create_overview(self):
        self.conn = sqlite3.connect('C:\Labhub\Repos\smartlab-network\open-cytomat-plus\slots.db')
        self.cursor = self.conn.cursor()
        
        column_list = self.list_of_columns_in_table()
        command_list_keys = self.list_of_commands_key()
        dict_commands = self.dict_of_commands_in_overview()
        
        self.check_list_slot, self.check_list_list, self.cmd_list = self.check_if_command_gets_slot_and_return_is_list_and_cmd(dict_commands, command_list_keys)
        print(self.check_list_slot)
        chose_command_list = self.chose_command_()
        
        records = self.get_data_db()
        
        for idx, column in enumerate(column_list):
            self.create_cell(col = idx, row = 0, is_header=True, cell_text=column)
            
        self.create_cell(col = len(column_list), row = 0, is_header = True, cell_text = "commands", column_span = len(command_list_keys))
        for row_idx, row_data in enumerate(records):
            for column_idx, data in enumerate(row_data):
               self.create_cell(row = row_idx+1, col= column_idx, cell_text=data)
             
               
            slot = int(row_data[0])
            

            for column_idx_btn, button_data in enumerate(command_list_keys):
                cmd = chose_command_list[column_idx_btn]
                print(self.check_list_slot[column_idx_btn])
                print(self.cmd_list[column_idx_btn].__name__)
                print(str(signature(cmd)))
                
                if self.check_list_slot[column_idx_btn]:
                    self.create_overview_button(row = row_idx+1, col = (len(column_list)+column_idx_btn), text=button_data, command = lambda: self.c.execute(cmd(slot)))
                else:
                    self.create_overview_button(row = row_idx+1, col = (len(column_list)+column_idx_btn), text=button_data, command = lambda: self.c.execute(cmd()))
             

    def check_if_command_gets_slot_and_return_is_list_and_cmd(self, dict_commands, command_list_keys)->list[bool]:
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
        

    def chose_command_(self)->list:
        command_list = []
        for idx, return_ in enumerate(self.check_list_list):
            match (return_):
                case (True):
                    command_list.append(self.cmd_list[idx])
                case (False):
                    command_list.append(lambda: self.cmd_list[idx])
        return command_list
            

    def command_3(self,slot):
        print(slot)



        






    def create_overview_teeview(self):
        self.conn = sqlite3.connect('C:\Labhub\Repos\smartlab-network\open-cytomat-plus\slots.db')
        self.cursor = self.conn.cursor()

        column_list = self.list_overview_coulmns()
        self.style = ttk.Style()
        self.style.configure("Treeview.Heading", font=("TkDefaultFont", 16))
        self.style.configure("Treeview", font = ("TkDefaultFont", 14))
        
        self.tree = ttk.Treeview(self.root)
        self.tree["columns"] = (column_list)


        #spalten definieren
        self.tree.column("#0", stretch=NO, width = 0)
        self.tree.heading("#0", text = "", anchor=CENTER)
        for column in column_list:
            self.tree.column(column, anchor=CENTER, width = len(column) * 6)
            self.tree.heading(column, text= column, anchor = CENTER)

        self.tree.grid(row=4, column=0, padx=20, pady=20, columnspan=5, sticky='nswe', ipadx=670, ipady=300)
        self.tree.bind("<Double-1>", self.on_tree_select)
        self.commit_db()


    def update_overview(self):
        self.conn = sqlite3.connect('C:\Labhub\Repos\smartlab-network\open-cytomat-plus\slots.db')
        self.cursor = self.conn.cursor()
        
        self.create_and_update_busy_label()

        self.cursor.execute("SELECT *, oid FROM slots")
        records = self.cursor.fetchall()

        self.tree.delete(*self.tree.get_children())
        columns_to_show = self.list_of_columns_in_table()
        all_columns = self.list_overview_coulmns()


        for record in records:
            values_to_insert = []
            for i in range(0, len(all_columns)):
                if i < len(columns_to_show):
                    values_to_insert = values_to_insert + [record[i],]
                else:
                    values_to_insert = values_to_insert + ["command",]
            self.tree.insert("", END, values=values_to_insert)



        self.commit_db()

    def on_tree_select(self, event):
        selected_item = self.tree.focus()

        item_values_list = self.tree.item(selected_item, 'values')
        item_values_dict = {self.tree.heading(col, "text"): item_values_list[idx] for idx, col in enumerate(self.tree["columns"])}

        region = self.tree.identify_region(event.x, event.y)
        #row_id = self.tree.identify_row(event.y)
        if region == "cell":
            column_id = self.tree.identify_column(event.x)
            column_idx = int(column_id[1:]) - 1
            if column_idx >= len(self.list_of_columns_in_table()):
                self.chose_command(column_idx, item_values_dict)
               

"""
    def create_new_window(self, item_values):
        #Create new window
        self.new_window = Toplevel(self.root)
        self.new_window.title("Commands")
        self.new_window.geometry("600x300")
        
        slot = int(item_values['SlotNumber'])
        plate_id = item_values['CurrentPlateId']

        #Create Buttons for the new windows
        get_plate_from_slot_out = Button(self.new_window, text=f"Get plate: {plate_id} from slot: {slot} out", command = lambda: self.execute(self.c.plate_handler.move_plate_from_slot_to_transfer_station(slot)))
        do_media_change_then_bring_back = Button(self.new_window ,text=f"Do mediachange with plate: {plate_id}, then bring back to slot: {slot}", command = lambda: self.c.execute(self.c.plate_handler.mediachange(slot)))

        command_3 = Button(self.new_window, text="command3", command =self.command_3)

        #grid/show the buttons to the new window 
        get_plate_from_slot_out.grid(row=0, column=0, columnspan=3, ipadx=100, ipady=30, sticky = 'nswe')
        do_media_change_then_bring_back.grid(row=1, column=0, columnspan=3, ipadx=100, ipady=30, sticky= 'nswe')
        command_3.grid(row=2, column=0, columnspan=3, ipadx=100, ipady=30, sticky='nswe')

        self.commit_db()
    """

         



       
gui = GUI()
gui.dict_of_commands_in_overview()
#gui.create_insert_boxes()
#gui.create_submit_btn()
#gui.create_actions_label()
gui.create_overview()
#gui.create_and_update_busy_label()

#gui.update_overview()
gui.loop_gui()