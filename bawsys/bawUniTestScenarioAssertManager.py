"""
https://opensource.org/license/mit/
MIT License

Author: Antonioni Marco

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""

from bawsys import bawEnvironment as bpmEnv
from bawsys import bawUtils as bawUtils
from bawsys import bawUniTestScenarioAsserter as scenAsserter
from bawsys import bawUniTestScenarioSqliteExport as sqlite
import json, logging, os

class ScenarioAssertsManager:
    """Run the user defined assertions on the process instances stored by a unit test scenario.

    Attributes:
        bpmEnvironment (bawEnv.BpmEnvironment): Environment providing the SQLite database name and the output file name.
        dynamicAM (module): Dynamically loaded assertions module that exposes executeAsserts(asserter, listOfInstances); None if no assertions manager is configured.
    """

    def __init__(self, bpmEnvironment : bpmEnv.BpmEnvironment, bpmDynamicModuleAsserts):
        """Create the manager.

        Args:
            bpmEnvironment (bawEnv.BpmEnvironment): Environment of the load test.
            bpmDynamicModuleAsserts (module): Dynamically loaded module exposing executeAsserts(asserter, listOfInstances); None to disable the assertions.
        Returns:
            None
        Raises:
            None. (only assigns attributes)
        """
        self.bpmEnvironment = bpmEnvironment
        self.dynamicAM = bpmDynamicModuleAsserts


    def executeAsserts(self):
        """Execute the user defined assertions on the process instances read from the SQLite database.

        If an assertions module is configured, the process instances are read from the database, the module's executeAsserts() is called with a ScenarioAsserter and the result is logged. When all the assertions pass, the failures file (output file name + '.failures') is removed if present; otherwise the failures file is written with the analyzed instances and the failed assertions. Any exception raised while running or reporting the assertions (including BaseException) is handled and logged as error.

        Args:
            None
        Returns:
            bool: True if the assertions were executed and some of them failed (failures file written), False if all the assertions passed, if no assertions module is configured or if an exception was handled while running them.
        Raises:
            TypeError: if the output file name (BAW_UNIT_TEST_OUT_FILE_NAME) is not configured, since '.failures' cannot be appended to None.
        """
        executed = False
        if self.dynamicAM != None:
            dbName = self.bpmEnvironment.getValue(self.bpmEnvironment.keyBAW_UNIT_TEST_OUT_SQLITEDB_NAME)
            failuresName = self.bpmEnvironment.getValue(self.bpmEnvironment.keyBAW_UNIT_TEST_OUT_FILE_NAME)+".failures"
            dbMgr : sqlite.TestScenarioSqliteExporter = sqlite.TestScenarioSqliteExporter(dbName)
            listOfInstances = dbMgr.queryAll()
            if listOfInstances == None:
                listOfInstances = []
            # crea asserter
            asserter = scenAsserter.ScenarioAsserter(self.bpmEnvironment)
            logging.info("Now running unit tests...")
            try:
                self.dynamicAM.executeAsserts(asserter, listOfInstances)
                if len(asserter.failures) == 0:
                    try:
                        os.remove(failuresName)
                    except OSError:
                        pass
                    logging.info("Unit tests completed successfully !")                    
                else:
                    # predisporre out su file                    
                    with open(failuresName, 'w') as f:
                        print("\nUnit tests failed at "+bawUtils._getDateTimeISO8601()+" !!!\n\n",
                                "==============================\n",
                                "Process instances analyzed:", 
                                len(listOfInstances), "\n", 
                                "==============================\n",
                                json.dumps(listOfInstances, indent=2), 
                                "\n\n",
                                "==============================\n",
                                "Failed assertions:", 
                                len(asserter.failures), "\n", 
                                "==============================\n",
                                json.dumps(asserter.failures, indent=2),"\n\n", file=f)

                    logging.info("Unit tests failed ! For details see file %s", failuresName)
                    executed = True                
            except BaseException as exception:
                logging.warning(f"Exception Name: {type(exception).__name__}")
                logging.warning(f"Exception Desc: {exception}")
                logging.error("ERROR, exception catched during assertions !!!")
        return executed


