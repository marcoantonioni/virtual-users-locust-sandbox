"""
https://opensource.org/license/mit/
MIT License

Author: Antonioni Marco

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""

import bawsys.bawCommandLineManager as clpm
from bawsys import bawEnvironment as bpmEnv
from bawsys import bawSystem as bawSys
import requests, sys, logging, csv
from json import JSONDecodeError
from urllib.parse import quote
from bawsys import bawUtils as bawUtils 

class GroupsTeamsManager:
    """Manager that adds or removes users to BAW groups and team bindings, reading the definitions from CSV files.

    At construction it logs in with the power user (and, for non traditional deployments, obtains the CSRF token needed by the team bindings operations). The groups and teams defined on the server are queried, the CSV archives are read and the requested operation is applied through the BAW REST APIs.

    Attributes:
        appAcronym (str): Acronym of the process application, read from the environment, None until a query method runs.
        appName (str): Name of the process application, None until _queryGroupList() runs.
        appSnapName (str): Name of the application snapshot, None until a query method runs.
        appSnapTip (str): Value of the 'use tip' environment setting, None until a query method runs.
        useTip (bool): True if the tip snapshot is used (team bindings cannot be changed in that case).
        loggedIn (bool): True if the power user login (and the CSRF token retrieval) succeeded.
        authorizationBearerToken (str): Bearer token of the power user in Zen mode, None otherwise.
        cookieTraditional (requests.cookies.RequestsCookieJar): Login cookies in traditional mode, None otherwise.
        csrfToken (str): CSRF token required by the team bindings operations, None in traditional mode or on failure.
        bpmEnvironment (bawsys.bawEnvironment.BpmEnvironment): The BAW environment configuration.
        listOfGroups (list): The bawSys.BpmGroupOperate objects read from the groups archive.
        dictOfGroups (dict): Groups defined on the server, group name (str) -> bawSys.BpmGroupInfo.
        filteredListOfGroupsInfo (list): The bawSys.BpmGroupInfo objects of the groups to operate on.
        listOfTeams (list): The bawSys.TeamBindingOperate objects read from the teams archive.
        dictOfTeams (dict): Team bindings defined on the server, team name (str) -> bawSys.TeamBindingInfo.
        filteredListOfTeamInfo (list): The bawSys.TeamBindingInfo objects of the teams to operate on.
    """

    def __init__(self, bpmEnvironment : bpmEnv.BpmEnvironment):
        """Initialize the manager, log in with the power user and, if needed, get the CSRF token.

        For non traditional deployments the CSRF token is requested and loggedIn becomes False if it cannot be obtained.

        Args:
            bpmEnvironment (bawsys.bawEnvironment.BpmEnvironment): The BAW environment with the server URLs and the power user credentials.
        Returns:
            None
        Raises:
            requests.exceptions.RequestException: on network errors (including ConnectionError and Timeout) during the login requests.
            ValueError: if a login response is not valid JSON.
            KeyError: if a login response lacks the expected token keys.
            AttributeError: if the power user name or password is not configured (None) in traditional mode.
            UnicodeEncodeError: if the credentials cannot be encoded as latin1 in traditional mode.
            TypeError: if the server base host or base URI is not configured (None) when the CSRF token is requested.
        """
        self.appAcronym = None
        self.appName = None
        self.appSnapName = None 
        self.appSnapTip = None
        self.useTip = False

        self.loggedIn = False
        self.authorizationBearerToken : str = None
        self.cookieTraditional = None
        self.csrfToken = None
        self.bpmEnvironment = bpmEnvironment
        self._headers = {'Content-Type': 'application/json', 'Accept': 'application/json'}

        self.listOfGroups = []
        self.dictOfGroups = {}
        self.filteredListOfGroupsInfo = []
        
        self.listOfTeams = []
        self.dictOfTeams = {}
        self.filteredListOfTeamInfo = []

        self.loggedIn, self.authorizationBearerToken, self.cookieTraditional, self._headers = bawSys.loginPowerUser(bpmEnvironment)
        if self.loggedIn and not bawSys._isBawTraditional(bpmEnvironment):
            # BPMCSRFToken is required by team bindings operations
            userName = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_POWER_USER_NAME)
            userPassword = bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_POWER_USER_PASSWORD)
            baseHost : str = bawUtils.removeSlash(bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_BASE_HOST), False)
            self.csrfToken = bawSys._csrfToken(bpmEnvironment, baseHost, userName, userPassword)
            self.loggedIn = self.csrfToken != None

    def _dumpError(self, context, response):
        """Log the error of a failed BAW REST response.

        The error message is read from the 'Data'/'errorMessage' keys of the JSON body; JSON decoding errors and missing keys are handled and logged as errors.

        Args:
            context (str): Name of the operation that failed, used as prefix of the log message.
            response (requests.Response): The failed HTTP response.
        Returns:
            None
        Raises:
            TypeError: if the JSON body is not a dict (a key lookup on it is not possible).
        """
        bpmErrorMessage = ''
        try:
            try:
                jsObj = response.json()
                data = jsObj["Data"]
                bpmErrorMessage = data["errorMessage"]
            except KeyError:
                pass

            logging.error("%s Error, status %d, message %s", context, response.status_code, bpmErrorMessage)

        except JSONDecodeError:
            logging.error("%s Error, response could not be decoded as JSON, status %d", context, response.status_code)
        except KeyError:
            logging.error("%s Error, response did not contain expected key 'Data', 'errorMessage', status %d", context, response.status_code)

    #============================================================
    # Groups
    #============================================================
    def _readGroupsArchive(self, fullPathName : str):
        """Read the groups archive CSV file and prepare the groups to operate on.

        Each line (columns GROUP and USER) is skipped if the group name starts with '#'; the user names may contain ranges that are expanded. Groups that are not present on the server (dictOfGroups) are logged as warning and skipped. The attributes listOfGroups and filteredListOfGroupsInfo are updated.

        Args:
            fullPathName (str): The full path name of the groups archive CSV file.
        Returns:
            bool: Always True when the file is processed.
        Raises:
            TypeError: if fullPathName is None.
            OSError: if the file cannot be opened or read (for example FileNotFoundError).
            UnicodeDecodeError: if the file content cannot be decoded.
            csv.Error: if the file is not a valid CSV file.
            AttributeError: if the GROUP column is missing in a line.
            SystemExit: if a user range definition is not valid.
        """
        # legge file e crea oggetto lista gruppi
        with open(fullPathName,'r') as data:
            for item in csv.DictReader(data, skipinitialspace=True):
                groupName = bawSys.preparePropertyItem(item, 'GROUP')
                userName = bawSys.preparePropertyItem(item, 'USER')

                # trim, if teamName empty or start with # then skip line
                if groupName != "":
                    groupName = groupName.strip()
                if groupName.startswith("#") == False:

                    usersList = bawSys.expandUserNames(userName)

                    # crea oggetto Gruppo e associa utenze
                    try:
                        bpmGrpInfo : bawSys.BpmGroupInfo = self.dictOfGroups[groupName]
                        group = bawSys.BpmGroupOperate(groupName, usersList)
                        self.listOfGroups.append(group)
                        if bpmGrpInfo.operateGroup == None:
                            bpmGrpInfo.operateGroup = group
                        else:
                            if bpmGrpInfo.operateGroup.members != None:
                                bpmGrpInfo.operateGroup.members = bpmGrpInfo.operateGroup.members + group.members
                            else:
                                bpmGrpInfo.operateGroup.members = [] + group.members
                                
                        self.filteredListOfGroupsInfo.append(bpmGrpInfo)
                    except KeyError:
                        logging.warning("_readGroupsArchive error, group '%s' not present on server, skipped", groupName)

        return True
    
    def _queryGroupList(self):
        """Query the list of groups defined on the BAW server.

        It also reads the process application settings from the environment and fills dictOfGroups. A non successful response is logged and False is returned.

        Args:
            None
        Returns:
            bool: True if the groups were retrieved, False if the server returned a status code other than 200.
        Raises:
            requests.exceptions.RequestException: on network errors (including ConnectionError and Timeout) of the GET request.
            ValueError: if the response body is not valid JSON.
            KeyError: if the response or a group lacks the expected keys.
            TypeError: if the response is not a JSON object or the error response cannot be read.
        """
        ok = False
        # legge lista gruppi da server
        hostUrl : str = bawUtils.removeSlash(self.bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_BASE_HOST), False)
        baseUri : str = bawUtils.removeSlash(self.bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_BASE_URI_SERVER), False)

        self.appAcronym : str = self.bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_PROCESS_APPLICATION_ACRONYM)
        self.appName : str = self.bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_PROCESS_APPLICATION_NAME)
        self.appSnapName : str = self.bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_PROCESS_APPLICATION_SNAPSHOT_NAME)
        self.appSnapTip : str = self.bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_PROCESS_APPLICATION_SNAPSHOT_USE_TIP)
        self.useTip = False
        if (self.appSnapTip or "").lower() == "true":
            self.useTip = True
        if self.appSnapName == None or self.appSnapName == "":
            self.useTip = True

        if baseUri == None:
            baseUri = ""
        uriBaseRest = baseUri+"/rest/bpm/wle/v1"

        urlGroups = hostUrl+uriBaseRest+"/groups?includeDeleted=false&parts=all"
        response = requests.get(url=urlGroups, headers=self._headers, verify=False, timeout=bawUtils.HTTP_TIMEOUT)
        if response.status_code == 200:
            data = response.json()["data"]
            groups = data["groups"]
            #print(json.dumps(groups, indent=2))
            for g in groups:
                grpInfo : bawSys.BpmGroupInfo = bawSys.BpmGroupInfo(g)
                self.dictOfGroups[grpInfo.groupName] = grpInfo

                # print(grpInfo.groupName)
            ok = True
        else:
            self._dumpError("_queryGroupList", response)

        return ok

    def _operateGroups(self, mode : str):
        """Add or remove the members of the filtered groups on the BAW server.

        For each group a PUT request is sent for each user. On a response with status code 300 or higher the error is logged and the process terminates.

        Args:
            mode (str): Operation mode, 'remove' (case insensitive) removes the members, any other value adds them.
        Returns:
            bool: Always True when all the operations were completed.
        Raises:
            AttributeError: if mode is None.
            requests.exceptions.RequestException: on network errors (including ConnectionError and Timeout) of the PUT requests.
            TypeError: if a user name is None.
            SystemExit: if the server answers with a status code of 300 or higher.
        """
        hostUrl : str = bawUtils.removeSlash(self.bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_BASE_HOST), False)
        baseUri : str = bawUtils.removeSlash(self.bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_BASE_URI_SERVER), False)
        if baseUri == None:
            baseUri = ""
        uriBaseRest = baseUri+"/rest/bpm/wle/v1"

        # itera su lista gruppi filtrata e aggiunge/rimuove elenco utenze
        grpInfo : bawSys.BpmGroupInfo = None
        for grpInfo in self.filteredListOfGroupsInfo:
            action = "addMember"
            if mode.lower() == "remove":
                action = "removeMember"
            grpName = grpInfo.groupName
            opGrp : bawSys.BpmGroupOperate = grpInfo.operateGroup
            if opGrp.members != None:
                print("Updating group", grpName)
                for user in opGrp.members:
                    urlGroup = hostUrl+uriBaseRest+"/group/"+quote(grpName, safe="")+"?action="+action+"&user="+quote(user, safe="")+"&parts=none"
                    response = requests.put(url=urlGroup, headers=self._headers, verify=False, timeout=bawUtils.HTTP_TIMEOUT)
                    if response.status_code >= 300:
                        self._dumpError("_operateGroups", response)
                        sys.exit()
        return True
    
    def manageGroups(self, fullPathName: str, mode: str):
        """Add or remove the users of a groups file to the groups of the BAW server.

        It queries the groups of the server, reads the groups archive and operates on the groups; the steps stop at the first failure.

        Args:
            fullPathName (str): The full path name of the groups CSV file.
            mode (str): Operation mode, 'remove' (case insensitive) removes the users, any other value adds them.
        Returns:
            bool: True if the groups operations were completed, False if the groups query failed.
        Raises:
            requests.exceptions.RequestException: on network errors (including ConnectionError and Timeout).
            ValueError: if a response body is not valid JSON.
            KeyError: if a response lacks the expected keys.
            TypeError: if fullPathName is None or a response/user value has an unexpected type.
            OSError: if the groups file cannot be opened or read.
            UnicodeDecodeError: if the groups file cannot be decoded.
            csv.Error: if the groups file is not a valid CSV file.
            AttributeError: if the GROUP column is missing or mode is None.
            SystemExit: if a user range is not valid or the server rejects a group update.
        """
        if self._queryGroupList() == True:
            if self._readGroupsArchive(fullPathName) == True:            
                if self._operateGroups(mode) == True:
                    print("Completed groups operations")
                    return True
        return False

    #============================================================
    # Teams
    #============================================================

    def _readTeamsArchive(self, fullPathName : str):
        """Read the teams archive CSV file and prepare the team bindings to operate on.

        Each line (columns TEAM, GROUP, USER and MANAGER) is skipped if the team name starts with '#'; the user names may contain ranges that are expanded. Teams that are not present on the server (dictOfTeams) are logged as warning and skipped. The attributes listOfTeams and filteredListOfTeamInfo are updated.

        Args:
            fullPathName (str): The full path name of the teams archive CSV file.
        Returns:
            bool: Always True when the file is processed.
        Raises:
            TypeError: if fullPathName is None.
            OSError: if the file cannot be opened or read (for example FileNotFoundError).
            UnicodeDecodeError: if the file content cannot be decoded.
            csv.Error: if the file is not a valid CSV file.
            AttributeError: if the TEAM column is missing in a line.
            SystemExit: if a user range definition is not valid.
        """
        # legge file e crea oggetto lista gruppi
        with open(fullPathName,'r') as data:
            for item in csv.DictReader(data, skipinitialspace=True):
                teamName = bawSys.preparePropertyItem(item, 'TEAM')
                groupName = bawSys.preparePropertyItem(item, 'GROUP')
                userName = bawSys.preparePropertyItem(item, 'USER')
                managerGroup = bawSys.preparePropertyItem(item, 'MANAGER')

                # trim, if teamName empty or start with # then skip line
                if teamName != "":
                    teamName = teamName.strip()
                if teamName.startswith("#") == False:
                    usersList = bawSys.expandUserNames(userName)

                    # crea oggetto Team e associa utenze
                    try:
                        bpmTeamInfo : bawSys.TeamBindingInfo = self.dictOfTeams[teamName]
                        team = bawSys.TeamBindingOperate(teamName, groupName, usersList, managerGroup)
                        self.listOfTeams.append(team)
                        if bpmTeamInfo.operateTeam == None:
                            if len(team.members) == 1 and team.members[0] == None:
                                team.members = []
                            if len(team.groups) == 1 and team.groups[0] == None:
                                team.groups = []
                            bpmTeamInfo.operateTeam = team
                        else:
                            bpmTeamInfo.operateTeam.managerGroup = managerGroup
                            if groupName != None and groupName != "":
                                if bpmTeamInfo.operateTeam.groups != None:
                                    bpmTeamInfo.operateTeam.groups = bpmTeamInfo.operateTeam.groups + [groupName]
                                else:
                                    bpmTeamInfo.operateTeam.groups = [groupName]

                            if bpmTeamInfo.operateTeam.members != None:
                                bpmTeamInfo.operateTeam.members = bpmTeamInfo.operateTeam.members + usersList
                            else:
                                bpmTeamInfo.operateTeam.members = [] + usersList                
                        self.filteredListOfTeamInfo.append(bpmTeamInfo)
                    except KeyError:
                        logging.warning("_readTeamsArchive error, Team '%s' not present on server, skipped", teamName)

        return True
    
    def _queryTeamList(self):
        """Query the team bindings of the application snapshot from the BAW server.

        It reads the process application settings from the environment, sets the CSRF token header and fills dictOfTeams. Team bindings cannot be operated on the tip snapshot, in that case an error is logged and False is returned; a non successful response is logged and False is returned.

        Args:
            None
        Returns:
            bool: True if the team bindings were retrieved, False if the tip snapshot is configured or the server returned a status code other than 200.
        Raises:
            TypeError: if the application acronym is not configured (None) or the error response cannot be read.
            requests.exceptions.RequestException: on network errors (including ConnectionError and Timeout) of the GET request.
            ValueError: if the response body is not valid JSON.
            KeyError: if the response or a team binding lacks the expected keys.
        """
        ok = False
        # legge lista gruppi da server
        hostUrl : str = bawUtils.removeSlash(self.bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_BASE_HOST), False)
        baseUri : str = bawUtils.removeSlash(self.bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_BASE_URI_SERVER), False)

        self.appAcronym : str = self.bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_PROCESS_APPLICATION_ACRONYM)
        self.appSnapName : str = self.bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_PROCESS_APPLICATION_SNAPSHOT_NAME)
        self.appSnapTip : str = self.bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_PROCESS_APPLICATION_SNAPSHOT_USE_TIP)
        self.useTip = False
        if (self.appSnapTip or "").lower() == "true":
            self.useTip = True
        if self.appSnapName == None or self.appSnapName == "":
            self.useTip = True
        if self.useTip == True:
            logging.error("Cannot operate on team bindings with Tip configuration, change the configuration to point to a NON tip snapshot")
            return False

        if baseUri == None:
            baseUri = ""

        uriBaseRest = baseUri+"/ops/std/bpm/containers"

        self._headers['BPMCSRFToken'] = self.csrfToken

        urlTeamBindings = hostUrl+uriBaseRest+"/"+self.appAcronym+"/versions/"+self.appSnapName+"/team_bindings"
        response = requests.get(url=urlTeamBindings, headers=self._headers, verify=False, timeout=bawUtils.HTTP_TIMEOUT)
        if response.status_code == 200:
            team_bindings = response.json()["team_bindings"]
            for t in team_bindings:
                teamInfo : bawSys.TeamBindingInfo = bawSys.TeamBindingInfo(t)
                self.dictOfTeams[teamInfo.name] = teamInfo
            ok = True
        else:
            self._dumpError("_queryTeamList", response)

        return ok

    def _operateTeams(self, mode : str):
        """Update users, groups and manager of the filtered team bindings on the BAW server.

        For each team a POST (add) or a DELETE (remove) request is sent; the loop stops at the first response with status code 300 or higher, which is logged.

        Args:
            mode (str): Operation mode, 'add' (case insensitive) adds users, groups and manager, any other value removes them.
        Returns:
            bool: True if all the team bindings were updated, False if the server answered with a status code of 300 or higher.
        Raises:
            AttributeError: if mode is None.
            TypeError: if the application acronym or snapshot name is not configured (None) or a team has no members list.
            requests.exceptions.RequestException: on network errors (including ConnectionError and Timeout) of the POST or DELETE requests.
        """
        ok = True
        # legge lista gruppi da server
        hostUrl : str = bawUtils.removeSlash(self.bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_BASE_HOST), False)
        baseUri : str = bawUtils.removeSlash(self.bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_BASE_URI_SERVER), False)
        self.appAcronym : str = self.bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_PROCESS_APPLICATION_ACRONYM)
        self.appSnapName : str = self.bpmEnvironment.getValue(bpmEnv.BpmEnvironment.keyBAW_PROCESS_APPLICATION_SNAPSHOT_NAME)
        if baseUri == None:
            baseUri = ""
        uriBaseRest = baseUri+"/ops/std/bpm/containers"
        self._headers['BPMCSRFToken'] = self.csrfToken
        urlTeamBindingsBase = hostUrl+uriBaseRest+"/"+self.appAcronym+"/versions/"+self.appSnapName+"/team_bindings/"

        teamInfo : bawSys.TeamBindingInfo = None 
        for teamInfo in self.filteredListOfTeamInfo:
            urlUpdate = urlTeamBindingsBase + quote(teamInfo.name, safe="")
            print("Updating team [",teamInfo.name,"] users[",len(teamInfo.operateTeam.members),"] groups[",len(teamInfo.operateTeam.groups),"]")
            response = None
            data = {}
            if mode.lower() == 'add':
                data["set_auto_refresh_enabled"] = True
                if teamInfo.operateTeam.members != None:
                    data["add_users"] = teamInfo.operateTeam.members
                if teamInfo.operateTeam.groups != None:
                    data["add_groups"] = teamInfo.operateTeam.groups
                if teamInfo.operateTeam.managerGroup != None:
                    data["add_manager"] = teamInfo.operateTeam.managerGroup

                # print(json.dumps(data, indent = 2))

                response = requests.post(url=urlUpdate, headers=self._headers, json=data, verify=False, timeout=bawUtils.HTTP_TIMEOUT)
            else:
                if teamInfo.operateTeam.members != None:
                    data["remove_users"] = teamInfo.operateTeam.members
                if teamInfo.operateTeam.groups != None:
                    data["remove_groups"] = teamInfo.operateTeam.groups
                if teamInfo.operateTeam.managerGroup != None:
                    data["remove_manager"] = teamInfo.operateTeam.managerGroup

                # print(json.dumps(data, indent = 2))

                response = requests.delete(url=urlUpdate, headers=self._headers, json=data, verify=False, timeout=bawUtils.HTTP_TIMEOUT)
            
            if response.status_code >= 300:
                self._dumpError("_operateTeams", response)
                ok = False
                break

        return ok
    
    def manageTeams(self, fullPathName: str, mode: str):
        """Add or remove the users, groups and manager of a teams file to the team bindings of the BAW server.

        It queries the team bindings of the server, reads the teams archive and operates on the teams; the steps stop at the first failure.

        Args:
            fullPathName (str): The full path name of the teams CSV file.
            mode (str): Operation mode, 'add' (case insensitive) adds the items, any other value removes them.
        Returns:
            bool: True if the teams operations were completed, False if a step failed (tip snapshot configured, query or update error).
        Raises:
            requests.exceptions.RequestException: on network errors (including ConnectionError and Timeout).
            ValueError: if a response body is not valid JSON.
            KeyError: if a response lacks the expected keys.
            TypeError: if fullPathName is None, a required configuration value is None or a response has an unexpected type.
            OSError: if the teams file cannot be opened or read.
            UnicodeDecodeError: if the teams file cannot be decoded.
            csv.Error: if the teams file is not a valid CSV file.
            AttributeError: if the TEAM column is missing or mode is None.
            SystemExit: if a user range definition is not valid.
        """
        if self._queryTeamList() == True:
            if self._readTeamsArchive(fullPathName) == True:            
                if self._operateTeams(mode) == True:
                    print("Completed teams operations")
                    return True
        return False

def manageGroupsTeams(argv):
    """Manage groups and teams of a BAW environment from the command line arguments.

    Options: -e/--environment environment file, -o/--operation operation to apply ('add' or 'remove'), -g/--groups groups CSV file, -t/--teams teams CSV file. If the arguments are not valid, or argv is None, a usage message is printed; if the login fails 'Not logged in' is printed.

    Args:
        argv (list): The command line arguments (without the script name), or None.
    Returns:
        None
    Raises:
        TypeError: if the environment file (-e) is not given or a required configuration value is None.
        OSError: if the environment, groups or teams file cannot be opened or read.
        requests.exceptions.RequestException: on network errors (including ConnectionError and Timeout).
        ValueError: if a response body is not valid JSON or a file cannot be decoded.
        KeyError: if a response lacks the expected keys.
        AttributeError: if a mandatory column is missing in the CSV files or a credential is not configured.
        UnicodeEncodeError: if the credentials cannot be encoded as latin1 in traditional mode.
        csv.Error: if a CSV file is not valid.
        SystemExit: if a user range is not valid or the server rejects a group update.
    """
    ok = False
    if argv != None:
        bpmEnvironment : bpmEnv.BpmEnvironment = bpmEnv.BpmEnvironment()
        cmdLineMgr = clpm.CommandLineParamsManager()
        cmdLineMgr.builDictionary(argv, "e:o:g:t:", ["environment=", "operation=", "groups=", "teams="])
        if cmdLineMgr.isExit() == False:
            ok = True
            _fullPathBawEnv = cmdLineMgr.getParam("e", "environment")
            _operation = cmdLineMgr.getParam("o", "operation")
            _fullPathGroupFile = cmdLineMgr.getParam("g", "groups")
            _fullPathTeamsFile = cmdLineMgr.getParam("t", "teams")
            
            bpmEnvironment.loadEnvironment(_fullPathBawEnv)
            bpmEnvironment.dumpValues()

            gtMgr = GroupsTeamsManager(bpmEnvironment)
            if gtMgr.loggedIn == True:
                if _operation != None:
                    if _fullPathGroupFile != None:
                        print("Working on Groups [",_operation,"]...")
                        gtMgr.manageGroups(_fullPathGroupFile, _operation)
                    if _fullPathTeamsFile != None:
                        print("Working on Teams[",_operation,"]...")

                        gtMgr.manageTeams(_fullPathTeamsFile, _operation)
            else:
                print("Not logged in")
    if ok == False:
        print("Wrong arguments, use -e param to specify environment file")


def main(argv):
    """Entry point of the script: set the log level to INFO and manage groups and teams.

    Args:
        argv (list): The command line arguments (without the script name), see manageGroupsTeams().
    Returns:
        None
    Raises:
        BaseException: any exception raised by manageGroupsTeams(), for example OSError, TypeError, KeyError, ValueError, requests.exceptions.RequestException or SystemExit.
    """
    logger = logging.getLogger('root')
    logger.setLevel(logging.INFO)    
    manageGroupsTeams(argv)

if __name__ == "__main__":
    main(sys.argv[1:])
