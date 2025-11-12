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

def get_variables_and_parameters(data):
    parameters = []
    variables = []
    for j in range(1, len(data[0])):
        variable = False
        pivot_year = data[1][0]
        pivot = None
        for i in range(1, len(data)):
            if data[i][0] == pivot_year:
                pivot = data[i][j]
            else:
                if pivot != data[i][j]:
                    variable = True
        if variable or data[0][j] == "value":
            variables.append(data[0][j])
        else:
            parameters.append(data[0][j])

    return parameters, variables

def sqlite_to_excel(db_path, excel_path):
    conn = sqlite3.connect(db_path)

    tables = pd.read_sql_query("SELECT name FROM sqlite_master WHERE type='table';", conn)

    with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
        for table_name in tables['name']:
            df = pd.read_sql_query(f"SELECT * FROM {table_name}", conn)
            data = [df.keys().tolist()] + df.values.tolist()

            if data[0][0] == "year":

                parameters, variables = get_variables_and_parameters(data)
                if not variables:
                    print(f"no variables in {table_name}")

                new_data = []
                for p in parameters:
                    new_data.append([p])
                new_data.append([data[0][0]])
                new_data.append([data[1][0]])

                i = 2
                while data[i-1][0] + 1 == data[i][0] and i < len(data):
                    new_data.append([data[i][0]])
                    i += 1

                k = 0
                for i in range(1, len(data)):
                    if not isinstance(data[i-1][0], int) or data[i][0] != data[i-1][0] + 1:
                        k = 0
                        new_data[len(parameters)].extend(variables)
                    for j in range(1, len(data[0])):
                        if k == 0 and data[0][j] in parameters:
                            idx = parameters.index(data[0][j])
                            for _ in variables:
                                new_data[idx].append(data[i][j])
                        elif data[0][j] in variables:
                            new_data[len(parameters) + 1 + k].append(data[i][j])
                    k += 1

                data = new_data

            df = pd.DataFrame(data)
            df.to_excel(writer, sheet_name=table_name[:31], index=False, header=False)

    conn.close()
    print(f"Data successfully exported to {excel_path}")


if __name__ == "__main__":
    excel_file_path = "optiGOB-template.xlsx"
    output_excel = "output.xlsx"
    sqlite_db_path = "database/optigob.db"

    # excel_to_sqlite(excel_file_path, sqlite_db_path)
    sqlite_to_excel(sqlite_db_path, output_excel)
