"""
https://opensource.org/license/mit/
MIT License

Author: Antonioni Marco

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""

import logging, json, random, time
from urllib.parse import quote
from locust import task, SequentialTaskSet
from bawsys.bawProcessInstanceManager import BpmProcessInstance as bpmPI
from bawsys import bawEnvironment as bpmEnv
from bawsys import bawSystem as bawSys 
from bawsys import bawRestResponseManager as responseMgr 
from bawsys import bawUtils as bawUtils 
from bawsys import bawUniTestScenarioManager as bawTSM
from requests.cookies import cookiejar_from_dict

class SequenceOfBpmTasks(SequentialTaskSet):
    """Locust SequentialTaskSet implementing the BAW virtual user workflow.

    Attributes:
        isUnitTest (bool): True when running as part of a unit-test scenario (default False).
        tasks (list): Ordered list of Locust task methods executed by this task set.
    """

    def __init__(self, *args, **kwargs):
        """Initialize the sequential task set and default isUnitTest to False.

        Args:
            *args (tuple): Positional arguments forwarded to SequentialTaskSet.__init__.
            **kwargs (dict): Keyword arguments forwarded to SequentialTaskSet.__init__.
        Returns:
            None
        Raises:
            TypeError: if SequentialTaskSet.__init__ receives invalid arguments.
        """
        super().__init__(*args, **kwargs)

        # unit test scenario
        self.isUnitTest = False

    #==========================================================
    # Supporting functions
    #==========================================================

    def forceLogin(self):
        """Reset the user's authentication state and trigger bawLogin().

        Args:
            None
        Returns:
            None
        Raises:
            requests.exceptions.RequestException: on network errors during login.
            ValueError: if a Zen login response is not valid JSON or think-time bounds are invalid.
            KeyError: if a Zen login response lacks expected token keys.
            AttributeError: if self.user lacks expected attributes.
        """
        self.user.loggedIn = False
        self.user.cookieTraditional = None
        self.user.authorizationBearerToken = None
        self.bawLogin()

    def isActionEnabled(self, key):
        """Check whether a given BAW action is activated for the current user.

        Args:
            key (str): Action key name (e.g. BpmEnvironment.keyBAW_ACTION_CLAIM).
        Returns:
            bool: True if selectedUserActions is not None and the action equals BpmEnvironment.keyBAW_ACTION_ACTIVATED, False otherwise.
        Raises:
            AttributeError: if self.user lacks selectedUserActions or selectedUserActions lacks get.
        """
        actions = self.user.selectedUserActions
        return actions != None and actions.get(key) == bpmEnv.BpmEnvironment.keyBAW_ACTION_ACTIVATED

    def isVerboseEnabled(self):
        """Return whether verbose logging is enabled for the current user.

        Args:
            None
        Returns:
            bool: Value of self.user.verbose.
        Raises:
            AttributeError: if self.user lacks verbose.
        """
        return self.user.verbose

    def idleUser(self):
        """Increment the user's idle counter and log an info message when maxIdleLoops is exceeded.

        Args:
            None
        Returns:
            None
        Raises:
            AttributeError: if self.user lacks idleNotify, idleCounter, maxIdleLoops, or userCreds.
            TypeError: if idleCounter or maxIdleLoops is not numeric.
        """
        if self.user.idleNotify == True:
            self.user.idleCounter += 1
            if self.user.idleCounter > self.user.maxIdleLoops:
                self.user.idleCounter = 0
                logging.info("User[%s] - idle ...", self.user.userCreds.getName() )

    def nothingToDo(self, message: str):
        """Log the idle message when verbose mode is enabled, or update the idle counter otherwise.

        Args:
            message (str): Message to log when verbose mode is enabled.
        Returns:
            None
        Raises:
            AttributeError: if self.user lacks expected attributes.
            TypeError: if idleCounter or maxIdleLoops is not numeric.
        """
        if self.isVerboseEnabled() == True:
            logging.info("User[%s] - %s", self.user.userCreds.getName(), message )
        else:
            self.idleUser()

    def _think(self):
        """Sleep for a random duration between the user's min_think_time and max_think_time.

        Args:
            None
        Returns:
            None
        Raises:
            AttributeError: if self.user lacks min_think_time or max_think_time.
            ValueError: if min_think_time > max_think_time or the sleep duration is negative.
            TypeError: if think-time bounds are not integers.
        """
        time.sleep( random.randint(self.user.min_think_time, self.user.max_think_time) )

    def _buildPayload(self, taskSubject, preExistPayload = None):
        """Delegate payload construction for a task subject to self.user._payload.

        Args:
            taskSubject (str): Task or process subject name.
            preExistPayload (dict, optional): Existing task data dictionary to merge or reuse; defaults to None.
        Returns:
            dict: Payload info dictionary returned by self.user._payload.
        Raises:
            AttributeError: if self.user lacks _payload.
            Exception: any exception raised by the configured dynamic payload manager.
        """
        return self.user._payload(taskSubject, preExistPayload)

    def _prepareHeaders(self, forceBasicAuth=False):
        """Build HTTP headers for BAW REST calls and update session cookies in traditional mode.

        In Zen mode, sets the Bearer Authorization header. In traditional mode, sets Basic Authorization
        when forceBasicAuth is True, or copies cookieTraditional into self.client.cookiejar.

        Args:
            forceBasicAuth (bool, optional): If True in traditional mode, include an HTTP Basic Authorization header; defaults to False.
        Returns:
            dict: HTTP headers dictionary with 'Content-Type', 'Accept', and optionally 'Authorization'.
        Raises:
            AttributeError: if self.user lacks expected authentication attributes or credentials are None when forceBasicAuth is True.
            TypeError: if authorizationBearerToken is None in Zen mode.
            UnicodeEncodeError: if credentials cannot be encoded as latin1 when forceBasicAuth is True.
        """
        _headers = {'Content-Type': 'application/json', 'Accept': 'application/json'}
        if self.user.runningTraditional == False:
            _headers['Authorization'] = 'Bearer '+self.user.authorizationBearerToken
        else:
            if forceBasicAuth == True:
                _headers['Authorization'] = bawUtils._basicAuthHeader(self.user.userCreds.getName(), self.user.userCreds.getPassword())
            else:
                if self.user.cookieTraditional != None:
                    cookiejar_from_dict(self.user.cookieTraditional.get_dict(), self.client.cookiejar)
        return _headers

    def _buildTaskUrl(self, bpmTask : bawSys.BpmTask):
        """Construct the REST endpoint URL for a specific BAW task.

        Args:
            bpmTask (bawSystem.BpmTask): Task instance (federated or standalone).
        Returns:
            str: Full URL for the task resource.
        Raises:
            AttributeError: if bpmTask or self.user lacks expected methods or attributes.
            TypeError: if URL components or bpmTask.getId() are not strings.
        """
        fullUrl = ""
        if bpmTask.isFederatedSystem():
            fullUrl = bpmTask.getFederatedSystem().getRestUrlPrefix()+"/v1/task/"+bpmTask.getId()
        else:
            hostUrl : str = bawUtils.removeSlash(self.user.getEnvValue(bpmEnv.BpmEnvironment.keyBAW_BASE_HOST), False)
            baseUri : str = bawUtils.removeSlash(self.user.getEnvValue(bpmEnv.BpmEnvironment.keyBAW_BASE_URI_SERVER), False)
            fullUrl = hostUrl+baseUri+"/rest/bpm/wle/v1/task/"+bpmTask.getId()
        return fullUrl

    def _buildTaskList(self, tasksCount, tasksList, interaction):
        """Filter raw task dictionaries by snapshot, interaction, process name, and user subject.

        Args:
            tasksCount (int): Total task count reported by the server, used for debug logging.
            tasksList (list[dict]): List of raw task dictionaries returned by the BAW REST API (consumed via pop()).
            interaction (str): Task interaction filter ('available', 'claimed', or 'claimed_and_available').
        Returns:
            bawSystem.BpmTaskList: Filtered list of BpmTask instances.
        Raises:
            KeyError: if a task dictionary lacks mandatory keys required by BpmTask.__init__.
            TypeError: if tasksList or listOfProcessNames is not iterable or a task entry is not a mapping.
            AttributeError: if self.user, epm, or PI_NAME lacks expected methods or attributes.
        """

        logging.debug("_buildTaskList - tasksCount %s, taskListLen %d", tasksCount, len(tasksList))

        isClaiming = interaction == "available"

        epm = self.user.getExposedProcessManager()
        snapName = epm.getSnapshotName()    

        configuredSnapName = self.user.getEnvValue(bpmEnv.BpmEnvironment.keyBAW_PROCESS_APPLICATION_SNAPSHOT_NAME)
        useTip = (self.user.getEnvValue(bpmEnv.BpmEnvironment.keyBAW_PROCESS_APPLICATION_SNAPSHOT_USE_TIP) or "").lower() == "true"
        if configuredSnapName == None or configuredSnapName == "":
            configuredSnapName = snapName
            useTip = True

        # loop invariants
        snapshotMatches = snapName == configuredSnapName
        listOfProcessNames = epm.getAppProcessNames()

        bpmTaksItems = []
        while len(tasksList) > 0:            
            bpmTask : bawSys.BpmTask = bawSys.BpmTask( tasksList.pop() )

            if not snapshotMatches:
                continue

            # tip configured or task of the configured snapshot
            taskSnapName = bpmTask.getSnapshotName()
            if not (useTip or (taskSnapName != None and taskSnapName == configuredSnapName)):
                continue

            # available tasks (to claim) have a role, claimed tasks have not
            if (bpmTask.getRole() != None) != isClaiming:
                continue

            # inserisce in lista se task di processo configurato
            processName = bpmTask.getProcessName()
            matchingProcesses = sum(1 for procName in listOfProcessNames if processName in procName)
            if matchingProcesses > 0 and self.user.isSubjectForUser(bpmTask.getSubject()) == True:
                bpmTaksItems.extend([bpmTask] * matchingProcesses)
        
        return bawSys.BpmTaskList(len(bpmTaksItems), bpmTaksItems)

    def _listTasks(self, interaction, size):
        """Query BAW or PFS for tasks and return a filtered BpmTaskList.

        Ignores HTTP 401 and 409 in RestResponseManager; triggers forceLogin() on 401.

        Args:
            interaction (str): Task interaction filter ('available', 'claimed', or 'claimed_and_available').
            size (int): Maximum number of tasks to request.
        Returns:
            bawSystem.BpmTaskList: Filtered task list when status is 200 and 'items' is present, or None otherwise.
        Raises:
            requests.exceptions.RequestException: on network errors during the GET request or forceLogin().
            KeyError: if 'size' is missing from 'data' or a task dictionary lacks mandatory keys.
            TypeError: if 'data' is None or processAppName is None.
            AttributeError: if self.user or self.client lacks expected attributes.
        """
        if self.user.loggedIn == True:
            taskListFederated = False
            hostUrl : str = bawUtils.removeSlash(self.user.getEnvValue(bpmEnv.BpmEnvironment.keyBAW_BASE_HOST), False)
            processAppName = self.user.getEnvValue(bpmEnv.BpmEnvironment.keyBAW_PROCESS_APPLICATION_NAME)
            
            # query task list
            constParams : str = "interaction=claimed_and_available&calcStats=false&includeAllBusinessData=false"

            my_headers = self._prepareHeaders()

            baseUri = bawUtils.removeSlash(self.user.getEnvValue(bpmEnv.BpmEnvironment.keyBAW_BASE_URI_SERVER), False)
            uriBaseTaskList = baseUri+"/rest/bpm/wle/v1/tasks"

            if self.user.runningTraditional == False:
                if self.user.getEnvValue(bpmEnv.BpmEnvironment.keyBAW_DEPLOYMENT_MODE) == bpmEnv.BpmEnvironment.valBAW_DEPLOYMENT_MODE_PAK_FEDERATED:
                    taskListFederated = True
                    uriBaseTaskList = "/pfs/rest/bpm/federated/v1/tasks"

            fullUrl = hostUrl+uriBaseTaskList+"?"+constParams+"&offset=0&size="+str(size)+"&processAppName="+quote(processAppName, safe="")

            logging.debug("==>> _listTasks fullURL: %s", fullUrl)

            with self.client.get(url=fullUrl, headers=my_headers, catch_response=True) as response:

                restResponseManager: responseMgr.RestResponseManager = responseMgr.RestResponseManager("_listTasks", response, self.user.userCreds.getName(), None, [401, 409])
                if restResponseManager.getStatusCode() == 200:

                    _taskList = None
                    data = restResponseManager.getObject("data")
                    totalSize = data["size"]
                    items = data.get("items")

                    if items != None:
                        if logging.getLogger().isEnabledFor(logging.DEBUG):
                            logging.debug("_listTasks [%s] user %s, size %d, numtasks %d, response %s", interaction, self.user.userCreds.getName(), totalSize, len(items), json.dumps(restResponseManager.getJson(), indent = 2))
                        _taskList : bawSys.BpmTaskList = self._buildTaskList(totalSize, items, interaction)
                        if taskListFederated == True:
                            _taskList.setFederationInfos(restResponseManager.getObject("federationResult"))                        
                    return _taskList
                else:
                    if restResponseManager.getStatusCode() == 401:
                        self.forceLogin()
            return None

    #==========================================================
    # Task supporting functions
    #==========================================================

    def _taskRequest(self, context: str, bpmTask : bawSys.BpmTask, verb: str, query: str, onSuccess = None):
        """Execute a REST request on a task and optionally invoke a callback on HTTP 200.

        Ignores HTTP 401 and 409 in RestResponseManager; triggers forceLogin() on 401.

        Args:
            context (str): Name of the caller, used in logs.
            bpmTask (bawSystem.BpmTask): Target task instance.
            verb (str): HTTP method name on self.client ('get' or 'put').
            query (str): Query string appended to the task URL.
            onSuccess (callable, optional): Callback called with RestResponseManager when status code is 200; defaults to None.
        Returns:
            bool: True if the user is logged in and the status code is 200, False otherwise.
        Raises:
            requests.exceptions.RequestException: on network errors during the HTTP request or forceLogin().
            AttributeError: if self.client lacks the method named verb or self.user lacks expected attributes.
            TypeError: if query or URL components are not strings.
            Exception: any exception raised by onSuccess(restResponseManager).
        """
        if self.user.loggedIn == True:
            my_headers = self._prepareHeaders()
            fullUrl = self._buildTaskUrl(bpmTask) + query
            with getattr(self.client, verb)(url=fullUrl, headers=my_headers, catch_response=True) as response:
                restResponseManager: responseMgr.RestResponseManager = responseMgr.RestResponseManager(context, response, self.user.userCreds.getName(), bpmTask, [401, 409])
                if restResponseManager.getStatusCode() == 200:
                    if onSuccess != None:
                        onSuccess(restResponseManager)
                    return True
                else:
                    if restResponseManager.getStatusCode() == 401:
                        self.forceLogin()
        return False

    def _logTaskState(self, context: str, bpmTask : bawSys.BpmTask, restResponseManager: responseMgr.RestResponseManager):
        """Log the task state from the REST response when debug logging is enabled.

        Args:
            context (str): Caller context name for the log message.
            bpmTask (bawSystem.BpmTask): Task instance being logged.
            restResponseManager (bawRestResponseManager.RestResponseManager): Response manager wrapping the server JSON.
        Returns:
            None
        Raises:
            KeyError: if 'state' is missing from response data when debug logging is enabled.
            TypeError: if response data is None when debug logging is enabled.
            AttributeError: if self.user, bpmTask, or restResponseManager lacks expected methods or attributes.
        """
        if logging.getLogger().isEnabledFor(logging.DEBUG):
            data = restResponseManager.getObject("data")
            logging.debug("%s, user %s, task %s, state %s", context, self.user.userCreds.getName(), bpmTask.getId(), data["state"] )

    def _taskClaim(self, bpmTask : bawSys.BpmTask):
        """Claim an available task for the current user via a PUT request.

        Args:
            bpmTask (bawSystem.BpmTask): Task to claim.
        Returns:
            bool: True if the claim request returned HTTP 200, False otherwise.
        Raises:
            requests.exceptions.RequestException: on network errors during the HTTP request or forceLogin().
            KeyError: if debug logging is enabled and 'state' is missing from response data.
            TypeError: if debug logging is enabled and response data is None.
        """
        return self._taskRequest("_taskClaim", bpmTask, "put", "?action=assign&toMe=true&parts=none",
                                 lambda rm: self._logTaskState("_taskClaim", bpmTask, rm))

    def _taskRelease(self, bpmTask: bawSys.BpmTask):
        """Release a claimed task back to its role or team via a PUT request.

        Args:
            bpmTask (bawSystem.BpmTask): Task to release.
        Returns:
            bool: True if the release request returned HTTP 200, False otherwise.
        Raises:
            requests.exceptions.RequestException: on network errors during the HTTP request or forceLogin().
            KeyError: if debug logging is enabled and 'state' is missing from response data.
            TypeError: if debug logging is enabled and response data is None.
        """
        return self._taskRequest("_taskRelease", bpmTask, "put", "?action=assign&back=true&parts=none",
                                 lambda rm: self._logTaskState("_taskRelease", bpmTask, rm))

    def _taskComplete(self, bpmTask: bawSys.BpmTask, payload):
        """Complete a claimed task with the given JSON payload via a PUT request.

        Args:
            bpmTask (bawSystem.BpmTask): Task to complete.
            payload (dict): Task output variables serialized as JSON in the params query parameter.
        Returns:
            bool: True if the complete request returned HTTP 200, False otherwise.
        Raises:
            TypeError: if payload is not JSON-serializable, or debug logging is enabled and response data is None.
            requests.exceptions.RequestException: on network errors during the HTTP request or forceLogin().
            KeyError: if debug logging is enabled and 'state' is missing from response data.
        """
        jsonStr = quote(json.dumps(payload), safe="")
        return self._taskRequest("_taskComplete", bpmTask, "put", "?action=complete&parts=none&params="+jsonStr,
                                 lambda rm: self._logTaskState("_taskComplete", bpmTask, rm))

    def _taskGetDetails(self, bpmTask : bawSys.BpmTask):
        """Fetch task details (actions and variable names) and store them on bpmTask.

        Args:
            bpmTask (bawSystem.BpmTask): Task whose details are fetched.
        Returns:
            bool: True if the request returned HTTP 200, False otherwise.
        Raises:
            requests.exceptions.RequestException: on network errors during the HTTP request or forceLogin().
            KeyError: if 'data', 'actions', or 'variables' is missing from the 200 response.
            TypeError: if response data is None or not a mapping.
        """
        def onSuccess(rm):
            """Extract actions and variable names from the response and store them on bpmTask.

            Args:
                rm (bawRestResponseManager.RestResponseManager): Response manager wrapping the task details JSON.
            Returns:
                None
            Raises:
                KeyError: if 'data', 'actions', or 'variables' is missing from the response data.
                TypeError: if data1 or data2 is None or not a mapping.
            """
            data1 = rm.getObject("data")
            data2 = data1["data"]
            bpmTask.setActions(data1["actions"])
            bpmTask.setVariableNames(bawUtils._getAttributeNamesFromDictionary(data2["variables"]))
        return self._taskRequest("_taskGetDetails", bpmTask, "get", "?parts=data,actions", onSuccess)

    def _taskGetData(self, bpmTask: bawSys.BpmTask):
        """Fetch task variable data after refreshing details and store cleaned data on bpmTask.

        Args:
            bpmTask (bawSystem.BpmTask): Task whose variable data is fetched.
        Returns:
            bool: True if the user is logged in and both detail and data requests returned HTTP 200, False otherwise.
        Raises:
            requests.exceptions.RequestException: on network errors during HTTP requests or forceLogin().
            KeyError: if expected keys are missing from a 200 response.
            TypeError: if response data or 'resultMap' is None or not a mapping.
        """
        if self.user.loggedIn == True:
            if self._taskGetDetails(bpmTask) == True:
                def onSuccess(rm):
                    """Clean '@metadata' from resultMap and store it on bpmTask.

                    Args:
                        rm (bawRestResponseManager.RestResponseManager): Response manager wrapping the task data JSON.
                    Returns:
                        None
                    Raises:
                        KeyError: if 'resultMap' is missing from data.
                        TypeError: if data or resultMap is None or not a mapping.
                    """
                    data = rm.getObject("data")
                    bpmTask.setTaskData(bawUtils._cleanVarData(data["resultMap"]))
                    logging.debug("_taskGetData, user %s, task %s", self.user.userCreds.getName(), bpmTask.getId() )
                return self._taskRequest("_taskGetData", bpmTask, "get", "?action=getData&fields="+bpmTask.buildListOfVarNames(), onSuccess)
        return False

    def _taskSetData(self, bpmTask: bawSys.BpmTask, payload):
        """Update task variable data via a PUT setData request and store the cleaned result on bpmTask.

        Args:
            bpmTask (bawSystem.BpmTask): Target task instance.
            payload (dict): Variable payload dictionary serialized as JSON in the params query parameter.
        Returns:
            bool: True if the request returned HTTP 200, False otherwise.
        Raises:
            TypeError: if payload is not JSON-serializable, or response data or 'resultMap' is None.
            requests.exceptions.RequestException: on network errors during the HTTP request or forceLogin().
            KeyError: if 'resultMap' is missing from the 200 response data.
        """
        def onSuccess(rm):
            """Clean '@metadata' from resultMap and store it on bpmTask.

            Args:
                rm (bawRestResponseManager.RestResponseManager): Response manager wrapping the updated task data JSON.
            Returns:
                None
            Raises:
                KeyError: if 'resultMap' is missing from data.
                TypeError: if data or resultMap is None or not a mapping.
            """
            data = rm.getObject("data")
            bpmTask.setTaskData(bawUtils._cleanVarData(data["resultMap"]))
            logging.debug("_taskSetData, user %s, task %s", self.user.userCreds.getName(), bpmTask.getId() )
        jsonStr = quote(json.dumps(payload), safe="")
        return self._taskRequest("_taskSetData", bpmTask, "put", "?action=setData&params="+jsonStr, onSuccess)

    #==========================================================
    # Task functions
    #==========================================================
    
    @task
    def bawLogin(self):
        """Log the virtual user in to BAW (traditional or Zen mode) if not already logged in.

        Resets idleCounter and sleeps for think time on successful login; logs an error on failure.

        Args:
            None
        Returns:
            None
        Raises:
            requests.exceptions.RequestException: on network errors during login.
            ValueError: if a Zen login response is not valid JSON or think-time bounds are invalid.
            KeyError: if a Zen login response lacks 'access_token' or 'accessToken'.
            AttributeError: if self.user lacks expected attributes.
        """
        if self.user.loggedIn == False:
            if self.isActionEnabled(bpmEnv.BpmEnvironment.keyBAW_ACTION_LOGIN ):
                if self.user.userCreds != None:
                    self.user.loggedIn = False
                    self.user.cookieTraditional = None
                    self.user.authorizationBearerToken = None
                    userName = self.user.userCreds.getName()
                    userPassword = self.user.userCreds.getPassword()    
                    if self.user.runningTraditional == True:
                        self.user.cookieTraditional = bawSys._loginTraditional(self.user.getEnvironment(), userName, userPassword)
                        if self.user.cookieTraditional != None:
                            self.user.loggedIn = True
                    else:
                        self.user.authorizationBearerToken = bawSys._loginZen(self.user.getEnvironment(), userName, userPassword)
                        if self.user.authorizationBearerToken != None:
                            self.user.loggedIn = True
                    if self.user.loggedIn == True:
                        self.user.idleCounter = 0
                        logging.info("User[%s] - bawLogin - logged in", userName)
                        self._think()
                    else:
                        logging.error("User[%s] - bawLogin - failed login", userName)

    @task
    def bawRefreshListTask(self):
        """Refresh the user's claimed and available task list.

        Calls forceLogin() if not logged in, and sleeps for think time when logged in and action is enabled.

        Args:
            None
        Returns:
            None
        Raises:
            requests.exceptions.RequestException: on network errors during task listing or forceLogin().
            KeyError: if the server response or a task entry lacks expected keys.
            TypeError: if response data or URL configuration values have unexpected types.
            ValueError: if think-time bounds are invalid or a login response is invalid JSON.
        """
        if self.user.loggedIn == True:
            if self.isActionEnabled(bpmEnv.BpmEnvironment.keyBAW_ACTION_REFRESH_TASK_LIST ):
                taskList : bawSys.BpmTaskList = self._listTasks("claimed_and_available", 25)
                if taskList != None:
                    logging.debug("User[%s] - bawRefreshListTask num TASKS [%d]", self.user.userCreds.getName(),taskList.getCount())
                else:
                    self.nothingToDo("bawRefreshListTask task in list")
                self._think()
        else:
            self.forceLogin()

    @task
    def bawClaimTask(self):
        """List available tasks, pick one at random, and claim it if ACTION_CLAIM is available.

        Calls forceLogin() if not logged in, and sleeps for think time when logged in and action is enabled.

        Args:
            None
        Returns:
            None
        Raises:
            requests.exceptions.RequestException: on network errors during HTTP calls or forceLogin().
            KeyError: if server responses or task entries lack expected keys.
            TypeError: if response data or configuration values have unexpected types.
            ValueError: if think-time bounds are invalid or a login response is invalid JSON.
        """
        if self.user.loggedIn == True:
            if self.isActionEnabled(bpmEnv.BpmEnvironment.keyBAW_ACTION_CLAIM ):
                taskList : bawSys.BpmTaskList = self._listTasks("available", 25)
                if taskList != None and taskList.getCount() > 0:
                    bpmTask : bawSys.BpmTask = taskList.getPreparedTaskRandom()
                    if self._taskGetDetails(bpmTask) == True:
                        logging.debug("User[%s] - bawClaimTask TASK [%s] DETAIL BEFORE CLAIM actions[%s] variables[%s]", self.user.userCreds.getName(),bpmTask.getId(), bpmTask.getActions(), bpmTask.getVariableNames())
                        if bpmTask.hasAction("ACTION_CLAIM"):
                            if self._taskClaim(bpmTask) == True:
                                self.user.idleCounter = 0
                                logging.info("User[%s] - bawClaimTask - claimed task[%s] subject[%s]", self.user.userCreds.getName(), bpmTask.getId(), bpmTask.getSubject())
                            if logging.getLogger().isEnabledFor(logging.DEBUG):
                                if self._taskGetDetails(bpmTask) == True:
                                    logging.debug("User[%s] - bawClaimTask TASK [%s] DETAIL AFTER CLAIM actions[%s] variables[%s]", self.user.userCreds.getName(), bpmTask.getId(), bpmTask.getActions(), bpmTask.getVariableNames())
                        else:
                            logging.debug("User[%s] - bawClaimTask TASK [%s] CONFLICT, cannot claim task, actions %s", self.user.userCreds.getName(), bpmTask.getId(), bpmTask.getActions())
                else:
                    self.nothingToDo("bawClaimTask no task to claim")
                self._think()
        else:
            self.forceLogin()

    @task
    def bawCompleteTask(self):
        """List claimed tasks, pick one at random, read its data, build a payload, and complete it.

        Calls forceLogin() if not logged in; sleeps for the payload's think time before completing.

        Args:
            None
        Returns:
            None
        Raises:
            requests.exceptions.RequestException: on network errors during HTTP calls or forceLogin().
            KeyError: if server responses, task entries, or payload info dicts lack expected keys.
            TypeError: if response data or payload values have unexpected types or are not JSON-serializable.
            ValueError: if think-time values are invalid or a login response is invalid JSON.
        """
        if self.user.loggedIn == True:
            if self.isActionEnabled(bpmEnv.BpmEnvironment.keyBAW_ACTION_COMPLETE ):
                taskList = self._listTasks("claimed", 25)
                if taskList != None and taskList.getCount() > 0:    
                    bpmTask : bawSys.BpmTask = taskList.getPreparedTaskRandom()
                    if self._taskGetDetails(bpmTask) == True:
                        logging.debug("User[%s] - bawCompleteTask TASK [%s] DETAIL BEFORE COMPLETE actions[%s] variables[%s]", self.user.userCreds.getName(), bpmTask.getId(), bpmTask.getActions(), bpmTask.getVariableNames())
                        if bpmTask.hasAction("ACTION_COMPLETE"):
                            if self._taskGetData(bpmTask) == True:
                                payloadInfos = self._buildPayload(bpmTask.getSubject(), bpmTask.getTaskData() )
                                payload = bawUtils._extractPayloadOptionalThinkTime(payloadInfos, self.user, True)
                                logging.info("User[%s] - bawCompleteTask working on task[%s] subject[%s]", self.user.userCreds.getName(), bpmTask.getId(), bpmTask.getSubject())
                                if self._taskComplete(bpmTask, payload) == True:
                                    self.user.idleCounter = 0
                                    logging.info("User[%s] - bawCompleteTask - completed task[%s] subject[%s]", self.user.userCreds.getName(), bpmTask.getId(), bpmTask.getSubject())
                            else:
                                logging.debug("User[%s] - bawCompleteTask TASK [%s] ERROR, cannot _taskGetData, actions %s", self.user.userCreds.getName(), bpmTask.getId(), bpmTask.getActions())
                        else:
                            logging.debug("User[%s] - bawCompleteTask TASK [%s] CONFLICT, cannot complete already claimed task, actions %s", self.user.userCreds.getName(), bpmTask.getId(), bpmTask.getActions())
                else:
                    self.nothingToDo("bawCompleteTask no task to complete")
        else:
            self.forceLogin()

    @task
    def bawGetTaskData(self):
        """List claimed tasks, pick one at random, and retrieve its variable data.

        Calls forceLogin() if not logged in, and sleeps for think time when logged in and action is enabled.

        Args:
            None
        Returns:
            None
        Raises:
            requests.exceptions.RequestException: on network errors during HTTP calls or forceLogin().
            KeyError: if server responses or task entries lack expected keys.
            TypeError: if response data has unexpected types or task data is not JSON-serializable in debug mode.
            ValueError: if think-time bounds are invalid or a login response is invalid JSON.
        """
        if self.user.loggedIn == True:
            if self.isActionEnabled(bpmEnv.BpmEnvironment.keyBAW_ACTION_GETDATA ):
                taskList = self._listTasks("claimed", 25)
                if taskList != None and taskList.getCount() > 0:    
                    bpmTask : bawSys.BpmTask = taskList.getPreparedTaskRandom()
                    if self._taskGetData(bpmTask) == True:
                        self.user.idleCounter = 0
                        logging.info("User[%s] - bawGetTaskData - read data from task[%s] subject[%s]", self.user.userCreds.getName(), bpmTask.getId(), bpmTask.getSubject())
                    if logging.getLogger().isEnabledFor(logging.DEBUG):
                        logging.debug("User[%s] - bawGetTaskData TASK [%s] CLEANED TASK DATA %s", self.user.userCreds.getName(), bpmTask.getId(), json.dumps(bpmTask.getTaskData(), indent = 2))
                else:
                    self.nothingToDo("bawGetTaskData no task to set data")
                self._think()
        else:
            self.forceLogin()

    @task
    def bawSetTaskData(self):
        """List claimed tasks, pick one at random, build a payload, and update its data.

        Calls forceLogin() if not logged in; sleeps for the payload's think time before updating.

        Args:
            None
        Returns:
            None
        Raises:
            requests.exceptions.RequestException: on network errors during HTTP calls or forceLogin().
            KeyError: if server responses, task entries, or payload info dicts lack expected keys.
            TypeError: if response data or payload values have unexpected types or are not JSON-serializable.
            ValueError: if think-time values are invalid or a login response is invalid JSON.
        """
        if self.user.loggedIn == True:
            if self.isActionEnabled(bpmEnv.BpmEnvironment.keyBAW_ACTION_SETDATA ):
                taskList = self._listTasks("claimed", 25)
                if taskList != None and taskList.getCount() > 0:    
                    bpmTask : bawSys.BpmTask = taskList.getPreparedTaskRandom()
                    if self._taskGetDetails(bpmTask) == True:
                        if logging.getLogger().isEnabledFor(logging.DEBUG):
                            logging.debug("User[%s] - bawSetTaskData TASK [%s] DETAIL BEFORE SET DATA actions[%s] data[%s]", self.user.userCreds.getName(), bpmTask.getId(), bpmTask.getActions(), json.dumps(bpmTask.getTaskData(), indent = 2))
                        if bpmTask.hasAction("ACTION_SETTASK"):
                            if self._taskGetData(bpmTask) == True:
                                payloadInfos = self._buildPayload(bpmTask.getSubject(), bpmTask.getTaskData())
                                payload = bawUtils._extractPayloadOptionalThinkTime(payloadInfos, self.user, True)
                                logging.info("User[%s] - bawSetTaskData working on task[%s] subject[%s]", self.user.userCreds.getName(), bpmTask.getId(), bpmTask.getSubject())
                                if self._taskSetData(bpmTask, payload) == True:
                                    self.user.idleCounter = 0
                                    logging.info("User[%s] - bawSetTaskData - set data and postponed on task[%s] subject[%s]", self.user.userCreds.getName(), bpmTask.getId(), bpmTask.getSubject())
                                if logging.getLogger().isEnabledFor(logging.DEBUG):
                                    logging.debug("User[%s] - bawSetTaskData TASK [%s] UPDATED TASK DATA %s", self.user.userCreds.getName(), bpmTask.getId(), json.dumps(bpmTask.getTaskData(), indent = 2))
                            else:
                                logging.debug("User[%s] - bawSetTaskData TASK [%s] ERROR, cannot _taskGetData, actions %s", self.user.userCreds.getName(), bpmTask.getId(), bpmTask.getActions())
                        else:
                            logging.debug("User[%s] - bawSetTaskData TASK [%s] HAS NO ACTION_SETTASK, available actions %s", self.user.userCreds.getName(), bpmTask.getId(), bpmTask.getActions())
                else:
                    self.nothingToDo("bawSetTaskData no task to set data to")
        else:
            self.forceLogin()

    @task
    def bawReleaseTask(self):
        """List claimed tasks, pick one at random, and release it if ACTION_CANCELCLAIM is available.

        Calls forceLogin() if not logged in, and sleeps for think time when logged in and action is enabled.

        Args:
            None
        Returns:
            None
        Raises:
            requests.exceptions.RequestException: on network errors during HTTP calls or forceLogin().
            KeyError: if server responses or task entries lack expected keys.
            TypeError: if response data is not JSON-serializable in debug mode or has unexpected types.
            ValueError: if think-time bounds are invalid or a login response is invalid JSON.
        """
        if self.user.loggedIn == True:
            if self.isActionEnabled(bpmEnv.BpmEnvironment.keyBAW_ACTION_RELEASE ):
                taskList = self._listTasks("claimed", 25)
                if taskList != None and taskList.getCount() > 0:    
                    bpmTask : bawSys.BpmTask = taskList.getPreparedTaskRandom()
                    if self._taskGetDetails(bpmTask) == True:
                        if logging.getLogger().isEnabledFor(logging.DEBUG):
                            logging.debug("User[%s] - bawReleaseTask TASK [%s] DETAIL BEFORE RELEASE actions[%s] data[%s]", self.user.userCreds.getName(), bpmTask.getId(), bpmTask.getActions(), json.dumps(bpmTask.getTaskData(), indent = 2))
                        if bpmTask.hasAction("ACTION_CANCELCLAIM"):
                            if self._taskRelease(bpmTask) == True:
                                self.user.idleCounter = 0
                                logging.info("User[%s] - bawReleaseTask - released task[%s] subject[%s]", self.user.userCreds.getName(), bpmTask.getId(), bpmTask.getSubject())
                            logging.debug("User[%s] - bawReleaseTask TASK [%s] RELEASED ", self.user.userCreds.getName(), bpmTask.getId())
                        else:
                            logging.debug("User[%s] - bawReleaseTask TASK [%s] HAS NO ACTION_CANCELCLAIM, available actions %s", self.user.userCreds.getName(), bpmTask.getId(), bpmTask.getActions())
                else:
                    self.nothingToDo("bawReleaseTask no task to release")
                self._think()
        else:
            self.forceLogin()

    @task
    def bawCreateInstance(self):
        """Start a new BAW process instance for a random exposed process when not in unit-test mode.

        Calls forceLogin() if not logged in or if no process info is available; sleeps for the payload's think time.

        Args:
            None
        Returns:
            None
        Raises:
            requests.exceptions.RequestException: on network errors during exposed-item lookup, instance creation, or forceLogin().
            KeyError: if server responses or payload info dicts lack expected keys.
            ValueError: if a response body is not valid JSON or think-time values are invalid.
            TypeError: if payload values are not JSON-serializable or configuration values have unexpected types.
        """
        if self.isUnitTest == False:
            if self.user.loggedIn == True:
                if self.isActionEnabled(bpmEnv.BpmEnvironment.keyBAW_ACTION_CREATEPROCESS ): 
                    pim = self.user.getPIM()
                    if pim.consumeInstance() == True:
                        pem = self.user.getEPM()
                        processInfo: bawSys.BpmExposedProcessInfo = pem.nextRandomProcessInfos()
                        if processInfo != None:
                            if pem.loadExposedItemsForUser(self.user.getEnvironment(), processInfo, self.user):
                                processName = processInfo.getAppProcessName()
                                jsonPayloadInfos = self._buildPayload("Start-"+processName)
                                jsonPayload = bawUtils._extractPayloadOptionalThinkTime(jsonPayloadInfos, self.user, True)
                                strPayload = json.dumps(jsonPayload)
                                my_headers = self._prepareHeaders()
                                processInstanceInfo : bpmPI = pim.createInstance(self.user.getEnvironment(), self.user.runningTraditional, self.user.userCreds.getName(), processInfo, strPayload, my_headers, self.user.cookieTraditional)
                                if processInstanceInfo != None:
                                    logging.info("User[%s] - bawCreateInstance - process name[%s] - process id[%s], state[%s]", self.user.userCreds.getName(), processName, processInstanceInfo.getPiid(), processInstanceInfo.getState())
                        else:
                            logging.error("User[%s] - bawCreateInstance no process info available", self.user.userCreds.getName())
                            # da rivedere gestione errore creazione istanza
                            self.forceLogin()
                    else:
                        logging.debug("User[%s] - bawCreateInstance reached total limit", self.user.userCreds.getName())

            else:
                self.forceLogin()

    #==========================================================
    # List of enabled tasks
    #==========================================================
    tasks = [bawLogin, 
                bawCreateInstance, 
                bawRefreshListTask, 
                bawClaimTask, 
                bawGetTaskData, 
                bawSetTaskData, 
                bawCompleteTask, 
                bawReleaseTask]

class UnitTestScenario(SequenceOfBpmTasks):
    """SequenceOfBpmTasks subclass for unit-test scenarios that creates instances in batch once.

    Attributes:
        tsMgr (bawUniTestScenarioManager.TestScenarioManager): Shared TestScenarioManager instance, None until initialized.
        instanceCreated (bool): Flag tracking whether the scenario batch has already been created.
        isUnitTest (bool): Always True for UnitTestScenario.
        tasks (list): Ordered list of Locust task methods, starting with bawCreateScenarioInstances.
    """
    tsMgr = None
    instanceCreated = False

    def __init__(self, *args, **kwargs):
        """Initialize the unit-test task set and create the shared TestScenarioManager if needed.

        Args:
            *args (tuple): Positional arguments forwarded to SequenceOfBpmTasks.__init__.
            **kwargs (dict): Keyword arguments forwarded to SequenceOfBpmTasks.__init__.
        Returns:
            None
        Raises:
            TypeError: if SequenceOfBpmTasks.__init__ receives invalid arguments.
            AttributeError: if self.user lacks getEnvironment.
        """
        super().__init__(*args, **kwargs)

        self.isUnitTest = True
        self.instanceCreated = False
        if UnitTestScenario.tsMgr == None:
            UnitTestScenario.tsMgr : bawTSM.TestScenarioManager = bawTSM.TestScenarioManager(self.user.getEnvironment())
    
    @task
    def bawCreateScenarioInstances(self):
        """Create the configured batch of process instances once and register them with TestScenarioManager.

        Consumes all instance slots on BpmProcessInstanceManager so subsequent tasks do not create extra instances.

        Args:
            None
        Returns:
            None
        Raises:
            requests.exceptions.RequestException: on network errors during exposed process loading or login.
            KeyError: if server responses or payload dicts lack expected keys.
            ValueError: if a server response is not valid JSON or no exposed processes are available.
            TypeError: if payload values are not JSON-serializable or credentials/URLs have unexpected types.
            AttributeError: if self.user or UnitTestScenario.tsMgr lacks expected methods.
        """
        if UnitTestScenario.instanceCreated == False:
            UnitTestScenario.instanceCreated = True            
            pim = self.user.getPIM()
            maxInstances = pim.getmMaxInstancesPerRun()
            pim.consumeAllInstances()
            userName = self.user.getEnvironment().getValue(bpmEnv.BpmEnvironment.keyBAW_POWER_USER_NAME)

            if self.isActionEnabled(bpmEnv.BpmEnvironment.keyBAW_ACTION_CREATEPROCESS ):                              
                logging.info("User[%s] - bawCreateScenarioInstances - creating [%d] instances", userName, maxInstances)
            else:
                maxInstances = 0
                logging.info("User[%s] - bawCreateScenarioInstances - no instances will be created, action 'BAW_ACTION_CREATEPROCESS' is disabled.", userName)

            listOfInstances = pim._createProcessInstancesBatch(self.user.getEnvironment(), self.user.getExposedProcessManager(), pim, 
                                                                self.user.getDynamicModule(), maxInstances, isLog=False)
            for p in listOfInstances:
                UnitTestScenario.tsMgr.addInstance(p)
        return
            
    #==========================================================
    # List of enabled tasks
    #==========================================================
    tasks = [bawCreateScenarioInstances] + SequenceOfBpmTasks.tasks
