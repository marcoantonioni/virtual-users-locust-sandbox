import os, json, sqlite3

TABLE_BAW_PROCESS_INSTANCES = '''
    CREATE TABLE BAW_PROCESS_INSTANCES (
        PID            TEXT    PRIMARY KEY UNIQUE NOT NULL,
        NAME           TEXT    NOT NULL,
        DATA           JSON    NOT NULL
    );
    '''

INSERT_PROCESS_INSTANCE = '''
    INSERT INTO BAW_PROCESS_INSTANCES (PID, NAME, DATA) VALUES (?, ?, ?);
    '''

SELECT_PROCESS_INSTANCE = '''
    SELECT PID, NAME, JSON_EXTRACT(DATA, '$.name'), JSON_EXTRACT(DATA, '$.age') FROM BAW_PROCESS_INSTANCES;
    '''

DELETE_PROCESS_INSTANCES = """
    DELETE FROM BAW_PROCESS_INSTANCES;
    """

def createDbAndSchema(dbName):
    """Create the SQLite database and the BAW_PROCESS_INSTANCES table, or empty the table if the database already exists.

    Progress messages are printed on the console.

    Args:
        dbName (str): The path of the SQLite database file.
    Returns:
        None
    Raises:
        sqlite3.Error: If the database cannot be opened, or the table cannot be created or emptied.
    """
    isNew = not os.path.exists(dbName)
    conn = sqlite3.connect(dbName)
    cursor = conn.cursor()
    if isNew:
        print("Opened database successfully");
        cursor.execute(TABLE_BAW_PROCESS_INSTANCES)
        conn.commit()
        print("Table created successfully")
        print(TABLE_BAW_PROCESS_INSTANCES)
    else:
        cursor.execute(DELETE_PROCESS_INSTANCES)
        conn.commit()
    conn.close()

def addRecord(dbName, pid, name, jsObj):
    """Insert a process instance record into the BAW_PROCESS_INSTANCES table.

    Progress messages are printed on the console.

    Args:
        dbName (str): The path of the SQLite database file.
        pid (str): The process instance id (primary key, must be unique).
        name (str): The name of the process instance.
        jsObj (dict | str): The JSON data of the instance; a dict is serialized with json.dumps, any other value is stored as is.
    Returns:
        None
    Raises:
        sqlite3.Error: If the database cannot be opened or the insert fails (e.g. sqlite3.IntegrityError for a duplicate pid).
        TypeError: If jsObj is a dict that is not JSON serializable.
    """
    data = jsObj
    if type(data) == dict:
        data = json.dumps(jsObj)

    conn = sqlite3.connect(dbName)
    cursor = conn.cursor()
    print("Opened database successfully");

    count = cursor.execute(INSERT_PROCESS_INSTANCE, (pid, name, data))
    conn.commit()
    print("Row inserted successfully", count)

    conn.close()

def queryAll(dbName):
    """Print all the records of the BAW_PROCESS_INSTANCES table.

    For each row the PID, the NAME and the "name" and "age" fields extracted from the JSON data are printed on the console.

    Args:
        dbName (str): The path of the SQLite database file.
    Returns:
        None
    Raises:
        sqlite3.Error: If the database cannot be opened or the query fails (e.g. the table does not exist).
    """
    conn = sqlite3.connect(dbName)
    cursor = conn.cursor()
    cursor.execute(SELECT_PROCESS_INSTANCE)
    records = cursor.fetchall()
    print("Total rows are:  ", len(records))
    print("Printing each row")
    row : tuple = None
    for row in records:
        #print(type(row), row)
        print("PID: ", row[0])
        print("NAME: ", row[1])
        print("name: ", row[2])
        print("age: ", row[3])
        print()
    conn.close()

#-----------------------------

#---------------------
dbName = 'test1.db'
createDbAndSchema(dbName)

for i in range(5):
    addRecord(dbName, str(i), 'Proc'+str(i), {'name':'Marco'+str(i), 'age': 59})

queryAll(dbName)

