from tkinter import *
from cytomat_plus.db import DB

class ManagerSlots():
    __root: Frame
    __db: DB
    def __init__(self, root, db):
        self.__root = root
        self.__db = db
        self.create()
        
    def create(self):
        self.set_grid_settings()
        self.create_header()
        self.create_entry_area()    
    
    def create_header(self):
        self.__header_slots = Label(self.__root, text = "Set the Slots wich should be used", font = ('Helvetica', 20), pady = 1, padx = 1)
        self.__header_slots.grid(row = 0, column=0, columnspan = 4, sticky='nsew')
        
    def create_entry_area(self):
        self.__entry_bottom = Entry(self.__root, textvariable = 'bottom')
        self.__entry_bottom.grid(row = 1, column = 0, sticky = 'nsew')
        
        self.__middle_label = Label(self.__root, text = '-', font=('Helvetica', 18))
        self.__middle_label.grid(row= 1, column = 1, sticky = 'nsew')
        
        self.__entry_upper = Entry(self.__root, textvariable = 'upper')
        self.__entry_upper.grid(row = 1, column = 2, sticky = 'nsew')
    
        self.__enter_button = Button(self.__root, text = 'Enter', command = self.enter_button_callback)
        self.__enter_button.grid(row = 1, column = 3, sticky = 'nsew')
        
    def set_grid_settings(self):
        self.__root.columnconfigure(0, weight = 2)
        self.__root.columnconfigure(1, weight = 1)
        self.__root.columnconfigure(2, weight = 2)
        self.__root.columnconfigure(3, weight = 1)
        
    def enter_button_callback(self):
        pass

class SlotsRow():
    def __init__(self) -> None:
        pass