import sys
import subprocess

from cytomat import status
#sys.path.insert(0,"C:\\labhub\\Repos\\smartlab-network\\open-cytomat-plus\\src")
sys.path.insert(1,"C:\\labhub\\Repos\\smartlab-network\\open-cytomat\\src")
from cytomat.cytomat import Cytomat
from cytomat.status import OverviewStatus
from.status_queue import StatusQueue
from .plate_handler_plus import PlateHandlerPlus
from typing import Union
#from ws_barcode_scanner import BarcodeScanner
#from .cytomat_gui_v2 import GUI
import time


#current firmware settings: left stack 1-21, right stack 22-42
class CytomatPlus(Cytomat):
    
    plate_handler: PlateHandlerPlus
    __status_queue: StatusQueue
    
    def __init__(self, serial_port: str):
        super().__init__(serial_port)
        self.plate_handler = PlateHandlerPlus(self._Cytomat__serial_port)
        self.__interrupted = False
        self.execute_error = None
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

        for command in command_list:
            self.wait_until_not_busy(timeout, poll_interval)
            try:
                command()
                self.wait_until_not_busy(timeout, poll_interval)
            except Exception as e:
                return e

    def run_foc(self, plate: str, _timeout: int =180):
        cmd_l = f'C:\\labhub\\Import\\FOC48.bat {plate}'
        try:
            process = subprocess.run(cmd_l, timeout=_timeout, shell = True)
            print("done")
        except subprocess.TimeoutExpired:
            print(" timeout expired")

    def read_barcode(self):
        self.scanner.query_for_codes()

    def get_status(self):
        return self.overview_status