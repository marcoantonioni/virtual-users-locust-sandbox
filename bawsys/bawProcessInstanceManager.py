"""
https://opensource.org/license/mit/
MIT License

Author: Antonioni Marco

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""

import requests, json, logging, random, time
from urllib.parse import quote
import bawsys.bawEnvironment as bpmEnv
import bawsys.bawSystem as bawSys
import bawsys.bawUtils as bawUtils
import bawsys.bawExposedProcessManager as bpmExpProcs

requests.packages.urllib3.disable_warnings() 

class BpmProcessInstance:
    """Data holder describing a process instance that has just been started.

    Attributes:
        state (str): Execution state of the new instance.
        piid (str): Process instance id.
        caseFolderID (str): Id of the case folder (case solutions only).
        caseFolderServerName (str): Server name of the case folder.
        result (str): Result of the start request.
        startingDocumentServerName (str): Server name of the starting document.
        parentCaseId (str): Id of the parent case.
        parentActivityId (str): Id of the parent activity.
        workflowApplication (str): Name of the workflow application.
        caseIdentifier (str): Case identifier (None when running traditional BAW).
        caseTypeId (str): Case type id (None when running traditional BAW).
        caseStageStatus (str): Case stage status (None when running traditional BAW).
        caseProcessTypeLocation (str): Case process type location (None when running traditional BAW).
    """
    def __init__(self, state: str, piid: str, caseFolderID: str, caseFolderServerName: str, result: str, 
                    startingDocumentServerName: str, parentCaseId: str, parentActivityId: str, workflowApplication: str,
                    caseIdentifier: str, caseTypeId: str, caseStageStatus: str, caseProcessTypeLocation: str):
      """Store the values returned when a process instance is started.

      Args:
          state (str): Execution state of the new instance.
          piid (str): Process instance id.
          caseFolderID (str): Id of the case folder.
          caseFolderServerName (str): Server name of the case folder.
          result (str): Result of the start request.
          startingDocumentServerName (str): Server name of the starting document.
          parentCaseId (str): Id of the parent case.
          parentActivityId (str): Id of the parent activity.
          workflowApplication (str): Name of the workflow application.
          caseIdentifier (str): Case identifier, None when running traditional BAW.
          caseTypeId (str): Case type id, None when running traditional BAW.
          caseStageStatus (str): Case stage status, None when running traditional BAW.
          caseProcessTypeLocation (str): Case process type location, None when running traditional BAW.
      Returns:
          None
      Raises:
          None. (values are only stored)
      """
      self.state = state 
      self.piid = piid
      self.caseFolderID = caseFolderID
      self.caseFolderServerName = caseFolderServerName
      self.result = result
      self.startingDocumentServerName = startingDocumentServerName
      self.parentCaseId = parentCaseId
      self.parentActivityId = parentActivityId
      self.workflowApplication = workflowApplication
      self.caseIdentifier = caseIdentifier
      self.caseTypeId = caseTypeId
      self.caseStageStatus = caseStageStatus
      self.caseProcessTypeLocation = caseProcessTypeLocation

    def getState(self):
      """Return the state.

      Args:
          None
      Returns:
          str: The state.
      Raises:
          None. (plain attribute access)
      """
      return self.state 

    def getPiid(self):
      """Return the process instance id (piid).

      Args:
          None
      Returns:
          str: The process instance id (piid).
      Raises:
          None. (plain attribute access)
      """
      return self.piid

    def getCaseFolderID(self):
      """Return the case folder id.

      Args:
          None
      Returns:
          str: The case folder id.
      Raises:
          None. (plain attribute access)
      """
      return self.caseFolderID

    def getCaseFolderServerName(self):
      """Return the case folder server name.

      Args:
          None
      Returns:
          str: The case folder server name.
      Raises:
          None. (plain attribute access)
      """
      return self.caseFolderServerName

    def getResult(self):
      """Return the start result.

      Args:
          None
      Returns:
          str: The start result.
      Raises:
          None. (plain attribute access)
      """
      return self.result

    def getStartingDocumentServerName(self):
      """Return the starting document server name.

      Args:
          None
      Returns:
          str: The starting document server name.
      Raises:
          None. (plain attribute access)
      """
      return self.startingDocumentServerName

    def getParentCaseId(self):
      """Return the parent case id.

      Args:
          None
      Returns:
          str: The parent case id.
      Raises:
          None. (plain attribute access)
      """
      return self.parentCaseId

    def getParentActivityId(self):
      """Return the parent activity id.

      Args:
          None
      Returns:
          str: The parent activity id.
      Raises:
          None. (plain attribute access)
      """
      return self.parentActivityId

    def getWorkflowApplication(self):
      """Return the workflow application name.

      Args:
          None
      Returns:
          str: The workflow application name.
      Raises:
          None. (plain attribute access)
      """
      return self.workflowApplication

    def getCaseIdentifier(self):
      """Return the case identifier.

      Args:
          None
      Returns:
          str: The case identifier.
      Raises:
          None. (plain attribute access)
      """
      return self.caseIdentifier

    def getCaseTypeId(self):
      """Return the case type id.

      Args:
          None
      Returns:
          str: The case type id.
      Raises:
          None. (plain attribute access)
      """
      return self.caseTypeId

    def getCaseStageStatus(self):
      """Return the case stage status.

      Args:
          None
      Returns:
          str: The case stage status.
      Raises:
          None. (plain attribute access)
      """
      return self.caseStageStatus

    def getCaseProcessTypeLocation(self):
      """Return the case process type location.

      Args:
          None
      Returns:
          str: The case process type location.
      Raises:
          None. (plain attribute access)
      """
      return self.caseProcessTypeLocation


class BpmExecProcessInstance:
    """Data holder describing an existing (executing or closed) process instance.

    Attributes:
        executionState (str): Execution state of the instance (e.g. Active, Completed).
        piid (str): Process instance id.
        name (str): Instance name, in the form 'bpdName:id'.
        bpdName (str): Name of the business process definition.
        snapshotId (str): Id of the snapshot the instance belongs to.
        projectId (str): Id of the process application (None when not available).
        dueDate (str): Due date of the instance.
        creationDate (str): Creation date of the instance.
        lastModTime (str): Last modification time of the instance.
        closedDate (str): Closing date of the instance (empty string when not closed).
        variables (dict): Process variables of the instance, None until they are loaded.
    """
    def __init__(self, executionState: str, piid: str, name: str, bpdName: str, snapshotId: str, 
                    projectId: str, dueDate: str, creationDate: str, lastModTime: str, closedDate: str):
      """Store the values describing a process instance.

      The 'variables' attribute is initialized to None.

      Args:
          executionState (str): Execution state of the instance.
          piid (str): Process instance id.
          name (str): Instance name.
          bpdName (str): Name of the business process definition.
          snapshotId (str): Id of the snapshot.
          projectId (str): Id of the process application, may be None.
          dueDate (str): Due date.
          creationDate (str): Creation date.
          lastModTime (str): Last modification time.
          closedDate (str): Closing date, empty string when not closed.
      Returns:
          None
      Raises:
          None. (values are only stored)
      """
      self.executionState = executionState 
      self.piid = piid
      self.name = name
      self.bpdName = bpdName
      self.snapshotId = snapshotId
      self.projectId = projectId
      self.dueDate = dueDate
      self.creationDate = creationDate
      self.lastModTime = lastModTime
      self.closedDate = closedDate
      self.variables = None


# max number of consecutive failures while creating a batch of process instances
_MAX_CONSECUTIVE_CREATE_FAILURES = 5

class BpmProcessInstanceManager:
    """Creates, searches and exports process instances using the REST API of BAW.

    The authenticated calls are performed with the power user, whose login (and headers) is cached and renewed on a 401 response.

    Attributes:
        maxInstancesPerRun (int): Maximum number of instances that can be created in a run (default 10).
        createdInstancesPerRun (int): Number of instances already created (consumed) in the run.
        loggedIn (bool): True once the power user login succeeded.
        _headers (dict): REST headers, including the Authorization header after the login.
        _bpmEnvironment (bawEnv.BpmEnvironment): Environment used by the last login, None before.
        _session (requests.Session): Session reused for the authenticated calls of the power user.
    """

    def __init__(self):
        """Create the manager with default limits and a reusable HTTP session.

        Args:
            None
        Returns:
            None
        Raises:
            None. (only attributes are initialized)
        """
        self.maxInstancesPerRun = 10
        self.createdInstancesPerRun = 0
        self.loggedIn = False
        self._headers = {'Content-Type': 'application/json', 'Accept': 'application/json'}
        self._bpmEnvironment = None
        # connection reuse for the authenticated calls of the power user
        self._session = requests.Session()

    def setupMaxInstances(self, bpmEnvironment : bpmEnv.BpmEnvironment):
        """Set the maximum number of instances per run from the environment.

        The value is read from the BAW_PROCESS_INSTANCES_MAX key; if the environment or the value is None the current limit is kept.

        Args:
            bpmEnvironment (bawEnv.BpmEnvironment): Environment holding the configuration, may be None.
        Returns:
            None
        Raises:
            ValueError: if the configured value is not a valid integer.
            TypeError: if the configured value cannot be converted to int.
        """
        if bpmEnvironment != None:
            strMax = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_PROCESS_INSTANCES_MAX)
            if strMax != None:
                self.maxInstancesPerRun = int(strMax)
    
    def getmMaxInstancesPerRun(self):
      """Return the maximum number of instances that can be created per run.

      Args:
          None
      Returns:
          int: The maximum number of instances per run.
      Raises:
          None. (plain attribute access)
      """
      return self.maxInstancesPerRun

    def consumeAllInstances(self):
       """Mark all the instances of the run as already created.

       After the call consumeInstance() returns False.

       Args:
           None
       Returns:
           None
       Raises:
           None. (only an attribute is updated)
       """
       self.createdInstancesPerRun = self.maxInstancesPerRun
       
    def consumeInstance(self):
        """Consume one of the instances available in the run.

        Args:
            None
        Returns:
            bool: True if an instance was available (and the counter was incremented), False if the maximum was already reached.
        Raises:
            None. (only a counter is updated)
        """
        ok = False
        if self.createdInstancesPerRun < self.maxInstancesPerRun:
          self.createdInstancesPerRun += 1
          ok = True
        return ok

    def _ensureLogin(self, bpmEnvironment : bpmEnv.BpmEnvironment, force=False):
        """Log in with the power user only if not already logged in or if forced.

        The authorization headers are cached for next calls. The environment is stored for later re-logins.

        Args:
            bpmEnvironment (bawEnv.BpmEnvironment): Environment providing the server URLs and the power user credentials.
            force (bool): If True the login is performed even when already logged in (default False).
        Returns:
            bool: True if the power user is logged in, False if the login failed.
        Raises:
            requests.exceptions.RequestException: on network errors (including ConnectionError and Timeout) during the login requests.
            ValueError: if a login response is not valid JSON (Zen mode).
            KeyError: if a Zen login response lacks the expected token keys.
            AttributeError: if bpmEnvironment is None or the power user credentials are not configured (traditional mode).
            UnicodeEncodeError: if the credentials cannot be encoded as latin1 (traditional mode).
        """
        self._bpmEnvironment = bpmEnvironment
        if self.loggedIn == False or force:
            loggedIn, token, cookies, headers = bawSys.loginPowerUser(bpmEnvironment)
            self.loggedIn = loggedIn
            if loggedIn:
                self._headers = headers
        return self.loggedIn

    def _request(self, method: str, url: str):
        """Send an authenticated request to the server using the cached headers.

        In case of 401 (expired token) the power user logs in again and the request is retried once.

        Args:
            method (str): HTTP method (e.g. 'GET', 'POST').
            url (str): Full URL of the request.
        Returns:
            requests.Response: The response of the request (the retried one after a 401 and a successful new login).
        Raises:
            requests.exceptions.RequestException: on network errors (including ConnectionError and Timeout) of the request.
            ValueError: if the login after a 401 returns an invalid JSON (Zen mode).
            KeyError: if the login after a 401 lacks the expected token keys.
            AttributeError: if the manager never logged in (no stored environment) and a 401 is received.
            UnicodeEncodeError: if the credentials cannot be encoded as latin1 during the re-login (traditional mode).
        """
        response = self._session.request(method, url, headers=self._headers, verify=False, timeout=bawUtils.HTTP_TIMEOUT)
        if response.status_code == 401 and self._ensureLogin(self._bpmEnvironment, force=True):
            response = self._session.request(method, url, headers=self._headers, verify=False, timeout=bawUtils.HTTP_TIMEOUT)
        return response

    def createInstance(self, bpmEnvironment : bpmEnv.BpmEnvironment, runningTraditional, userName, processInfo: bawSys.BpmExposedProcessInfo, payload : str, my_headers, my_cookies=None):                
        """Start a new process instance by calling the start URL of the exposed process.

        The status code of an unsuccessful response (>= 300 and not 401) is logged as error.

        Args:
            bpmEnvironment (bawEnv.BpmEnvironment): Environment providing the base host.
            runningTraditional (bool): True if BAW is traditional; if False the case related values are read from the response.
            userName (str): User name, only used in the error log.
            processInfo (bawSys.BpmExposedProcessInfo): Information about the exposed process, providing the start URL.
            payload (str): JSON text with the input of the process, it is url-encoded in the request.
            my_headers (dict): HTTP headers of the request (including Authorization).
            my_cookies (requests.cookies.RequestsCookieJar): Cookies of the request, optional (default None).
        Returns:
            BpmProcessInstance: The started instance, or None if the response status is not 200.
        Raises:
            requests.exceptions.RequestException: on network errors (including ConnectionError and Timeout) of the POST request.
            ValueError: if a 200 response body is not valid JSON.
            KeyError: if a 200 response lacks one of the expected keys in 'data'.
            TypeError: if payload is not a string.
        """
        hostUrl : str = bawUtils.removeSlash(bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_BASE_HOST), False)
        urlStartInstance = hostUrl+processInfo.getStartUrl()+"&parts=header&params="+quote(payload, safe="")
        response = requests.post(url=urlStartInstance, headers=my_headers, cookies=my_cookies, verify=False, timeout=bawUtils.HTTP_TIMEOUT)
        if response.status_code == 200:
            data = response.json()["data"]
            commonValues = [data["state"], data["piid"], data["caseFolderID"], data["caseFolderServerName"], data["result"], 
                            data["startingDocumentServerName"], data["parentCaseId"], data["parentActivityId"], data["workflowApplication"]]
            if runningTraditional == False:
                caseValues = [data["caseIdentifier"], data["caseTypeId"], data["caseStageStatus"], data["caseProcessTypeLocation"]]
            else:
                caseValues = [None, None, None, None]
            return BpmProcessInstance(*commonValues, *caseValues)
        else:
            if response.status_code >= 300 and response.status_code != 401:
                logging.error("createInstance error, user %s, status code [%d], message [%s]", userName, response.status_code, response.text)
        return None

    def searchProcessInstances(self, bpmEnvironment : bpmEnv.BpmEnvironment, bpdName: str, status: str, dateFrom: str, dateTo: str):
        """Search the process instances of the configured process application.

        The search is performed with the power user and filtered by status and modification date. An unsuccessful response (>= 300 and not 401) is logged as error.

        Args:
            bpmEnvironment (bawEnv.BpmEnvironment): Environment providing the server URLs, the power user and the application acronym.
            bpdName (str): Name of the process definition used to filter the result, None for all the processes.
            status (str): Comma separated status filter (e.g. 'Active,Completed'), None or empty for no filter.
            dateFrom (str): Lower bound of the last modification time (ISO format), None or empty for no filter.
            dateTo (str): Upper bound of the last modification time (ISO format), None or empty for no filter.
        Returns:
            list: List of BpmExecProcessInstance, or None if the login failed or the response status is not 200.
        Raises:
            requests.exceptions.RequestException: on network errors (including ConnectionError and Timeout) during the login requests.
            ValueError: if a login response is not valid JSON (Zen mode).
            KeyError: if a Zen login response lacks the expected token keys.
            AttributeError: if bpmEnvironment is None or the power user credentials are not configured (traditional mode).
            UnicodeEncodeError: if the credentials cannot be encoded as latin1 (traditional mode).
            requests.exceptions.JSONDecodeError: if a 200 response body is not valid JSON (subclass of ValueError).
            KeyError: if the response lacks one of the expected keys.
            TypeError: if the application acronym is not configured or a filter is not a string.
        """
        listOfInstances = None

        if self._ensureLogin(bpmEnvironment):
            userName = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_POWER_USER_NAME)
            hostUrl : str = bawUtils.removeSlash(bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_BASE_HOST), False)
            baseUri : str = bawUtils.removeSlash(bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_BASE_URI_SERVER), False)
            appAcronym : str = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_PROCESS_APPLICATION_ACRONYM)

            statusFilter = ""
            if status != None and status != "":
                statusFilter = "&statusFilter="+quote(status, safe=",")
            
            modifiedAfter = ""
            if dateFrom != None and dateFrom != "":
                modifiedAfter = "&modifiedAfter="+quote(dateFrom, safe=":")

            modifiedBefore = ""
            if dateTo != None and dateTo != "":
                modifiedBefore = "&modifiedBefore="+quote(dateTo, safe=":")

            fullUrl = hostUrl+baseUri+"/rest/bpm/wle/v1/processes/search?projectFilter="+quote(appAcronym, safe="")+statusFilter+modifiedAfter+modifiedBefore
            response = self._request("POST", fullUrl)
            if response.status_code == 200:
                processes = response.json()["data"]["processes"]
                listOfInstances = []
                for p in processes:
                    if bpdName == None or bpdName == p["bpdName"]:
                      execProc = BpmExecProcessInstance(p["executionState"], p["piid"], p["name"], p["bpdName"], p["snapshotID"], 
                                                        p["projectID"], p["dueDate"], p["creationDate"], p["lastModificationTime"], p.get("closedDate", ""))
                      listOfInstances.append(execProc)
            else:
                if response.status_code >= 300 and response.status_code != 401:
                    logging.error("searchProcessInstances error, user %s, status code [%d], message [%s]", userName, response.status_code, response.text)

        return listOfInstances

    def _getProcessDetails(self, hostUrl, baseUri, pid):
        """Read the variables of a process instance.

        Args:
            hostUrl (str): Base host URL without trailing slash.
            baseUri (str): Base URI of the server without trailing slash.
            pid (str): Process instance id.
        Returns:
            dict: The process variables without '@metadata' entries, or None if the response status is not 200.
        Raises:
            requests.exceptions.RequestException: on network errors (including ConnectionError and Timeout) of the request.
            ValueError: if a 200 response body is not valid JSON, or if the login after a 401 returns an invalid JSON.
            KeyError: if the response lacks the expected keys.
            TypeError: if one of the arguments is not a string.
            AttributeError: if the manager never logged in and a 401 is received.
        """
        fullUrl = hostUrl+baseUri+"/rest/bpm/wle/v1/process/"+pid+"?parts=data"
        response = self._request("GET", fullUrl)
        if response.status_code == 200:
            variables = response.json()["data"]["variables"]
            return bawUtils._cleanVarData(variables)
        return None

    def exportProcessInstancesData(self, bpmEnvironment : bpmEnv.BpmEnvironment, bpdName: str, status: str, dateFrom: str, dateTo: str):
        """Search the process instances and load the variables of each one.

        Args:
            bpmEnvironment (bawEnv.BpmEnvironment): Environment providing the server URLs and the power user.
            bpdName (str): Name of the process definition used to filter the instances, None for all.
            status (str): Comma separated status filter, None or empty for no filter.
            dateFrom (str): Lower bound of the last modification time, None or empty for no filter.
            dateTo (str): Upper bound of the last modification time, None or empty for no filter.
        Returns:
            list: List of BpmExecProcessInstance with the 'variables' attribute set (None where not readable), or None if the search failed.
        Raises:
            requests.exceptions.RequestException: on network errors (including ConnectionError and Timeout) of the requests.
            ValueError: if a response body (or a login response) is not valid JSON.
            KeyError: if a response lacks the expected keys.
            AttributeError: if the environment or the power user credentials are not valid.
            TypeError: if a configuration value or a filter is not a string.
            UnicodeEncodeError: if the credentials cannot be encoded as latin1 (traditional mode).
        """
        listOfInstances = self.searchProcessInstances(bpmEnvironment, bpdName, status, dateFrom, dateTo)
        if listOfInstances != None:
            hostUrl : str = bawUtils.removeSlash(bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_BASE_HOST), False)
            baseUri : str = bawUtils.removeSlash(bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_BASE_URI_SERVER), False)
            for instance in listOfInstances:
                if bpdName == None or bpdName == instance.bpdName:
                    instance.variables = self._getProcessDetails(hostUrl, baseUri, instance.piid)
        return listOfInstances

    def getProcessInstanceByPid(self, bpmEnvironment, pid, variables=True):
        """Read a process instance (and optionally its variables) by process instance id.

        An unsuccessful response (>= 300 and not 401) is logged as error.

        Args:
            bpmEnvironment (bawEnv.BpmEnvironment): Environment providing the server URLs and the power user.
            pid (str): Process instance id.
            variables (bool): If True the process variables are loaded too (default True).
        Returns:
            BpmExecProcessInstance: The instance, or None if the login failed or the response status is not 200.
        Raises:
            requests.exceptions.RequestException: on network errors (including ConnectionError and Timeout) during the login requests.
            ValueError: if a login response is not valid JSON (Zen mode).
            KeyError: if a Zen login response lacks the expected token keys.
            AttributeError: if bpmEnvironment is None or the power user credentials are not configured (traditional mode).
            UnicodeEncodeError: if the credentials cannot be encoded as latin1 (traditional mode).
            requests.exceptions.JSONDecodeError: if a 200 response body is not valid JSON (subclass of ValueError).
            KeyError: if a response lacks the expected keys.
            TypeError: if pid is not a string.
        """
        if self._ensureLogin(bpmEnvironment):
            userName = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_POWER_USER_NAME)
            hostUrl : str = bawUtils.removeSlash(bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_BASE_HOST), False)
            baseUri : str = bawUtils.removeSlash(bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_BASE_URI_SERVER), False)

            fullUrl = hostUrl+baseUri+"/rest/bpm/wle/v1/process/"+pid+"?parts=header|data"
            response = self._request("GET", fullUrl)
            if response.status_code == 200:
                p = response.json()["data"]
                name = p["name"]
                bpdName = name.split(":")[0]

                execProc = BpmExecProcessInstance(p["executionState"], p["piid"], name, bpdName, p["snapshotID"], 
                                                  None, p["dueDate"], p["creationTime"], p["lastModificationTime"], p.get("closedDate", ""))
                if variables:
                    execProc.variables = self._getProcessDetails(hostUrl, baseUri, pid)    
                return execProc
            else:
                if response.status_code >= 300 and response.status_code != 401:
                    logging.error("getProcessInstanceByPid error, user %s, status code [%d], message [%s]", userName, response.status_code, response.text)
        return None

    def exportProcessInstancesDataByPid(self, bpmEnvironment : bpmEnv.BpmEnvironment, listOfPids):
        """Read the process instances (with variables) of a list of process instance ids.

        Ids that are not found are logged as errors and skipped.

        Args:
            bpmEnvironment (bawEnv.BpmEnvironment): Environment providing the server URLs and the power user.
            listOfPids (list): Process instance ids (str).
        Returns:
            list: List of BpmExecProcessInstance for the ids that were found.
        Raises:
            requests.exceptions.RequestException: on network errors (including ConnectionError and Timeout) of the requests.
            ValueError: if a response body (or a login response) is not valid JSON.
            KeyError: if a response lacks the expected keys.
            AttributeError: if the environment or the power user credentials are not valid.
            TypeError: if listOfPids is not iterable or an id is not a string.
            UnicodeEncodeError: if the credentials cannot be encoded as latin1 (traditional mode).
        """
        listOfInstances = []
        for pid in listOfPids:      
            procId = self.getProcessInstanceByPid(bpmEnvironment, pid)
            if procId != None:      
                listOfInstances.append( procId )
            else:
                logging.error("Process id [%s] not found", pid)          
        return listOfInstances

    @staticmethod
    def _createProcessInstancesBatch(bpmEnvironment : bpmEnv.BpmEnvironment, 
                                      bpmExposedProcessManager : bpmExpProcs.BpmExposedProcessManager,
                                      bpmProcessInstanceManager, 
                                      bpmDynamicModule,
                                      maxInstances : int, isLog=True):
      """Create a batch of process instances of randomly chosen exposed processes.

      The exposed processes are loaded (and the power user logged in) through the exposed process manager, the input payload of each instance is built by the dynamic module for the subject 'Start-<processName>'. Errors raised while creating an instance are logged and the creation is retried after one second; after 5 consecutive failures the creation is stopped and the instances created so far are returned. An instance for which no data is returned still counts in the batch.

      Args:
          bpmEnvironment (bawEnv.BpmEnvironment): Environment providing the server URLs and the power user credentials.
          bpmExposedProcessManager (bpmExpProcs.BpmExposedProcessManager): Manager of the exposed processes, loaded by this function.
          bpmProcessInstanceManager (BpmProcessInstanceManager): Manager used to create each instance.
          bpmDynamicModule (module): Dynamic module providing buildPayloadForSubject(subject, None, index) that returns a dict with the key 'jsonObject'.
          maxInstances (int): Number of instances to create.
          isLog (bool): Not used (default True).
      Returns:
          list: List of BpmProcessInstance successfully created.
      Raises:
          requests.exceptions.RequestException: on network errors while loading the exposed processes.
          ValueError: if no exposed process is available (random choice on an empty list) or a response is not valid JSON.
          KeyError: if a response lacks the expected keys.
          TypeError: if the login failed in non-traditional mode (missing token) or the payload cannot be serialized.
          AttributeError: if the power user credentials are not configured.
          UnicodeEncodeError: if the credentials cannot be encoded as latin1 (traditional mode).
          Exception: any error raised by bpmDynamicModule.buildPayloadForSubject.
      """
      listOfInstances = []
      authorizationBearerToken = bpmExposedProcessManager.LoadProcessInstancesInfos(bpmEnvironment, None)

      userName = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_POWER_USER_NAME)
      userPassword = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_POWER_USER_PASSWORD)
      runningTraditional = bawSys._isBawTraditional(bpmEnvironment)

      _headers = {'Content-Type': 'application/json', 'Accept': 'application/json'}
      if runningTraditional == False:
          _headers['Authorization'] = 'Bearer '+authorizationBearerToken
      else:
          _headers['Authorization'] = bawUtils._basicAuthHeader(userName, userPassword)

      processInfoKeys = bpmExposedProcessManager.getKeys()
      totalKeys = len(processInfoKeys)

      count = 0
      failures = 0
      while count < maxInstances:
          rndIdx : int = random.randint(0, (totalKeys-1))
          key = processInfoKeys[rndIdx]
          processName = key.split("/")[0]
          processInfo = bpmExposedProcessManager.getProcessInfos(key)  
          jsonPayloadInfos = bpmDynamicModule.buildPayloadForSubject("Start-"+processName, None, count)
          jsonPayload = jsonPayloadInfos["jsonObject"]
          strPayload = json.dumps(jsonPayload)

          try:
            processInstanceInfo = bpmProcessInstanceManager.createInstance(bpmEnvironment, runningTraditional, userName, processInfo, strPayload, _headers)
            if processInstanceInfo != None:
                listOfInstances.append(processInstanceInfo)
                logging.info("ProcessInstanceManager [%d/%d]- Created process[%s] instance id[%s] state[%s]", count+1, maxInstances, processName, processInstanceInfo.getPiid(), processInstanceInfo.getState())
            count += 1
            failures = 0
          except Exception:
            failures += 1
            logging.exception("Error creating new process instance, attempt [%d/%d]", failures, _MAX_CONSECUTIVE_CREATE_FAILURES)
            if failures >= _MAX_CONSECUTIVE_CREATE_FAILURES:
                logging.error("Too many consecutive errors creating process instances, creation stopped at [%d/%d]", count, maxInstances)
                break
            time.sleep(1)

      return listOfInstances
