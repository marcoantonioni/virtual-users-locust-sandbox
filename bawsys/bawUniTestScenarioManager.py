"""
https://opensource.org/license/mit/
MIT License

Author: Antonioni Marco

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""

import bawsys.bawEnvironment as bawEnv
import bawsys.bawUtils as bawUtils
from bawsys.bawProcessInstanceManager import BpmProcessInstance
from bawsys.bawProcessInstanceManager import BpmProcessInstanceManager
import logging
from datetime import datetime

# states of a process instance that is not going to change anymore
_FINAL_STATES = ("Completed", "Terminated", "Failed")

class TestScenarioManager:
    """Track the process instances of a unit test scenario and decide when the scenario is over.

    The last created instance is also available as the singleton TestScenarioManager.tsMgr.

    Attributes:
        tsMgr (TestScenarioManager): Class level reference to the last created manager, None before the first instance.
        bpmEnvironment (bawEnv.BpmEnvironment): Environment of the load test.
        listOfPids (list[str]): Ids of the process instances created by the scenario.
        startedAt (datetime.datetime): Time when the manager was created.
        endedAt (datetime.datetime): Time when the scenario ended, None while running.
        startedAtISO (str): startedAt formatted as ISO 8601.
        endedAtISO (str): endedAt formatted as ISO 8601, None while running.
        timeLimitExceeded (bool): True if the scenario was ended for exceeding the maximum duration.
    """
    tsMgr = None

    def __init__(self, bawEnv : bawEnv.BpmEnvironment):
        """Create the manager, register it as the singleton instance and record the start time.

        Args:
            bawEnv (bawEnv.BpmEnvironment): Environment of the load test.
        Returns:
            None
        Raises:
            None. (only assigns attributes and reads the current time)
        """
        TestScenarioManager.tsMgr = self
        self.bpmEnvironment = bawEnv
        self.listOfPids = []
        self.startedAt = datetime.now()
        self.endedAt = None
        self.startedAtISO = bawUtils._getDateTimeISO8601(self.startedAt)
        self.endedAtISO = None
        self.timeLimitExceeded = False

    @staticmethod
    def getInstance():
        """Return the singleton instance of the manager.

        Args:
            None
        Returns:
            TestScenarioManager: The last created manager, or None if none was created yet.
        Raises:
            None. (plain class attribute access)
        """
        return TestScenarioManager.tsMgr

    def addInstance(self, processInstanceInfo: BpmProcessInstance):
        """Register a process instance created by the scenario.

        Args:
            processInstanceInfo (BpmProcessInstance): Process instance whose id (piid) is stored.
        Returns:
            None
        Raises:
            AttributeError: if processInstanceInfo is None or has no getPiid() method.
        """
        self.listOfPids.append(processInstanceInfo.getPiid())

    def pollInstances(self, bpmProcessInstanceManager : BpmProcessInstanceManager):
        """Check whether the unit test scenario is over.

        The scenario is over if the maximum number of process instances is not configured, if the maximum duration (minutes) has been exceeded, or if at least that number of instances is in a final state (Completed, Terminated, Failed). Instances states are read from the server. Exceptions raised while polling the instances are handled and logged; the scenario is then not terminated, except when the configured number of instances is not a valid integer (then True is returned).

        Args:
            bpmProcessInstanceManager (BpmProcessInstanceManager): Manager used to read the state of each process instance.
        Returns:
            bool: True if the unit test scenario must be terminated, False if it must continue.
        Raises:
            ValueError: if the configured maximum duration (BAW_UNIT_TEST_MAX_DURATION) is not an integer.
        """
        terminateUnitTest = True
        strNumProcesses = self.bpmEnvironment.getValue(bawEnv.BpmEnvironment.keyBAW_PROCESS_INSTANCES_MAX)
        if strNumProcesses != None:      
            strMaxDuration = self.bpmEnvironment.getValue(bawEnv.BpmEnvironment.keyBAW_UNIT_TEST_MAX_DURATION)
            if strMaxDuration != None:
                maxDuration = int(strMaxDuration)
                self.endedAt = datetime.now()
                deltaTime = self.endedAt - self.startedAt
                self.timeLimitExceeded = (deltaTime.total_seconds() / 60) >= maxDuration
                if self.timeLimitExceeded:
                    self.endedAtISO = bawUtils._getDateTimeISO8601(self.endedAt)
                    logging.debug("Unit test scenario exceeded the configured time limit")
                    return terminateUnitTest
            try:
                numProcesses = int(strNumProcesses)   
                terminateUnitTest = False   
                if len(self.listOfPids) >= numProcesses:
                    counter = 0
                    for pid in self.listOfPids:
                        procInstance = bpmProcessInstanceManager.getProcessInstanceByPid(self.bpmEnvironment, pid, variables=False)
                        if procInstance != None:
                            if procInstance.executionState in _FINAL_STATES:
                                counter += 1
                        else:
                            logging.error("Error getting process status for pid [%s]", pid)
                    if counter >= numProcesses:
                        self.endedAt = datetime.now()
                        self.endedAtISO = bawUtils._getDateTimeISO8601(self.endedAt)
                        terminateUnitTest = True
            except BaseException as exception:
                logging.warning(f"Exception Name: {type(exception).__name__}")
                logging.warning(f"Exception Desc: {exception}")
                logging.error("Error polling instances.")
        return terminateUnitTest