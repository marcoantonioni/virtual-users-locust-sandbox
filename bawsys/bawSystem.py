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
    """Snapshot of a process application installed on the BAW server.

    Attributes:
        snapName (str): Snapshot name.
        snapId (str): Snapshot identifier (ID).
        snapAcronym (str): Snapshot acronym.
        snapActive (bool): True if the snapshot is active.
        snapTip (bool): True if the snapshot is the tip (current work in progress).
        snapBranchID (str): Identifier of the branch the snapshot belongs to.
    """
    def __init__(self, appSnapInfo):
        """Build the snapshot info from the server JSON.

        Args:
            appSnapInfo (dict): Snapshot dictionary returned by the server; must contain the keys 'name', 'ID', 'acronym', 'active', 'snapshotTip' and 'branchID'.
        Returns:
            None
        Raises:
            KeyError: if one of the expected keys is missing from appSnapInfo.
            TypeError: if appSnapInfo is None or not subscriptable.
        """
        self.snapName = appSnapInfo["name"]
        self.snapId = appSnapInfo["ID"] # 2064
        self.snapAcronym = appSnapInfo["acronym"]
        self.snapActive = appSnapInfo["active"]
        self.snapTip = appSnapInfo["snapshotTip"]
        self.snapBranchID = appSnapInfo["branchID"] # 2063

class ApplicationInfo:
    """Process application installed on the BAW server, with its installed snapshots.

    Attributes:
        appId (str): Application identifier (ID).
        appAcronym (str): Application short name (acronym).
        appname (str): Application name.
        appDefVersion (str): Default snapshot version name.
        appDefBranchId (str): Identifier of the default branch.
        versions (list[ApplicationSnapshotInfo]): Installed snapshots of the application.
    """
    def __init__(self, appInfo):
        """Build the application info, including its installed snapshots, from the server JSON.

        Args:
            appInfo (dict): Application dictionary returned by the server; must contain 'ID', 'shortName', 'name', 'defaultVersion', 'defaultBranchID' and 'installedSnapshots' (list of snapshot dictionaries).
        Returns:
            None
        Raises:
            KeyError: if one of the expected keys is missing from appInfo or from a snapshot dictionary.
            TypeError: if appInfo is None/not subscriptable or 'installedSnapshots' is not iterable.
        """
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
    """Information about a BPM group.

    Attributes:
        groupID (str): Group identifier, None if no group data was supplied.
        groupName (str): Group name, None if no group data was supplied.
        displayName (str): Group display name, None if no group data was supplied.
        description (str): Group description, None if absent.
        deleted (bool): True if the group is flagged as deleted (default False).
        members (list): Group members as returned by the server, None if absent.
        operateGroup (BpmGroupOperate): Optional group definition to apply on the server, None by default.
    """
    def __init__(self, grp):
        """Build the group info from the server JSON.

        Args:
            grp (dict): Group dictionary returned by the server, or None to create an empty instance. 'groupID', 'groupName', 'displayName' and 'deleted' are mandatory; 'members' and 'description' are optional.
        Returns:
            None
        Raises:
            KeyError: if grp is not None and a mandatory key is missing ('members'/'description' are optional and a missing key is ignored).
            TypeError: if grp is not None and not subscriptable.
        """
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
    """Definition of a group (name and members) to be created or updated on the server.

    Attributes:
        groupName (str): Group name.
        members (list): User names that are members of the group.
    """
    def __init__(self, name, users):
        """Store the group name and its members.

        Args:
            name (str): Group name.
            users (list): User names that are members of the group.
        Returns:
            None
        Raises:
            None. (values are only stored)
        """
        self.groupName = name
        self.members = users

class TeamBindingInfo:
    """Information about a team binding.

    Attributes:
        name (str): Team name, None if no data was supplied.
        participantId (str): Participant identifier, None if no data was supplied.
        managerName (str): Name of the manager group, None if absent.
        userMembers (list): User members of the team, None if no data was supplied.
        groupMembers (list): Group members of the team, None if no data was supplied.
        operateTeam (TeamBindingOperate): Optional team definition to apply on the server, None by default.
    """
    def __init__(self, tbi):
        """Build the team binding info from the server JSON.

        Args:
            tbi (dict): Team binding dictionary returned by the server, or None to create an empty instance. 'name', 'participant_id', 'user_members' and 'group_members' are mandatory; 'manager_name' is optional.
        Returns:
            None
        Raises:
            KeyError: if tbi is not None and a mandatory key is missing ('manager_name' is optional and a missing key is ignored).
            TypeError: if tbi is not None and not subscriptable.
        """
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
    """Definition of a team binding (name, groups, users and manager group) to be applied on the server.

    Attributes:
        groupName (str): Team name.
        members (list): User names that are members of the team.
        managerGroup (str): Name of the manager group.
        groups (list[str]): Group names bound to the team; empty when no group was given.
    """
    def __init__(self, name, group, users, managerGroup):
        """Store the team binding definition.

        Args:
            name (str): Team name.
            group (str): Name of the group to bind; an empty string means no group.
            users (list): User names that are members of the team.
            managerGroup (str): Name of the manager group.
        Returns:
            None
        Raises:
            None. (values are only stored)
        """
        self.groupName = name
        self.members = users
        self.managerGroup = managerGroup
        if group != "": 
            self.groups = [group]
        else:
            self.groups = []

class BpmExposedProcessInfo:
    """Information about a process exposed (startable) by a process application snapshot.

    Attributes:
        appName (str): Process application name.
        appAcronym (str): Process application acronym.
        snapshotName (str): Snapshot name, empty string if None was supplied.
        tip (bool): True if the snapshot is the tip.
        processName (str): Exposed process name.
        appId (str): Process application identifier.
        appBpdId (str): Identifier of the business process definition.
        startUrl (str): URL used to start the process.
    """
    def __init__(self, appName, appAcronym, snapshotName, tip, processName, appId, appBpdId, startUrl):
        """Store the exposed process information.

        Args:
            appName (str): Process application name.
            appAcronym (str): Process application acronym.
            snapshotName (str): Snapshot name; None is converted to an empty string.
            tip (bool): True if the snapshot is the tip.
            processName (str): Exposed process name.
            appId (str): Process application identifier.
            appBpdId (str): Identifier of the business process definition.
            startUrl (str): URL used to start the process.
        Returns:
            None
        Raises:
            None. (values are only stored)
        """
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
        """Build a key that identifies the exposed process.

        Args:
            None
        Returns:
            str: Key in the form 'processName/appName/appAcronym/snapshotName'.
        Raises:
            TypeError: if one of the components is not a string (e.g. None).
        """
        return self.getAppProcessName()+"/"+self.getAppName()+"/"+self.getAppAcronym()+"/"+self.getSnapshotName()

    def getAppName(self):
        """Return the process application name.

        Args:
            None
        Returns:
            str: Process application name.
        Raises:
            None. (plain attribute access)
        """
        return self.appName
    
    def getAppAcronym(self):
        """Return the process application acronym.

        Args:
            None
        Returns:
            str: Process application acronym.
        Raises:
            None. (plain attribute access)
        """
        return self.appAcronym
    
    def getSnapshotName(self):
        """Return the snapshot name.

        Args:
            None
        Returns:
            str: Snapshot name (empty string if none).
        Raises:
            None. (plain attribute access)
        """
        return self.snapshotName
    
    def isTip(self):
        """Return whether the snapshot is the tip.

        Args:
            None
        Returns:
            bool: True if the snapshot is the tip.
        Raises:
            None. (plain attribute access)
        """
        return self.tip
    
    def getAppProcessName(self):
        """Return the exposed process name.

        Args:
            None
        Returns:
            str: Process name.
        Raises:
            None. (plain attribute access)
        """
        return self.processName
    
    def getAppId(self):
        """Return the process application identifier.

        Args:
            None
        Returns:
            str: Process application identifier.
        Raises:
            None. (plain attribute access)
        """
        return self.appId
    
    def getAppBpdId(self):
        """Return the business process definition identifier.

        Args:
            None
        Returns:
            str: Business process definition identifier.
        Raises:
            None. (plain attribute access)
        """
        return self.appBpdId

    def getStartUrl(self):
        """Return the URL used to start the process.

        Args:
            None
        Returns:
            str: Start URL.
        Raises:
            None. (plain attribute access)
        """
        return self.startUrl

class BpmFederatedSystem:
    """A federated system (BAW or case) registered in the BAW federation.

    Attributes:
        restUrlPrefix (str): REST URL prefix, e.g. '/...server-base-uri.../rest/bpm/wle'.
        systemID (str): System identifier.
        displayName (str): System display name.
        systemType (str): 'SYSTEM_TYPE_WLE' or 'SYSTEM_TYPE_CASE'.
        id (str): Federated system id.
        taskCompletionUrlPrefix (str): Task completion URL prefix, e.g. '/...server-base-uri.../teamworks'.
        version (str): System version.
        indexRefreshInterval (int): Index refresh interval (default 0).
        statusCode (str): Status code of the system.
        targetObjectStoreName (str): Target object store name, present only if systemType is SYSTEM_TYPE_CASE.
    """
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
        """Store the federated system information.

        Args:
            restUrlPrefix (str): REST URL prefix of the system.
            systemID (str): System identifier.
            displayName (str): System display name.
            systemType (str): 'SYSTEM_TYPE_WLE' or 'SYSTEM_TYPE_CASE'.
            id (str): Federated system id.
            taskCompletionUrlPrefix (str): Task completion URL prefix.
            version (str): System version.
            indexRefreshInterval (int): Index refresh interval.
            statusCode (str): Status code of the system.
            targetObjectStoreName (str): Target object store name; None unless systemType is SYSTEM_TYPE_CASE.
        Returns:
            None
        Raises:
            None. (values are only stored)
        """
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
        """Return the system identifier.

        Args:
            None
        Returns:
            str: System identifier.
        Raises:
            None. (plain attribute access)
        """
        return self.systemID

    def getRestUrlPrefix(self):
        """Return the REST URL prefix.

        Args:
            None
        Returns:
            str: REST URL prefix.
        Raises:
            None. (plain attribute access)
        """
        return self.restUrlPrefix

    def getStatusCode(self):
        """Return the status code of the system.

        Args:
            None
        Returns:
            str: Status code.
        Raises:
            None. (plain attribute access)
        """
        return self.statusCode

class BpmTask:

    """A BAW task, built from a task-list entry and enriched with state, actions and data.

    Attributes:
        state (str): Task state, None until set with setState().
        variableNames (list[str]): Names of the task variables (default empty).
        actions (list[str]): Actions available on the task (default empty).
        data (dict): Task data, None until set with setTaskData().
        federatedSystem (BpmFederatedSystem): Federated system the task belongs to, None if not federated.
        id (str): Task identifier (TASK.TKIID).
        status (str): Task status.
        subject (str): Task display name.
        role (str): Display name of the role the task is assigned to.
        processAppAcronym (str): Acronym of the process application.
        processName (str): Process name, empty string if not available.
        systemID (str): Federated system identifier, empty string if not federated.
        snapshotName (str): Snapshot name, empty string/None for the tip.
        snapshotId (str): Snapshot identifier, empty string if absent.
    """
    def __init__(self, task):

        """Build the task from a task-list entry returned by the server.

        Args:
            task (dict): Task dictionary; must contain 'TASK.TKIID', 'STATUS', 'TAD_DISPLAY_NAME', 'ASSIGNED_TO_ROLE_DISPLAY_NAME' and 'PROCESS_APP_ACRONYM'. 'systemID', 'SNAPSHOT_NAME', 'SNAPSHOT_ID', 'PT_NAME' and 'PI_NAME' are optional (the process name is taken from 'PT_NAME' or else from 'PI_NAME' before the first ':').
        Returns:
            None
        Raises:
            KeyError: if one of the mandatory keys is missing from task.
            TypeError: if task is None or not a mapping.
            AttributeError: if 'PI_NAME' is present but is not a string.
        """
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
        """Return the task identifier.

        Args:
            None
        Returns:
            str: Task identifier.
        Raises:
            None. (plain attribute access)
        """
        return self.id

    def getStatus(self):
        """Return the task status.

        Args:
            None
        Returns:
            str: Task status.
        Raises:
            None. (plain attribute access)
        """
        return self.status
    
    def getSubject(self):
        """Return the task subject (display name).

        Args:
            None
        Returns:
            str: Task display name.
        Raises:
            None. (plain attribute access)
        """
        return self.subject
    
    def getState(self):
        """Return the task state.

        Args:
            None
        Returns:
            str: Task state, None if not set.
        Raises:
            None. (plain attribute access)
        """
        return self.state

    def setState(self, state):
        """Set the task state.

        Args:
            state (str): New task state.
        Returns:
            None
        Raises:
            None. (value is only stored)
        """
        self.state = state
    
    def getRole(self):
        """Return the display name of the role the task is assigned to.

        Args:
            None
        Returns:
            str: Role display name.
        Raises:
            None. (plain attribute access)
        """
        return self.role

    def getSystemID(self):
        """Return the federated system identifier of the task.

        Args:
            None
        Returns:
            str: System identifier, empty string if not federated.
        Raises:
            None. (plain attribute access)
        """
        return self.systemID
    
    def getProcessName(self):
        """Return the process name.

        Args:
            None
        Returns:
            str: Process name, empty string if not available.
        Raises:
            None. (plain attribute access)
        """
        return self.processName
    
    def getProcessAppAcronym(self):
        """Return the process application acronym.

        Args:
            None
        Returns:
            str: Process application acronym.
        Raises:
            None. (plain attribute access)
        """
        return self.processAppAcronym
    
    def getSnapshotName(self):
        """Return the snapshot name.

        Args:
            None
        Returns:
            str: Snapshot name.
        Raises:
            None. (plain attribute access)
        """
        return self.snapshotName

    def getSnapshotId(self):
        """Return the snapshot identifier.

        Args:
            None
        Returns:
            str: Snapshot identifier.
        Raises:
            None. (plain attribute access)
        """
        return self.snapshotId

    def getVariableNames(self):
        """Return the names of the task variables.

        Args:
            None
        Returns:
            list[str]: Variable names.
        Raises:
            None. (plain attribute access)
        """
        return self.variableNames
    def setVariableNames(self, variableNames):
        """Set the names of the task variables.

        Args:
            variableNames (list[str]): Variable names.
        Returns:
            None
        Raises:
            None. (value is only stored)
        """
        self.variableNames = variableNames

    def getActions(self):
        """Return the actions available on the task.

        Args:
            None
        Returns:
            list[str]: Task actions.
        Raises:
            None. (plain attribute access)
        """
        return self.actions
    
    def setActions(self, actions):
        """Set the actions available on the task.

        Args:
            actions (list[str]): Task actions.
        Returns:
            None
        Raises:
            None. (value is only stored)
        """
        self.actions = actions

    def hasAction(self, action):
        """Check whether an action is available on the task.

        Args:
            action (str): Action name to look for.
        Returns:
            bool: True if the action is in the task actions, False otherwise.
        Raises:
            TypeError: if the actions attribute has been set to None.
        """
        return action in self.actions
    
    def setTaskData(self, data):
        """Set the task data.

        Args:
            data (dict): Task data.
        Returns:
            None
        Raises:
            None. (value is only stored)
        """
        self.data = data

    def getTaskData(self):
        """Return the task data.

        Args:
            None
        Returns:
            dict: Task data, None if not set.
        Raises:
            None. (plain attribute access)
        """
        return self.data

    def setFederatedSystem(self, fedSys):
        """Set the federated system the task belongs to.

        Args:
            fedSys (BpmFederatedSystem): Federated system; None for a non-federated task.
        Returns:
            None
        Raises:
            None. (value is only stored)
        """
        self.federatedSystem = fedSys

    def getFederatedSystem(self):
        """Return the federated system the task belongs to.

        Args:
            None
        Returns:
            BpmFederatedSystem: Federated system, None if not set.
        Raises:
            None. (plain attribute access)
        """
        return self.federatedSystem

    def isFederatedSystem(self):
        """Check whether the task belongs to a federated system.

        Args:
            None
        Returns:
            bool: True if a federated system has been set, False otherwise.
        Raises:
            None. (plain comparison)
        """
        return self.federatedSystem != None

    def buildListOfVarNames(self):
        """Build the comma-separated list of the task variable names.

        Args:
            None
        Returns:
            str: Variable names joined by ',' (empty string if there are none).
        Raises:
            TypeError: if a variable name is not a string or the variable names have been set to None.
        """
        return ",".join(self.getVariableNames())

class BpmTaskList:
    """List of BAW tasks with the federated systems they refer to.

    Attributes:
        count (int): Number of tasks in the list.
        bpmTasks (list[BpmTask]): The tasks.
        bpmFederatedSystems (dict): Federated systems keyed by systemID (str) with BpmFederatedSystem values.
    """
    count : int = 0
    bpmTasks : BpmTask = None

    def __init__(self, count, bpmTasks):
        """Store the tasks and initialise the federated systems map.

        Args:
            count (int): Number of tasks.
            bpmTasks (list[BpmTask]): The tasks.
        Returns:
            None
        Raises:
            None. (values are only stored)
        """
        self.count = count
        self.bpmTasks = bpmTasks
        self.bpmFederatedSystems = dict()

    def getCount(self):
        """Return the number of tasks.

        Args:
            None
        Returns:
            int: Number of tasks.
        Raises:
            None. (plain attribute access)
        """
        return self.count

    def getTasks(self):
        """Return the tasks.

        Args:
            None
        Returns:
            list[BpmTask]: The tasks.
        Raises:
            None. (plain attribute access)
        """
        return self.bpmTasks
    
    def getPreparedTask( self, idx ):
        """Return the task at the given index with its federated system attached.

        Args:
            idx (int): Index of the task in the list.
        Returns:
            BpmTask: The task, with the federated system set when its systemID is found in bpmFederatedSystems.
        Raises:
            IndexError: if idx is out of range.
            TypeError: if the tasks list is None.
        """
        bpmTask : BpmTask = self.getTasks()[idx]
        if bpmTask != None:
            fedSys = self.bpmFederatedSystems.get(bpmTask.getSystemID())
            if fedSys != None:
                bpmTask.setFederatedSystem(fedSys)
        return bpmTask
    
    def getPreparedTaskRandom(self):
        """Return a randomly chosen task with its federated system attached.

        Args:
            None
        Returns:
            BpmTask: A random task, prepared as in getPreparedTask().
        Raises:
            ValueError: if the list is empty (count is 0).
            IndexError: if count is greater than the real number of tasks.
            TypeError: if the tasks list is None.
        """
        idx : int = random.randint(0, self.getCount()-1)
        return self.getPreparedTask( idx )
    
    def setFederationInfos( self, listOfBpmSystems ):
        """Register the federated systems from the server JSON.

        The systems are stored in bpmFederatedSystems keyed by systemID.

        Args:
            listOfBpmSystems (list[dict]): Federated systems; each dictionary must contain 'restUrlPrefix', 'systemID', 'displayName', 'systemType', 'id', 'taskCompletionUrlPrefix', 'version', 'indexRefreshInterval' and 'statusCode', plus 'targetObjectStoreName' when systemType is 'SYSTEM_TYPE_CASE'.
        Returns:
            None
        Raises:
            KeyError: if one of the expected keys is missing.
            TypeError: if listOfBpmSystems is None or not iterable.
        """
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
    """Obtain a CSRF token by performing a login on the BAW ops system endpoint.

    Performs an HTTP POST (TLS verification disabled, timeout bawUtils.HTTP_TIMEOUT). JSON decoding errors, missing keys and non-success status codes are caught and logged as errors.

    Args:
        bpmEnvironment (bawEnv.BpmEnvironment): Environment used to read the base URI of the server.
        baseHost (str): Base URL of the server (scheme and host).
        userName (str): User name for HTTP basic authentication.
        userPassword (str): Password for HTTP basic authentication.
    Returns:
        str: The CSRF token, or None if the login failed (status code >= 300), the response is not valid JSON or has no 'csrf_token' key.
    Raises:
        requests.exceptions.RequestException: on network errors (including ConnectionError and Timeout) of the POST request.
        TypeError: if baseHost or the configured base URI is not a string (e.g. None).
    """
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
    """Read a property from a dictionary and strip surrounding whitespace.

    A missing key (KeyError) is handled and results in None.

    Args:
        item (dict): Dictionary to read from.
        key (str): Key of the property.
    Returns:
        str: The stripped value, or None if the key is missing or the value is None.
    Raises:
        AttributeError: if the value is not None and not a string.
        TypeError: if item is not subscriptable.
    """
    try:
        t = item[key]
        if t != None:
            return t.strip()
    except KeyError:
        pass
    return None

def getUserNumber( userId : str ):
    # error if empty or first char is a number
    """Split a user id into its name prefix and its trailing number.

    Only the first sequence of digits is used for the number.

    Args:
        userId (str): User id such as 'user12'; it must not start with a digit and must end with a digit.
    Returns:
        dict: {'name': str, 'number': int} with the text before the first digit sequence and the integer value of that sequence, or None if userId is empty, starts with a digit or does not end with a digit.
    Raises:
        TypeError: if userId is not a string (e.g. a number).
    """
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
    """Parse a user range definition such as 'user1..user10'.

    Errors in the range definition are logged and terminate the process with sys.exit().

    Args:
        userId (str): User id or range definition; None is accepted and means no range.
    Returns:
        dict: {'infoFrom': dict, 'infoTo': dict}, where each value is the result of getUserNumber(), or None if userId is None or does not contain '..'.
    Raises:
        SystemExit: if the range is malformed (not exactly two segments), the names are invalid or differ, or the first number is greater than the second (an error is logged first).
        AttributeError: if userId is not None and not a string.
    """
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
    """Return the list of user names defined by userId, a single name or a range like 'user1..user10'.

    Args:
        userId (str): Single user name or range definition.
    Returns:
        list[str]: The user names of the range (both ends included), or a list containing only userId if it is not a range.
    Raises:
        SystemExit: if the range definition is not valid (see usersRange()).
        AttributeError: if userId is not None and not a string.
    """
    rangeOfUsers = usersRange( userId )
    if rangeOfUsers == None:
        return [userId]
    infoFrom = rangeOfUsers["infoFrom"]
    infoTo = rangeOfUsers["infoTo"]
    return [infoFrom["name"]+str(num) for num in range(infoFrom["number"], infoTo["number"] + 1)]

def _isBawTraditional( bpmEnvironment : bpmEnv.BpmEnvironment ):
    """Check whether BAW is deployed in traditional mode.

    Args:
        bpmEnvironment (bawEnv.BpmEnvironment): Environment holding the BAW deployment mode setting.
    Returns:
        bool: True if the deployment mode is traditional, False otherwise (including when it is not configured).
    Raises:
        None. (missing configuration values are returned as None)
    """
    runTraditional = False

    # runMode = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_TASK_LIST_STRATEGY)    
    # if runMode == bpmEnv.BpmEnvironment.valBAW_TASK_LIST_STRATEGY_STANDALONE:
    #     runTraditional = True
    runMode = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_DEPLOYMENT_MODE)    
    if runMode == bpmEnv.BpmEnvironment.valBAW_DEPLOYMENT_MODE_TRADITIONAL:
        runTraditional = True
    return runTraditional

def _loginZen(bpmEnvironment : bpmEnv.BpmEnvironment, userName = None, userPassword = None):
    """Log in to Zen/IAM and obtain the Zen access token.

    Performs two HTTP calls with TLS verification disabled: a password grant on the IAM identity token endpoint, then a validation call on the base host.

    Args:
        bpmEnvironment (bawEnv.BpmEnvironment): Environment providing the IAM host, base host and, if needed, the power user credentials.
        userName (str): User name; if None (or userPassword is None) the configured power user credentials are used.
        userPassword (str): User password; see userName.
    Returns:
        str: The Zen access token, or None if the identity token request or the Zen validation request does not return status 200.
    Raises:
        requests.exceptions.RequestException: on network errors (including ConnectionError and Timeout) of the HTTP requests.
        ValueError: if a 200 response body is not valid JSON (requests.exceptions.JSONDecodeError).
        KeyError: if a 200 response lacks 'access_token' or 'accessToken'.
    """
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
    """Log in to a traditional BAW server using HTTP basic authentication.

    Calls the 'user/current' REST endpoint with TLS verification disabled.

    Args:
        bpmEnvironment (bawEnv.BpmEnvironment): Environment providing the base host and base URI of the server.
        userName (str): User name.
        userPassword (str): User password.
    Returns:
        requests.cookies.RequestsCookieJar: The session cookies of the response when the status is 200, or None otherwise (the error is logged).
    Raises:
        requests.exceptions.RequestException: on network errors (including ConnectionError and Timeout) of the GET request.
    """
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
    """Log in with the configured power user.

    Uses the traditional login with a Basic Authorization header or the Zen login with a Bearer token, depending on the deployment mode.

    Args:
        bpmEnvironment (bawEnv.BpmEnvironment): Environment providing the deployment mode, the server URLs and the power user credentials.
    Returns:
        tuple: (loggedIn, authorizationBearerToken, cookieTraditional, headers) where loggedIn (bool) tells whether the login succeeded, authorizationBearerToken (str) is the Zen token (None in traditional mode or on failure), cookieTraditional (RequestsCookieJar) holds the cookies (None in Zen mode or on failure) and headers (dict) are the REST headers, with 'Authorization' set when logged in.
    Raises:
        requests.exceptions.RequestException: on network errors during the login requests.
        ValueError: if a login response is not valid JSON (Zen mode).
        KeyError: if a Zen login response lacks the expected token keys.
        AttributeError: if the power user name or password is not configured (None) in traditional mode.
        UnicodeEncodeError: if the credentials cannot be encoded as latin1 in traditional mode.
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
