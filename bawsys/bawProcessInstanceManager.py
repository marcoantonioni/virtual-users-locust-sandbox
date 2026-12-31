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
    def __init__(self, state: str, piid: str, caseFolderID: str, caseFolderServerName: str, result: str, 
                    startingDocumentServerName: str, parentCaseId: str, parentActivityId: str, workflowApplication: str,
                    caseIdentifier: str, caseTypeId: str, caseStageStatus: str, caseProcessTypeLocation: str):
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
      return self.state 

    def getPiid(self):
      return self.piid

    def getCaseFolderID(self):
      return self.caseFolderID

    def getCaseFolderServerName(self):
      return self.caseFolderServerName

    def getResult(self):
      return self.result

    def getStartingDocumentServerName(self):
      return self.startingDocumentServerName

    def getParentCaseId(self):
      return self.parentCaseId

    def getParentActivityId(self):
      return self.parentActivityId

    def getWorkflowApplication(self):
      return self.workflowApplication

    def getCaseIdentifier(self):
      return self.caseIdentifier

    def getCaseTypeId(self):
      return self.caseTypeId

    def getCaseStageStatus(self):
      return self.caseStageStatus

    def getCaseProcessTypeLocation(self):
      return self.caseProcessTypeLocation


class BpmExecProcessInstance:
    def __init__(self, executionState: str, piid: str, name: str, bpdName: str, snapshotId: str, 
                    projectId: str, dueDate: str, creationDate: str, lastModTime: str, closedDate: str):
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

    def __init__(self):
        self.maxInstancesPerRun = 10
        self.createdInstancesPerRun = 0
        self.loggedIn = False
        self._headers = {'Content-Type': 'application/json', 'Accept': 'application/json'}
        self._bpmEnvironment = None
        # connection reuse for the authenticated calls of the power user
        self._session = requests.Session()

    def setupMaxInstances(self, bpmEnvironment : bpmEnv.BpmEnvironment):
        if bpmEnvironment != None:
            strMax = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_PROCESS_INSTANCES_MAX)
            if strMax != None:
                self.maxInstancesPerRun = int(strMax)
    
    def getmMaxInstancesPerRun(self):
      return self.maxInstancesPerRun

    def consumeAllInstances(self):
       self.createdInstancesPerRun = self.maxInstancesPerRun
       
    def consumeInstance(self):
        ok = False
        if self.createdInstancesPerRun < self.maxInstancesPerRun:
          self.createdInstancesPerRun += 1
          ok = True
        return ok

    def _ensureLogin(self, bpmEnvironment : bpmEnv.BpmEnvironment, force=False):
        """
        Login with the power user only if not already logged in (or if forced), the
        authorization headers are cached for next calls
        """
        self._bpmEnvironment = bpmEnvironment
        if self.loggedIn == False or force:
            loggedIn, token, cookies, headers = bawSys.loginPowerUser(bpmEnvironment)
            self.loggedIn = loggedIn
            if loggedIn:
                self._headers = headers
        return self.loggedIn

    def _request(self, method: str, url: str):
        """
        Authenticated request, in case of 401 (expired token) login again and retry once
        """
        response = self._session.request(method, url, headers=self._headers, verify=False, timeout=bawUtils.HTTP_TIMEOUT)
        if response.status_code == 401 and self._ensureLogin(self._bpmEnvironment, force=True):
            response = self._session.request(method, url, headers=self._headers, verify=False, timeout=bawUtils.HTTP_TIMEOUT)
        return response

    def createInstance(self, bpmEnvironment : bpmEnv.BpmEnvironment, runningTraditional, userName, processInfo: bawSys.BpmExposedProcessInfo, payload : str, my_headers, my_cookies=None):                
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
        fullUrl = hostUrl+baseUri+"/rest/bpm/wle/v1/process/"+pid+"?parts=data"
        response = self._request("GET", fullUrl)
        if response.status_code == 200:
            variables = response.json()["data"]["variables"]
            return bawUtils._cleanVarData(variables)
        return None

    def exportProcessInstancesData(self, bpmEnvironment : bpmEnv.BpmEnvironment, bpdName: str, status: str, dateFrom: str, dateTo: str):
        listOfInstances = self.searchProcessInstances(bpmEnvironment, bpdName, status, dateFrom, dateTo)
        if listOfInstances != None:
            hostUrl : str = bawUtils.removeSlash(bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_BASE_HOST), False)
            baseUri : str = bawUtils.removeSlash(bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_BASE_URI_SERVER), False)
            for instance in listOfInstances:
                if bpdName == None or bpdName == instance.bpdName:
                    instance.variables = self._getProcessDetails(hostUrl, baseUri, instance.piid)
        return listOfInstances

    def getProcessInstanceByPid(self, bpmEnvironment, pid, variables=True):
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
