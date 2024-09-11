from ctypes import resize
from doctest import FAIL_FAST
from logging import root
from msilib.schema import SelfReg
from shelve import DbfilenameShelf
from sqlite3 import dbapi2
import sys 
import sqlite3
import threading
import time
from tkinter import *
from tkinter.tix import COLUMN
from tkinter.ttk import Progressbar
from token import PERCENT
from turtle import width
from typing import Self

import cytomat
#from ws_barcode_scanner import BarcodeScanner

#sys.path.insert(1,"C:\\labhub\\Repos\\smartlab-network\\open-cytomat-plus\\src")
sys.path.insert(0,"C:\\labhub\\Repos\\smartlab-network\\open-cytomat\\src")

from .cytomat_plus import CytomatPlus
from cytomat import parameters

class DB():
    def __init__(self):
        self.conn = sqlite3.connect('C:\Labhub\Repos\smartlab-network\open-cytomat-plus\slots.db')
        self.cursor = self.conn.cursor()
        self.cursor.execute("SELECT SlotNumber, Role, AssignedPlatePlateId FROM slots")
        self.data_db = self.cursor.fetchall()
    

    def get_column_names(self):
        column_names = ["SlotNumber", "Role", "AssignedPlatePlateId"]
        
        return column_names

    def slot(self, row_idx: int)->int:
        return self.data_db[row_idx-1][0]
    
    def role(self, row_idx: int)->int:
        return self.data_db[row_idx-1][1]
    
    def plate(self, row_idx: int)->str:
        return self.data_db[row_idx-1][2]

    def insert(self):
        pass


class GUI():
    __DB : DB
    __root: Tk
    def __init__(self):
        self.__root = Tk()
        self.__root.title = ("Cytomat Gui")
        #self.root.geometry("1920x1080")
        self.__root.geometry("920x640")
        self.__DB = DB();
        self.nr_cmd = 3
        self.scale_factor_x = 8
        self.obj_list_rows: list[GUI_row] = []
        self.__interrupted: bool = False

    def get_root(self):
        return self.__root




    def create_overview(self):
        self.set_dynamic_window_settings()
        self.create_headers()

        for row_idx in range(len(DB().data_db)):
            row = GUI_row(row_idx, root=self.__root, gui = self, DB=self.__DB)
            self.obj_list_rows.append(row)

        self.create_progressbar()
        self.create_status_label()
        self.create_interrupt_btn()

    def set_dynamic_window_settings(self):
        self.__root.columnconfigure(0, weight=1)
        self.__root.columnconfigure(1, weight=1)
        self.__root.columnconfigure(2, weight=1)
        self.__root.columnconfigure(3, weight=1)
        self.__root.columnconfigure(4, weight=1)
        self.__root.columnconfigure(5, weight=1)

        for i in range(len(DB().data_db) + 2):
            self.__root.rowconfigure(i, weight = 1)
    
    def create_headers(self):
        self.__header_1 = Label(self.__root, text='SlotNumer', bg= 'lightgray', relief='solid', borderwidth= 2, pady = 5 )
        self.__header_1.grid(column=0, row=0, pady = 20, sticky = 'nsew', columnspan= 1, ipadx = len('SlotNumber'))

        self.__header_2 = Label(self.__root, text='Role', bg= 'lightgray', relief='solid', borderwidth= 2, pady = 5 )
        self.__header_2.grid(column=1, row=0, pady = 20, sticky = 'nsew', columnspan= 1, ipadx = len("Role"))

        self.__header_3 = Label(self.__root, text='AssignedPlatePlateId', bg= 'lightgray', relief='solid', borderwidth= 2, pady = 5 )
        self.__header_3.grid(column=2, row=0, pady = 20, sticky = 'nsew', columnspan= 1, ipadx= len("AssignedPlatePlateId"))

        self.__header_4 = Label(self.__root, text='command', bg= 'lightgray', relief='solid', borderwidth= 2, pady = 5 )
        self.__header_4.grid(column=3, row=0, pady = 20, sticky = 'nsew', columnspan= 3, ipadx = len("commands"))


        

    def create_progressbar(self):
        self.__progressbar = Progressbar()
        self.__progressbar.grid(row = len(DB().data_db )+ 1, column=1, columnspan=2, ipadx = 200, pady = 40, sticky = 'n')

    def create_status_label(self):
        self.__status_label = Label(text = "status")
        self.__status_label.grid(row = len(DB().data_db)+ 1, column=1, columnspan=2, ipadx = 200, pady = 70, sticky = 'n')

    def create_interrupt_btn(self):
        self.__interrupt_btn = Button(text="Interrupt", bg = 'red', command = self.interrupt)
        self.__interrupt_btn.grid(row = len(DB().data_db )+ 1, column = 4, ipadx = 100, ipady = 50, pady = 20)

    def interrupt(self):
        self.__interrupted = True

    def update_progressbar(self, percent: float):
        self.__progressbar.step(percent)
        self.__root.update()
    
    def update_status_label(self, text: str):
        self.__status_label.config(f"currentliy running: {text}")
        self.__root.update()

    def check_if_interrupted(self):
        if self.__interrupted:
            print("The Cytomat has been interrupted")
            exit()


            
    def busy(self, busy: bool):
        for row in self.obj_list_rows:
            row.busy(busy)        

    
class GUI_row():
    
    cytomat = CytomatPlus(parameters.COM_port)
    __busy = True
    __label_slot : Label
    __label_role : Label
    __label_plate: Label
    __btn_media  : Button
    __btn_eject  : Button
    __btn_test   : Button
    __DB         : DB
    row_idx      : int
    #db_row: DB_row

    def __init__(self, row_idx, root, gui, DB):
        self.__root: Tk= root
        self.cy= GUI_row.cytomat
        self.gui: GUI = gui
        self.__DB = DB
        self.row_idx=row_idx

        self.create()
        
    def create(self):
        self.__label_slot =Label(self.__root, text=self.__DB.slot(self.row_idx) , relief='solid', bg= 'white', pady = 5, padx = 1)
        self.__label_role =Label(self.__root, text=self.__DB.role(self.row_idx) , relief='solid', bg= 'white', pady = 5, padx = 1)
        self.__label_plate=Label(self.__root, text=self.__DB.plate(self.row_idx), relief='solid', bg= 'white', pady = 5, padx = 1)
        self.__btn_media  = Button(self.__root, text = "Mediachange", command = self.threadning_media)
        self.__btn_eject  = Button(self.__root, text = "Eject",       command = self.threadning_eject)
        self.__btn_test   = Button(self.__root, text = "Test",        command = self.threadning_test)
        
        self.__label_slot.grid(  column = 0, row = self.row_idx+1, sticky='nsew', pady = 1)
        self.__label_role.grid(  column = 1, row = self.row_idx+1, sticky='nsew', pady = 1)
        self.__label_plate.grid( column = 2, row = self.row_idx+1, sticky='nsew', pady = 1)
        self.__btn_media.grid(   column=  3, row = self.row_idx +1, sticky = 'nsew', ipadx = len("Mediachange"))
        self.__btn_eject.grid(   column=  4, row = self.row_idx +1, sticky = 'nsew', ipadx = len("Eject"))
        self.__btn_test.grid(    column=  5, row = self.row_idx +1, sticky = 'nsew', ipadx = len("Test"))


    def busy(self, busy: bool):
        self.__busy=busy 
        if (busy):
            self.__label_slot.config( bg = 'white')        
            self.__label_role.config( bg = 'white')        
            self.__label_plate.config(bg = 'white')        
            self.__btn_media.config(state = NORMAL)
            self.__btn_eject.config(state = NORMAL)
            self.__btn_test.config( state = NORMAL)
        else:
            self.__label_slot.config( bg = 'grey')        
            self.__label_role.config( bg = 'grey')        
            self.__label_plate.config(bg = 'grey')        
            self.__btn_media.config(state = DISABLED)
            self.__btn_eject.config(state = DISABLED)
            self.__btn_test.config( state = DISABLED)
        self.__root.update()

    def busy_row(self, busy: bool):
        if (busy):
            self.__label_slot.config(bg= 'green')
            self.__label_role.config(bg= 'green')
            self.__label_plate.config(bg= 'green')
            
        else:
            self.__label_slot.config(bg= 'white')
            self.__label_role.config(bg= 'white')
            self.__label_plate.config(bg= 'white') 
        self.__busy = busy                               #cahnge busy of all objects
        self.__root.update()

    def threadning_media(self):
        thread_media = threading.Thread(target=self.callback_media)
        thread_media.start()

    def threadning_eject(self):
        thread_media = threading.Thread(target=self.callback_eject)
        thread_media.start()

    def threadning_test(self):
        thread_media = threading.Thread(target=self.callback_test)
        thread_media.start()

    
            
    
    def callback_media(self):        
        if (self.__busy):            
            self.gui.busy(False)
            self.busy_row(True)
            time.sleep(0.05)
            self.mediachange()
            self.gui.busy(True)
            self.busy_row(False)
        else:
            print('occupied')
    
    def callback_eject(self):
        if (self.__busy):            
            self.gui.busy(False)
            self.busy_row(True)
            self.eject()
            self.gui.busy(True)
            self.busy_row(False)
        else:
            print('occupied')
            
    def callback_test(self):
        if (self.__busy):
            self.gui.busy(False)
            self.busy_row(True)
            self.test()
            self.gui.busy(True)
            self.busy_row(False)
        else:
            print('occupied')    
    
    
            
    
    def mediachange(self):
        print('call mediachange')
        time.sleep(5)
        
    def eject(self):
        print("call eject")
        time.sleep(2)

    def test(self):
        print("call test")
        self.cy.execute(self.cy.plate_handler.test())

        time.sleep(2)


#gui = GUI()
#gui.create_overview()
#gui.root.mainloop()