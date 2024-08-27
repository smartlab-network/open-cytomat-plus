import sys 
import sqlite3
from tkinter import *
sys.path.insert(0,"C:\\labhub\\Repos\\smartlab-network\\open-cytomat-plus_ex\\src")


root = Tk()
root.title('Cytomat plate gui')



conn = sqlite3.connect('C:\labhub\Repos\smartlab-network\open-cytomat-plus_ex\src\cytomat_plus\example.db')
cursor = conn.cursor()


cursor.execute(""" CREATE TABLE IF NOT EXISTS plates (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,               
                    age INTEGER NOT NULL
                    )""")

cursor.execute('INSERT INTO users')

conn.commit()

root.mainloop()