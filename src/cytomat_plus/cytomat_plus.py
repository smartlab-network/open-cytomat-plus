import sys
sys.path.insert(0,"C:\\labhub\\Repos\\smartlab-network\\open-cytomat-plus_\\src")
sys.path.insert(1,"C:\\labhub\\Repos\\smartlab-network\\open-cytomat\\src")
from cytomat.cytomat import Cytomat
from cytomat.status import OverviewStatus
from cytomat_plus.plate_handler_plus import PlateHandlerPlus
from typing import Optional
from typing import Union
import time


#current firmware settings: left stack 1-21, right stack 22-42
class CytomatPlus(Cytomat):
    
    plate_handler: PlateHandlerPlus
    
    def __init__(self, serial_port: str):
        super().__init__(serial_port)
        self.plate_handler = PlateHandlerPlus(self._Cytomat__serial_port)
        
    def test(self):
        pass
    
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