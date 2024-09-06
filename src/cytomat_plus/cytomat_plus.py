from stat import FILE_ATTRIBUTE_NORMAL
import sys
#sys.path.insert(0,"C:\\labhub\\Repos\\smartlab-network\\open-cytomat-plus\\src")
sys.path.insert(1,"C:\\labhub\\Repos\\smartlab-network\\open-cytomat\\src")
from inspect import signature
from cytomat.cytomat import Cytomat
from cytomat.status import OverviewStatus
from .plate_handler_plus import PlateHandlerPlus
from typing import Optional
from typing import Union
from ws_barcode_scanner import BarcodeScanner
import time


#current firmware settings: left stack 1-21, right stack 22-42
class CytomatPlus(Cytomat):
    
    plate_handler: PlateHandlerPlus
    
    def __init__(self, serial_port: str):
        super().__init__(serial_port)
        self.plate_handler = PlateHandlerPlus(self._Cytomat__serial_port)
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
                                    
    def execute(self,command_list: Union[list[OverviewStatus], OverviewStatus], timeout: float = 10, poll_interval: float = 0.5)-> OverviewStatus:
        if not isinstance(command_list, list):
            command_list = [command_list]
        
        for command in command_list:
            self.wait_until_not_busy(timeout, poll_interval)
            #time.sleep(5)
            command()
            self.wait_until_not_busy(timeout, poll_interval)
        status = self.overview_status
        return status
    
    def read_barcode(self):
        self.scanner.query_for_codes()
        
    def command_3(self,slot):
        print(slot)
        sig = signature(self.execute_command)
        print(str(sig))
    

