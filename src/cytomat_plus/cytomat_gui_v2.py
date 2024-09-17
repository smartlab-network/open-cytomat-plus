import sys 
import sqlite3
import threading 
import time
from tkinter import *
from tkinter.ttk import Progressbar
from queue import Empty, Queue
from waiting import wait 

import cytomat
from cytomat import status
#from ws_barcode_scanner import BarcodeScanner

#sys.path.insert(1,"C:\\labhub\\Repos\\smartlab-network\\open-cytomat-plus\\src")
sys.path.insert(0,"C:\\labhub\\Repos\\smartlab-network\\open-cytomat\\src")

from .cytomat_plus import CytomatPlus
from cytomat import  parameters

class DB():
    def __init__(self):
        self.conn = sqlite3.connect('C:\Labhub\Repos\smartlab-network\open-cytomat-plus\slots.db')
        self.cursor = self.conn.cursor()
        self.cursor.execute('SELECT SlotNumber, Role, AssignedPlatePlateId FROM slots ORDER BY SlotNumber ASC')
        self.data_db = self.cursor.fetchall()
    

    def get_column_names(self):
        column_names = ["SlotNumber", "Role", "AssignedPlatePlateId"]
        
        return column_names

    def slot(self, row_idx: int)->int:
        return self.data_db[row_idx][0]
    
    def role(self, row_idx: int)->int:
        return self.data_db[row_idx][1]
    
    def plate(self, row_idx: int)->str:
        return self.data_db[row_idx][2]

    def insert(self):
        pass


class GUI():
    __DB : DB
    __root: Tk
    __cytomat: CytomatPlus
    status_queue: Queue
    def __init__(self):
        self.__root = Tk()
        self.__root.title("Cytomat Gui")
        #self.root.geometry("1920x1080")
        self.__root.geometry("920x640")
        self.__DB = DB();
        self.__cytomat = CytomatPlus(parameters.COM_port)
        self.nr_cmd = 3
        self.scale_factor_x = 8
        self.obj_list_rows: list[GUI_row] = []
        self.__interrupted: bool = False
        self.__status_queue: Queue = self.__cytomat.get_status_queue()
        self.executing = False
        self.__btn_unlock = True
        self.__mutex = self.get_mutex()


    def get_root(self):
        return self.__root

    def get_btn_unlock(self)->bool:
        return self.__btn_lock

    def set_btn_unlock(self, b:bool):
        self.__btn_lock = b

    def create_overview(self):
        self.set_dynamic_window_settings()
        self.create_headers()

        for row_idx in range(len(DB().data_db)):
            print(row_idx)
            row = GUI_row(row_idx+1, root=self.__root, gui = self, DB=self.__DB, cytomat=self.__cytomat)
            self.obj_list_rows.append(row)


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




    def get_mutex(self):
        return self.__cytomat.get_mutex()

    """
    """

    def reinitialize_plate_handler_window(self, queue):
        self.__reboot_window = Toplevel(master = self.__root)
        self.__reboot_window.title("Initialize Plate_handler")
        self.__reboot_window.geometry("400x300+400+400")
        self.__reboot_window.overrideredirect(True)

        self.__cyto_init_btn = Button(self.__reboot_window, text = 'Initialize Cytomat Platehandler', bg = 'red', command = lambda: self.callback_cyto_init_btn(queue))
        self.__cyto_init_btn.grid(ipadx = 400, ipady = 400)

    def callback_cyto_init_btn(self, queue: Queue):
        self.__cyto_init_btn.config(state = DISABLED)

        
        thread_init = threading.Thread(target=self.cyto_init)
        thread_init.start()

        thread_init.join()

        get = queue.get_nowait()
        queue.put({"busy": False})

        self.__cyto_init_btn.destroy()

        done_label = Label(self.__reboot_window, text="The Cytomat has been Re-initialized")
        done_label.grid(ipadx = 400, ipady = 400)

        self.close_cyto_init_btn()
        self.set_btn_unlock(True)

    def cyto_init(self):

        self.__cytomat.set_interrupted(False)
        self.__cytomat.execute(lambda: self.__cytomat.plate_handler.initialize(), timeout=30)

    def close_cyto_init_btn(self):
        self.__reboot_window.destroy()


    def wait_until_not_busy(self, queue:Queue, timeout:float  = 60, poll_intervall: float = 0.1):

        if queue.empty() is True:
            print("Queue is Empty, this should not happen, Idiot")
        else:
            max_time = timeout
            start_time = time.time()

            get = queue.get_nowait()
            queue.put(get)
            busy = get.get('busy')

            while busy is True:
                if (time.time()-start_time) >= max_time:
                    raise TimeoutError(f"Still busy after {max_time} seconds")
                time.sleep(poll_intervall)
                print("!")
                get = queue.get_nowait()
                queue.put(get)
                busy = get.get('busy')

    """
    """


    def clear_queue(self):
        if not self.status_queue.empty():
                item = self.status_queue.get_nowait()

   
    def check_status_queue(self):

        if self.__interrupted is True:
            self.update_status_queue(interrupted = True)

            return None

        if self.__status_queue.empty() is True:
            print("Queue Emtpy")
            #TODO wirte Error handling
            pass

        with self.__mutex:
            status = self.__status_queue.get_nowait()
            self.__status_queue.put(status)

        if status.get('updated') is True:
            current_idx = status.get('current_idx')
            total = status.get('total')
            current_cmd = status.get('current_cmd')

            self.update_status_label(current_cmd)
            print(current_idx/total)
            self.update_progressbar((current_idx/total) * 100)
            self.update_status_queue(updated = False)


        elif status.get('done') is True:
            self.update_progressbar(100)
            self.update_status_label("Done")
            self.update_status_queue(updated=False)
            time.sleep(1)
            self.set_btn_unlock(True)
            return None

        self.__progress_window.update()
        time.sleep(0.5)
        self.check_status_queue()

    def create_progress_window(self):
        self.__progress_window = Toplevel(master = self.__root)
        self.__progress_window.geometry("800x200+400+400")
        self.__progress_window.title("Progress window")
        #self.__progress_window.overrideredirect(True)

        self.create_progressbar()
        self.create_status_label()
        self.create_interrupt_btn()

    def close_progress_window(self):
        self.__progress_window.destroy()



    """

    """
    def create_progressbar(self):
        self.__progressbar = Progressbar(self.__progress_window, maximum=100)
        self.__progressbar.grid(row = 0, column=0, columnspan=2, padx=5, pady = 50, sticky = 'new', ipadx = 200)

    def create_status_label(self):
        self.__status_label = Label(self.__progress_window, text = "status")
        self.__status_label.grid(row = 0, column=1, columnspan=2, ipadx = 200, pady = 50, sticky = 'sew')

    def create_interrupt_btn(self):
        self.__interrupt_btn = Button(self.__progress_window, text="Interrupt", bg = 'red', command = self.interrupt_btn_callback)  #calling interrupte cmd
        self.__interrupt_btn.grid(row = 0, column = 3, ipadx = 100, ipady = 50, pady = 20, padx=5)

    def interrupt_btn_callback(self):    #setting interrupted True so it can be updated in the Queue
        self.__interrupted = True

    def get_interrupted(self):
        return self.__interrupted

    def update_progressbar(self, percent: float):
        self.__progressbar["value"] = percent
        self.__root.update_idletasks()
    
    def update_status_label(self, text: str):
        self.__status_label.config(text = text)
        self.__root.update()


    """

    """

    def update_status_queue(self, interrupted: bool = None, current_idx: int = None, total: int = None, current_cmd: str = None , Done: bool = None, updated: bool = None):         #only allowed to get arguments of the info dict
        with self.__mutex:
            infos = self.__status_queue.get_nowait()
            infos['interrupted'] = interrupted
            infos['current_idx'] = current_idx
            infos['total'] = total
            infos['current_cmd'] = current_cmd
            infos['done'] = Done
            infos['updated'] = updated

            self.__status_queue.put(infos)

            
    def busy(self, busy: bool):
        for row in self.obj_list_rows:
            row.busy(busy)



    
class GUI_row():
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

    def __init__(self, row_idx, root, gui, DB, cytomat):
        self.__root: Tk = root
        self.cy = cytomat
        self.gui: GUI = gui
        self.__DB = DB

        self.row_idx=row_idx

        self.create()
        
    def create(self):
        self.__label_slot =Label(self.__root, text=self.__DB.slot(self.row_idx-1) , relief='solid', bg= 'white', pady = 5, padx = 1)
        self.__label_role =Label(self.__root, text=self.__DB.role(self.row_idx-1) , relief='solid', bg= 'white', pady = 5, padx = 1)
        self.__label_plate=Label(self.__root, text=self.__DB.plate(self.row_idx-1), relief='solid', bg= 'white', pady = 5, padx = 1)
        self.__btn_media  = Button(self.__root, text = "Mediachange", command = self.callback_mediachange)
        self.__btn_eject  = Button(self.__root, text = "Eject",       command = self.callback_eject)
        self.__btn_test   = Button(self.__root, text = "Test",        command = self.callback_test)
        
        self.__label_slot.grid(  column = 0, row = self.row_idx, sticky='nsew', pady = 1)
        self.__label_role.grid(  column = 1, row = self.row_idx, sticky='nsew', pady = 1)
        self.__label_plate.grid( column = 2, row = self.row_idx, sticky='nsew', pady = 1)
        self.__btn_media.grid(   column=  3, row = self.row_idx, sticky = 'nsew', ipadx = len("Mediachange"))
        self.__btn_eject.grid(   column=  4, row = self.row_idx, sticky = 'nsew', ipadx = len("Eject"))
        self.__btn_test.grid(    column=  5, row = self.row_idx, sticky = 'nsew', ipadx = len("Test"))


    def busy(self, unlock: bool): 
        if (unlock) is True:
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
            
        self.__busy=unlock
        self.__root.update()

    def busy_row(self, unlock: bool):
        if (unlock) is True:
            self.__label_slot.config(bg= 'white')
            self.__label_role.config(bg= 'white')
            self.__label_plate.config(bg= 'white') 
            
        else:
            self.__label_slot.config(bg= 'green')
            self.__label_role.config(bg= 'green')
            self.__label_plate.config(bg= 'green')

        self.__busy = unlock                        #cahnge busy of all objects
        self.__root.update()



   

    
    def callback_mediachange(self):        
        if (self.__busy):
            self.gui.set_btn_unlock(False)
            self.gui.busy(self.gui.get_btn_unlock)
            self.busy_row(self.gui.get_btn_unlock)

            self.gui.create_progress_window()

            thread_media = threading.Thread(target=self.mediachange)
            thread_media.start()

            self.gui.check_status_queue()
            
            self.gui.close_progress_window()

            thread_media.join()

            if self.gui.get_interrupted() is True:
                queue = Queue()
                queue.put({"busy": True})

                self.gui.reinitialize_plate_handler_window(queue)
                print("hey")
                wait_thread = threading.Thread(target=self.gui.wait_until_not_busy, args=(queue, ))
                wait_thread.start()
                print("hey")
                wait_thread.join()
            
            
            
            print(self.gui.get_btn_unlock())

            self.gui.busy(self.gui.get_btn_unlock)
            self.busy_row(self.gui.get_btn_unlock)
        else:
            print('occupied')
    
    def callback_eject(self):
        if (self.__busy):            
            self.gui.busy(False)
            self.busy_row(True)

            self.gui.create_progress_window()

            thread_eject = threading.Thread(target=self.eject)
            thread_eject.start()

            self.gui.check_status_queue()

            self.gui.close_progress_window()

            self.gui.busy(True)
            self.busy_row(False)
        else:
            print('occupied')
            
    def callback_test(self):
        if (self.__busy):
            self.gui.busy(False)
            self.busy_row(True)

            self.gui.create_progress_window()

            thread_test = threading.Thread(target=self.test)
            thread_test.start()

            self.gui.check_status_queue()

            self.gui.close_progress_window()

            self.gui.busy(True)
            self.busy_row(False)
        else:
            print('occupied')    
    
    
            
    
    def mediachange(self):
        liste_cmd = [lambda: print("1"), lambda: print("2"), lambda: print("3"), lambda: print("4"), lambda: print("5")]
        print('call mediachange')

        self.cy.execute(liste_cmd)
        
    def eject(self):
        print("call eject")
        time.sleep(2)

    def test(self):
        print("call test")
        self.cy.execute(self.cy.plate_handler.test())


#gui = GUI()
#gui.create_overview()
#gui.root.mainloop()