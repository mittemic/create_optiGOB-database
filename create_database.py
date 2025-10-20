import os
import sqlite3
import pandas as pd
import csv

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
            if data[i][j] is None or data[i][j] == '':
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
                        target_value = target_value = data[i+steps][j]
                        base_value = target_value

                for k in range(steps):
                    data[i+k][j] = base_value + (k+1) / (steps+1) * (target_value - base_value)

    return data

def create_table(table_name, csv_path, csv_file):
    print(f"Importing '{csv_file}' into table '{table_name}'...")

    with open(csv_path, newline='') as f:
        reader = csv.reader(f)
        data = list(reader)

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
    variable_list = a = [[] for _ in range(len(variable_title_list))]
    parameter_list = [[] for _ in range(len(parameter_name_list))]

    j = 1
    while j < len(data[0]):
        for i in range(indices['year'] + 1, len(data)):
            years.append(int(data[i][0]))
            p = 0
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

def create_protein_content(csv_path, csv_file):
    table_name = "protein_content"

    print(f"Importing '{csv_file}' into table '{table_name}'...")

    with open(csv_path, newline='') as f:
        reader = csv.reader(f)
        data = list(reader)

    types = []
    conversions = []
    for i in range(1, len(data)):
        types.append(data[i][0])
        conversions.append(data[i][1])

    d = {'type': types, 'conversion': conversions}
    df = pd.DataFrame(data=d)
    return df

def csvs_to_sqlite(csv_folder, sqlite_db_path):
    """
    Reads all CSV files in a folder and stores them as separate tables
    in a single SQLite database file.

    Parameters:
        csv_folder (str): Path to the folder containing CSV files.
        sqlite_db_path (str): Path to the SQLite database file to create or update.
    """
    # Connect (or create) the SQLite database
    conn = sqlite3.connect(sqlite_db_path)
    cursor = conn.cursor()

    # List all CSV files in the folder
    csv_files = [f for f in os.listdir(csv_folder) if f.lower().endswith(".csv")]

    if not csv_files:
        print("No CSV files found in the folder.")
        return

    for csv_file in csv_files:
        table_name = os.path.splitext(csv_file)[0]  # Use filename (without extension) as table name
        csv_path = os.path.join(csv_folder, csv_file)

        if "protein_content" in csv_file.lower():
            df = create_protein_content(csv_path, csv_file)
        else:
            df = create_table(table_name, csv_path, csv_file)

        df.to_sql(table_name, conn, if_exists='replace', index=False)

    # Commit changes and close
    conn.commit()
    conn.close()
    print(f"\nAll CSV files imported successfully into '{sqlite_db_path}'.")


if __name__ == "__main__":
    # Example usage:
    csv_folder = "csv_files"
    sqlite_db_path = "database/optigob.db"

    csvs_to_sqlite(csv_folder, sqlite_db_path)