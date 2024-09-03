import sys 
import sqlite3
from tkinter import ttk
from tkinter import *
sys.path.insert(0,"C:\\labhub\\Repos\\smartlab-network\\open-cytomat-plus\\src")
sys.path.insert(1,"C:\\labhub\\Repos\\smartlab-network\\open-cytomat\\src")

from cytomat_plus.cytomat_plus import CytomatPlus
from cytomat import parameters

class GUI():
    def __init__(self):
        self.root = Tk()
        self.root.title('Cytomat gui')
        self.root.geometry("1400x1000+200+100")
        self.conn = sqlite3.connect('C:\Labhub\Repos\smartlab-network\open-cytomat-plus\slots.db')
        self.cursor = self.conn.cursor()
        self.c = CytomatPlus(parameters.COM_port)

    def commit_db(self):
        self.conn.commit()

    def close_db(self):
        self.conn.close()

    def loop_gui(self):
        self.root.mainloop()

    def list_of_columns_in_table(self, table_name: str = "slots")-> list[str]:
        self.conn = sqlite3.connect('C:\Labhub\Repos\smartlab-network\open-cytomat-plus\slots.db')
        self.cursor = self.conn.cursor()
        
        self.cursor.execute(f"PRAGMA table_info({table_name})")
        columns = self.cursor.fetchall()
        column_names = [column[1] for column in columns]

        return column_names
    
    def create_insert_boxes(self):
        column_names = self.list_of_columns_in_table()

        for name in column_names:
            setattr(self, name, StringVar())
        
        for i, name in enumerate(column_names):
            label = Label(self.root, text=name )
            label.grid(row=0, column=i)
            
            entry = Entry(self.root, textvariable=getattr(self, name),width=40)
            entry.grid(row=1, column=i)




    def create_submit_btn(self):
        self.submit_btn = Button(self.root, text="Add to Database", command = self.submit_insert)
        self.submit_btn.grid(row=2, column=1, columnspan=3, pady=10, padx=10, ipadx=100)

    def insert(self):
        self.conn = sqlite3.connect('C:\Labhub\Repos\smartlab-network\open-cytomat-plus\slots.db')
        self.cursor = self.conn.cursor()
        self.cursor.execute("INSERT INTO Slots VALUES (:SlotNumber, :Role, :AssignedPlatePlateId, :CurrentPlateId)",
                            {
                                'SlotNumber': self.plate_id.get(),
                                'Role': self.slot.get(),
                                'AssignedPlatePlateId': self.owner.get(),
                                'CurrentPlateId': self.experiment.get(),
                            })
        self.commit_db()

        
    def submit_insert(self):
        self.conn = sqlite3.connect('C:\Labhub\Repos\smartlab-network\open-cytomat-plus\slots.db')
        self.cursor = self.conn.cursor()

        self.insert()
        self.update_overview()
        self.plate_id.delete(0,END)
        self.slot.delete(0,END)
        self.owner.delete(0,END)
        self.experiment.delete(0,END)
        self.status.delete(0,END)

        self.commit_db()

    def create_actions_label(self):
        self.actions_label = Label(self.root, text="Actions", font=("Helvetica", 24, "bold"))
        self.actions_label.grid(row=3, column=2, pady=20)

    def fetch(self):
        pass


    def create_overview(self):
        self.conn = sqlite3.connect('C:\Labhub\Repos\smartlab-network\open-cytomat-plus\slots.db')
        self.cursor = self.conn.cursor()

        column_list = self.list_of_columns_in_table()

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

        for item in self.tree.get_children():
            self.tree.delete(item)

        for record in records:
            self.tree.insert("", END, values=record)


        self.commit_db()


    def command_1(self):
        print("i am command1")

    def command_2(self):
        print("i am command2")

    def command_3(self):
        print("i am command3")


    def create_new_window(self):
        self.new_window = Toplevel(self.root)
        self.new_window.title("Commands")
        self.new_window.geometry("300x300")

        command_1 = Button(self.new_window, text="command1", command =self.command_1)
        command_2 = Button(self.new_window ,text="command2", command =self.command_2)
        command_3 = Button(self.new_window, text="command3", command =self.command_3)

        command_1.grid(row=0, column=0, columnspan=3, ipadx=100, ipady=30)
        command_2.grid(row=1, column=0, columnspan=3, ipadx=100, ipady=30)
        command_3.grid(row=2, column=0, columnspan=3, ipadx=100, ipady=30)

    def on_tree_select(self, event):
        selected_item = self.tree.focus()
        item_values = self.tree.item(selected_item, 'values')
    
        if item_values:
            	self.create_new_window()


gui = GUI()

gui.create_insert_boxes()
gui.create_submit_btn()
gui.create_actions_label()
gui.create_overview()

gui.update_overview()
gui.loop_gui()