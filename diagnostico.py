import openpyxl

def inspeccionar_excel(archivo):
    wb = openpyxl.load_workbook(archivo, data_only=True)
    print(f"Inspeccionando: {archivo}\n")
    
    for sheet in wb.worksheets:
        # Buscamos la fila donde aparece la palabra "Description" o "Item"
        # que suele ser el encabezado donde empiezan los datos
        for row in range(1, 20): # Revisamos las primeras 20 filas
            for col in range(1, 5):
                val = sheet.cell(row=row, column=col).value
                if val and "description" in str(val).lower():
                    print(f"Pestaña: '{sheet.title}' -> Encabezado encontrado en fila {row}")
                    break
        else:
            print(f"Pestaña: '{sheet.title}' -> No encontré encabezado (Revisar manualmente)")

inspeccionar_excel("data/0-Hato Rincon HAP 83012(CL-3-6-26).xlsx") # Pon aquí el nombre real de tu archivo