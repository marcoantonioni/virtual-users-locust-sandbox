"""
https://opensource.org/license/mit/
MIT License

Author: Antonioni Marco

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""

import logging, os, json, sqlite3
from contextlib import closing

class TestScenarioSqliteExporter:
    """Store and read the unit test scenario data in a SQLite database.

    The database has the tables BAW_PROCESS_INSTANCES (PID, DATA as JSON) and BAW_UNIT_TEST_SCENARIO (scenario summary). Errors on the public methods are logged instead of being raised.

    Attributes:
        dbName (str): Path of the SQLite database file.
        stmtCreateTableProcessInstances (str): SQL that creates the process instances table.
        stmtCreateTableUnitTestScenario (str): SQL that creates the scenario summary table.
        stmtInsertObject (str): SQL that inserts a process instance.
        stmtInsertInfos (str): SQL that inserts the scenario summary.
        stmtQueryAllObjects (str): SQL that reads all the process instances.
        stmtDeleteAll (str): SQL that deletes all the process instances.
    """

    stmtCreateTableProcessInstances = """
        CREATE TABLE BAW_PROCESS_INSTANCES (
            PID     TEXT    PRIMARY KEY UNIQUE NOT NULL,
            DATA    JSON    NOT NULL
        );
    """

    stmtCreateTableUnitTestScenario = """
        CREATE TABLE BAW_UNIT_TEST_SCENARIO (
            STARTED_AT          TEXT    NOT NULL,
            ENDED_AT            TEXT    NOT NULL,
            NUM_INSTANCES       INTEGER NOT NULL,
            TIME_LIMIT_EXCEEDED INTEGER NOT NULL,
            ASSERTS_MGR         TEXT    NOT NULL
        );
    """

    stmtInsertObject = """
        INSERT INTO BAW_PROCESS_INSTANCES (PID, DATA) VALUES (?, ?);
    """
    
    stmtInsertInfos = """
        INSERT INTO BAW_UNIT_TEST_SCENARIO (STARTED_AT, ENDED_AT, NUM_INSTANCES, TIME_LIMIT_EXCEEDED, ASSERTS_MGR) VALUES (?, ?, ?, ?, ?);
    """

    stmtQueryAllObjects = """
        SELECT PID, JSON_EXTRACT(DATA, '$') FROM BAW_PROCESS_INSTANCES;
    """

    stmtDeleteAll = """
        DELETE FROM BAW_PROCESS_INSTANCES;
    """

    def __init__(self, dbName : str):
        """Create the exporter for a database file.

        Args:
            dbName (str): Path of the SQLite database file.
        Returns:
            None
        Raises:
            None. (only assigns an attribute; the database is not opened)
        """
        self.dbName = dbName

    def _logError(self, where: str, exception: BaseException):
        """Log an exception raised by a database operation.

        Args:
            where (str): Name of the operation that failed.
            exception (BaseException): The exception to log.
        Returns:
            None
        Raises:
            None. (only logging calls)
        """
        logging.warning(f"Exception Name: {type(exception).__name__}")
        logging.warning(f"Exception Desc: {exception}")
        logging.error(f"ERROR TestScenarioSqliteExporter, {where}")

    def createDbAndSchema(self):
        """Create a new database file with the schema, deleting any existing file.

        All exceptions (file removal, sqlite3.Error) are handled and logged.

        Args:
            None
        Returns:
            None
        Raises:
            None. (all exceptions are caught and logged)
        """
        try:
            if os.path.exists(self.dbName):
                os.remove(self.dbName)
            with closing(sqlite3.connect(self.dbName)) as conn:
                with conn:
                    conn.execute(self.stmtCreateTableProcessInstances)
                    conn.execute(self.stmtCreateTableUnitTestScenario)
        except Exception as exception:
            self._logError("createDbAndSchema", exception)

    def setScenarioInfos(self, startedAt: str, endedAt: str, numInstances: int, timeLimitExceeded: int, assertManager: str):
        """Store the summary of the unit test scenario in the database.

        All exceptions (e.g. sqlite3.Error) are handled and logged.

        Args:
            startedAt (str): Start time of the scenario, ISO 8601.
            endedAt (str): End time of the scenario, ISO 8601.
            numInstances (int): Number of process instances of the scenario.
            timeLimitExceeded (int): 1 if the scenario exceeded its time limit, 0 otherwise.
            assertManager (str): Name of the assertions manager used.
        Returns:
            None
        Raises:
            None. (all exceptions are caught and logged)
        """
        try:
            with closing(sqlite3.connect(self.dbName)) as conn:
                with conn:
                    conn.execute(self.stmtInsertInfos, (startedAt, endedAt, numInstances, timeLimitExceeded, assertManager))
        except Exception as exception:
            self._logError("setScenarioInfos", exception)

    def _insertRecords(self, records):
        """Insert process instance records into the database with a single connection and commit.

        Args:
            records (list[tuple]): Tuples (pid, jsonData) with the process instance id and its JSON serialization.
        Returns:
            None
        Raises:
            sqlite3.Error: if the database cannot be opened or the insert fails (e.g. missing table, duplicated PID).
            TypeError: if records is not iterable.
        """
        with closing(sqlite3.connect(self.dbName)) as conn:
            with conn:
                conn.executemany(self.stmtInsertObject, records)

    def addRecord(self, jsObj):
        """Store a single process instance, given as a dictionary, in the database.

        A value that is not a dictionary is logged as error and ignored; exceptions (e.g. missing 'processId' key, sqlite3.Error, serialization errors) are handled and logged.

        Args:
            jsObj (dict): Process instance data; the key 'processId' is used as primary key.
        Returns:
            None
        Raises:
            None. (all exceptions are caught and logged)
        """
        if isinstance(jsObj, dict):
            try:
                self._insertRecords([(jsObj['processId'], json.dumps(jsObj))])
            except Exception as exception:
                self._logError("addRecord", exception)
        else:
            logging.error("ERROR TestScenarioSqliteExporter, addRecord, not a json object")

    def addScenario(self, listOfObjs):
        """Store a list of process instances in the database with a single transaction.

        Each instance is saved as JSON with the keys processName, processId, state and variables. Database errors are handled and logged, but errors while building the records are not.

        Args:
            listOfObjs (list): Process instance objects (e.g. BpmExecProcessInstance) with the attributes bpdName, piid, executionState and variables.
        Returns:
            None
        Raises:
            AttributeError: if an item lacks one of the expected attributes.
            TypeError: if listOfObjs is not iterable or an item variables value is not JSON serializable.
            ValueError: if an item variables value contains circular references.
        """
        records = []
        for item in listOfObjs:
            instance = {
                "processName": item.bpdName,
                "processId": item.piid,
                "state": item.executionState,
                "variables": item.variables
            }
            records.append((instance["processId"], json.dumps(instance)))
        try:
            self._insertRecords(records)
        except Exception as exception:
            self._logError("addScenario", exception)

    def queryAll(self):
        """Read all the process instances stored in the database.

        Exceptions (e.g. sqlite3.Error, JSON decoding errors) are handled and logged; the instances read before the error are returned.

        Args:
            None
        Returns:
            list[dict]: The process instances (processName, processId, state, variables); empty if there are none or if an error occurred.
        Raises:
            None. (all exceptions are caught and logged)
        """
        instances = []
        try:
            with closing(sqlite3.connect(self.dbName)) as conn:
                for row in conn.execute(self.stmtQueryAllObjects):
                    instances.append(json.loads(row[1]))
        except Exception as exception:
            self._logError("queryAll", exception)
        return instances
