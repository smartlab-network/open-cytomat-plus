from queue import Empty, Queue
from threading import Lock
import time 

class StatusQueue():
    __status_queue: Queue

    def __init__(self):
        self.__status_queue = Queue()
        #Generall form of the Queue dictionary 
        self.mutex = Lock()

        self.status_dict_init = {   "interrupted": False,
                                    "updated": False,
                                    "done": False,
                                    "pause": False,
                                    "current_idx": 0,   
                                    "total": 0 ,
                                    "current_cmd":"",
                                    "mother_function": None,
                                    "inversive_funktion": None}
        
        self.__status_queue.put(self.status_dict_init.copy())

    def update_status_queue(self,   interrupted: bool = None,
                                    updated: bool = None,
                                    done: bool = None,
                                    pause: bool = None,
                                    current_idx: int = None,
                                    total: int = None,
                                    current_cmd: str = None,
                                    mother_function = None,
                                    inversive_function = None):
        
        #Setting a lock, so only one thread at the time can manipulate the Queue 
        with self.mutex:
            status = self.__status_queue.get_nowait()
            for key, value in locals().items():
                if value is not None:
                    status[key] = value

            self.__status_queue.put_nowait(status)

    def get_status_queue(self):
        return self.__status_queue
    
    def get_content(self)->dict:
        with self.mutex:
            status = self.__status_queue.get_nowait()
            self.__status_queue.put_nowait(status)
        return status

    def set_initial_queue_conditions(self):
        self.update_status_queue(self.status_dict_init.copy())

    def status_queue_empty(self):
        if self.__status_queue.empty():
            return True
        else:
            return False