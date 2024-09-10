import sys 
import sqlite3
import threading
import time
from tkinter import *
#from ws_barcode_scanner import BarcodeScanner

#sys.path.insert(1,"C:\\labhub\\Repos\\smartlab-network\\open-cytomat-plus\\src")
sys.path.insert(0,"C:\\labhub\\Repos\\smartlab-network\\open-cytomat\\src")

from .cytomat_plus import CytomatPlus
from cytomat import parameters


class GUI():
    def __init__(self):
        self.root = Tk()
        self.root.title = ("Cytomat Gui")
        #self.root.geometry("1920x1080")
        self.root.geometry("920x640")
        self.nr_cmd = 3
        self.scale_factor_x = 8
        self.obj_list_rows: list[GUI_row] = []
        __status:Label
        
    def create_overview(self):
        self.create_headers()
        for row_idx in range(len(DB().data_db)):
            row = GUI_row(row_idx, root=self.root, gui = self)
            self.obj_list_rows.append(row) 
            
        
    
    def create_headers(self):
        col_names = DB().get_column_names()
        for idx, column_name in enumerate(col_names):
            label = Label(self.root, text=column_name, bg= 'lightgray', relief='solid', borderwidth= 2, pady = 5 )
            label.grid(column=idx, row=0, pady = 1, sticky = 'nsew', columnspan= 1, ipadx= int(len(column_name) * self.scale_factor_x))
            
        label = Label(self.root, text="commands", bg= 'lightgray', relief='solid', borderwidth= 2, padx=1, pady = 5)
        label.grid(column=len(col_names), row=0, pady = 1, sticky = 'nsew', columnspan= self.nr_cmd, ipadx= int(len(column_name) * self.scale_factor_x))
        
    def bActive(self, bActive: bool):
        for row in self.obj_list_rows:
            row.bActive(bActive)
        

    def disable_all_buttons(self):
        for row in self.obj_list_rows:
            row.disable_button()
        self.root.update_idletasks()
          
    def enable_all_buttons(self):
        self.root.after(100, self.clear_event_queue)
        time.sleep(2)
        for row in self.obj_list_rows:  
            row.enable_button()
        
        
    def clear_event_queue(self):
        self.root.update_idletasks()
        self.root.update()
        

class DB():
    def __init__(self):
        self.conn = sqlite3.connect('C:\Labhub\Repos\smartlab-network\open-cytomat-plus\slots.db')
        self.cursor = self.conn.cursor()
        self.cursor.execute("SELECT SlotNumber, Role, AssignedPlatePlateId FROM slots")
        self.data_db = self.cursor.fetchall()
    

    def get_column_names(self):
        column_names = ["SlotNumber", "Role", "AssignedPlatePlateId"]
        
        return column_names
       

class DB_row():
    db = DB()
    __slot: int
    __role: int
    __plate: str
    
    def __init__(self, row_idx):
            self.cursor = DB_row.db.cursor
            self.row_idx = row_idx
            self.row_data = self.get_row_data()
            __slot  =self.row_data[0]
            __role  =self.row_data[1]
            __plate =self.row_data[2]
            
    def get_row_data(self):
        row = DB_row.db.data_db[self.row_idx]
        return row
    
    def slot(self)->int:
        return self.__slot
    
    def role(self)->int:
        return self.__role
    
    def plate(self)->str:
        return self.__plate    

    def insert_data(self):
        pass

    
class GUI_row():
    
    cytomat = CytomatPlus(parameters.COM_port)
    __bActive = True
    __label_slot :Label
    __label_role :Label
    __label_plate:Label
    __btn_media  : Button
    __btn_eject  : Button
    __btn_test   : Button
    db_row: DB_row

    def __init__(self, row_idx, root, gui):
        self.root: Tk= root
        self.cytomat = GUI_row.cytomat
        self.gui: GUI = gui
        
        self.row_idx = row_idx
        self.db_row  = DB_row(self.row_idx)
        self.row_data = DB_row(self.row_idx).row_data
        self.slot = self.row_data[0]
        self.labels = self.create()
        #self.button_1 = self.create_button("Mediachange", 0)
        #self.button_2 = self.create_button("Get Plate",   1)
        #self.button_3 = self.create_button("command_3",   2)
        self.create()
        
    def create(self):
        self.__label_slot =Label(self.root, text=self.db_row.slot , relief='solid', bg= 'white', pady = 5, padx = 1)
        self.__label_role =Label(self.root, text=self.db_row.role , relief='solid', bg= 'white', pady = 5, padx = 1)
        self.__label_plate=Label(self.root, text=self.db_row.plate, relief='solid', bg= 'white', pady = 5, padx = 1)
        self.__btn_media  = Button(self.root, text = "Mediachange", command = self.callback_media)
        self.__btn_eject  = Button(self.root, text = "Eject",       command = self.callback_eject)
        self.__btn_test   = Button(self.root, text = "Test",        command = self.callback_test)
        
        self.__label_slot.grid(  column = 0, row = self.row_idx+1, sticky='nsew', pady = 1)
        self.__label_role.grid(  column = 1, row = self.row_idx+1, sticky='nsew', pady = 1)
        self.__label_plate.grid( column = 2, row = self.row_idx+1, sticky='nsew', pady = 1)
        self.__btn_media.grid(   column=  3, row= self.row_idx +1, sticky = 'nsew')
        self.__btn_eject.grid(   column=  4, row= self.row_idx +1, sticky = 'nsew')
        self.__btn_test.grid(    column=  5, row= self.row_idx +1, sticky = 'nsew')  


    '''
    def create_button(self, text, cmd_id):
        button = Button(self.root, text = text, command = lambda: self.commands(cmd_id))
        button.grid(column= len(self.row_data)+ cmd_id, row= self.row_idx +1, sticky = 'nsew')
        
        return button
    '''

    #for col, data in enumerate(self.row_data):
            #label = Label(self.root, text = self.db_row.slotNumber, relief='solid', bg= 'white', pady = 5, padx = 1)
            #label.grid(column = col, row = self.row_idx+1, sticky='nsew', pady = 1)
            
    '''
    def disable_button(self):
        self.__label_slot.config(bg= 'yellow')        
        self.__btn_media.config(state = DISABLED)
        self.__btn_eject.config(state = DISABLED)
        self.__btn_text.config(state = DISABLED)
        
    def enable_button(self):
        self.button_1.config(state = NORMAL)
        self.button_2.config(state = NORMAL)
        self.button_3.config(state = NORMAL)
    
    '''
    def bActive(self, bActive: bool):
        self.__bActive=bActive 
        if (bActive):
            self.__label_slot.config(bg= 'white')        
            self.__btn_media.config(state = NORMAL)
            self.__btn_eject.config(state = NORMAL)
            self.__btn_test.config(state  = NORMAL)
        else:
            self.__label_slot.config(bg= 'yellow')        
            self.__btn_media.config(state = DISABLED)
            self.__btn_eject.config(state = DISABLED)
            self.__btn_test.config(state = DISABLED)
        self.root.update()

    def bOccupied(self, bActive: bool):
        self.__bActive=bActive 
        if (bActive):
            self.__label_slot.config(bg= 'green')
            self.__label_plate.config(bg= 'green')
            
        else:
            self.__label_slot.config(bg= 'white')        
            self.__label_plate.config(bg= 'white') 
        self.root.update()
            
    
    def callback_media(self):        
        if (self.__bActive):            
            self.gui.bActive(False)
            self.bOccupied(True)
            time.sleep(5)
            self.mediachange()
            self.gui.bActive(True)
            self.bOccupied(False)
        else:
            print('occupied')
    
    def callback_eject(self):
        if (self.__bActive):            
            self.gui.bActive(False)
            self.mediachange()
            self.gui.bActive(True)
        else:
            print('occupied')
            
    def callback_test(self):
        if (self.__bActive):            
            self.gui.bActive(False)
            self.mediachange()
            self.gui.bActive(True)
        else:
            print('occupied')    
    
            
    def mediachange(self):
        print('call mediachange')
        

    '''
    def commands(self, cmd_id):
        self.root.after(100, self.root.update_idletasks)
        self.root.after(100, self.root.update)
        
        self.gui.disable_all_buttons()
        self.root.after(100, lambda: self.execute_command(cmd_id))
        
    def execute_command(self, cmd_id):
    
        pass

    def execute_command(self, cmd_id):
        try:
            match (cmd_id):
                case 0:
                    self.cytomat.execute(self.cytomat.plate_handler.test2(self.slot))
                case 1:
                    self.cytomat.execute(self.cytomat.plate_handler.test())
                case 2:
                    self.cytomat.execute(lambda: command_3(self.slot))
                    
        finally:
            self.gui.enable_all_buttons()
            
    

def command_3(slot):
    time.sleep(5)
    print(slot)
    '''




#gui = GUI()
#gui.create_overview()
#gui.root.mainloop()