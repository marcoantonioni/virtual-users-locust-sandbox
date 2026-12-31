"""
https://opensource.org/license/mit/
MIT License

Author: Antonioni Marco

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""

# Entry point for BAW Virtual Users Tool

from locust import FastHttpUser, between, events
from locust.runners import MasterRunner
import logging
import bawsys.bawTasks as bpmTask
import bawsys.bawProcessInstanceManager as bpmPIM

import bawsys.bawEnvironment as bawEnv
import bawsys.bawUserTaskSubjects as bpmUTS
import bawsys.bawCredentialsManager as bpmCreds
import bawsys.bawExposedProcessManager as bpmExpProcs
import bawsys.bawUtils as bawUtils
from bawsys import bawSystem as bawSys
from bawsys import bawUniTestScenarioManager as bawUnitTests 
from bawsys import bawUniTestScenarioSqliteExport as sqliteExporter
from bawsys import bawUniTestScenarioAssertManager as scenarioAsserts

import gevent, time
from locust.runners import STATE_STOPPING, STATE_STOPPED, STATE_CLEANUP, WorkerRunner

bpmEnvironment : bawEnv.BpmEnvironment = bawEnv.BpmEnvironment()
bpmUserSubjects : bpmUTS.BpmUserSubjects =bpmUTS.BpmUserSubjects()
bpmExposedProcessManager : bpmExpProcs.BpmExposedProcessManager = bpmExpProcs.BpmExposedProcessManager()
bpmProcessInstanceManager : bpmPIM.BpmProcessInstanceManager = bpmPIM.BpmProcessInstanceManager()
credsMgr : bpmCreds.CredentialsManager = bpmCreds.CredentialsManager()
# dynamic payload module, set by on_locust_init
bpmDynamicModule = None

# virtual user actions accepted in BAW_VU_ACTIONS
_VALID_USER_ACTIONS = frozenset([
    bawEnv.BpmEnvironment.keyBAW_ACTION_REFRESH_TASK_LIST,
    bawEnv.BpmEnvironment.keyBAW_ACTION_CLAIM,
    bawEnv.BpmEnvironment.keyBAW_ACTION_COMPLETE,
    bawEnv.BpmEnvironment.keyBAW_ACTION_RELEASE,
    bawEnv.BpmEnvironment.keyBAW_ACTION_GETDATA,
    bawEnv.BpmEnvironment.keyBAW_ACTION_SETDATA,
    bawEnv.BpmEnvironment.keyBAW_ACTION_CREATEPROCESS
])

class IBMBusinessAutomationWorkflowUser(FastHttpUser):
    """Locust virtual user that simulates an IBM Business Automation Workflow (BAW) user.

    Each instance takes the next available credentials, runs the load test task sequence or the unit test scenario and performs the configured BAW actions (task list refresh, claim, complete, ...).

    Attributes:
        host (str): Base URL of the BAW server, a placeholder at class level and updated in on_start() from the BAW_BASE_HOST environment value.
        min_time (float): Minimum Locust wait time between tasks, in seconds (default 0.0).
        max_time (float): Maximum Locust wait time between tasks, in seconds (default 0.25).
        wait_time (Callable): Locust wait time function built with between(min_time, max_time).
        min_think_time (int): Minimum think time of the virtual user, set in on_start() from the environment (default 0).
        max_think_time (int): Maximum think time of the virtual user, set in on_start() from the environment (default 1).
        loggedIn (bool): True once the virtual user is logged in to BAW (default False).
        runningTraditional (bool): True if BAW is deployed in traditional mode, set in on_start().
        cookieTraditional (requests.cookies.RequestsCookieJar): Session cookies used in traditional mode, None until login.
        authorizationBearerToken (str): Bearer token used in Zen mode, None until login.
        userCreds (bawsys.bawCredentialsManager.UserCredentials): Credentials assigned to this virtual user, None if no more credentials were available.
        selectedUserActions (dict): Actions enabled for the virtual user (action key -> activation value), None until configureVirtualUserActions() runs.
        idleNotify (bool): True if the idle notification is enabled (default False).
        idleCounter (int): Counter of idle loops of the virtual user (default 0).
        maxIdleLoops (int): Number of interactions after which the idle notification is raised (default 0).
        verbose (bool): True if verbose output is enabled for the virtual user (default False).
        spawnedUsers (int): Class level counter of the virtual users that obtained credentials (default 0).
        tasks (list): Locust tasks of the user, set in the constructor to the load test task sequence or to the unit test scenario.
    """

    #----------------------------------------
    # locust vars

    # to avoid --host in launch parmas, will be updated in 'on_start' method
    host = "https://www.ibm.com/products/business-automation-workflow"

    # locust wait time
    min_time : float = 0.0
    max_time : float = 0.25
    wait_time = between(min_time, max_time)

    #----------------------------------------
    # BAW user vars
    min_think_time : int = 0
    max_think_time : int = 1  
    loggedIn : bool = False
    runningTraditional = False
    cookieTraditional = None
    authorizationBearerToken : str = None    
    userCreds : bpmCreds.UserCredentials = None
    selectedUserActions = None
    idleNotify = False
    idleCounter = 0
    maxIdleLoops = 0
    verbose = False
    spawnedUsers = 0

    def __init__(self, environment):
        """Initialize the virtual user and assign it the next available credentials.

        The task set depends on the BAW_RUN_MODE environment value: the unit test scenario is used when the run mode is not empty and not 'load_test', otherwise the load test task sequence is used. If no more credentials are available a warning is logged, the environment is flagged as ended and the Locust runner is asked to quit; otherwise the class level spawnedUsers counter is incremented.

        Args:
            environment (locust.env.Environment): The Locust environment the user belongs to.
        Returns:
            None
        Raises:
            AttributeError: if no more credentials are available and environment.runner is None.
        """
        super().__init__(environment)

        # to awoid warnings during startup, _dummyTask removed by bawTasks.SequenceOfBpmTasks
        self.tasks = [self._dummyTask]

        strRunMode = bpmEnvironment.getValue(bawEnv.BpmEnvironment.keyBAW_RUN_MODE)
        if strRunMode == None or strRunMode == "" or strRunMode.lower() == "load_test":
            self.tasks = [ bpmTask.SequenceOfBpmTasks ]
        else:
            self.tasks = [ bpmTask.UnitTestScenario ]

        self.userCreds = credsMgr.getNextUserCredentials()
        if self.userCreds == None:
            logging.warning("Warning, credentials limit set to [%d], no more credentials available, next virtual users will not start.", IBMBusinessAutomationWorkflowUser.spawnedUsers)
            environment.reached_end = True
            environment.runner.quit()        
        else:
            IBMBusinessAutomationWorkflowUser.spawnedUsers += 1

    # used to avoid unuseful warning from Locust startup
    def _dummyTask(self):
        """Placeholder task used only to avoid the Locust startup warning about users without tasks.

        It logs a warning and is replaced in the constructor by the real tasks.

        Args:
            None
        Returns:
            None
        Raises:
            None. (it only writes a log message)
        """
        logging.warning("_dummyTask")

    #----------------------------------------
    # user functions

    def getDynamicModule(self):
        """Return the dynamic payload manager module loaded at Locust initialization.

        Args:
            None
        Returns:
            module: The payload manager module, or None if it was not loaded yet or loading failed.
        Raises:
            None. (it only returns a module level variable)
        """
        return bpmDynamicModule

    def _payload(self, subject, preExistPayload = None):
        """Build the payload for a task subject using the dynamic payload manager module.

        Args:
            subject (str): The task subject text, for example 'Start-ProcessName' to start a process instance.
            preExistPayload (dict): Optional data of the task used as starting payload, None if not available.
        Returns:
            dict: The value returned by the payload manager buildPayloadForSubject(), a dict with keys 'jsonObject' (the payload) and 'thinkTime' (think time of the subject, -1 for the global think time).
        Raises:
            AttributeError: if the dynamic payload manager module has not been loaded (it is None).
            Exception: any exception raised by the buildPayloadForSubject() function of the dynamic module.
        """
        return bpmDynamicModule.buildPayloadForSubject(subject, preExistPayload)

    def getEnvValue(self, key):
        """Return a value of the BAW environment configuration.

        Args:
            key (str): The configuration key to read.
        Returns:
            str: The configuration value (without quotes), or None if the key is not configured.
        Raises:
            None. (a missing key is returned as None)
        """
        return bpmEnvironment.getValue(key)

    def getEnvironment(self):
        """Return the BAW environment object shared by all virtual users.

        Args:
            None
        Returns:
            bawsys.bawEnvironment.BpmEnvironment: The module level BAW environment object.
        Raises:
            None. (it only returns a module level variable)
        """
        return bpmEnvironment
    
    def getExposedProcessManager(self):
        """Return the exposed process manager shared by all virtual users.

        Args:
            None
        Returns:
            bawsys.bawExposedProcessManager.BpmExposedProcessManager: The module level exposed process manager.
        Raises:
            None. (it only returns a module level variable)
        """
        return bpmExposedProcessManager

    def context(self):
        """Return the context of the virtual user, used to identify it.

        Args:
            None
        Returns:
            dict: A dict with the key 'username' set to the user name of the virtual user.
        Raises:
            AttributeError: if the virtual user has no credentials (userCreds is None).
        """
        return {"username": self.userCreds.getName()}

    def isSubjectForUser(self, taskSubjectText):
        """Check if the given task subject text matches one of the subjects assigned to the virtual user.

        The subjects of the user are read from the user subjects dictionary, a user not present in the dictionary has no subjects. Each subject is compared with the task subject using the isMatchingTaskSubject() function of the dynamic payload manager module.

        Args:
            taskSubjectText (str): The task subject text to check.
        Returns:
            bool: True if the taskSubjectText matches a subject of the user, False otherwise (also when the subjects dictionary is not loaded).
        Raises:
            AttributeError: if the user has no credentials (userCreds is None) or the dynamic payload manager module is not loaded, when the subjects dictionary is available.
            Exception: any exception raised by the isMatchingTaskSubject() function of the dynamic module.
        """
        dictionary = bpmUserSubjects.getDictionary()
        if dictionary is None:
            return False
        # userId not in dictionary: no subjects for this user
        for t in dictionary.get(self.userCreds.getName(), []):
            if bpmDynamicModule.isMatchingTaskSubject(taskSubjectText, t) != -1:
                return True
        return False
    
    def getPIM(self):
        """Return the process instance manager shared by all virtual users.

        Args:
            None
        Returns:
            bawsys.bawProcessInstanceManager.BpmProcessInstanceManager: The module level process instance manager.
        Raises:
            None. (it only returns a module level variable)
        """
        return bpmProcessInstanceManager
    
    def getEPM(self):
        """Return the exposed process manager shared by all virtual users.

        Args:
            None
        Returns:
            bawsys.bawExposedProcessManager.BpmExposedProcessManager: The module level exposed process manager.
        Raises:
            None. (it only returns a module level variable)
        """
        return bpmExposedProcessManager
    
    def configureVirtualUserActions(self):
        """Configure the virtual user actions, only once for the user.

        The login action is always activated, the other actions are read from the comma separated BAW_VU_ACTIONS environment value; unknown actions are ignored. If BAW_VU_ACTIONS is not configured an error is logged and the Locust runner is asked to quit.

        Args:
            None
        Returns:
            None
        Raises:
            AttributeError: if BAW_VU_ACTIONS is not configured and self.environment.runner is None.
        """
        if self.selectedUserActions == None:
            self.selectedUserActions = dict()
            self.selectedUserActions[bawEnv.BpmEnvironment.keyBAW_ACTION_LOGIN] = bawEnv.BpmEnvironment.keyBAW_ACTION_ACTIVATED
            setOfActions = bpmEnvironment.getValue(bawEnv.BpmEnvironment.keyBAW_VU_ACTIONS)
            if setOfActions != None:
                actions = setOfActions.split(",")
                for act in actions:
                    action = act.strip().upper()
                    if action in _VALID_USER_ACTIONS:
                        self.selectedUserActions[action] = bawEnv.BpmEnvironment.keyBAW_ACTION_ACTIVATED
            else:
                # abort run
                logging.error("Error BAW_VU_ACTIONS parameter is not configured correctly !")
                self.environment.runner.quit()
                
    def setIdleMode(self):
        """Set the idle notification mode of the virtual user from the environment configuration.

        The idle notification is enabled when the idle notify value is 'true' (case insensitive); the number of interactions after which to notify is read as an integer. An invalid number is handled by logging an error and asking the Locust runner to quit.

        Args:
            None
        Returns:
            None
        Raises:
            AttributeError: if the number of interactions is not a valid integer and self.environment.runner is None.
        """
        strNotify : str = bpmEnvironment.getValue(bawEnv.BpmEnvironment.keyBAW_VU_IDLE_NOTIFY)
        strMaxInterctions : str = bpmEnvironment.getValue(bawEnv.BpmEnvironment.keyBAW_VU_IDLE_NOTIFY_AFTER_NUM_INTERACTIONS)
        if strNotify != None:
            if strNotify.lower() == "true":
                self.idleNotify = True
                if strMaxInterctions != None:
                    try:
                        self.maxIdleLoops = int(strMaxInterctions)
                    except ValueError:
                        # abort run
                        logging.error("Error in IDLE parameters !")
                        self.environment.runner.quit()

    #----------------------------------------
    # for each virtual user

    def on_start(self):
        """Locust hook called when the virtual user starts.

        It reads the host, the think times, the idle mode, the actions, the BAW deployment type (traditional or not) and the verbose flag from the environment.

        Args:
            None
        Returns:
            None: The return value of the parent on_start() method.
        Raises:
            TypeError: if the BAW_VU_THINK_TIME_MIN or BAW_VU_THINK_TIME_MAX value is not configured (None).
            ValueError: if the think time values are not valid integers.
            AttributeError: if the virtual user has no credentials (userCreds is None).
        """
        self.host = bawUtils.removeSlash(bpmEnvironment.getValue(bawEnv.BpmEnvironment.keyBAW_BASE_HOST), False)
        self.min_think_time = int(bpmEnvironment.getValue(bawEnv.BpmEnvironment.keyBAW_VU_THINK_TIME_MIN))
        self.max_think_time = int(bpmEnvironment.getValue(bawEnv.BpmEnvironment.keyBAW_VU_THINK_TIME_MAX))
        self.setIdleMode()
        self.configureVirtualUserActions()
        self.runningTraditional = bawSys._isBawTraditional(bpmEnvironment)

        strVerbose : str = bpmEnvironment.getValue(bawEnv.BpmEnvironment.keyBAW_VU_VERBOSE)
        if strVerbose != None:
            self.verbose = strVerbose.lower() == "true"

        # TSM

        logging.debug("User %s is starting... ", self.userCreds.getName())

        return super().on_start()
    
    def on_stop(self):
        """Locust hook called when the virtual user stops.

        It logs the name of the user, if credentials were assigned, and then calls the parent on_stop() method.

        Args:
            None
        Returns:
            None: The return value of the parent on_stop() method.
        Raises:
            None. (only a log message is written before the parent method is called)
        """
        if self.userCreds != None:
            logging.debug("MyUser %s is stopping... ", self.userCreds.getName())
        return super().on_stop()

#----------------------------------------
# global events managers

@events.init_command_line_parser.add_listener
def _(parser):
    """Add the BAW custom arguments to the Locust command line parser.

    The added arguments are --BAW_ENV, --BAW_USERS, --BAW_TASK_SUBJECTS and --BAW_USER_TASK_SUBJECTS, they can also be set with the LOCUST_BAW_* environment variables and are shown in the web UI. Registered as listener of the Locust init_command_line_parser event.

    Args:
        parser (configargparse.ArgumentParser): The Locust parser to add the arguments to.
    Returns:
        None
    Raises:
        argparse.ArgumentError: if one of the arguments is already defined in the parser.
        TypeError: if the parser does not support the env_var or include_in_web_ui options.
    """
    parser.add_argument("--BAW_ENV", type=str, env_var="LOCUST_BAW_ENV", include_in_web_ui=True, default="", help="ok")
    parser.add_argument("--BAW_USERS", type=str, env_var="LOCUST_BAW_USERS", include_in_web_ui=True, default="", help="ok")
    parser.add_argument("--BAW_TASK_SUBJECTS", type=str, env_var="LOCUST_BAW_TASK_SUBJECTS", include_in_web_ui=True, default="", help="ok")
    parser.add_argument("--BAW_USER_TASK_SUBJECTS", type=str, env_var="LOCUST_BAW_USER_TASK_SUBJECTS", include_in_web_ui=True, default="", help="ok")

@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    """Log the BAW configuration at the start of a run.

    Registered as listener of the Locust test_start event.

    Args:
        environment (locust.env.Environment): The Locust environment, its parsed_options holds the BAW_ENV and BAW_USERS values.
        **kwargs (dict): Additional keyword arguments sent by the event, not used.
    Returns:
        None
    Raises:
        AttributeError: if the parsed options do not contain BAW_ENV or BAW_USERS.
    """
    logging.info("A 'BAW Virtual User Tool' run is starting, configured with")
    logging.info("  BAW_ENV [%s]", environment.parsed_options.BAW_ENV)
    logging.info("  BAW_USERS [%s]", environment.parsed_options.BAW_USERS)

@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    """Log that a BAW test is ending.

    Registered as listener of the Locust test_stop event.

    Args:
        environment (locust.env.Environment): The Locust environment, not used.
        **kwargs (dict): Additional keyword arguments sent by the event, not used.
    Returns:
        None
    Raises:
        None. (it only writes a log message)
    """
    logging.info("A BAW test is ending")

@events.init.add_listener
def on_locust_init(environment, **kwargs):
    """Initialize the BAW environment when Locust starts.

    Registered as listener of the Locust init event. It checks the mandatory BAW_ENV, BAW_USERS, BAW_TASK_SUBJECTS and BAW_USER_TASK_SUBJECTS parameters (the runner is asked to quit if one is missing), loads the environment, the credentials, the user task subjects dictionary and the exposed processes, imports the dynamic payload manager module into the global bpmDynamicModule, sets the maximum number of process instances and, on master and standalone nodes only, spawns the greenlet running unitTestInstancesExporter(). Every exception is handled and logged.

    Args:
        environment (locust.env.Environment): The Locust environment, its parsed_options holds the BAW parameters.
        **kwargs (dict): Additional keyword arguments sent by the event, not used.
    Returns:
        None
    Raises:
        None. (all exceptions, including BaseException subclasses, are caught and logged)
    """
    try:
        if isinstance(environment.runner, MasterRunner):
            logging.debug("Running on master node")
        else:
            logging.debug("Running on a worker or standalone node")

        #----------------------------------------
        # setup environment and users
        _fullPathBawEnv = environment.parsed_options.BAW_ENV
        _fullPathBawUsers = environment.parsed_options.BAW_USERS
        _fullPathBawTaskSubjects = environment.parsed_options.BAW_TASK_SUBJECTS
        _fullPathBawUserTaskSubjects = environment.parsed_options.BAW_USER_TASK_SUBJECTS
        if not (_fullPathBawEnv and _fullPathBawUsers and _fullPathBawTaskSubjects and _fullPathBawUserTaskSubjects):
            logging.error("ERROR missed one or more mandatory environment variables, BAW_ENV[%s] BAW_USERS[%s] BAW_TASK_SUBJECTS[%s] BAW_USER_TASK_SUBJECTS[%s]", _fullPathBawEnv, _fullPathBawUsers, _fullPathBawTaskSubjects, _fullPathBawUserTaskSubjects)
            environment.runner.quit()
        else:
            logging.debug("Setup BAW environment with BAW_ENV[%s] BAW_USERS[%s] BAW_TASK_SUBJECTS[%s] BAW_USER_TASK_SUBJECTS[%s]", _fullPathBawEnv, _fullPathBawUsers, _fullPathBawTaskSubjects, _fullPathBawUserTaskSubjects)

            # read properties
            bpmEnvironment.loadEnvironment(_fullPathBawEnv)
            bpmEnvironment.dumpValues()

            # read credentials
            credsMgr.setupCredentials(_fullPathBawUsers, bpmEnvironment)

            # read user tasks dictionary
            taskSubjects = bpmUTS.setupTaskSubjects(_fullPathBawTaskSubjects)
            userTaskSubjects = bpmUTS.setupUserTaskSubjects(_fullPathBawUserTaskSubjects)
            userSubjectsDictionary = bpmUTS.createUserSubjectsDictionary(userTaskSubjects, taskSubjects)
            bpmUserSubjects.setDictionary(userSubjectsDictionary)
            bpmExposedProcessManager.LoadProcessInstancesInfos(bpmEnvironment, environment)

            logging.debug("User Subjects Dictionary %s", userSubjectsDictionary)
            logging.info("*** BAW EXPOSED PROCESSES in Application [%s] Acronym [%s] Snapshot [%s] Tip [%s]", bpmExposedProcessManager.getAppName(), bpmExposedProcessManager.getAppAcronym(), bpmExposedProcessManager.getSnapshotName(), bpmExposedProcessManager.isTip())
            
            for key in bpmExposedProcessManager.getKeys():
                processInfo : bpmExpProcs.BpmExposedProcessInfo = bpmExposedProcessManager.getProcessInfos(key)
                if processInfo != None:
                    logging.info("Process [%s]", processInfo.getAppProcessName())
                else:
                    logging.info("!!! object with key[%s] not found", key)
                
            if bpmExposedProcessManager.hasExposedProcesses() == False:
                if bawUtils.isUnitTestRun(bpmEnvironment):
                    logging.error("!!! ERROR, no exposed processes for this configuration, cannot run unit test !!!")
                    environment.runner.quit()
                else:
                    logging.info("!!! WARNING, no exposed processes for this configuration, cannot create new process instances !!!")
            logging.info("***********************")


            dynamicPLM : str = bpmEnvironment.getValue(bpmEnvironment.keyBAW_PAYLOAD_MANAGER)
            global bpmDynamicModule
            try:
                bpmDynamicModule = bawUtils.import_module(dynamicPLM)
            except (ImportError, ModuleNotFoundError, AttributeError):
                logging.error("ERROR module not found [%s]", dynamicPLM)
                environment.runner.quit()

            bpmProcessInstanceManager.setupMaxInstances(bpmEnvironment)

            # only run this on master & standalone
            if not isinstance(environment.runner, WorkerRunner):
                gevent.spawn(unitTestInstancesExporter, environment)

    except BaseException as exception:
        logging.warning(f"Exception Name: {type(exception).__name__}")
        logging.warning(f"Exception Desc: {exception}")
        logging.error("Error in on_locust_init.")


@events.quitting.add_listener
def on_locust_quitting(environment, **kwargs):
    """Log that Locust is quitting.

    Registered as listener of the Locust quitting event.

    Args:
        environment (locust.env.Environment): The Locust environment, not used.
        **kwargs (dict): Additional keyword arguments sent by the event, not used.
    Returns:
        None
    Raises:
        None. (it only writes a log message)
    """
    logging.debug("Quitting now...")
    return

@events.quit.add_listener
def on_locust_quit(**kwargs):
    """Log that the Locust process has quit.

    Registered as listener of the Locust quit event.

    Args:
        **kwargs (dict): Keyword arguments sent by the event, not used.
    Returns:
        None
    Raises:
        None. (it only writes a log message)
    """
    logging.debug("Quit.")
    return

def unitTestInstancesExporter(environment):
    """Wait for the end of the unit test scenario and export the data of its process instances.

    Meant to run in a greenlet. After an initial delay of 15 seconds it returns immediately if no unit test scenario is running; otherwise it polls the scenario every 5 seconds until the runner is stopping. When the scenario is complete (or its time limit is exceeded) it stops the virtual users, reads the process instances by pid, writes them to the output file and, if configured, to the SQLite database and runs the asserts manager, then clears the statistics and quits the runner. Errors writing the output are logged, any other Exception is logged as well.

    Args:
        environment (locust.env.Environment): The Locust environment, used to read the runner state and to stop and quit the runner.
    Returns:
        None
    Raises:
        None. (all Exception subclasses are caught and logged; BaseException subclasses such as gevent.GreenletExit are not caught)
    """
    try:
        time.sleep(15)
        scenarioMgr : bawUnitTests.TestScenarioManager = bawUnitTests.TestScenarioManager.getInstance()
        # if not running unit test
        if scenarioMgr is None:
            logging.debug("Not unit testing")
            return

        while environment.runner.state not in [STATE_STOPPING, STATE_STOPPED, STATE_CLEANUP]:
            # export & save instances
            if scenarioMgr.pollInstances(bpmProcessInstanceManager):
                completionCause = "all instances completed"
                if scenarioMgr.timeLimitExceeded:
                    completionCause = "time limit exceeded and some instances may be in active state"
                logging.info("Terminating unit test scenario, %s, stopping all virtual users.", completionCause)
                logging.info("Unit test scenario started at %s, ended at %s.", scenarioMgr.startedAtISO, scenarioMgr.endedAtISO)

                # termina esecuzione virtual users
                environment.runner.stop()

                logging.info("Exporting data of test scenario, wait...")

                listOfPids = scenarioMgr.listOfPids
                listOfInstances = bpmProcessInstanceManager.exportProcessInstancesDataByPid( bpmEnvironment=bpmEnvironment, listOfPids=listOfPids)
                ouputName = bpmEnvironment.getValue(bpmEnvironment.keyBAW_UNIT_TEST_OUT_FILE_NAME)

                intTimeExceeded = 1 if scenarioMgr.timeLimitExceeded else 0
                assertsMgrName = bpmEnvironment.getValue(bpmEnvironment.keyBAW_UNIT_TEST_ASSERTS_MANAGER) or ""
                try:
                    bawUtils._writeOutScenarioInstances(listOfInstances, ouputName, scenarioMgr.startedAtISO, scenarioMgr.endedAtISO, len(listOfInstances), intTimeExceeded, assertsMgrName)
                    logging.info("Unit test data of [%d] process instances written to file [%s]", len(listOfInstances), ouputName)

                    useSqlite = bpmEnvironment.getValue(bpmEnvironment.keyBAW_UNIT_TEST_OUT_USE_DB)
                    if useSqlite != None and useSqlite.lower() == "true":
                        dbName = bpmEnvironment.getValue(bpmEnvironment.keyBAW_UNIT_TEST_OUT_SQLITEDB_NAME)
                        sqLiteExporter : sqliteExporter.TestScenarioSqliteExporter = sqliteExporter.TestScenarioSqliteExporter(dbName)
                        sqLiteExporter.createDbAndSchema()
                        sqLiteExporter.setScenarioInfos(scenarioMgr.startedAtISO, scenarioMgr.endedAtISO, len(listOfInstances), intTimeExceeded, assertsMgrName)
                        sqLiteExporter.addScenario(listOfInstances)
                        logging.info("Unit test data of [%d] process instances written to db [%s]", len(listOfInstances), dbName)
                        bpmDynamicModuleAsserts = bawUtils.setupAssertsManagerModule(bpmEnvironment)
                        assertsMgr : scenarioAsserts.ScenarioAssertsManager = scenarioAsserts.ScenarioAssertsManager(bpmEnvironment, bpmDynamicModuleAsserts)
                        assertsMgr.executeAsserts()

                except Exception as exception:
                    logging.warning(f"Exception Name: {type(exception).__name__}")
                    logging.warning(f"Exception Desc: {exception}")
                    logging.error("Error writing unit test process instance data")
                logging.info("Unit test scenario terminated")
                # elimina statistiche e termina esecuzione
                environment.stats.clear_all()
                environment.runner.quit()
                return

            time.sleep(5)
    except Exception:
        logging.error("Error running unitTestInstancesExporter")
