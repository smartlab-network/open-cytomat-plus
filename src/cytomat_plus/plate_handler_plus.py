from ast import Raise
from operator import invert
import sys
import time
import os
sys.path.insert(1,"C:\\labhub\\Repos\\smartlab-network\\open-cytomat\\src")
from cytomat.plate_handler import PlateHandler
from cytomat.status import OverviewStatus
from cytomat.serial_port import SerialPort
from cytomat import parameters
from cytomat.utils import ConvertSteps as CS

class PlateHandlerPlus(PlateHandler):

    def __init__(self, serial_port: SerialPort) -> None:
        super().__init__(serial_port)
        self.lid_holder_slot = parameters.lid_holder_slot
        self.pipet_station_slot = parameters.pipet_station_slot
        self.max_steps_shovel = parameters.max_steps_shovel
              
    def move_x_to_slot(self, slot: int) -> OverviewStatus:
        """time
        Move along to the given slot (only moves along the x axis)

        Parameters
        ----------
        slot
            The target slot
        """
        return self._PlateHandler__serial_port.issue_action_command(f"ll:xp {slot:03}")
    
    def leave_lid_at_holder(self) -> list[OverviewStatus]:
        if parameters.lid_holder_slot != None:
            command_list: list[OverviewStatus]
            command_list = [
                            lambda: self.rotate_handler_to_slot(self.lid_holder_slot),
                            lambda: self.move_x_to_slot(self.lid_holder_slot),
                            lambda: self.move_handler_above_slot_height(self.lid_holder_slot),
                            lambda: self.extend_shovel(),
                            lambda: self.run_height_in_relative_mm(-15),
                            lambda: time.sleep(2),
                            lambda: self.retract_shovel(),
                            lambda: self.reset_handler_position()]
            return command_list
        else:
            return print("Cup holder not initialized, missing arg type int at the initialisation of Object type CytomatPlus") 
    
    def get_lid_from_holder(self)-> list[OverviewStatus]:
        if parameters.lid_holder_slot != None:
            command_list: list[OverviewStatus]
            command_list = [
                            lambda: self.rotate_handler_to_slot(self.lid_holder_slot),
                            lambda: self.move_x_to_slot(self.lid_holder_slot),
                            lambda: self.move_handler_below_slot_height(self.lid_holder_slot),
                            lambda: self.extend_shovel(),
                            lambda: self.run_height_in_relative_mm(15),
                            lambda: time.sleep(2),
                            lambda: self.retract_shovel()]
            return command_list


    def pipet_station(self, rows: int, distance_mm: float, start_mm: float) -> list[OverviewStatus]:
        if (rows * distance_mm) + start_mm > CS.steps_to_mm_shovel( self.max_steps_shovel ):
            raise ValueError("The parameters are ot compatible with the Plate handler")
            
        command_list: list[OverviewStatus]
        command_list = [
            lambda: self.rotate_handler_to_slot(self.pipet_station_slot),
            lambda: self.move_x_to_slot(self.pipet_station_slot),
            lambda: self.move_handler_below_slot_height(self.pipet_station_slot),
            lambda: self.run_shovel_in_relative_mm(start_mm)        
        ]
        for i in range(rows):
            command_list.append(lambda: time.sleep(0.5))
            command_list.append(lambda: self.run_shovel_in_relative_mm(distance_mm))
            command_list.append(lambda: time.sleep(0.5))
            command_list.append(lambda: self.run_height_in_relative_mm(15))
            command_list.append(lambda: time.sleep(0.5))
            command_list.append(lambda: self.run_height_in_relative_mm(-15))
            command_list.append(lambda: time.sleep(0.5))
            
        command_list.append(lambda: self.retract_shovel())
        return command_list
    
    def do_media_change_from_slot(self, slot: int):
        command_list: list[OverviewStatus]
        command_list = [
            lambda: self.move_plate_from_slot_to_handler(slot),
            lambda: self.leave_lid_at_holder(),
            lambda: self.pipet_station(),
            lambda: self.get_lid_from_holder(),
            lambda: self.move_plate_from_handler_to_slot(slot)
        ]
        return command_list


    def get_plate_do_messurement_bring_bag_plate(self, slot_a: int, slot_b:int) -> list[OverviewStatus]:
        command_list :list[OverviewStatus]
        command_list = [
            lambda: self.move_plate_from_slot_to_handler(slot_a),
            lambda: self.move_plate_from_handler_to_slot(slot_b),
            lambda: self.foc_cmd(),
            lambda: self.move_plate_from_slot_to_handler(slot_b),
            lambda: self.move_plate_from_handler_to_slot(slot_a)
            ]
        return command_list

    def get_plate_do_messurement_bring_bag_plate_inverted(self, slot_a: int, slot_b:int)->list[OverviewStatus]:
            command_list = [
                lambda: self.move_plate_from_slot_to_handler(slot_a),
                lambda: self.move_plate_from_handler_to_slot(slot_b),
                lambda: time.sleep(0.1),
                lambda: self.move_plate_from_slot_to_handler(slot_b),
                lambda: self.move_plate_from_handler_to_slot(slot_a)
                ]
            return command_list


    def move_plate_from_slot_a_to_slot_b(self, slot_a: int, slot_b:int):
        command_list :list[OverviewStatus]
        command_list = [
        lambda: self.move_plate_from_slot_to_handler(slot_a),
        lambda: self.move_plate_from_handler_to_slot(slot_b)]

        return command_list


    def foc_cmd(self):
        command_list = list[OverviewStatus]
        command_list = [
            lambda: os.system(r'C:\labhub\Import\FOC48.bat')]
        return command_list 

    def test(self) -> list[OverviewStatus]:
        command_list: list[OverviewStatus]
        command_list = [
            lambda: self.open_transfer_door(),
            lambda: self.close_transfer_door()]
        return command_list
    
    def test2(self, slot: int)-> list[OverviewStatus]:
        print(slot)
        command_list: list[OverviewStatus]


        command_list = [
            lambda: self.rotate_handler_to_slot(slot),
            lambda: self.move_handler_below_slot_height(slot)]
        return command_list


    def test3(self) -> list[OverviewStatus]:
        command_list: list[OverviewStatus]
        command_list = [
            lambda: print(1),
            lambda: print(2),
            lambda: print(3),
            lambda: print(4),
            lambda: print(5),
            lambda: print(6)]

        return command_list

    def test3_inverted(self):
            command_list = [
                lambda: print(6),
                lambda: print(5),
                lambda: print(4),
                lambda: print(3),
                lambda: print(2),
                lambda: print(1)]

            return command_list
