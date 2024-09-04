import sys 
import sqlite3
from tkinter import ttk
from tkinter import *
from ws_barcode_scanner import BarcodeScanner
sys.path.insert(1,"C:\\labhub\\Repos\\smartlab-network\\open-cytomat-plus\\src")
sys.path.insert(0,"C:\\labhub\\Repos\\smartlab-network\\open-cytomat\\src")

from cytomat_plus import CytomatPlus
from cytomat import parameters

class GUI():
    def __init__(self):
        self.root = Tk()
        self.root.title('Cytomat gui')
        self.root.geometry("1400x1000+200+100")
        self.conn = sqlite3.connect('C:\Labhub\Repos\smartlab-network\open-cytomat-plus\slots.db')
        self.cursor = self.conn.cursor()
        self.c = CytomatPlus("COM1")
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
        dict_of_commands = self.dict_of_commands_in_overview()
        key_list = list(dict_of_commands.keys())
        list_of_columns_in_table = self.list_of_columns_in_table()

        list_overview_columns = list_of_columns_in_table + key_list

        return list_overview_columns
    
    def dict_of_commands_in_overview(self):
        dict_of_commands = {
            "Get Plate out from current slot": {"command": self.c.plate_handler.move_plate_from_slot_to_transfer_station, "index": 0},
            "Do mediachange with plate, then bring back to slot": {"command": self.c.plate_handler.do_media_change_from_slot, "index": 1},
            "command 3": {"command": self.command_3, "index": 2}
        }
        return dict_of_commands
    




    #insert boxes stuff 
    def create_insert_boxes(self):
        column_names = self.list_of_columns_in_table()

        for i, name in enumerate(column_names):

            setattr(self,f"{name}_var", StringVar())

            entry = Entry(self.root, textvariable=getattr(self, f"{name}_var"), width=40)
            setattr(self, f"{name}_entry", entry)
            entry.grid(row=1,column=i)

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




    def create_overview(self):
        self.conn = sqlite3.connect('C:\Labhub\Repos\smartlab-network\open-cytomat-plus\slots.db')
        self.cursor = self.conn.cursor()

        column_list = self.list_overview_coulmns()

        self.tree = ttk.Treeview(self.root)
        self.tree["columns"] = (column_list)


        #spalten definieren
        self.tree.column("#0", stretch=NO, width = 0)
        self.tree.heading("#0", text = "", anchor=CENTER)
        for column in column_list:
            self.tree.column(column, anchor=CENTER, width = 100)
            self.tree.heading(column, text= column, anchor = CENTER)

        self.tree.grid(row=4, column=0, rowspan=20, padx=20, pady=20, columnspan=5, sticky='nswe')
        self.tree.bind("<Double-1>", self.on_tree_select)
        self.commit_db()


    def update_overview(self):
        self.conn = sqlite3.connect('C:\Labhub\Repos\smartlab-network\open-cytomat-plus\slots.db')
        self.cursor = self.conn.cursor()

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
            if column_idx > len(self.list_of_columns_in_table()):
                self.chose_command(column_idx, item_values_dict)

    def chose_command(self,index , item):
        key_command = list(item.keys())[index]
        key_slot = list(item.keys())[0]

        dict_of_commands_in_overview = self.dict_of_commands_in_overview()
        command = dict_of_commands_in_overview[key_command]["command"]
        slot = item[key_slot]
        self.execute_command(command, slot)
        



    def execute_command(self, command, slot: int = None):
            #self.command_3(slot)

            command(slot)
            #self.c.execute(command(slot))
        
        
    
    def command_3(self,slot):
        print(f"slot is: {slot}")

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

gui.create_insert_boxes()
gui.create_submit_btn()
gui.create_actions_label()
gui.create_overview()

gui.update_overview()
gui.loop_gui()