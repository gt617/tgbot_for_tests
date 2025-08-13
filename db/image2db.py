from openpyxl import load_workbook
import sqlite3

wb = load_workbook('data.xlsx')
ws = wb.active

conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()
cursor.execute('''
CREATE TABLE IF NOT EXISTS images(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    article TEXT,
    name TEXT,
    image_data BLOB,
    UNIQUE(article)
)
''')

for img in ws._images:
    if hasattr(img, 'anchor') and hasattr(img.anchor, '_from'):
        row = img.anchor._from.row + 1 
        col = img.anchor._from.col + 1
        cell_ref = ws.cell(row=row, column=col-1).value
        
        img_data = img._data()
        associated_text = ws.cell(row=row, column=col + 1).value if col > 1 else None
        
        cursor.execute(
            "INSERT INTO images (article, image_data, name) VALUES (?, ?, ?)",
            (cell_ref, img_data, associated_text)
        )

cursor.execute('CREATE INDEX IF NOT EXISTS idx_article ON images(article)')
cursor.execute('CREATE INDEX IF NOT EXISTS idx_name ON images(name)')
conn.commit()
conn.close()
print("Готово!")