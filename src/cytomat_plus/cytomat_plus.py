import sys
import threading

from cytomat import status
#sys.path.insert(0,"C:\\labhub\\Repos\\smartlab-network\\open-cytomat-plus\\src")
sys.path.insert(1,"C:\\labhub\\Repos\\smartlab-network\\open-cytomat\\src")
from inspect import signature
from cytomat.cytomat import Cytomat
from cytomat.status import OverviewStatus
from.status_queue import StatusQueue
from .plate_handler_plus import PlateHandlerPlus
from queue import Queue, Empty
from typing import Union
#from ws_barcode_scanner import BarcodeScanner
#from .cytomat_gui_v2 import GUI
import time


#current firmware settings: left stack 1-21, right stack 22-42
class CytomatPlus(Cytomat):
    
    plate_handler: PlateHandlerPlus
    __status_queue: StatusQueue
    
    def __init__(self, serial_port: str, status_queue):
        super().__init__(serial_port)
        self.plate_handler = PlateHandlerPlus(self._Cytomat__serial_port)
        self.__interrupted = False
        self.__status_queue = status_queue
        print("cytomat")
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
                  
    """
    Queue Dictionary: {"current_idx": int, "total": int, "current_cmd": str, "updated": bool, "interrupted": bool, "Done?": bool}
    """
    def execute(self, command_list: Union[list[OverviewStatus], OverviewStatus], timeout: float = 30, poll_interval: float = 0.5)-> OverviewStatus:
        if not isinstance(command_list, list):
            command_list = [command_list]

        for idx, command in enumerate(command_list):
            #TODO write error handling
            try:
                status = self.__status_queue.get_content()
                print( f"52: the status is: {status}")
            except Empty:
                print("status is Empty")
                return
            #GUI acction: when the pause button is pressed, in the progress window, the pause flag is set to True, untill a new Button is Pressed in the Interrupt window
            if status.get("pause") is True:
                self.wait_for_queue_to_update()
                #The opptions are continue, reverse and initialize, in the 2. and 3. case "interrupt"is set to True
                if self.__status_queue.get_content().get("interrupted") is True:
                    print("63: execute, state: interrupted = True")
                    return
 
            self.wait_until_not_busy(timeout, poll_interval)
            self.__status_queue.update_status_queue(updated = True, current_idx = idx, total = len(command_list), current_cmd = command.__name__)
            command()
            self.wait_until_not_busy(timeout, poll_interval)

            time.sleep(2)

        self.__status_queue.update_status_queue(done = True)

    def wait_for_queue_to_update(self):
        while self.__status_queue.get_content().get('pause') is True:
            time.sleep(0.1)
            print("waiting")

    def interrupt(self, status):
        print("interrupted") 

    def set_interrupted(self, status_bool):
        self.__interrupted = status_bool

    def get_interrupted(self):
        return self.__interrupted
    
    def read_barcode(self):
        self.scanner.query_for_codes()

    def get_status(self):
        return self.overview_status
