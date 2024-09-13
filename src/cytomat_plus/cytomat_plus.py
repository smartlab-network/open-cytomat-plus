import sys
import threading
#sys.path.insert(0,"C:\\labhub\\Repos\\smartlab-network\\open-cytomat-plus\\src")
sys.path.insert(1,"C:\\labhub\\Repos\\smartlab-network\\open-cytomat\\src")
from inspect import signature
from cytomat.cytomat import Cytomat
from cytomat.status import OverviewStatus
from .plate_handler_plus import PlateHandlerPlus
from queue import Queue
from typing import Union
from ws_barcode_scanner import BarcodeScanner
#from .cytomat_gui_v2 import GUI
import time


#current firmware settings: left stack 1-21, right stack 22-42
class CytomatPlus(Cytomat):
    
    plate_handler: PlateHandlerPlus
    
    def __init__(self, serial_port: str):
        super().__init__(serial_port)
        self.plate_handler = PlateHandlerPlus(self._Cytomat__serial_port)
        self.__status_queue = Queue()
        self.__status_queue.put({"interrupted": False, "updated": False})
        self.__interrupted = False
        self.__queue_updated = False
        self.__mutex = threading.Lock()
        #self.scanner = BarcodeScanner("COM3")

    def wait_until_not_busy(self, timeout:float  = 10, poll_intervall: float = 0.05):
        status = self.overview_status
        max_time = timeout
        start_time = time.time()
        while status.busy:
            if (time.time()-start_time) >= max_time:
                raise TimeoutError(f"Device still busy after {max_time} seconds")
            time.sleep(poll_intervall)
            status = self.overview_status
                 
            
    def execute(self, command_list: Union[list[OverviewStatus], OverviewStatus], timeout: float = 10, poll_interval: float = 0.5)-> OverviewStatus:
        if not isinstance(command_list, list):
            command_list = [command_list]



        for idx, command in enumerate(command_list):

            status = self.get_status_from_status_queue()

            if status.get("interrupted") is True:
                self.interrupt()
            else:
                self.update_queue({"current_idx": idx, "total": len(command_list), "current_cmd": command.__name__, "updated": True})
                time.sleep(2)
                self.wait_until_not_busy(timeout, poll_interval)
                command()
                self.wait_until_not_busy(timeout, poll_interval)

        self.update_queue(None)


    def interrupt(self):
        raise InterruptedError("The Cytomat has been Interrupted")

    def update_queue(self, *args):
        for arg in args:
            self.__status_queue.put(arg)

    def get_queue_updated(self):
        return self.__queue_updated

    def get_status_queue(self):
        return self.__status_queue

    def get_status(self):
        status = self.overview_status
        return status

    def get_status_from_status_queue(self):             #gets queue items and clears it without blocking
        return self.__status_queue.get_nowait()

    def set_interrupted(self, status_bool):
        self.__interrupted = status_bool

    def get_interrupted(self):
        return self.__interrupted
    
    def read_barcode(self):
        self.scanner.query_for_codes()

    def get_mutex(self):
        return self.__mutex
    

