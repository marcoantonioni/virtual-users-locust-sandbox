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
        self.dbName = dbName
        
    @staticmethod
    def _logException(exception, context: str):
        logging.warning(f"Exception Name: {type(exception).__name__}")
        logging.warning(f"Exception Desc: {exception}")
        logging.error("ERROR TestScenarioSqliteExporter, %s", context)

    def createDbAndSchema(self):
        try:
            if os.path.exists(self.dbName):
                os.remove(self.dbName)
            with closing(sqlite3.connect(self.dbName)) as conn:
                cursor = conn.cursor()
                cursor.execute(self.stmtCreateTableProcessInstances)
                cursor.execute(self.stmtCreateTableUnitTestScenario)
                conn.commit()
        except Exception as exception:
            self._logException(exception, "createDbAndSchema")

    def setScenarioInfos(self, startedAt: str, endedAt: str, numInstances: int, timeLimitExceeded: int, assertManager: str):
        try:
            with closing(sqlite3.connect(self.dbName)) as conn:
                conn.execute(self.stmtInsertInfos, (startedAt, endedAt, numInstances, timeLimitExceeded, assertManager))
                conn.commit()
        except Exception as exception:
            self._logException(exception, "setScenarioInfos")

    def _insertRecord(self, conn, jsObj):
        if isinstance(jsObj, dict):
            try:
                conn.execute(self.stmtInsertObject, (jsObj['processId'], json.dumps(jsObj)))
            except Exception as exception:
                self._logException(exception, "addRecord")
        else:
            logging.error("ERROR TestScenarioSqliteExporter, addRecord, not a json object")

    def addRecord(self, jsObj):
        try:
            with closing(sqlite3.connect(self.dbName)) as conn:
                self._insertRecord(conn, jsObj)
                conn.commit()
        except Exception as exception:
            self._logException(exception, "addRecord")

    def addScenario(self, listOfObjs):
        # one connection and one transaction for all the instances
        try:
            with closing(sqlite3.connect(self.dbName)) as conn:
                for item in listOfObjs:
                    instance = {}
                    instance["processName"] = item.bpdName
                    instance["processId"] = item.piid 
                    instance["state"] = item.executionState
                    instance["variables"] = item.variables
                    self._insertRecord(conn, instance)
                conn.commit()
        except Exception as exception:
            self._logException(exception, "addScenario")

    def queryAll(self):
        instances = []
        try:
            with closing(sqlite3.connect(self.dbName)) as conn:
                cursor = conn.cursor()
                cursor.execute(self.stmtQueryAllObjects)
                for row in cursor.fetchall():
                    instances.append(json.loads(row[1]))
        except Exception as exception:
            self._logException(exception, "queryAll")
        return instances
