import sqlite3
import pandas as pd
import math

def complete_data(data, year_idx):

    for i in range(year_idx + 1, len(data)):
        for j in range(len(data[0])):
            if j == 0:
                data[i][j] = int(data[i][j])
            else:
                try:
                    data[i][j] = float(data[i][j])
                except:
                    pass

    i = year_idx + 2
    while i < len(data):
        if data[i][0] != data[i-1][0] + 1:
            missing_year = data[i-1][0] + 1
            new_entry = [missing_year]
            while len(new_entry) < len(data[i]):
                new_entry.append(None)
            data.insert(i, new_entry)
        else:
            i += 1

    for j in range(1, len(data[0])):
        for i in range(year_idx + 1, len(data)):
            if data[i][j] is None or data[i][j] == '' or math.isnan(data[i][j]):
                steps = 1
                while i + steps < len(data) and (data[i+steps][j] is None or data[i+steps][j] == ''):
                    steps += 1

                if isinstance(data[i-1][j], (int, float)):
                    base_value = data[i-1][j]
                    if i + steps == len(data):
                        target_value = base_value
                    else:
                        target_value = data[i+steps][j]
                else:
                    if i + steps == len(data):
                        print("something went wrong filling in data!")
                        base_value = 0
                        target_value = 0
                    else:
                        target_value = data[i+steps][j]
                        base_value = target_value

                for k in range(steps):
                    data[i+k][j] = base_value + (k+1) / (steps+1) * (target_value - base_value)

    return data

def create_table(data): #table_name, csv_path, csv_file):
    indices = {}
    for i in range(10):
        indices.update({data[i][0].lower() : i})
        if data[i][0] == "year":
            break
    parameter_name_list = list(indices.keys())
    if 'year' in parameter_name_list:
        parameter_name_list.remove('year')

    variable_title_list = [data[indices['year']][1]]
    while variable_title_list[0] != data[indices['year']][1 + len(variable_title_list)]:
        variable_title_list.append(data[indices['year']][1 + len(variable_title_list)])

    data = complete_data(data, indices['year'])

    years = []
    variable_list = [[] for _ in range(len(variable_title_list))]
    parameter_list = [[] for _ in range(len(parameter_name_list))]

    j = 1
    while j < len(data[0]):
        for i in range(indices['year'] + 1, len(data)):
            years.append(int(data[i][0]))
            for p in range(len(parameter_name_list)):
                param_value = data[indices[parameter_name_list[p]]][j]
                if param_value != '':
                    parameter_list[p].append(param_value)
                else:
                    for k in range(len(variable_title_list)):
                        param_value = data[indices[parameter_name_list[p]]][j+k]
                        if param_value != '':
                            parameter_list[p].append(param_value)
                            break
            for k in range(len(variable_title_list)):
                variable_list[k].append(data[i][j+k])
        j += len(variable_title_list)

    d = {'year': years}
    for p in range(len(parameter_name_list)):
        d.update({parameter_name_list[p]: parameter_list[p]})
    for v in range(len(variable_title_list)):
        d.update({variable_title_list[v]: variable_list[v]})
    df = pd.DataFrame(data=d)
    return df

def create_protein_content(data):
    types = []
    conversions = []
    for i in range(1, len(data)):
        types.append(data[i][0])
        conversions.append(data[i][1])

    d = {'type': types, 'conversion': conversions}
    df = pd.DataFrame(data=d)
    return df

def excel_to_sqlite(excel_path, sqlite_db_path):
    conn = sqlite3.connect(sqlite_db_path)

    xls_sheets = pd.ExcelFile(excel_path).sheet_names
    for sheet in xls_sheets:
        data = pd.read_excel(excel_path, sheet_name=sheet, header=None).values.tolist()
        for i in range(len(data)):
            for j in range(len(data[i])):
                if isinstance(data[i][j], float) and math.isnan(data[i][j]):
                    data[i][j] = ""

        print(f"Importing '{sheet}'...")

        if sheet == "protein_content":
            df = create_protein_content(data)
        else:
            df = create_table(data)

        df.to_sql(sheet, conn, if_exists='replace', index=False)

    conn.commit()
    conn.close()
    print(f"\nAll Excel sheets imported successfully into '{sqlite_db_path}'.")

if __name__ == "__main__":
    # Example usage:
    excel_file_path = "optiGOB-template.xlsx"
    sqlite_db_path = "database/optigob.db"

    excel_to_sqlite(excel_file_path, sqlite_db_path)

