import sqlite3

class DB():
    def __init__(self):
        self.conn = sqlite3.connect('C:\Labhub\Repos\smartlab-network\open-cytomat-plus\slots.db')
        self.cursor = self.conn.cursor()         

    def get_column_names(self):
        column_names = ["SlotNumber", "Role", "AssignedPlatePlateId"]
        
        return column_names

    def get_SlotNumber_data(self)-> list[list]:
        self.cursor.execute('SELECT SlotNumber, Role, AssignedPlatePlateId, Occupied FROM slots ORDER BY SlotNumber ASC')
        self.data_db = self.cursor.fetchall()
        return self.data_db

    def slot(self, row_idx: int)->int:
        return self.data_db[row_idx][0]
    
    def role(self, row_idx: int)->int:
        return self.data_db[row_idx][1]
    
    def plate(self, row_idx: int)->str:
        return self.data_db[row_idx][2]

    def occupied(self, row_idx: int)->int:
        return self.data_db[row_idx][3]

    def update_slot(self, row_idx: int):
        pass

    def assigne_plate(self, row_idx: int, plate_id:str):
        self.cursor.execute("UPDATE slots SET AssignedPlatePlateId = ? WHERE SlotNumber = ?", (plate_id, self.slot(row_idx)))
        self.conn.commit()

    def delete_plate(self, row_idx):
        self.cursor.execute("UPDATE slots SET AssignedPlatePlateId = ? WHERE SlotNumber = ?", (None, self.slot(row_idx),))
        self.conn.commit()

    def check_if_plate_is_in(self, plate_id)->bool:
        self.cursor.execute("SELECT 1 FROM slots WHERE AssignedPlatePlateId = ?",(plate_id,))

        result = self.cursor.fetchone()
        if result:
            return True
        else:
            return False

    def update_occupied(self, row_idx: int, occupied: int):
        self.cursor.execute("UPDATE slots SET Occupied = ? WHERE SlotNumber = ?", (occupied, self.slot(row_idx),))
        self.conn.commit()

    def write_log(self, plate_id: str, action: str, time_stamp):
        self.cursor.execute("INSERT INTO PlateActions (TimeStamp, PlateId, Acction) Values (?,?,?),",(time_stamp, plate_id, action,))
        self.conn.commit()