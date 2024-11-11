import sqlite3
from sqlite3 import IntegrityError

class DB():
    def __init__(self):
        self.conn = sqlite3.connect('C:\ProgramData\Cytomat\slots.db')
        self.cursor = self.conn.cursor()    
    """
    getter 
    """
    def get_column_names(self):
        column_names = ['SlotNumber', 'Role', 'AssignedPlatePlateId']
        return column_names

    def get_SlotNumber_data(self)-> list[list]:
        self.cursor.execute('SELECT SlotNumber, Role, AssignedPlatePlateId, Occupied FROM slots ORDER BY SlotNumber ASC')
        self.data_db = self.cursor.fetchall()
        return self.data_db
        
    def get_slots(self):
        self.cursor.execute('SELECT SlotNumber FROM slots ORDER BY SlotNumber ASC')
        data = [row[0] for row in self.cursor.fetchall()]
        return data

    def get_usable_rows(self, role):
        self.cursor.execute('SELECT SlotNumber, Role, AssignedPlatePlateId, Occupied FROM slots WHERE role = ? AND plate IS NOT NULL', (role, ))
        data = self.cursor.fetchall()
        return data
        
    def get_roled_slots(self):
        self.cursor.execute('SELECT SlotNumber FROM slots WHERE NOT role = 0 ORDER BY SlotNumber ASC')
        data = [row[0] for row in self.cursor.fetchall()]
        print(data)
        return data
    
    def get_unroled_slots(self):
        self.cursor.execute('SELECT SlotNumber FROM slots WHERE role = 0 ORDER BY SlotNumber ASC')
        data = [row[0] for row in self.cursor.fetchall()]
        print(data)
        return data
        
    def slot(self, row_idx: int)->int:
        return self.data_db[row_idx][0]
    
    def role(self, row_idx: int)->int:
        return self.data_db[row_idx][1]
    
    def plate(self, row_idx: int)->str:
        return self.data_db[row_idx][2]

    def occupied(self, row_idx: int)->int:
        return self.data_db[row_idx][3]
    
    """
    setter
    """
    def insert_new_row(self, slot, role: int = 0, plate: str = None, occupied: int = 0, current_plate_id: str = None):
        try:
            self.cursor.execute('INSERT INTO slots (SlotNumber, Role, AssignedPlatePlateId, Occupied, CurrentPlateId) VALUES (?, ?, ?, ?, ?)', (slot, role, plate, occupied, current_plate_id))
            self.conn.commit()
            
        except IntegrityError as e:
            print(e)
            
    def assigne_slot(self, slot: int):
        try:
            self.cursor.execute('INSERT INTO slots (SotNumber) VALUES (?)',(slot))
            self.conn.commit()
            
        except IntegrityError as e:
            print(e)
            
    def update_slot(self, new_slot: int, old_slot: int):
        try:
            self.cursor.execute('UPDATE slots SET SlotNumber = ? WHERE SlotNumber = ?', (new_slot, old_slot))
            self.conn.commit()
            
        except IntegrityError as e:
            print(e)
        
    def assigne_plate(self, row_idx: int, plate_id:str):
        try:    
            self.cursor.execute('UPDATE slots SET AssignedPlatePlateId = ? WHERE SlotNumber = ?', (plate_id, self.slot(row_idx)))
            self.conn.commit()
        
        except IntegrityError as e:
            print(e)
        
    def set_role(self, role: int, slot: int):
        self.cursor.execute('UPDATE slots SET Role 0 ? WHERE SlotNumber = ?', (role, slot))
        self.conn.commit()
            
    def update_occupied(self, row_idx: int, occupied: int):
        self.cursor.execute('UPDATE slots SET Occupied = ? WHERE SlotNumber = ?', (occupied, self.slot(row_idx),))
        self.conn.commit()
        
    """
    delete
    """
    def clear_entire_table(self):
        self.cursor.execute('DELETE FROM slots')
        self.conn.commit()
        
    def delete_plate(self, row_idx):
        self.cursor.execute('UPDATE slots SET AssignedPlatePlateId = ? WHERE SlotNumber = ?', (None, self.slot(row_idx),))
        self.conn.commit()
    
    def delete_row(self, slot):
        self.cursor.execute('DELETE FROM slots WHERE SlotNumber = ?', (slot, ))
        self.conn.commit()
    
    """
    rest
    """
    def is_plate_assigned(self, plate_id)->bool:
        self.cursor.execute('SELECT 1 FROM slots WHERE AssignedPlatePlateId = ?',(plate_id,))
        result = self.cursor.fetchone()
        if result:
            return True
        else:
            return False
    
    def write_log(self, plate_id: str, action: str, time_stamp):
        self.cursor.execute('INSERT INTO PlateActions (TimeStamp, PlateId, Acction) Values (?,?,?),',(time_stamp, plate_id, action,))
        self.conn.commit()