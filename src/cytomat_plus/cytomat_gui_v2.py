import sys 
import threading 
import subprocess
import time
from datetime import datetime
from tkinter import *
from tkinter.ttk import Progressbar
#from ws_barcode_scanner import BarcodeScanner
#sys.path.insert(1,"C:\\labhub\\Repos\\smartlab-network\\open-cytomat-plus\\src")
sys.path.insert(0,'C:\\labhub\\Repos\\smartlab-network\\open-cyomat\\src')

from .status_queue import StatusQueue
from .db import DB
from .cytomat_plus import CytomatPlus
from cytomat import  parameters


class GUI():
    __root: Tk
    __cytomat: CytomatPlus
    __status_queue: StatusQueue
    __DB: DB

    def __init__(self):
        self.__root = Tk()
        self.__root.title('Cytomat Gui')
        self.__root.geometry('1920x1080')
        #self.__root.attributes('-fullscreen', True)

        self.__status_queue = StatusQueue()
        self.__cytomat = CytomatPlus(parameters.COM_port, self.__status_queue)
        self.__DB = DB()

        self.__interrupted: bool = False
        self.checker: bool = False
        self.busy_v: bool = False
        self.__pause: bool = False
        self.check_if_transfer_occupied()
        self.__root.protocol('WM_DELETE_WINDOW', self.on_close)
        self.busy_row: int = None

    def get_root(self):
        return self.__root
    
    #sets all of rows in state busy
    def set_busy_state(self, busy: bool):
        for row in self.obj_list_rows:
            row.busy(busy)

    def get_cytomat_status(self):
        return self.__cytomat.get_status()

    """
    Creates Overview consisting of 4 headers and n rows x 6 columns of witch 3 are Data and 3 commands
    """
    def create_overview(self):
        self.set_dynamic_window_settings()
        self.create_headers()
        self.create_row_objects()

    #every row in th gui consists of an object of the gui_row class
    def create_row_objects(self):
        self.__list_og_row_obj = []
        data_db = self.__DB.get_SlotNumber_data()

        for row_idx in range(len(data_db)):
            row = GUI_row(row_idx+1, root=self.__root, gui = self, DB=self.__DB, cytomat=self.__cytomat, transfer_oc=self.checker)
            self.__list_og_row_obj.append(row)

    #every row object is re initialzied
    def update_overview(self):
        self.create_row_objects()

    #settings to scale the grid proportional to the window size  
    def set_dynamic_window_settings(self):
        self.__root.columnconfigure(0, weight=1)
        self.__root.columnconfigure(1, weight=1)
        self.__root.columnconfigure(2, weight=1)
        self.__root.columnconfigure(3, weight=1)
        self.__root.columnconfigure(4, weight=1)
        self.__root.columnconfigure(5, weight=1)

        for i in range(len(self.__DB.get_SlotNumber_data()) + 2):
            self.__root.rowconfigure(i, weight = 1)
    
    def create_headers(self):
        self.__header_1 = Label(self.__root, text='SlotNumer', bg= 'lightgray', relief='solid', borderwidth= 2, pady = 5, font=('Helvetica', 16) )
        self.__header_1.grid(column=0, row=0, pady = 20, sticky = 'nsew', columnspan= 1, ipadx = len('SlotNumber'))

        self.__header_2 = Label(self.__root, text='Role', bg= 'lightgray', relief='solid', borderwidth= 2, pady = 5, font=('Helvetica', 16) )
        self.__header_2.grid(column=1, row=0, pady = 20, sticky = 'nsew', columnspan= 1, ipadx = len('Role'))

        self.__header_3 = Label(self.__root, text='AssignedPlatePlateId', bg= 'lightgray', relief='solid', borderwidth= 2, pady = 5 , font=('Helvetica', 16))
        self.__header_3.grid(column=2, row=0, pady = 20, sticky = 'nsew', columnspan= 1, ipadx= len('AssignedPlatePlateId'))

        self.__header_4 = Label(self.__root, text='command', bg= 'lightgray', relief='solid', borderwidth= 2, pady = 5, font=('Helvetica', 16) )
        self.__header_4.grid(column=3, row=0, pady = 20, sticky = 'nsew', columnspan= 3, ipadx = len('commands'))

    """
    """

    """
    every 100ms the function calls itself as long the main window exists(without blocking the main thread) and checks if the transfer station state has changed. 
    If so the function updates the overview 
    """
    def check_if_transfer_occupied(self):
        if not self.__root.winfo_exists():
            return 
    
        transfer_station_occupied = self.get_cytomat_status().transfer_station_occupied
        if self.checker != transfer_station_occupied:
            self.checker = transfer_station_occupied
            self.update_overview()

        self.after_id = self.__root.after(100, self.check_if_transfer_occupied)
    
    """
    It kills all the backround operations to close the main window properly without raising an error(just check_if_transfer_occupied)
    """
    def on_close(self):
        if self.after_id is not None:
            self.__root.after_cancel(self.after_id)
        self.__root.destroy()

    """
    creates a window to insert new plates. It consits of a year, month, day and index Entry, wich can be in- or decresed by an plus or minus button.
    """
    def create_insert_new_plate_window(self, row_idx):
        self.__insert_window = Toplevel(master = self.__root)
        self.__insert_window.title('insert window')
        self.__insert_window.geometry('1000x400+400+400')

        self.__insert_window.columnconfigure(0, weight=1)
        self.__insert_window.columnconfigure(1, weight=1)
        self.__insert_window.columnconfigure(2, weight=1)
        self.__insert_window.columnconfigure(3, weight=1)
        self.__insert_window.columnconfigure(4, weight=1)
        self.__insert_window.columnconfigure(5, weight=1)

        self.__insert_window.rowconfigure(0, weight=1)
        self.__insert_window.rowconfigure(1, weight=1)
        self.__insert_window.rowconfigure(2, weight=1)
        self.__insert_window.rowconfigure(2, weight=1)

        self.year = StringVar()
        self.month = StringVar()
        self.day = StringVar()
        self.index_ = StringVar()

        current_year = datetime.now().year
        current_month = datetime.now().month
        current_day = datetime.now().day

        self.year.set(f'{current_year:02}')
        self.month.set(f'{current_month:02}')
        self.day.set(f'{current_day:02}')
        self.index_.set('a')

        year_label = Label(master = self.__insert_window, text= 'year', font = ('Helvetica', 14), relief='solid')
        month_label = Label(master = self.__insert_window, text = 'month', font = ('Helvetica', 14),relief='solid')
        day_label = Label(master = self.__insert_window, text = 'day', font = ('Helvetica', 14), relief='solid')
        index_label = Label(master = self.__insert_window, text ='index', font = ('Helvetica', 14), relief='solid')

        year_label.grid(row = 1, column = 0, ipady = 20, sticky = 'ew')
        month_label.grid(row = 1, column = 1, ipady = 20, sticky = 'ew')
        day_label.grid(row = 1, column = 2, ipady = 20, sticky = 'ew')
        index_label.grid(row = 1, column = 3, ipady = 20, sticky = 'ew')

        entry_year = Entry(master = self.__insert_window, textvariable = self.year,  state = 'readonly', relief = 'solid', font = ('Helvetica', 14))
        entry_month = Entry(master =self.__insert_window, textvariable =self.month,  state='readonly', relief = 'solid', font = ('Helvetica', 14))
        entry_day = Entry(master =self.__insert_window, textvariable = self.day, state='readonly', relief = 'solid', font = ('Helvetica', 14))
        entry_idx = Entry(master =self.__insert_window,textvariable = self.index_, state = 'readonly',relief = 'solid', font = ('Helvetica', 14))

        entry_year.grid(row = 2, column = 0, ipady = 40, ipadx = 80)
        entry_month.grid(row = 2, column = 1,ipady = 40, ipadx = 80)
        entry_day.grid(row = 2, column = 2, ipady = 40, ipadx = 80)
        entry_idx.grid(row = 2, column = 3,ipady = 40, ipadx= 80)

        submit_btn = Button(master =self.__insert_window, text = "Submit",command = lambda: self.submit_btn_callback(row_idx), font = ('Helvetica', 12), relief = 'solid')
        submit_btn.grid(row=0, column=4, ipadx = 80, ipady = 40, rowspan=4, sticky='ns')

        year_btn_plus = Button(master =self.__insert_window, text = '+', command = lambda: self.year_change(0), font = ('Helvetica', 20), relief = 'solid')
        year_btn_minus = Button(master =self.__insert_window, text = '-', command = lambda: self.year_change(1), font = ('Helvetica', 20), relief = 'solid')
        year_btn_plus.grid(row = 0, column=0, sticky = 'ew', ipady = 40)
        year_btn_minus.grid(row = 3, column=0, sticky = 'ew', ipady = 40)

        month_btn_plus = Button(master =self.__insert_window, text = '+', command = lambda: self.month_change(0), font = ('Helvetica', 20), relief = 'solid')
        month_btn_minus = Button(master =self.__insert_window, text = '-', command = lambda: self.month_change(1), font = ('Helvetica', 20), relief = 'solid')
        month_btn_plus.grid(row = 0, column = 1, sticky = 'ew', ipady = 40)
        month_btn_minus.grid(row = 3, column = 1, sticky = 'ew', ipady = 40)

        day_btn_plus = Button(master =self.__insert_window, text = '+', command = lambda: self.day_change(0), font = ('Helvetica', 20), relief = 'solid')
        day_btn_minus = Button(master =self.__insert_window, text = '-', command = lambda: self.day_change(1), font = ('Helvetica', 20), relief = 'solid')
        day_btn_plus.grid(row = 0, column = 2, sticky = 'ew', ipady = 40)
        day_btn_minus.grid(row = 3, column = 2, sticky = 'ew', ipady = 40)

        idx_btn_plus = Button(master =self.__insert_window, text = '+', command = lambda: self.idx_change(0), font = ('Helvetica', 20), relief = 'solid')
        idx_btn_minus = Button(master =self.__insert_window, text = '-', command = lambda: self.idx_change(1), font = ('Helvetica', 20), relief = 'solid')
        idx_btn_plus.grid(row = 0, column = 3, sticky = 'ew', ipady = 40)
        idx_btn_minus.grid(row=3, column = 3, sticky = 'ew', ipady = 40)

        self.wait_for_submit = IntVar()
        self.submit_insert = False
        self.__insert_window.protocol('WM_DELETE_WINDOW',self.on_close_insert_window)

        self.__insert_window.update()
        self.__insert_window.update_idletasks()

    def on_close_insert_window(self):
        self.submit_insert = False
        self.close_insert_window()
        self.wait_for_submit.set(1)

    def close_insert_window(self):
        self.__insert_window.destroy()

    def submit_btn_callback(self, row_idx: int):
        plate_id = self.year.get() + self.month.get() + self.day.get() + self.index_.get()

        if self.__DB.is_plate_assigned(plate_id):
            print("This Plate is allready assigned to a Slot")
            return 
        self.__DB.assigne_plate(plate_id=plate_id, row_idx=row_idx)
        self.close_insert_window()
        self.update_overview()
        self.submit_insert = True
        self.wait_for_submit.set(1)

    """
    p_o_m stands for plus or minus, 0 is plus, 1 is minus
    """
    def year_change(self, p_o_m: int):
        curr_year = int(self.year.get())
        if p_o_m == 0:
            new_year = curr_year + 1
        else:
            new_year = curr_year - 1

        self.year.set(f'{new_year:02}')

    def month_change(self, p_o_m: int):
        curr_month = int(self.month.get())
        if p_o_m == 0:
            new_month = curr_month +1
        else:
            new_month = curr_month -1

        if new_month > 12:
            new_month = 1

        if new_month < 1:
            new_month = 12
        self.month.set(f'{new_month:02}')

    def day_change(self, p_o_m: int):
        curr_day = int(self.day.get())
        if p_o_m == 0:
            new_day = curr_day +1 
        else:
            new_day = curr_day -1

        if new_day >31:
            new_day = 1

        if new_day <1:
            new_day =31

        self.day.set(f'{new_day:02}')
        
    def idx_change(self, p_o_m: int):
        curr_index = self.index_.get()
        curr_ascii = ord(curr_index)
        if p_o_m == 0:
            new_ascii = curr_ascii + 1
        else:
            new_ascii = curr_ascii - 1
        
        if new_ascii > ord('z'):
            new_index = 'a'
        elif new_ascii < ord('a'):
            new_index = 'z'
        else:
            new_index = chr(new_ascii)

        self.index_.set(new_index)

    """
    Creates a progress window with opens when a command has been clicked. Consisting of a progress bar, status label and an interrupt button
    """
    def create_progress_window(self):
        self.__progress_window = Toplevel(master = self.__root)
        self.__progress_window.geometry('800x200+400+400')
        self.__progress_window.title('Progress window')
        #self.__progress_window.overrideredirect(True)

        self.__progressbar = Progressbar(self.__progress_window, maximum=100)
        self.__progressbar.grid(row = 0, column=0, columnspan=2, padx=5, pady = 50, sticky = 'new', ipadx = 200)
        
        self.__status_label = Label(self.__progress_window, text = "status")
        self.__status_label.grid(row = 0, column=1, columnspan=2, ipadx = 200, pady = 50, sticky = 'sew')
        
        self.__pause_btn = Button(self.__progress_window, text="Pause", bg = 'red', command = self.pause_btn_callback)
        self.__pause_btn.grid(row = 0, column = 3, ipadx = 100, ipady = 50, pady = 20, padx=5)

    def close_progress_window(self):
        self.__progress_window.destroy()

    def pause_btn_callback(self):    #setting interrupted True so it can be updated in the Queue
        self.__pause = True
        print("set .__pause to True")

    def get_interrupted(self):
        return self.__interrupted

    def set_interrupted(self, vbool):
        self.__interrupted = vbool

    def update_progressbar(self, percent: float):
        self.__progressbar['value'] = percent
        self.__root.update_idletasks()
    
    def update_status_label(self, text: str):
        self.__status_label.config(text = text)
        self.__root.update()

    def is_progress_window_exists(self)->bool:
        return self.__progress_window.winfo_exists()

    """
    A loop with checks if the Queue, wich the main thread and the "Cytomat execute thread" are using to communicate,
    has been updated and then Updates the Progress window
    """
    def start_queue_checker(self):
        self.__status_queue.set_initial_queue_conditions()
        self.check_status_queue()

    def wait_for_queue_checker_to_end(self):
        self.__queue_checker_thread.join()

    def check_status_queue(self):
        print("361: queue counter")
        #should def not happen
        if self.__status_queue.status_queue_empty() is True:
            print("Queue Emtpy")
            #TODO wirte Error handling
            return
        #self.__status_queue.update_status_queue(pause=True)
        status = self.__status_queue.get_content()

        if self.__pause is True:
            self.__pause = False
            self.__status_queue.update_status_queue(pause=True)

            #The next operation for cytomat execute is chosen in interrupt window
            self.create_interrupt_window()

            #waits untill a button has been pressed
            self.__root.wait_variable(self.__interrupt_window_submit)

            match self.interrupt_window_return:
                case 'continue':
                    pass

                case 'get_back':
                    self.__status_queue.update_status_queue(pause=False, interrupted=True)
                    self.interrupt_state = ['get_back', status.get('current_idx')]
                    #self.check_status_queue_end.set(1)
                    return

                case 'initialize':
                    self.status_queue.update_status_queue(pause=False, interrupted=True)
                    self.interrupt_state = ['initialize']
                    time.sleep(0.2)#wait for the cytomat to read the updated status_queue, should be max 0.1 sec
                    self.__status_queue.set_initial_queue_conditions()
                    #self.check_status_queue_end.set(1)
                    return

                case _:
                    self.__status_queue.set_initial_queue_conditions()
                    return

            self.__status_queue.update_status_queue(pause=False)
            print("pause is False: 398")

        if status.get('done') is True:
            self.__status_queue.set_initial_queue_conditions()
            print(f"420. initial settings: {self.__status_queue.get_content()}")

            if self.is_progress_window_exists():
                self.update_progressbar(100)
                self.update_status_label("Done")
            time.sleep(0.1)
            return
        
        if status.get('updated') is True:
            self.__status_queue.update_status_queue(updated = False)
            current_idx = status.get('current_idx')
            total = status.get('total')
            current_cmd = status.get('current_cmd')
            print(f"updated")

            if self.is_progress_window_exists():
                self.update_status_label(current_cmd)
                self.update_progressbar((current_idx/total) * 100)

        self.__progress_window.update()
        #self.__status_queue.update_status_queue(pause=False)
        time.sleep(0.5)
        self.check_status_queue()


    """
    Creates a window to Initialize the Plate handler of the Cytomat after an command has been interrupted 
    """
    def create_interrupt_window(self):
        self.__reboot_window = Toplevel(master = self.__root)
        self.__reboot_window.title('Interrupt window')
        self.__reboot_window.geometry('600x350+400+400')
        self.__reboot_window.overrideredirect(True)

        self.__interrupt_window_submit = IntVar()

        self.__cyto_init_btn = Button(self.__reboot_window, bg = 'red', text="Re-Init Cytomat PH", command = self.callback_cyto_init_btn, relief='solid', font=('Helvetica', 16))
        self.__cyto_init_btn.pack(expand=True, fill='both')

        self.__continue_btn = Button(self.__reboot_window, text="Continue", command = self.callback_continue_btn, font =('Helvetica', 16))
        self.__continue_btn.pack(expand=True, fill='both')

        self.__get_back_btn = Button(self.__reboot_window, text = "Undo command", command=lambda: self.callback_get_back_btn(), font =('Helvetica', 16))
        self.__get_back_btn.pack(expand = True, fill = 'both')

        self.__reboot_window.update()
        self.__reboot_window.update_idletasks()

    def callback_get_back_btn(self):
        self.interrupt_window_return = 'get_back'
        self.__interrupt_window_submit.set(1)
        self.__interrupted = True
        self.__reboot_window.destroy()

    def callback_cyto_init_btn(self):
        self.interrupt_window_return = 'reinitialize'
        self.__interrupt_window_submit.set(1)
        self.__interrupted = True
        self.__reboot_window.destroy()

    def callback_continue_btn(self):
        self.interrupt_window_return = 'continue'
        self.__interrupt_window_submit.set(1)
        self.__reboot_window.destroy()
    """
    """
    def create_interrupt_actions_window(self):
        self.__display_interrupt_acction = Toplevel(master =self.__root)
        self.__display_interrupt_acction.geometry('600x350+400+400')
        self.__display_interrupt_acction.title('Interrupt Action')

        self.__display_action_label = Label(master=self.__display_interrupt_acction, text = "currently doing:")
        self.__display_action_label.pack(expand=True, fill='both')

    def modifiy_display_label(self,text_):
        self.__display_action_label.config(text=text_)
        self.__display_interrupt_acction.update()

    def destroy_display_interrupt(self):
        self.__display_interrupt_acction.destroy()
    
    def create_submit_delete_window(self):
        self.submit_delete_wait = IntVar()

        self.__submit_delete_window = Toplevel(master=self.__root)
        self.__submit_delete_window.geometry('600x350+400+400')
        self.__submit_delete_window.title('Submit Delete')
        self.__submit_delete_window.overrideredirect(True)

        self.__submit_delete_window.columnconfigure(0, weight=1)
        self.__submit_delete_window.rowconfigure(0, weight=1)
        self.__submit_delete_window.rowconfigure(1, weight=1)
        self.__submit_delete_window.rowconfigure(2, weight=1)
        
        self.__submit_delete_label = Label(master= self.__submit_delete_window, text=f"To delete plate:{self.plate} press button", font = ('Helvetica', 14))
        self.__submit_delete_label.grid(row =0, column=0, sticky='nswe')

        self.__subimt_delete_btn = Button(master = self.__submit_delete_window, command=self.submit_delete_callback, text = "Commit Delete")
        self.__subimt_delete_btn.grid(row=1, column=0)
        
        self.__cancel_delete = Button(master = self.__submit_delete_window, command=self.cancel_delete, text = "Cancel")
        self.__cancel_delete.grid(row=3, column=0)

    def submit_delete_callback(self):
        self.submit_delete = True
        self.submit_delete_wait.set(1)

    def cancel_delete(self):
        self.submit_delete = False
        self.submit_delete_wait.set(1)
"""
Every row of the gui consists of an object of the GUI_row class, a 6 collumns of wich 3 are data and 3 commands
"""
class GUI_row():
    __label_slot    : Label
    __label_role    : Label
    __label_plate   : Label
    __btn_media     : Button
    __btn_eject     : Button
    __btn_messurement   : Button
    __DB            : DB
    cy              : CytomatPlus
    row_idx         : int
    command_map: dict
    #db_row: DB_row

    def __init__(self, row_idx, root, gui, DB, cytomat, transfer_oc: bool):
        self.__root: Tk = root
        self.cy: CytomatPlus = cytomat
        self.gui: GUI = gui
        self.__DB = DB

        self.row_idx = row_idx
        self.slot = self.__DB.slot(self.row_idx-1)
        self.role = self.__DB.role(self.row_idx-1)
        self.plate = self.__DB.plate(self.row_idx-1)
        self.occupied = self.__DB.occupied(self.row_idx - 1) #DB value

        #print(f"SlotNumber:{self.slot}, Role: {self.role}, Occupied: {self.occupied}, AssignedPlatePlateId: {self.plate}")

        self.transfer_oc = transfer_oc
        self.cyto_status = self.gui.get_cytomat_status()
        self.command_map = self.command_map_()
        self.create()
        


    def create(self):
        if self.plate is None:
            plate_bool = False
        else: 
            plate_bool = True

        if self.occupied == 0:
            occupied_bool = False
        else:
            occupied_bool = True

        command_map = self.command_map[(self.transfer_oc, plate_bool, occupied_bool)]
        
        cmd_left =      command_map['cmd_left']
        bg_left =       command_map['color_left']
        text_left =     command_map['text_left']
        state_left =    command_map['state_left']

        cmd_middle =    command_map['cmd_middle']
        bg_middle =     command_map['color_middle']
        text_middle =   command_map['text_middle']
        state_middle =  command_map['state_middle']

        cmd_right =     command_map['cmd_right']
        bg_right =      command_map['color_right']
        text_right =    command_map['text_right']
        state_right =   command_map['state_right']
        
        self.__btn_media = Button(self.__root, text = text_left, bg = bg_left, command= cmd_left, state = state_left, font=('Helvetica', 14))
        self.__btn_eject = Button(self.__root, text = text_middle, bg = bg_middle, command = cmd_middle, state = state_middle, font=('Helvetica', 14))
        self.__btn_messurement = Button(self.__root, text = text_right, bg = bg_right, command = cmd_right, state = state_right, font=('Helvetica', 14))

        self.__label_slot =Label(self.__root, text=self.slot , relief='solid',  pady = 1, padx = 1, font=('Helvetica', 14))
        self.__label_role =Label(self.__root, text=self.role , relief='solid',  pady = 1, padx = 1, font=('Helvetica', 14))
        self.__label_plate=Label(self.__root, text=self.plate, relief='solid', pady = 1, padx = 1, font=('Helvetica', 14))

        if self.gui.busy_v is True:
            self.busy(True)
            
        if self.gui.busy_row == self.row_idx:
            self.busy_row(True)

        if self.role == 1:
            self.busy(True)

        self.__label_slot.grid(  column = 0, row = self.row_idx, sticky='nsew', pady = 1)
        self.__label_role.grid(  column = 1, row = self.row_idx, sticky='nsew', pady = 1)
        self.__label_plate.grid( column = 2, row = self.row_idx, sticky='nsew', pady = 1)
        self.__btn_media.grid(   column=  3, row = self.row_idx, sticky = 'nsew', ipadx = len('Mediachange'))
        self.__btn_eject.grid(   column=  4, row = self.row_idx, sticky = 'nsew', ipadx = len('Insert'))
        self.__btn_messurement.grid(    column=  5, row = self.row_idx, sticky = 'nsew', ipadx = len('Test'))

    # The three bools in the hashmap stand for 1.: Transfer_station Occupied, 2.: Plate is assigned, 3.: the Slot is occupied 
    def command_map_(self)->dict:
        cmd_map = {
            (False, False, False): {'cmd_left': None, 'state_left': 'disabled', 'color_left': 'white', 'text_left' :'mediachange',
                                    'cmd_middle': lambda: self.callback_register(), 'state_middle': 'normal', 'color_middle': 'green', 'text_middle':'Register',
                                    'cmd_right': None, 'state_right': 'disabled', 'color_right': 'white', 'text_right': 'FOC48'},

            (False, False, True): {'cmd_left': None, 'state_left': 'disabled', 'color_left': 'grey', 'text_left' :'None',
                                    'cmd_middle': None, 'state_middle': 'disabled', 'color_middle': 'grey', 'text_middle':'None',
                                    'cmd_right': None, 'state_right': 'disabled', 'color_right': 'grey', 'text_right': 'None'},

            (False, True, False): {'cmd_left': None, 'state_left': 'disabled', 'color_left': 'white', 'text_left' :'mediachange',
                                    'cmd_middle': lambda: self.callback_delete(), 'state_middle': 'normal', 'color_middle': 'yellow', 'text_middle':'Delete',
                                    'cmd_right': None, 'state_right': 'disabled', 'color_right': 'white', 'text_right': 'FOC48'},

            (False, True, True): {'cmd_left': lambda: self.callback_mediachange(), 'state_left': 'normal', 'color_left': 'green', 'text_left' :'mediachange',
                                    'cmd_middle': lambda: self.callback_eject(), 'state_middle': 'normal', 'color_middle': 'green', 'text_middle':'Eject',
                                    'cmd_right': lambda: self.callback_messurement(), 'state_right': 'normal', 'color_right': 'green', 'text_right': 'FOC48'},

            (True, False, False): {'cmd_left': None, 'state_left': 'disabled', 'color_left': 'white', 'text_left' :'mediachange',
                                    'cmd_middle': lambda: self.callback_register(), 'state_middle': 'normal', 'color_middle': 'green', 'text_middle':'Register',
                                    'cmd_right': None, 'state_right': 'disabled', 'color_right': 'white', 'text_right': 'FOC48'},

            (True, False, True): {'cmd_left': None, 'state_left': 'disabled', 'color_left': 'grey', 'text_left' :'None',
                                    'cmd_middle': None, 'state_middle': 'disabled', 'color_middle': 'grey', 'text_middle':'None',
                                    'cmd_right': None, 'state_right': 'disabled', 'color_right': 'grey', 'text_right': 'None'},

            (True, True, False): {'cmd_left': None, 'state_left': 'disabled', 'color_left': 'white', 'text_left' :'mediachange',
                                    'cmd_middle': lambda: self.callback_insert(), 'state_middle': 'normal', 'color_middle': 'green', 'text_middle':'Insert',
                                    'cmd_right': None, 'state_right': 'disabled', 'color_right': 'white', 'text_right': 'FOC48'},

            (True, True, True): {'cmd_left': lambda: self.callback_mediachange(), 'state_left': 'normal', 'color_left': 'green', 'text_left' :'mediachange',
                                    'cmd_middle': None, 'state_middle': 'disabled', 'color_middle': 'grey', 'text_middle':'Insert',
                                    'cmd_right': lambda: self.callback_messurement(), 'state_right': 'normal', 'color_right': 'green', 'text_right': 'FOC48'},
            }
        return cmd_map
    
    def busy(self, lock: bool): 
        if (lock) is True:
            self.__label_slot.config( bg = 'grey')        
            self.__label_role.config( bg = 'grey')        
            self.__label_plate.config(bg = 'grey')        
            self.__btn_media.config(state = DISABLED, bg = 'grey')
            self.__btn_eject.config(state = DISABLED, bg = 'grey')
            self.__btn_messurement.config( state = DISABLED, bg = 'grey')
        else:
            self.__label_slot.config(bg = 'white')      
            self.__label_role.config(bg = 'white')        
            self.__label_plate.config(bg = 'white')        
            self.__btn_media.config(state = NORMAL)
            self.__btn_eject.config(state = NORMAL)
            self.__btn_messurement.config( state = NORMAL)
        self.__root.update()

    def busy_row(self, lock: bool):
        if (lock) is True:
            self.__label_slot.config(bg= 'green')
            self.__label_role.config(bg= 'green')
            self.__label_plate.config(bg= 'green') 
        else:
            self.__label_slot.config(bg= 'white')
            self.__label_role.config(bg= 'white')
            self.__label_plate.config(bg= 'white')
        self.__root.update()

    """
    Callback functions of the Buttons
    """

    """
    checks if the busy is not busy, the assigned role is the right one and if the plate is not assigned allready.
    Then sets the Gui to busy and 
    """
    def callback_register(self):
        if self.gui.busy_v is True:
            return

        if self.role != 0:
            print("This Plate is not for storrage")
            return

        if self.plate is not None:
            print("The Slot is allready assigned to a Plate")
            return

        self.gui.busy_v = True
        self.gui.busy_row = int(self.row_idx)
        self.gui.busy(True)
        self.busy_row(True)

        self.gui.create_insert_new_plate_window(self.row_idx-1)
        self.__root.wait_variable(self.gui.wait_for_submit)
        
        self.gui.busy_v = False
        self.gui.busy_row = None
        self.gui.update_overview()

        """
        Delete logics
        """
    def callback_delete(self):
        self.gui.busy_v = True
        self.gui.busy_row = int(self.row_idx)

        self.gui.busy(True)
        self.busy_row(True)

        self.create_submit_delete_window()
        self.__root.wait_variable(self.gui.submit_delete_wait)

        if self.gui.submit_delete is True:
            self.delete_plate()

        self.__submit_delete_window.destroy()
        self.gui.busy_v = False
        self.gui.busy_row = None
        self.gui.update_overview()


    def delete_plate(self):
        self.__DB.delete_plate(int(self.row_idx-1))
        print('deleted')

    """
    insert logics
    """
    def callback_insert(self):
        status = self.gui.get_cytomat_status()

        #Basic checks, looking if the Plate is in the right state:
        if status.transfer_station_occupied is False:
            print("There is no plate on the transfer station")
            return

        if self.gui.busy_v is True:
            return

        if self.role != 0:
            print("This Plate is not for storrage")
            return

        #Blocking all the other buttons, Gui is busy now
        self.gui.busy_v = True
        self.gui.busy_row = int(self.row_idx)

        self.gui.busy(True)
        self.busy_row(True)

        self.gui.create_progress_window()

        thread_eject = threading.Thread(target=self.insert)
        thread_eject.daemon = True
        thread_eject.start()

        self.gui.check_status_queue()
        self.gui.close_progress_window()

        thread_eject.join()

        if self.gui.get_interrupted() is True:
            self.gui.set_interrupted(False)
            self.gui.create_interrupt_actions_window()
            match self.gui.interrupt_state[0]:
                case 'initialize':
                    self.gui.modifiy_display_label(text_ = "Currently doning: Initializing plate handler")
                    self.__thread_interrupt = threading.Thread(target = self.init_plate_handler)
                    self.__thread_interrupt.daemon = True
                    self.__thread_interrupt.start()

                case 'get_back':
                    self.gui.modifiy_display_label(text_ = "Currently doning: Reversing the acction")
                    modified_invert_list = self.invert_insert_list(self.gui.interrupt_state[1])
                    self.__thread_interrupt = threading.Thread(target = self.invert_action, args=(modified_invert_list))
                    self.__thread_interrupt.daemon = True
                    self.__thread_interrupt.start()
                case _: 
                    pass
            
            self.__thread_interrupt.join()
        else:
            self.__DB.update_occupied(self.row_idx-1, 1)

        self.__root.update()
        self.gui.busy_v = False
        self.gui.busy_row = None
        self.gui.update_overview()

    def insert(self):
        self.cy.execute(lambda: self.cy.plate_handler.move_plate_from_transfer_station_to_slot(self.slot), timeout = 20)
 
    def invert_insert_list(self, current_idx: int)->list:
        inverted_list = self.cy.plate_handler.inverted_move_plate_from_transfer_station_to_slot_v2(self.slot)
        modified_invert_list = []
        for i in range(current_idx):
            modified_invert_list.append(inverted_list[i])

        return modified_invert_list
    """
    eject logics
    """
    def callback_eject(self):
        status = self.gui.get_cytomat_status()

        if status.transfer_station_occupied is True:
            print("The transfer station is occupiued")
            return

        if self.gui.busy_v is True:
            return

        if self.role != 0:
            print("This Plate is not for storrage")
            return

        if self.plate is None:
            print("This slot is not assigned to a plate")
            return

        self.gui.busy_v = True
        self.gui.busy_row = int(self.row_idx)

        self.gui.set_busy_state(True)
        self.busy_row(True)

        self.gui.create_progress_window()

        thread_eject = threading.Thread(target=self.eject)
        thread_eject.daemon = True
        thread_eject.start()

        self.gui.check_status_queue()
        self.gui.close_progress_window()

        thread_eject.join()

        if self.gui.get_interrupted() is True:
            self.gui.create_interrupt_actions_window()
            self.gui.set_interrupted(False)

            match self.gui.interrupt_state[0]:
                case 'initialize':
                    self.gui.modifiy_display_label(text_ = "Currently doning: Initializing plate handler")
                    self.__thread_interrupt = threading.Thread(target = self.init_plate_handler)
                    self.__thread_interrupt.daemon = True
                    self.__thread_interrupt.start()

                case 'get_back':
                    self.gui.modifiy_display_label(text_ = "Currently doning: Reversing the acction")
                    modified_invert_list = self.invert_eject_list(self.gui.interrupt_state[1])
                    self.__thread_interrupt = threading.Thread(target = self.invert_action, args=(modified_invert_list))
                    self.__thread_interrupt.daemon = True
                    self.__thread_interrupt.start()
                case _: 
                    pass
            
            self.__thread_interrupt.join()
            self.gui.set_interrupted(False)

        else:
            self.__DB.update_occupied(self.row_idx-1, 0)    #TODO update in re_init_window 

        self.__root.update()
        self.gui.busy_v = False
        self.gui.busy_row = None
        self.gui.update_overview()

    def eject(self):
        print("running eject")
        self.cy.execute(lambda: self.cy.plate_handler.move_plate_from_slot_to_transfer_station(self.slot), timeout = 20)
        print("eject Done")

    def invert_eject_list(self, current_idx: int)->list:
        inverted_list = self.cy.plate_handler.inverted_move_plate_from_slot_to_transfer_station_v2(self.slot)
        modified_invert_list = []
        for i in range(current_idx+1):
            modified_invert_list.append(inverted_list[i])

        return modified_invert_list

    """
    mediachange logics
    """
    def callback_mediachange(self):
        if self.gui.busy_v is True:
            return

        if self.role != 0:
            print("his Plate is not for mediachange")
            return

        if self.plate is None:
            print("This slot is not assigned to a plate")
            return

        self.gui.busy_v = True
        self.gui.busy_row = int(self.row_idx)

        self.gui.set_busy_state(True)
        self.busy_row(True)

        self.gui.create_progress_window()

        thread_media = threading.Thread(target=self.mediachange)
        thread_media.daemon = True
        thread_media.start()

        #start_queue_checker()
        self.gui.start_queue_checker()
        self.gui.close_progress_window()

        thread_media.join()

        if self.gui.get_interrupted() is True:
            self.gui.set_interrupted(False)
            self.gui.create_interrupt_actions_window()

            match self.gui.interrupt_state[0]:
                case 'initialize':
                    self.gui.modifiy_display_label(text_ = "Currently doning: Initializing plate handler")
                    self.__thread_interrupt = threading.Thread(target = self.init_plate_handler)
                    self.__thread_interrupt.daemon = True
                    self.__thread_interrupt.start()

                case 'get_back':
                    self.gui.modifiy_display_label(text_ = "Currently doning: Reversing the acction")
                    modified_invert_list = self.invert_mediachange_list(self.gui.interrupt_state[1])
                    self.__thread_interrupt = threading.Thread(target = self.invert_action, args=(modified_invert_list,))
                    self.__thread_interrupt.daemon = True
                    self.__thread_interrupt.start()
                case _: 
                    pass
            
            self.gui.start_queue_checker()
            self.__thread_interrupt.join()
            self.gui.destroy_display_interrupt()
            self.gui.set_interrupted(False)

        self.gui.busy_v = False
        self.gui.busy_row = None
        self.gui.update_overview()

    def mediachange(self):
        self.cy.execute(self.cy.plate_handler.test3())

    def invert_mediachange_list(self, current_idx):
        inverted_list = self.cy.plate_handler.inverted_test3()
        modified_invert_list = []
        for i in range(current_idx+1):
            modified_invert_list.append(inverted_list[i])

        return modified_invert_list

    """
    messurement logics
    """
    def callback_messurement(self):
        #self.__DB.delete_plate(row_idx=self.row_idx-1)
        if self.gui.busy_v is True:
            print("Cyto is busy")
            return

        if self.role != 0:
            print("This Plate is not for mediachange")
            return

        if self.plate is None:
            print("This slot is not assigned to a plate")
            return

        if self.cyto_status.shovel_occupied is True:
            print("shovel occupied")
            return

        
        self.gui.busy_v = True
        self.gui.busy_row = int(self.row_idx)

        self.gui.set_busy_state(True)
        self.busy_row(True)

        self.gui.create_progress_window()

        try: 
            thread_messurement = threading.Thread(target=self.messurement)
            thread_messurement.daemon = True
            thread_messurement.start()

            self.gui.check_status_queue()
            self.gui.close_progress_window()

            thread_messurement.join()

            if self.gui.get_interrupted() is True:
            
                self.gui.set_interrupted(False)

                self.gui.reinitialize_plate_handler_window()
                self.__root.wait_variable(self.gui.done)
                
            self.__DB.write_log(time_stamp=datetime.now, action= '', plate_id=self.plate)
        except:
            self.__DB.write_log(time_stamp= datetime.now(), action='', plate_id=self.plate)

        finally:

            self.gui.busy_v = False
            self.gui.busy_row = None
            self.gui.update_overview()

    def messurement(self):
        self.cy.execute(self.cy.plate_handler.move_plate_from_slot_a_to_slot_b(slot_a = self.slot, slot_b = 6))
        self.run_foc()
        self.cy.execute(self.cy.plate_handler.move_plate_from_slot_a_to_slot_b(slot_a = 6, slot_b = self.slot))

    def run_foc(self, _timeout: int =180):
        cmd_l = f'C:\\labhub\\Import\\FOC48.bat {self.plate}'
        try:
            process = subprocess.run(cmd_l, timeout=_timeout, shell = True)
            print("done")
        except subprocess.TimeoutExpired:
            print(" timeout expired")

    def init_plate_handler(self):
        self.cy.execute(self.cy.plate_handler.initialize)

    def invert_action(self, todo_list):
        self.cy.execute(todo_list)
            