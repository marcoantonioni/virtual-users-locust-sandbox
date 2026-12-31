"""
https://opensource.org/license/mit/
MIT License

Author: Antonioni Marco

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""

import requests, random, logging, sys, re
from json import JSONDecodeError
import bawsys.bawEnvironment as bpmEnv
import bawsys.bawUtils as bawUtils
from requests.auth import HTTPBasicAuth

#==========================================================================

class ApplicationSnapshotInfo:
    def __init__(self, appSnapInfo):
        self.snapName = appSnapInfo["name"]
        self.snapId = appSnapInfo["ID"] # 2064
        self.snapAcronym = appSnapInfo["acronym"]
        self.snapActive = appSnapInfo["active"]
        self.snapTip = appSnapInfo["snapshotTip"]
        self.snapBranchID = appSnapInfo["branchID"] # 2063

class ApplicationInfo:
    def __init__(self, appInfo):
        self.appId = appInfo["ID"] # 2066
        self.appAcronym = appInfo["shortName"]
        self.appname = appInfo["name"]
        self.appDefVersion = appInfo["defaultVersion"]
        self.appDefBranchId = appInfo["defaultBranchID"] # 2063
        self.versions = []

        items = appInfo["installedSnapshots"]
        for item in items:
            self.versions.append(ApplicationSnapshotInfo(item))

class BpmGroupInfo:
    def __init__(self, grp):
        self.groupID = None
        self.groupName = None
        self.displayName = None
        self.description = None
        self.deleted = False
        self.members = None
        self.operateGroup = None
        if grp != None:
            self.groupID = grp["groupID"]
            self.groupName = grp["groupName"]
            self.displayName = grp["displayName"]
            self.deleted = grp["deleted"]
            try:
                self.members = grp["members"]
            except KeyError:
                pass
            try:
                self.description = grp["description"]
            except KeyError:
                pass

class BpmGroupOperate:
    def __init__(self, name, users):
        self.groupName = name
        self.members = users

class TeamBindingInfo:
    def __init__(self, tbi):
        self.name = None
        self.participantId = None
        self.managerName = None
        self.userMembers = None
        self.groupMembers = None
        self.operateTeam = None
        if tbi != None:
            self.name = tbi["name"]
            self.participantId = tbi["participant_id"]
            self.userMembers = tbi["user_members"]
            self.groupMembers = tbi["group_members"]
            try:
                self.managerName = tbi["manager_name"]
            except KeyError:
                pass

class TeamBindingOperate:
    def __init__(self, name, group, users, managerGroup):
        self.groupName = name
        self.members = users
        self.managerGroup = managerGroup
        if group != "": 
            self.groups = [group]
        else:
            self.groups = []

class BpmExposedProcessInfo:
    def __init__(self, appName, appAcronym, snapshotName, tip, processName, appId, appBpdId, startUrl):
        self.appName : str = appName
        self.appAcronym : str = appAcronym
        self.snapshotName : str = snapshotName
        if self.snapshotName == None:
            self.snapshotName = ""
        self.tip : bool = tip
        self.processName : str = processName
        self.appId : str = appId
        self.appBpdId : str = appBpdId
        self.startUrl : str = startUrl

        # print("BpmExposedProcessInfo",appName, appAcronym, snapshotName, tip, processName, appId, appBpdId)

    def getKey(self):
        return self.getAppProcessName()+"/"+self.getAppName()+"/"+self.getAppAcronym()+"/"+self.getSnapshotName()

    def getAppName(self):
        return self.appName
    
    def getAppAcronym(self):
        return self.appAcronym
    
    def getSnapshotName(self):
        return self.snapshotName
    
    def isTip(self):
        return self.tip
    
    def getAppProcessName(self):
        return self.processName
    
    def getAppId(self):
        return self.appId
    
    def getAppBpdId(self):
        return self.appBpdId

    def getStartUrl(self):
        return self.startUrl

class BpmFederatedSystem:
    restUrlPrefix : str = None # /...server-base-uri.../rest/bpm/wle
    systemID : str = None
    displayName : str = None
    systemType : str = None # SYSTEM_TYPE_WLE | SYSTEM_TYPE_CASE
    id : str = None
    taskCompletionUrlPrefix : str = None # /...server-base-uri.../teamworks
    version : str = None
    indexRefreshInterval : int = 0
    statusCode : str = None
    targetObjectStoreName : str = None # present only if systemType==SYSTEM_TYPE_CASE

    def __init__(self, restUrlPrefix, systemID, displayName, systemType, id, taskCompletionUrlPrefix, version, indexRefreshInterval, statusCode, targetObjectStoreName):
        self.restUrlPrefix = restUrlPrefix
        self.systemID = systemID
        self.displayName = displayName
        self.systemType = systemType
        self.id = id
        self.taskCompletionUrlPrefix = taskCompletionUrlPrefix
        self.version = version
        self.indexRefreshInterval = indexRefreshInterval
        self.statusCode = statusCode
        self.targetObjectStoreName = targetObjectStoreName

    def getSystemID(self):
        return self.systemID

    def getRestUrlPrefix(self):
        return self.restUrlPrefix

    def getStatusCode(self):
        return self.statusCode

class BpmTask:

    def __init__(self, task):

        self.state: str = None
        self.variableNames = []
        self.actions = []
        self.data: dict = None
        self.federatedSystem : BpmFederatedSystem = None

        self.id = task["TASK.TKIID"]
        self.status = task["STATUS"]
        self.subject = task["TAD_DISPLAY_NAME"]
        self.role = task["ASSIGNED_TO_ROLE_DISPLAY_NAME"]
        self.processAppAcronym = task["PROCESS_APP_ACRONYM"]
        self.processName = ""
        # next differs fields between traditional and container runtime
        # systemID is present only for federated systems
        self.systemID = task.get("systemID") or ""
        # null if Tip
        self.snapshotName = task.get("SNAPSHOT_NAME", "")
        self.snapshotId = task.get("SNAPSHOT_ID", "")
        if "PT_NAME" in task:
            self.processName = task["PT_NAME"]
        elif "PI_NAME" in task:
            self.processName = task["PI_NAME"].split(":")[0]

    def getId(self):
        return self.id

    def getStatus(self):
        return self.status
    
    def getSubject(self):
        return self.subject
    
    def getState(self):
        return self.state

    def setState(self, state):
        self.state = state
    
    def getRole(self):
        return self.role

    def getSystemID(self):
        return self.systemID
    
    def getProcessName(self):
        return self.processName
    
    def getProcessAppAcronym(self):
        return self.processAppAcronym
    
    def getSnapshotName(self):
        return self.snapshotName

    def getSnapshotId(self):
        return self.snapshotId

    def getVariableNames(self):
        return self.variableNames
    def setVariableNames(self, variableNames):
        self.variableNames = variableNames

    def getActions(self):
        return self.actions
    
    def setActions(self, actions):
        self.actions = actions

    def hasAction(self, action):
        return action in self.actions
    
    def setTaskData(self, data):
        self.data = data

    def getTaskData(self):
        return self.data

    def setFederatedSystem(self, fedSys):
        self.federatedSystem = fedSys

    def getFederatedSystem(self):
        return self.federatedSystem

    def isFederatedSystem(self):
        return self.federatedSystem != None

    def buildListOfVarNames(self):
        return ",".join(self.getVariableNames())

class BpmTaskList:
    count : int = 0
    bpmTasks : BpmTask = None

    def __init__(self, count, bpmTasks):
        self.count = count
        self.bpmTasks = bpmTasks
        self.bpmFederatedSystems = dict()

    def getCount(self):
        return self.count

    def getTasks(self):
        return self.bpmTasks
    
    def getPreparedTask( self, idx ):
        bpmTask : BpmTask = self.getTasks()[idx]
        if bpmTask != None:
            fedSys = self.bpmFederatedSystems.get(bpmTask.getSystemID())
            if fedSys != None:
                bpmTask.setFederatedSystem(fedSys)
        return bpmTask
    
    def getPreparedTaskRandom(self):
        idx : int = random.randint(0, self.getCount()-1)
        return self.getPreparedTask( idx )
    
    def setFederationInfos( self, listOfBpmSystems ):
        for bpmSystem in listOfBpmSystems:
            targetObjectStoreName = None
            systemType = bpmSystem["systemType"]
            if systemType == "SYSTEM_TYPE_CASE":
                targetObjectStoreName = bpmSystem["targetObjectStoreName"]
            bpmFedSys : BpmFederatedSystem = BpmFederatedSystem(bpmSystem["restUrlPrefix"], bpmSystem["systemID"], bpmSystem["displayName"], systemType, bpmSystem["id"], bpmSystem["taskCompletionUrlPrefix"], bpmSystem["version"], bpmSystem["indexRefreshInterval"], bpmSystem["statusCode"], targetObjectStoreName)
            self.bpmFederatedSystems[bpmFedSys.getSystemID()] = bpmFedSys

#==========================================================================


# 20240905 added bpmEnvironment param 
def _csrfToken(bpmEnvironment : bpmEnv.BpmEnvironment, baseHost, userName, userPassword):
    csrfToken : str = None
    my_headers = {'Content-Type': 'application/json'}
    basic = HTTPBasicAuth(userName, userPassword)

    # 20240815 (da verificare con test carico)
    baseUri = bpmEnvironment.getValue(bpmEnvironment.keyBAW_BASE_URI_SERVER)

    response = requests.post(url=baseHost+baseUri+"/ops/system/login", headers=my_headers, data="{}", verify=False, auth=basic, timeout=bawUtils.HTTP_TIMEOUT)
    #response = requests.post(url=baseHost+"/bas/bpm/system/login", headers=my_headers, data="{}", verify=False, auth=basic)
    
    if logging.getLogger().isEnabledFor(logging.DEBUG):
        logging.debug("_csrfToken status code: %s", response.status_code)
    if response.status_code < 300:
        try:
            csrfToken = response.json()["csrf_token"]                
        except JSONDecodeError:
            logging.error("_csrfToken error, user %s, response could not be decoded as JSON", userName)
        except KeyError:
            logging.error("_csrfToken error, user %s, did not contain expected key 'csrf_token'", userName)
    else:
        logging.error("_csrfToken error, status code: %d, message: %s", response.status_code, response.text)
    return csrfToken

def preparePropertyItem(item, key):
    try:
        t = item[key]
        if t != None:
            return t.strip()
    except KeyError:
        pass
    return None

def getUserNumber( userId : str ):
    # error if empty or first char is a number
    if not userId or '0' <= userId[0] <= '9':
        return None
    
    # error if last char is not a number
    if not ('0' <= userId[-1] <= '9'):
        return None
    
    matchNumbers = re.search(r'\d+', userId)
    matchStart = matchNumbers.start()
    userName = userId[0:matchStart]
    userNum = int ( matchNumbers.group() )
    return {'name': userName, 'number': userNum}

def usersRange( userId: str ):
    rangeOfUsers = None
    if userId != None and userId.find("..") != -1:
        uSegs = userId.split("..")
        if len(uSegs) == 2:
            infoFrom = getUserNumber( uSegs[0] )
            infoTo = getUserNumber( uSegs[1] )
            if infoFrom == None or infoTo == None or infoFrom["name"] != infoTo["name"]:
                logging.error("ERROR: wrong user names in range definition, error in %s", userId)
                sys.exit()
            if infoFrom["number"] <= infoTo["number"]:
                rangeOfUsers = {'infoFrom': infoFrom, 'infoTo': infoTo}
            else:
                logging.error("ERROR: wrong sequence for user number in range definition, error in %s", userId)
                sys.exit()
        else:
            logging.error("ERROR: wrong user range definition, error in %s", userId)
            sys.exit()
    return rangeOfUsers

def expandUserNames( userId: str ):
    """
    Returns the list of user names defined by userId, a single name or a range like 'user1..user10'
    """
    rangeOfUsers = usersRange( userId )
    if rangeOfUsers == None:
        return [userId]
    infoFrom = rangeOfUsers["infoFrom"]
    infoTo = rangeOfUsers["infoTo"]
    return [infoFrom["name"]+str(num) for num in range(infoFrom["number"], infoTo["number"] + 1)]

def _isBawTraditional( bpmEnvironment : bpmEnv.BpmEnvironment ):
    runTraditional = False

    # runMode = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_TASK_LIST_STRATEGY)    
    # if runMode == bpmEnv.BpmEnvironment.valBAW_TASK_LIST_STRATEGY_STANDALONE:
    #     runTraditional = True
    runMode = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_DEPLOYMENT_MODE)    
    if runMode == bpmEnv.BpmEnvironment.valBAW_DEPLOYMENT_MODE_TRADITIONAL:
        runTraditional = True
    return runTraditional

def _loginZen(bpmEnvironment : bpmEnv.BpmEnvironment, userName = None, userPassword = None):
    iamUrl = bawUtils.removeSlash(bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_IAM_HOST), False)
    hostUrl = bawUtils.removeSlash(bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_BASE_HOST), False)
    if userName == None or userPassword == None:
        userName = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_POWER_USER_NAME)
        userPassword = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_POWER_USER_PASSWORD)

    # form data is url-encoded by requests, safe for passwords with special characters
    params = {"grant_type": "password", "scope": "openid", "username": userName, "password": userPassword}
    my_headers = {'Content-Type': 'application/x-www-form-urlencoded;charset=UTF-8'}
    urlIdTk=iamUrl+"/idprovider/v1/auth/identitytoken"

    if logging.getLogger().isEnabledFor(logging.DEBUG):
        logging.debug("URL Login ZEN: %s", urlIdTk)

    response = requests.post(url=urlIdTk, data=params, headers=my_headers, verify=False, timeout=bawUtils.HTTP_TIMEOUT)
    
    if response.status_code == 200:
        access_token = response.json()["access_token"]
        my_headers = {'username': userName, 'iam-token': access_token }
        response = requests.get(url=hostUrl+"/v1/preauth/validateAuth", headers=my_headers, verify=False, timeout=bawUtils.HTTP_TIMEOUT)
        if response.status_code == 200:
            return response.json()["accessToken"]
    return None

def _loginTraditional(bpmEnvironment : bpmEnv.BpmEnvironment, userName: str, userPassword: str):
    hostUrl = bawUtils.removeSlash(bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_BASE_HOST), False)
    baseUri = bawUtils.removeSlash(bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_BASE_URI_SERVER), False)
    my_headers = {'Accept': 'application/json'}    
    fullUrl = hostUrl+baseUri+"/rest/bpm/wle/v1/user/current?includeInternalMemberships=false&includeEditableUserPreferences=false&parts=none"
    response = requests.get(url=fullUrl, headers=my_headers, verify=False, auth = HTTPBasicAuth(userName, userPassword), timeout=bawUtils.HTTP_TIMEOUT)
    if response.status_code == 200:
        return response.cookies
    logging.error("_loginTraditional error, status code: %d, message: %s", response.status_code, response.text)
    return None

def loginPowerUser(bpmEnvironment : bpmEnv.BpmEnvironment):
    """
    Login with the configured power user.

    Returns:
    tuple (loggedIn, authorizationBearerToken, cookieTraditional, headers)
    where headers are the REST headers (with 'Authorization') to be used by the caller
    """
    userName = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_POWER_USER_NAME)
    userPassword = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_POWER_USER_PASSWORD)
    headers = {'Content-Type': 'application/json', 'Accept': 'application/json'}
    authorizationBearerToken = None
    cookieTraditional = None
    if _isBawTraditional(bpmEnvironment):
        cookieTraditional = _loginTraditional(bpmEnvironment, userName, userPassword)
        loggedIn = cookieTraditional != None
        if loggedIn:
            headers['Authorization'] = bawUtils._basicAuthHeader(userName, userPassword)
    else:
        authorizationBearerToken = _loginZen(bpmEnvironment, userName, userPassword)
        loggedIn = authorizationBearerToken != None
        if loggedIn:
            headers['Authorization'] = 'Bearer '+authorizationBearerToken
    return loggedIn, authorizationBearerToken, cookieTraditional, headers
